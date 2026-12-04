"""Rapprochement DSN / récapitulatif de paie / FEC : valeurs, écarts, statuts.

Tout est calculé par le code, sans modèle : chaque chiffre de la feuille de
travail vient d'ici. Les contrôles (quelle ligne du récapitulatif, quel
total de la DSN, quels comptes du FEC) sont lus dans
`controles/rapprochement.toml`, pas écrits dans le code.

Le récapitulatif est annuel : le rapprochement à trois sources porte sur
l'exercice. La DSN et le FEC étant mensuels, `monthlyDetail` les compare
aussi mois par mois, pour voir où naît un écart.
"""

import tomllib
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from revue_paie.dsn import DsnTotals, readDsn, totalsByMonth, yearTotals
from revue_paie.errors import ControlsError, RecapError
from revue_paie.fec import FecEntry, Movement, movementsByMonth, readFec
from revue_paie.recap import Recap, findCode, findLine, normalize, readRecap

STATUS_OK = "OK"
STATUS_GAP = "Écart > seuil"
STATUS_INCOMPLETE = "Incomplet"

DSN_FIELDS: dict[str, Callable[[DsnTotals], Decimal]] = {
    "brut": lambda t: t.grossPay,
    "net_imposable": lambda t: t.netTaxable,
    "pas": lambda t: t.withholdingTax,
    "net_verse": lambda t: t.netPaid,
    "versements_organismes": lambda t: sum(t.organismPayments.values(), Decimal(0)),
}
FEC_SIDES: dict[str, Callable[[Movement], Decimal]] = {
    "debit": lambda m: m.debit,
    "credit": lambda m: m.credit,
    "debit_moins_credit": lambda m: m.debit - m.credit,
    "credit_moins_debit": lambda m: m.credit - m.debit,
}


@dataclass(frozen=True)
class RecapSource:
    column: str  # en-tête normalisé, pour la recherche
    columnLabel: str  # en-tête tel qu'écrit dans les contrôles, pour la feuille
    label: str | None = None
    occurrence: int = 1
    code: str | None = None


@dataclass(frozen=True)
class FecSource:
    accounts: tuple[str, ...]
    side: str


@dataclass(frozen=True)
class Control:
    controlId: str
    label: str
    recap: RecapSource | None
    dsnField: str | None
    fec: FecSource | None


@dataclass(frozen=True)
class Controls:
    controls: tuple[Control, ...]
    openingJournals: tuple[str, ...]


@dataclass(frozen=True)
class Sources:
    """Les trois sources lues, sans donnée nominative."""

    recap: Recap
    dsnByMonth: dict[str, DsnTotals]
    fecEntries: list[FecEntry]
    # Début de l'exercice suivant, s'il a été demandé au client. Lu par le
    # skill pour situer une écriture ; n'entre jamais dans le rapprochement.
    nextFecEntries: list[FecEntry] = field(default_factory=list)


@dataclass(frozen=True)
class ReconciliationLine:
    """Une ligne de l'onglet Rapprochement. `None` : source non concernée."""

    control: Control
    recap: Decimal | None
    dsn: Decimal | None
    fec: Decimal | None
    recapMinusDsn: Decimal | None
    dsnMinusFec: Decimal | None
    recapMinusFec: Decimal | None
    status: str


@dataclass(frozen=True)
class MonthlyLine:
    """Une ligne de l'onglet Détail mensuel : DSN contre FEC, un mois."""

    control: Control
    month: str
    dsn: Decimal
    fec: Decimal
    gap: Decimal


def readSources(
    dsnPaths: list[Path],
    fecPath: Path,
    recapPath: Path,
    nextFecPath: Path | None = None,
) -> Sources:
    """Lit les trois sources ; chaque lecteur écarte déjà les données nominatives.

    `nextFecPath` : FEC du début de l'exercice suivant, facultatif.
    """
    return Sources(
        recap=readRecap(recapPath),
        dsnByMonth=totalsByMonth([readDsn(path) for path in dsnPaths]),
        fecEntries=readFec(fecPath),
        nextFecEntries=readFec(nextFecPath) if nextFecPath else [],
    )


def loadControls(path: Path) -> Controls:
    """Lit et valide le fichier de contrôles. Lève `ControlsError`."""
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise ControlsError(f"Contrôles illisibles : {path.name} ({error}).") from error

    controls = []
    seen = set()
    for raw in data.get("controle", []):
        controlId = raw.get("id")
        if not controlId or controlId in seen:
            raise ControlsError(f"{path.name} : id absent ou répété ({controlId}).")
        seen.add(controlId)
        control = Control(
            controlId=controlId,
            label=raw.get("libelle", controlId),
            recap=_recapSource(raw.get("recap"), controlId, path),
            dsnField=_dsnField(raw.get("dsn"), controlId, path),
            fec=_fecSource(raw.get("fec"), controlId, path),
        )
        sources = [control.recap, control.dsnField, control.fec]
        if sum(source is not None for source in sources) < 2:
            raise ControlsError(
                f"{path.name}, contrôle {controlId} : au moins deux sources attendues."
            )
        controls.append(control)
    if not controls:
        raise ControlsError(f"{path.name} : aucun contrôle [[controle]].")
    return Controls(
        controls=tuple(controls),
        openingJournals=tuple(data.get("journaux_a_nouveaux", [])),
    )


