"""Lit le FEC : journal, numéro, date, compte, débit, crédit.
Il ignore les libellés et les comptes auxiliaires,
qui contiennent les noms des salariés.

Format fixé par l'article A47 A-1 du LPF : une ligne d'en-tête, des champs
séparés par une tabulation ou une barre verticale, des dates AAAAMMJJ, des
montants à virgule, soit en colonnes `Debit` / `Credit`, soit en `Montant` /
`Sens`.

Minimisation (RGPD) : en paie, le compte auxiliaire (`CompAuxNum`,
`CompAuxLib`) et le libellé d'écriture (`EcritureLib`) portent souvent le nom
du salarié (« 421TEMOINNOM01 », « Acompte TEMOINNOM01 »). Ils ne sont pas lus. Seuls
le journal, le numéro et la date d'écriture, le compte général et les
montants sortent de ce module. Test : `test_fecKeepsNoAuxiliaryOrLabel`.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from revue_paie.encoding import readSourceText
from revue_paie.errors import FecError

_REQUIRED = ("journalcode", "ecriturenum", "ecrituredate", "comptenum")
_DEBIT_CREDIT = ("debit", "credit")
_AMOUNT_SIDE = ("montant", "sens")
_DEBIT_SIDES = {"d", "+1", "1"}
_CREDIT_SIDES = {"c", "-1"}


@dataclass(frozen=True)
class FecEntry:
    """Une ligne d'écriture, sans auxiliaire ni libellé."""

    journal: str
    entryNumber: str
    entryDate: date
    account: str
    debit: Decimal
    credit: Decimal


@dataclass(frozen=True)
class Movement:
    """Mouvements d'un compte sur une période."""

    debit: Decimal = Decimal(0)
    credit: Decimal = Decimal(0)


def readFec(path: Path) -> list[FecEntry]:
    """Lit un FEC et n'en garde que les colonnes utiles au rapprochement.

    Lève `FecError` si le fichier manque, si le séparateur n'est pas reconnu,
    si une colonne obligatoire manque, ou si une date ou un montant est
    illisible. Le message donne la ligne et la colonne, jamais la valeur.
    """
    try:
        text = readSourceText(path)
    except OSError as error:
        raise FecError(f"FEC illisible : {path.name}. Vérifier le chemin.") from error

    lines = text.splitlines()
    if not lines:
        raise FecError(f"{path.name} : fichier vide.")
    header = lines[0]
    if "\t" in header:
        separator = "\t"
    elif "|" in header:
        separator = "|"
    else:
        raise FecError(
            f"{path.name} : séparateur non reconnu dans l'en-tête "
            "(tabulation ou barre verticale attendue)."
        )
    columns = [name.strip().lower() for name in header.split(separator)]
    index = {name: position for position, name in enumerate(columns)}

    if all(name in index for name in _DEBIT_CREDIT):
        amountColumns = _DEBIT_CREDIT
    elif all(name in index for name in _AMOUNT_SIDE):
        amountColumns = _AMOUNT_SIDE
    else:
        amountColumns = _DEBIT_CREDIT
    wanted = (*_REQUIRED, *amountColumns)
    missing = [name for name in wanted if name not in index]
    if missing:
        raise FecError(
            f"{path.name} : colonnes absentes de l'en-tête : {', '.join(missing)}."
        )

    entries = []
    for lineNumber, line in enumerate(lines[1:], start=2):
        if not line.strip():
            continue
        fields = line.split(separator)
        if len(fields) < len(columns):
            raise FecError(
                f"{path.name}, ligne {lineNumber} : {len(fields)} champs au lieu "
                f"de {len(columns)}."
            )

        # Seules les colonnes retenues sont extraites de la ligne.
        row = {name: fields[index[name]].strip() for name in wanted}
        if amountColumns == _DEBIT_CREDIT:
            debit = _amount(row["debit"], path, lineNumber, "Debit")
            credit = _amount(row["credit"], path, lineNumber, "Credit")
        else:
            debit, credit = _fromAmountAndSide(
                row["montant"], row["sens"], path, lineNumber
            )
        entries.append(
            FecEntry(
                journal=row["journalcode"],
                entryNumber=row["ecriturenum"],
                entryDate=_date(row["ecrituredate"], path, lineNumber),
                account=row["comptenum"],
                debit=debit,
                credit=credit,
            )
        )
    return entries


def movementsByMonth(
    entries: list[FecEntry], accountPrefix: str
) -> dict[str, Movement]:
    """Débits et crédits des comptes commençant par `accountPrefix`, par mois.

    Les mois sont des clés AAAA-MM, triées. Aucun journal n'est écarté : les
    à-nouveaux éventuels sont à exclure avant, en filtrant `entries`.
    """
    debits: dict[str, Decimal] = defaultdict(Decimal)
    credits: dict[str, Decimal] = defaultdict(Decimal)
    for entry in entries:
        if entry.account.startswith(accountPrefix):
            month = entry.entryDate.strftime("%Y-%m")
            debits[month] += entry.debit
            credits[month] += entry.credit
    return {
        month: Movement(debit=debits[month], credit=credits[month])
        for month in sorted(debits)
    }


def totalMovement(byMonth: dict[str, Movement]) -> Movement:
    """Somme des mouvements de tous les mois."""
    return Movement(
        debit=sum((m.debit for m in byMonth.values()), Decimal(0)),
        credit=sum((m.credit for m in byMonth.values()), Decimal(0)),
    )


def _amount(raw: str, path: Path, lineNumber: int, column: str) -> Decimal:
    cleaned = raw.replace(" ", "").replace(" ", "").replace(",", ".")
    if not cleaned:
        return Decimal(0)
    try:
        return Decimal(cleaned)
    except InvalidOperation as error:
        raise FecError(
            f"{path.name}, ligne {lineNumber} : montant illisible en {column}."
        ) from error


def _fromAmountAndSide(
    rawAmount: str, rawSide: str, path: Path, lineNumber: int
) -> tuple[Decimal, Decimal]:
    amount = _amount(rawAmount, path, lineNumber, "Montant")
    side = rawSide.lower()
    if side in _DEBIT_SIDES:
        return amount, Decimal(0)
    if side in _CREDIT_SIDES:
        return Decimal(0), amount
    raise FecError(
        f"{path.name}, ligne {lineNumber} : sens non reconnu (D, C, +1 ou -1 attendu)."
    )


def _date(raw: str, path: Path, lineNumber: int) -> date:
    if len(raw) != 8 or not raw.isdigit():
        raise FecError(
            f"{path.name}, ligne {lineNumber} : EcritureDate n'a pas la forme "
            "AAAAMMJJ attendue."
        )
    try:
        return date(int(raw[:4]), int(raw[4:6]), int(raw[6:]))
    except ValueError as error:
        raise FecError(
            f"{path.name}, ligne {lineNumber} : EcritureDate n'est pas une date."
        ) from error
