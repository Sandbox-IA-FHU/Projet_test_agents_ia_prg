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
    BANK_JOURNAL,
    EMPLOYER_ACCOUNTS,
    FEC_COLUMNS,
    GROSS_ACCOUNT,
    INSURANCE_ID,
    NET_ACCOUNT,
    ORGANISM_ACCOUNTS,
    PAYROLL_JOURNAL,
    RECAP_AMOUNT_COLUMN,
    URSSAF_ID,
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
# Ajoutées le 2026-12-04 (jeu `paie_v2`) : causes que les règles ne
# connaissent pas.
KIND_OUTSIDE_PAYROLL = "remuneration_hors_paie"
KIND_CROSS_POSTING = "imputation_croisee"
KIND_REVERSED = "contrepassation_non_reprise"
# Sans écart sur l'exercice : seulement pour des cas `retenue`.
KIND_BOOKED_NEXT_MONTH = "paie_passee_le_mois_suivant"
KIND_DSN_REGULARISED = "dsn_regularisee"

OUT_OF_SCOPE_ACCOUNT = "648000"
SUPPLIER_ACCOUNT = "401000"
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
    """La paie de décembre est passée sur l'exercice suivant, le 10 janvier.

    L'écriture quitte le FEC de l'exercice et entre dans celui de janvier
    suivant, sous le premier numéro du journal de paie ; la paie de janvier
    prend le numéro d'après. Sans le FEC suivant, rien ne distinguerait ce
    cas d'un mois non comptabilisé (diagnostic du 2026-12-04).
    """
    entry = _payrollEntry(12)
    amount = _entryDebit(dossier.fecFile, entry)
    _, rows = _readRows(dossier.fecFile)
    moved = [list(row) for row in rows if row[_COLUMN["EcritureNum"]] == entry]
    dropFecEntry(dossier.fecFile, entry)

    header, nextRows = _readRows(dossier.nextFecFile)
    first, second = _payrollEntry(1), _payrollEntry(2)
    for row in nextRows:
        if row[_COLUMN["EcritureNum"]] == first:
            row[_COLUMN["EcritureNum"]] = row[_COLUMN["PieceRef"]] = second
    day = f"{dossier.year + 1}0110"
    for row in moved:
        row[_COLUMN["EcritureNum"]] = row[_COLUMN["PieceRef"]] = first
        row[_COLUMN["EcritureDate"]] = row[_COLUMN["ValidDate"]] = day
    _writeRows(dossier.nextFecFile, header, nextRows + moved)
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
    _shiftDsnGross(dossier.dsnFiles[month - 1], amount)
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


# --- Jeu `paie_v2` (2026-12-04) -------------------------------------------
# Variantes et causes que `regles.py` ne connaît pas. Les règles ne sont pas
# retouchées pour les réussir : c'est ce qui permet de voir si un modèle
# apporte quelque chose.


def organismAsSupplier(dossier: FictiveDossier, month: int | None = 5) -> Anomaly:
    """L'organisme de prévoyance est comptabilisé comme un fournisseur (401).

    Variante de `compte_hors_perimetre`, côté crédit. `month=None` : toute
    l'année (organisme mal paramétré), l'écart ne se situe dans aucun mois.
    """
    account = ORGANISM_ACCOUNTS[INSURANCE_ID]
    months = range(1, 13) if month is None else (month,)
    numbers = tuple(_payrollEntry(m) for m in months)
    header, rows = _readRows(dossier.fecFile)
    amount = Decimal(0)
    for number in numbers:
        row = _onlyRow(rows, number, account)
        row[_COLUMN["CompteNum"]] = SUPPLIER_ACCOUNT
        amount += _amount(row[_COLUMN["Credit"]])
    _writeRows(dossier.fecFile, header, rows)
    where = None if month is None else _month(dossier, month)
    return Anomaly(KIND_OUT_OF_SCOPE_ACCOUNT, where, amount, numbers)


def outOfScopeInSeparateEntry(
    dossier: FictiveDossier, month: int = 5, amount: Decimal = Decimal("850.00")
) -> Anomaly:
    """Une prime est sortie de l'écriture de paie et passée en OD, au 648.

    Variante de `compte_hors_perimetre` : le montant manquant au 641 n'est
    pas dans l'écriture de paie du mois, mais dans une autre écriture.
    """
    entry = _payrollEntry(month)
    od = f"{OD_JOURNAL}{month:02d}"
    header, rows = _readRows(dossier.fecFile)
    grossRow = _onlyRow(rows, entry, GROSS_ACCOUNT)
    grossRow[_COLUMN["Debit"]] = _fecAmount(
        _amount(grossRow[_COLUMN["Debit"]]) - amount
    )
    netRow = _firstRow(rows, entry, NET_ACCOUNT)
    netRow[_COLUMN["Credit"]] = _fecAmount(_amount(netRow[_COLUMN["Credit"]]) - amount)
    day = grossRow[_COLUMN["EcritureDate"]]
    rows += [
        _newRow(OD_JOURNAL, od, day, OUT_OF_SCOPE_ACCOUNT, amount, Decimal(0)),
        _newRow(OD_JOURNAL, od, day, NET_ACCOUNT, Decimal(0), amount),
    ]
    _writeRows(dossier.fecFile, header, rows)
    return Anomaly(KIND_OUT_OF_SCOPE_ACCOUNT, _month(dossier, month), amount, (od,))


