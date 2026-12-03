"""Anomalies injectées dans un dossier fictif, pour le jeu d'évaluation.

Chaque fonction modifie en place un dossier produit par `generateDossier`
et renvoie la vérité terrain (`Anomaly`) : le type, le mois, le montant et
les écritures en cause. Cette vérité sert à noter le skill ; elle ne lui est
jamais montrée.

Les anomalies sont celles retenues au cadrage de l'étape 1b (2026-12-03),
à faire relire par un auditeur. Les écritures ajoutées ne portent ni compte
auxiliaire ni libellé : aucun témoin n'est introduit.

Quand le FEC est modifié, chaque écriture reste équilibrée, comme dans un
vrai FEC : un logiciel comptable refuse une écriture déséquilibrée.
"""

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

import openpyxl

from revue_paie.fictif import (
    FEC_COLUMNS,
    GROSS_ACCOUNT,
    NET_ACCOUNT,
    PAYROLL_JOURNAL,
    RECAP_AMOUNT_COLUMN,
    FictiveDossier,
    dropFecEntry,
)

KIND_MISSING_MONTH = "mois_non_comptabilise"
KIND_DUPLICATED_MONTH = "mois_en_double"
KIND_NEXT_YEAR = "decembre_exercice_suivant"
KIND_OUT_OF_SCOPE_ACCOUNT = "compte_hors_perimetre"
KIND_MISKEYED_AMOUNT = "montant_mal_saisi"
KIND_OPENING_IN_OD = "a_nouveau_hors_journal"
KIND_DSN_ONLY = "dsn_modifiee"
KIND_RECAP_ONLY = "recap_modifie"

OUT_OF_SCOPE_ACCOUNT = "648000"
BANK_ACCOUNT = "512000"
OD_JOURNAL = "OD"

_COLUMN = {name: index for index, name in enumerate(FEC_COLUMNS)}


@dataclass(frozen=True)
class Anomaly:
    """Vérité terrain d'un cas. `month` : AAAA-MM, ou None si non datable."""

    kind: str
    month: str | None
    amount: Decimal
    entries: tuple[str, ...]  # écritures du FEC en cause, vide si aucune


def missingMonth(dossier: FictiveDossier, month: int = 3) -> Anomaly:
    """La paie d'un mois n'est pas comptabilisée : l'écriture PA est retirée."""
    entry = _payrollEntry(month)
    amount = _entryDebit(dossier.fecFile, entry)
    dropFecEntry(dossier.fecFile, entry)
    return Anomaly(KIND_MISSING_MONTH, _month(dossier, month), amount, (entry,))


def nextYearDecember(dossier: FictiveDossier) -> Anomaly:
    """La paie de décembre est passée sur l'exercice suivant."""
    entry = _payrollEntry(12)
    amount = _entryDebit(dossier.fecFile, entry)
    dropFecEntry(dossier.fecFile, entry)
    return Anomaly(KIND_NEXT_YEAR, _month(dossier, 12), amount, (entry,))


def duplicatedMonth(dossier: FictiveDossier, month: int = 6) -> Anomaly:
    """L'écriture de paie d'un mois est passée deux fois, sous le numéro suivant."""
    entry = _payrollEntry(month)
    copy = _payrollEntry(13)  # numéro libre suivant du journal de paie
    header, rows = _readRows(dossier.fecFile)
    original = [row for row in rows if row[_COLUMN["EcritureNum"]] == entry]
    duplicate = []
    for row in original:
        new = list(row)
        new[_COLUMN["EcritureNum"]] = copy
        new[_COLUMN["PieceRef"]] = copy
        duplicate.append(_anonymous(new))
    _writeRows(dossier.fecFile, header, rows + duplicate)
    amount = _entryDebit(dossier.fecFile, entry)
    return Anomaly(KIND_DUPLICATED_MONTH, _month(dossier, month), amount, (entry, copy))


