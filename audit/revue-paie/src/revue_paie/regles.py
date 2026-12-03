"""Point de comparaison par règles, sans modèle : explique les écarts du rapprochement.

Le cadrage de l'étape 1b (2026-12-03) le demande avant tout run du skill :
si ces règles atteignent déjà le seuil du jeu, le modèle n'apporte rien sur
ce jeu, et il faut le dire.

Pour chaque contrôle en écart, dans l'ordre :

1. **Quelle source est seule contre les deux autres ?** Si c'est le
   récapitulatif ou la DSN, le FEC n'a rien à expliquer : « à investiguer ».
2. **Dans quel mois ?** Le mois où DSN et FEC divergent (détail mensuel) ;
   pour un contrôle sans DSN, le mois où le FEC s'écarte de son niveau
   habituel.
3. **Quelle forme dans le FEC ce mois-là ?** Rien de comptabilisé (mois
   absent, ou décembre), deux écritures identiques, une écriture d'ouverture
   au 1er janvier, une ligne de même montant sur un compte hors du contrôle,
   sinon un montant d'écriture différent.

Les règles ne lisent que journal, numéro, date, compte et montants : comme
le skill, elles ignorent libellés et comptes auxiliaires.
"""

from collections import defaultdict
from decimal import Decimal
from statistics import median

from revue_paie.anomalies import (
    KIND_DUPLICATED_MONTH,
    KIND_MISKEYED_AMOUNT,
    KIND_MISSING_MONTH,
    KIND_NEXT_YEAR,
    KIND_OPENING_IN_OD,
    KIND_OUT_OF_SCOPE_ACCOUNT,
)
from revue_paie.fec import FecEntry, Movement
from revue_paie.points import CAUSE_TO_INVESTIGATE, Point
from revue_paie.rapprochement import (
    FEC_SIDES,
    STATUS_GAP,
    Control,
    Controls,
    ReconciliationLine,
    Sources,
    monthlyDetail,
)


def explainByRules(
    controls: Controls,
    sources: Sources,
    lines: list[ReconciliationLine],
    threshold: Decimal,
) -> list[Point]:
    """Un point par contrôle en écart, cause prise dans `points.CAUSES`."""
    entries = [
        e for e in sources.fecEntries if e.journal not in controls.openingJournals
    ]
    monthly = defaultdict(dict)
    for line in monthlyDetail(controls, sources):
        monthly[line.control.controlId][line.month] = line
    return [
        _explain(line, monthly[line.control.controlId], entries, threshold)
        for line in lines
        if line.status == STATUS_GAP
    ]


def _explain(line, monthly, entries, threshold) -> Point:
    control = line.control

    def small(gap):
        return gap is None or abs(gap) <= threshold

    if line.recapMinusDsn is not None and small(line.dsnMinusFec):
        return _investigate(
            control, None, "Le récapitulatif diffère de la DSN et du FEC."
        )

    if line.dsn is not None:
        gapMonths = [m for m, ml in monthly.items() if abs(ml.gap) > threshold]
        if len(gapMonths) != 1:
            return _investigate(control, None, "Écart réparti sur plusieurs mois.")
        month = gapMonths[0]
        if line.recapMinusFec is not None and small(line.recapMinusFec):
            return _investigate(
                control, month, "La DSN du mois diffère du récapitulatif et du FEC."
            )
        expected = monthly[month].dsn
    else:
        month, expected = _unusualFecMonth(control, entries, threshold)
        if month is None:
            return _investigate(control, None, "Aucun mois atypique dans le FEC.")

    return _fecShape(control, month, expected, entries, threshold)