def duplicatedChargesEntry(dossier: FictiveDossier, month: int = 6) -> Anomaly:
    """Paie passée en deux écritures par mois ; celle des charges l'est deux fois.

    Chaque mois, les charges patronales sortent de l'écriture de paie dans
    une écriture à part (numéros 13 à 24 du journal de paie) : c'est le
    paramétrage de nombreux logiciels. Puis celle du mois est passée une
    seconde fois (numéro 25). Variante de `mois_en_double`.
    """
    header, rows = _readRows(dossier.fecFile)
    for number in range(1, 13):
        rows = _splitCharges(rows, number)
    charges = _payrollEntry(12 + month)
    copy = _payrollEntry(25)
    duplicate = [
        _anonymous(_renumbered(row, copy))
        for row in rows
        if row[_COLUMN["EcritureNum"]] == charges
    ]
    _writeRows(dossier.fecFile, header, rows + duplicate)
    amount = _entryDebit(dossier.fecFile, charges)
    return Anomaly(
        KIND_DUPLICATED_MONTH, _month(dossier, month), amount, (charges, copy)
    )


def bonusOutsidePayroll(
    dossier: FictiveDossier, month: int = 7, amount: Decimal = Decimal("1500.00")
) -> Anomaly:
    """Une prime est payée par la banque, au 641, sans passer par la paie.

    Ni DSN ni récapitulatif ne la connaissent, ni charges ni PAS : c'est une
    rémunération non déclarée, ce que l'auditeur doit voir d'emblée.
    """
    number = f"{BANK_JOURNAL}{12 + month:02d}"  # BQ01 à BQ11 : virements
    day = f"{dossier.year}{month:02d}15"
    header, rows = _readRows(dossier.fecFile)
    rows += [
        _newRow(BANK_JOURNAL, number, day, GROSS_ACCOUNT, amount, Decimal(0)),
        _newRow(BANK_JOURNAL, number, day, BANK_ACCOUNT, Decimal(0), amount),
    ]
    _writeRows(dossier.fecFile, header, rows)
    return Anomaly(KIND_OUTSIDE_PAYROLL, _month(dossier, month), amount, (number,))


def crossPosting(
    dossier: FictiveDossier, month: int = 8, amount: Decimal = Decimal("640.00")
) -> Anomaly:
    """Une partie des charges patronales URSSAF du mois est passée au 641.

    Deux contrôles s'écartent en sens contraire, dans la même écriture :
    salaire brut en trop, charges patronales en moins.
    """
    entry = _payrollEntry(month)
    header, rows = _readRows(dossier.fecFile)
    grossRow = _onlyRow(rows, entry, GROSS_ACCOUNT)
    chargeRow = _onlyRow(rows, entry, EMPLOYER_ACCOUNTS[URSSAF_ID])
    grossRow[_COLUMN["Debit"]] = _fecAmount(
        _amount(grossRow[_COLUMN["Debit"]]) + amount
    )
    chargeRow[_COLUMN["Debit"]] = _fecAmount(
        _amount(chargeRow[_COLUMN["Debit"]]) - amount
    )
    _writeRows(dossier.fecFile, header, rows)
    return Anomaly(KIND_CROSS_POSTING, _month(dossier, month), amount, (entry,))


def reversedNotRebooked(dossier: FictiveDossier, month: int = 3) -> Anomaly:
    """L'écriture de paie d'un mois est contrepassée en OD, et jamais repassée.

    Contrairement à un mois non comptabilisé, l'écriture est bien là : c'est
    la somme du mois qui est nulle.
    """
    entry = _payrollEntry(month)
    od = f"{OD_JOURNAL}{month:02d}"
    header, rows = _readRows(dossier.fecFile)
    reversal = []
    for row in rows:
        if row[_COLUMN["EcritureNum"]] != entry:
            continue
        new = _anonymous(_renumbered(row, od))
        new[_COLUMN["JournalCode"]] = OD_JOURNAL
        new[_COLUMN["JournalLib"]] = "Opérations diverses"
        new[_COLUMN["Debit"]], new[_COLUMN["Credit"]] = (
            row[_COLUMN["Credit"]],
            row[_COLUMN["Debit"]],
        )
        reversal.append(new)
    _writeRows(dossier.fecFile, header, rows + reversal)
    amount = _entryDebit(dossier.fecFile, entry)
    return Anomaly(KIND_REVERSED, _month(dossier, month), amount, (entry, od))