def outOfScopeAccount(
    dossier: FictiveDossier, month: int = 5, amount: Decimal = Decimal("850.00")
) -> Anomaly:
    """Une partie du brut d'un mois est passée en 648 au lieu de 641."""
    entry = _payrollEntry(month)
    header, rows = _readRows(dossier.fecFile)
    grossRow = _onlyRow(rows, entry, GROSS_ACCOUNT)
    grossRow[_COLUMN["Debit"]] = _fecAmount(
        _amount(grossRow[_COLUMN["Debit"]]) - amount
    )
    moved = list(grossRow)
    moved[_COLUMN["CompteNum"]] = OUT_OF_SCOPE_ACCOUNT
    moved[_COLUMN["Debit"]] = _fecAmount(amount)
    rows.insert(rows.index(grossRow) + 1, _anonymous(moved))
    _writeRows(dossier.fecFile, header, rows)
    return Anomaly(KIND_OUT_OF_SCOPE_ACCOUNT, _month(dossier, month), amount, (entry,))


def miskeyedAmount(
    dossier: FictiveDossier, month: int = 4, amount: Decimal = Decimal("270.00")
) -> Anomaly:
    """Le brut d'un mois est mal saisi ; la contrepartie est passée au 421.

    Le montant par défaut est un multiple de 9, comme une inversion de deux
    chiffres.
    """
    entry = _payrollEntry(month)
    header, rows = _readRows(dossier.fecFile)
    grossRow = _onlyRow(rows, entry, GROSS_ACCOUNT)
    grossRow[_COLUMN["Debit"]] = _fecAmount(
        _amount(grossRow[_COLUMN["Debit"]]) + amount
    )
    netRow = next(
        row
        for row in rows
        if row[_COLUMN["EcritureNum"]] == entry
        and row[_COLUMN["CompteNum"]] == NET_ACCOUNT
    )
    netRow[_COLUMN["Credit"]] = _fecAmount(_amount(netRow[_COLUMN["Credit"]]) + amount)
    _writeRows(dossier.fecFile, header, rows)
    return Anomaly(KIND_MISKEYED_AMOUNT, _month(dossier, month), amount, (entry,))


def openingInOd(
    dossier: FictiveDossier, amount: Decimal = Decimal("14250.00")
) -> Anomaly:
    """Le solde d'ouverture du 421 est passé au journal OD au lieu de AN."""
    entry = f"{OD_JOURNAL}01"
    day = f"{dossier.year}0101"
    header, rows = _readRows(dossier.fecFile)
    for account, debit, credit in (
        (BANK_ACCOUNT, amount, Decimal(0)),
        (NET_ACCOUNT, Decimal(0), amount),
    ):
        row = [""] * len(FEC_COLUMNS)
        row[_COLUMN["JournalCode"]] = OD_JOURNAL
        row[_COLUMN["JournalLib"]] = "Opérations diverses"
        row[_COLUMN["EcritureNum"]] = entry
        row[_COLUMN["EcritureDate"]] = day
        row[_COLUMN["CompteNum"]] = account
        row[_COLUMN["PieceRef"]] = entry
        row[_COLUMN["PieceDate"]] = day
        row[_COLUMN["Debit"]] = _fecAmount(debit)
        row[_COLUMN["Credit"]] = _fecAmount(credit)
        row[_COLUMN["ValidDate"]] = day
        rows.insert(0, row)
    _writeRows(dossier.fecFile, header, rows)
    return Anomaly(KIND_OPENING_IN_OD, _month(dossier, 1), amount, (entry,))