def reconcile(
    controls: Controls, sources: Sources, threshold: Decimal
) -> list[ReconciliationLine]:
    """Valeur de chaque source, écarts deux à deux, statut au regard du seuil."""
    year = yearTotals(sources.dsnByMonth)
    entries = _withoutOpening(sources.fecEntries, controls.openingJournals)
    lines = []
    for control in controls.controls:
        recap = _recapValue(control, sources.recap)
        dsn = DSN_FIELDS[control.dsnField](year) if control.dsnField else None
        fec = (
            sum(_fecByMonth(control, entries).values(), Decimal(0))
            if control.fec
            else None
        )
        gaps = (_gap(recap, dsn), _gap(dsn, fec), _gap(recap, fec))
        known = [gap for gap in gaps if gap is not None]
        # Une source prévue mais introuvable (ligne ou case vide) : le
        # contrôle n'est pas fait, et il ne doit pas paraître réussi.
        missing = control.recap is not None and recap is None
        if missing or not known:
            status = STATUS_INCOMPLETE
        elif any(abs(gap) > threshold for gap in known):
            status = STATUS_GAP
        else:
            status = STATUS_OK
        lines.append(
            ReconciliationLine(
                control=control,
                recap=recap,
                dsn=dsn,
                fec=fec,
                recapMinusDsn=gaps[0],
                dsnMinusFec=gaps[1],
                recapMinusFec=gaps[2],
                status=status,
            )
        )
    return lines


def monthlyDetail(controls: Controls, sources: Sources) -> list[MonthlyLine]:
    """DSN contre FEC, mois par mois, pour les contrôles qui ont les deux."""
    entries = _withoutOpening(sources.fecEntries, controls.openingJournals)
    lines = []
    for control in controls.controls:
        if control.dsnField is None or control.fec is None:
            continue
        fecByMonth = _fecByMonth(control, entries)
        months = sorted(set(sources.dsnByMonth) | set(fecByMonth))
        for month in months:
            totals = sources.dsnByMonth.get(month)
            dsn = DSN_FIELDS[control.dsnField](totals) if totals else Decimal(0)
            fec = fecByMonth.get(month, Decimal(0))
            lines.append(
                MonthlyLine(
                    control=control, month=month, dsn=dsn, fec=fec, gap=dsn - fec
                )
            )
    return lines


def _recapValue(control: Control, recap: Recap) -> Decimal | None:
    source = control.recap
    if source is None:
        return None
    try:
        if source.code is not None:
            line = findCode(recap, source.code)
        else:
            line = findLine(recap, source.label or "", source.occurrence)
    except RecapError:
        return None
    # Case vide : None, pas zéro, sinon la feuille afficherait un faux écart.
    return line.values.get(source.column)


def _fecByMonth(control: Control, entries: list[FecEntry]) -> dict[str, Decimal]:
    side = FEC_SIDES[control.fec.side]
    byMonth: dict[str, Decimal] = {}
    for account in control.fec.accounts:
        for month, movement in movementsByMonth(entries, account).items():
            byMonth[month] = byMonth.get(month, Decimal(0)) + side(movement)
    return dict(sorted(byMonth.items()))


def _withoutOpening(
    entries: list[FecEntry], journals: tuple[str, ...]
) -> list[FecEntry]:
    return [entry for entry in entries if entry.journal not in journals]


def _gap(left: Decimal | None, right: Decimal | None) -> Decimal | None:
    if left is None or right is None:
        return None
    return left - right


def _recapSource(raw: dict | None, controlId: str, path: Path) -> RecapSource | None:
    if raw is None:
        return None
    if "colonne" not in raw or not ("ligne" in raw or "code" in raw):
        raise ControlsError(
            f"{path.name}, contrôle {controlId} : recap demande colonne, et "
            "ligne ou code."
        )
    return RecapSource(
        column=normalize(raw["colonne"]),
        columnLabel=raw["colonne"],
        label=raw.get("ligne"),
        occurrence=int(raw.get("rang", 1)),
        code=str(raw["code"]) if "code" in raw else None,
    )


def _dsnField(raw: str | None, controlId: str, path: Path) -> str | None:
    if raw is not None and raw not in DSN_FIELDS:
        raise ControlsError(
            f"{path.name}, contrôle {controlId} : dsn inconnu ({raw}). "
            f"Valeurs admises : {', '.join(DSN_FIELDS)}."
        )
    return raw


def _fecSource(raw: dict | None, controlId: str, path: Path) -> FecSource | None:
    if raw is None:
        return None
    accounts = raw.get("comptes") or []
    side = raw.get("sens")
    if not accounts or side not in FEC_SIDES:
        raise ControlsError(
            f"{path.name}, contrôle {controlId} : fec demande comptes et un sens "
            f"parmi {', '.join(FEC_SIDES)}."
        )
    return FecSource(accounts=tuple(str(a) for a in accounts), side=side)