def _fecShape(control: Control, month, expected, entries, threshold) -> Point:
    """Ce que montre le FEC du mois, comparé au montant attendu."""
    byEntry = _controlAmountsByEntry(control, month, entries)
    booked = sum(byEntry.values(), Decimal(0))
    gap = expected - booked
    numbers = tuple(sorted(byEntry))

    if not byEntry:
        cause = KIND_NEXT_YEAR if month.endswith("-12") else KIND_MISSING_MONTH
        return Point(control.controlId, cause, month, (), "Aucune écriture ce mois-là.")

    for number, amount in byEntry.items():
        if abs(amount + gap) <= threshold and _isOpeningDate(entries, number):
            return Point(
                control.controlId,
                KIND_OPENING_IN_OD,
                month,
                (number,),
                "Écriture au premier jour de l'exercice, hors journal d'à-nouveaux.",
            )

    amounts = list(byEntry.values())
    if len(amounts) == 2 and abs(amounts[0] - amounts[1]) <= threshold:
        return Point(
            control.controlId,
            KIND_DUPLICATED_MONTH,
            month,
            numbers,
            "Deux écritures de même montant.",
        )

    outside = _sameAmountOutside(control, month, numbers, entries, gap, threshold)
    if outside is not None:
        return Point(
            control.controlId,
            KIND_OUT_OF_SCOPE_ACCOUNT,
            month,
            numbers,
            f"Même montant au compte {outside}, dans la même écriture.",
        )

    return Point(
        control.controlId,
        KIND_MISKEYED_AMOUNT,
        month,
        numbers,
        "Montant comptabilisé différent de la paie du mois.",
    )


def _investigate(control: Control, month, comment: str) -> Point:
    return Point(control.controlId, CAUSE_TO_INVESTIGATE, month, (), comment)


def _inControl(control: Control, account: str) -> bool:
    return any(account.startswith(prefix) for prefix in control.fec.accounts)


def _controlAmountsByEntry(control, month, entries) -> dict[str, Decimal]:
    side = FEC_SIDES[control.fec.side]
    byEntry: dict[str, Decimal] = defaultdict(Decimal)
    for entry in entries:
        if _monthOf(entry) == month and _inControl(control, entry.account):
            byEntry[entry.entryNumber] += side(_movement(entry))
    # Une écriture sans montant du côté contrôlé (le virement qui solde le
    # 421, par exemple) ne compte pas parmi les écritures du mois.
    return {number: amount for number, amount in byEntry.items() if amount}


def _unusualFecMonth(control, entries, threshold):
    """Mois où le FEC du contrôle s'écarte de sa médiane mensuelle."""
    byMonth: dict[str, Decimal] = defaultdict(Decimal)
    side = FEC_SIDES[control.fec.side]
    years = set()
    for entry in entries:
        if _inControl(control, entry.account):
            byMonth[_monthOf(entry)] += side(_movement(entry))
            years.add(entry.entryDate.year)
    if len(years) != 1:
        return None, None
    year = years.pop()
    for number in range(1, 13):
        byMonth.setdefault(f"{year}-{number:02d}", Decimal(0))
    typical = Decimal(median(byMonth.values()))
    # Mois vide, ou proche du double : décembre et ses primes restent en deçà.
    unusual = [m for m, v in byMonth.items() if v == 0 or v >= typical * Decimal("1.8")]
    if len(unusual) != 1 or typical <= threshold:
        return None, None
    month = unusual[0]
    # Montant attendu : le mois atypique ramené à un mois ordinaire.
    value = byMonth[month]
    expected = value / 2 if value > typical else typical
    return month, expected


def _sameAmountOutside(control, month, numbers, entries, gap, threshold):
    for entry in entries:
        if (
            entry.entryNumber in numbers
            and _monthOf(entry) == month
            and not _inControl(control, entry.account)
            and abs(entry.debit - entry.credit - gap) <= threshold
            and gap > threshold
        ):
            return entry.account
    return None


def _isOpeningDate(entries, number) -> bool:
    dates = {e.entryDate for e in entries if e.entryNumber == number}
    return len(dates) == 1 and min(dates).strftime("%m%d") == "0101"


def _monthOf(entry: FecEntry) -> str:
    return entry.entryDate.strftime("%Y-%m")


def _movement(entry: FecEntry) -> Movement:
    return Movement(debit=entry.debit, credit=entry.credit)