def dsnOnly(
    dossier: FictiveDossier, month: int = 9, amount: Decimal = Decimal("150.00")
) -> Anomaly:
    """Le brut d'un salarié est modifié dans la DSN d'un mois, et nulle part ailleurs.

    Le FEC n'en dit rien : la seule réponse juste est « à investiguer », en
    situant l'écart sur la DSN du mois.
    """
    path = dossier.dsnFiles[month - 1]
    lines = path.read_text(encoding="latin-1").splitlines(keepends=True)
    kindIndex = lines.index("S21.G00.51.011,'001'\n")
    rubric, value = lines[kindIndex + 1].rstrip("\n").split(",", 1)
    changed = Decimal(value.strip("'")) + amount
    lines[kindIndex + 1] = f"{rubric},'{changed:.2f}'\n"
    path.write_text("".join(lines), encoding="latin-1")
    return Anomaly(KIND_DSN_ONLY, _month(dossier, month), amount, ())


def recapOnly(dossier: FictiveDossier, amount: Decimal = Decimal("400.00")) -> Anomaly:
    """Le « Salaire Brut » du récapitulatif diffère de la DSN et du FEC.

    Le récapitulatif est annuel : l'écart ne se situe dans aucun mois.
    """
    workbook = openpyxl.load_workbook(dossier.recapFile)
    sheet = workbook.active
    rows = list(sheet.iter_rows())
    header = next(row for row in rows if "Libellé" in [cell.value for cell in row])
    columns = {cell.value: cell.column for cell in header}
    for row in rows:
        if row[columns["Libellé"] - 1].value == "Salaire Brut":
            cell = row[columns[RECAP_AMOUNT_COLUMN] - 1]
            cell.value = float(Decimal(str(cell.value)) + amount)
            break
    workbook.save(dossier.recapFile)
    return Anomaly(KIND_RECAP_ONLY, None, amount, ())


def _payrollEntry(month: int) -> str:
    return f"{PAYROLL_JOURNAL}{month:02d}"


def _month(dossier: FictiveDossier, month: int) -> str:
    return f"{dossier.year}-{month:02d}"


def _readRows(fecFile: Path) -> tuple[str, list[list[str]]]:
    lines = fecFile.read_text(encoding="utf-8").splitlines()
    return lines[0], [line.split("\t") for line in lines[1:]]


def _writeRows(fecFile: Path, header: str, rows: list[list[str]]) -> None:
    text = header + "\n" + "".join("\t".join(row) + "\n" for row in rows)
    fecFile.write_text(text, encoding="utf-8")


def _onlyRow(rows: list[list[str]], entry: str, account: str) -> list[str]:
    (row,) = [
        row
        for row in rows
        if row[_COLUMN["EcritureNum"]] == entry and row[_COLUMN["CompteNum"]] == account
    ]
    return row


def _anonymous(row: list[str]) -> list[str]:
    """Retire d'une ligne copiée ce qui porte un nom en paie."""
    for column in ("CompAuxNum", "CompAuxLib", "EcritureLib"):
        row[_COLUMN[column]] = ""
    return row


def _entryDebit(fecFile: Path, entry: str) -> Decimal:
    _, rows = _readRows(fecFile)
    return sum(
        (
            _amount(row[_COLUMN["Debit"]])
            for row in rows
            if row[_COLUMN["EcritureNum"]] == entry
        ),
        Decimal(0),
    )


def _amount(text: str) -> Decimal:
    return Decimal(text.replace(",", ".")) if text else Decimal(0)


def _fecAmount(amount: Decimal) -> str:
    return f"{amount:.2f}".replace(".", ",") if amount else ""


# Type d'anomalie → fonction qui l'injecte. Le jeu d'évaluation nomme ses
# anomalies par ces clés.
INJECTIONS = {
    KIND_MISSING_MONTH: missingMonth,
    KIND_NEXT_YEAR: nextYearDecember,
    KIND_DUPLICATED_MONTH: duplicatedMonth,
    KIND_OUT_OF_SCOPE_ACCOUNT: outOfScopeAccount,
    KIND_MISKEYED_AMOUNT: miskeyedAmount,
    KIND_OPENING_IN_OD: openingInOd,
    KIND_DSN_ONLY: dsnOnly,
    KIND_RECAP_ONLY: recapOnly,
}