def bookedNextMonth(dossier: FictiveDossier, month: int = 3) -> Anomaly:
    """La paie d'un mois est datée du 1er du mois suivant, dans l'exercice.

    Le détail mensuel montre deux écarts opposés, l'exercice aucun : rien à
    signaler au regard du rapprochement annuel. Cas `retenue`.
    """
    if not 1 <= month <= 11:
        raise ValueError("Mois 1 à 11 : décembre sortirait de l'exercice.")
    entry = _payrollEntry(month)
    day = f"{dossier.year}{month + 1:02d}01"
    header, rows = _readRows(dossier.fecFile)
    for row in rows:
        if row[_COLUMN["EcritureNum"]] == entry:
            for column in ("EcritureDate", "PieceDate", "ValidDate"):
                row[_COLUMN[column]] = day
    _writeRows(dossier.fecFile, header, rows)
    return Anomaly(KIND_BOOKED_NEXT_MONTH, _month(dossier, month), Decimal(0), (entry,))


def dsnRegularisedLater(
    dossier: FictiveDossier, month: int = 4, amount: Decimal = Decimal("300.00")
) -> Anomaly:
    """Un brut sous-déclaré dans la DSN d'un mois est régularisé deux mois après.

    Même trace que `bookedNextMonth`, côté DSN : deux écarts mensuels
    opposés, aucun sur l'exercice. Cas `retenue`.
    """
    if not 1 <= month <= 10:
        raise ValueError("Mois 1 à 10 : la régularisation doit rester dans l'exercice.")
    _shiftDsnGross(dossier.dsnFiles[month - 1], -amount)
    _shiftDsnGross(dossier.dsnFiles[month + 1], amount)
    return Anomaly(KIND_DSN_REGULARISED, _month(dossier, month), amount, ())


def _shiftDsnGross(path: Path, amount: Decimal) -> None:
    lines = path.read_text(encoding="latin-1").splitlines(keepends=True)
    kindIndex = lines.index("S21.G00.51.011,'001'\n")
    rubric, value = lines[kindIndex + 1].rstrip("\n").split(",", 1)
    changed = Decimal(value.strip("'")) + amount
    lines[kindIndex + 1] = f"{rubric},'{changed:.2f}'\n"
    path.write_text("".join(lines), encoding="latin-1")


def _splitCharges(rows: list[list[str]], month: int) -> list[list[str]]:
    """Sort les charges patronales de l'écriture de paie du mois."""
    entry = _payrollEntry(month)
    charges = _payrollEntry(12 + month)
    added = []
    for organism, expense in EMPLOYER_ACCOUNTS.items():
        expenseRow = _onlyRow(rows, entry, expense)
        organismRow = _onlyRow(rows, entry, ORGANISM_ACCOUNTS[organism])
        employer = _amount(expenseRow[_COLUMN["Debit"]])
        organismRow[_COLUMN["Credit"]] = _fecAmount(
            _amount(organismRow[_COLUMN["Credit"]]) - employer
        )
        rows.remove(expenseRow)
        moved = _anonymous(_renumbered(organismRow, charges))
        moved[_COLUMN["Credit"]] = _fecAmount(employer)
        added += [_anonymous(_renumbered(expenseRow, charges)), moved]
    return rows + added


def _renumbered(row: list[str], number: str) -> list[str]:
    new = list(row)
    new[_COLUMN["EcritureNum"]] = number
    new[_COLUMN["PieceRef"]] = number
    return new


def _newRow(journal, number, day, account, debit, credit) -> list[str]:
    """Une ligne sans auxiliaire ni libellé : aucun témoin n'est ajouté."""
    row = [""] * len(FEC_COLUMNS)
    row[_COLUMN["JournalCode"]] = journal
    row[_COLUMN["JournalLib"]] = {
        PAYROLL_JOURNAL: "Paie",
        BANK_JOURNAL: "Banque",
        OD_JOURNAL: "Opérations diverses",
    }[journal]
    row[_COLUMN["EcritureNum"]] = number
    row[_COLUMN["EcritureDate"]] = day
    row[_COLUMN["CompteNum"]] = account
    row[_COLUMN["PieceRef"]] = number
    row[_COLUMN["PieceDate"]] = day
    row[_COLUMN["Debit"]] = _fecAmount(debit)
    row[_COLUMN["Credit"]] = _fecAmount(credit)
    row[_COLUMN["ValidDate"]] = day
    return row


def _firstRow(rows: list[list[str]], entry: str, account: str) -> list[str]:
    return next(
        row
        for row in rows
        if row[_COLUMN["EcritureNum"]] == entry and row[_COLUMN["CompteNum"]] == account
    )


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
    # Le côté sans montant porte « 0,00 », comme dans un export réel : une case
    # vide rend la ligne illisible pour l'outil FEC du chatbot (essai du
    # 2026-12-22).
    return f"{amount:.2f}".replace(".", ",")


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
    # Jeu `paie_v2` : la clé nomme la variante, `Anomaly.kind` la cause.
    "organisme_en_fournisseur": organismAsSupplier,
    "compte_hors_perimetre_en_od": outOfScopeInSeparateEntry,
    "mois_en_double_charges_a_part": duplicatedChargesEntry,
    KIND_OUTSIDE_PAYROLL: bonusOutsidePayroll,
    KIND_CROSS_POSTING: crossPosting,
    KIND_REVERSED: reversedNotRebooked,
    KIND_BOOKED_NEXT_MONTH: bookedNextMonth,
    KIND_DSN_REGULARISED: dsnRegularisedLater,
}
