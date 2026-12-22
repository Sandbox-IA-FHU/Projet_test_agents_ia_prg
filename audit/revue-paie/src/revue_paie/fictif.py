"""Dossiers de paie fictifs : 12 DSN, un FEC et un récapitulatif annuel.

Aucun vrai fichier n'entre dans le dépôt : les tests et l'évaluation
fabriquent leurs dossiers ici, à partir d'une graine, dans un dossier
temporaire. Les trois sources sont cohérentes entre elles au centime ; une
anomalie se crée en modifiant un dossier généré.

Les salariés ont des NIR et des noms **témoins** (`FictiveDossier.witnesses`),
écrits dans la DSN et dans les comptes auxiliaires et libellés du FEC, là où
une vraie paie met les vrais noms. Aucun d'eux ne doit sortir d'un lecteur,
ni plus tard de la trace ou de la feuille de travail.

Les taux ci-dessous sont **inventés** pour produire des montants plausibles :
ce ne sont pas des taux de cotisation réels, et rien ici ne doit servir de
référence de calcul. Les libellés du récapitulatif sont génériques : ceux
d'un client réel n'entrent pas dans le dépôt.
"""

import calendar
import random
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import openpyxl

URSSAF_ID = "URSSAF-FICTIVE"
PENSION_ID = "RETRAITE-FICTIVE"
INSURANCE_ID = "PREVOYANCE-FICTIVE"
URSSAF_CODE = "100"

EMPLOYEE_RATES = {
    URSSAF_ID: Decimal("0.13"),
    PENSION_ID: Decimal("0.08"),
    INSURANCE_ID: Decimal("0.01"),
}
EMPLOYER_RATES = {
    URSSAF_ID: Decimal("0.30"),
    PENSION_ID: Decimal("0.06"),
    INSURANCE_ID: Decimal("0.015"),
}
TAXABLE_ADDBACK_RATE = Decimal("0.0288")  # part non déductible réintégrée
WITHHOLDING_RATE = Decimal("0.04")
WORK_ACCIDENT_SHARE = Decimal("0.05")  # part de l'URSSAF patronale en AT

# Comptes du FEC fictif (plan comptable général)
GROSS_ACCOUNT = "641100"
EMPLOYER_ACCOUNTS = {URSSAF_ID: "645100", PENSION_ID: "645300", INSURANCE_ID: "645200"}
ORGANISM_ACCOUNTS = {URSSAF_ID: "431000", PENSION_ID: "437100", INSURANCE_ID: "437200"}
WITHHOLDING_ACCOUNT = "442100"
NET_ACCOUNT = "421000"
BANK_ACCOUNT = "512000"
PAYROLL_JOURNAL = "PA"
BANK_JOURNAL = "BQ"
OPENING_JOURNAL = "AN"
OPENING_ACCOUNT = "890000"

FEC_COLUMNS = (
    "JournalCode",
    "JournalLib",
    "EcritureNum",
    "EcritureDate",
    "CompteNum",
    "CompteLib",
    "CompAuxNum",
    "CompAuxLib",
    "PieceRef",
    "PieceDate",
    "EcritureLib",
    "Debit",
    "Credit",
    "EcritureLet",
    "DateLet",
    "ValidDate",
    "Montantdevise",
    "Idevise",
)
RECAP_HEADER = (
    "Code",
    "Libellé",
    "Nb Salariés",
    "Base S.",
    "Taux S.",
    "Salarial",
    "Base P.",
    "Taux P.",
    "Patronal",
    "+ CSG",
    "+ FS/Prévoyance",
)
# Colonne qui porte le montant des lignes de gain et de total (« Salaire
# Brut », « Net à payer ») : « Salarial », confirmé par l'utilisateur le
# 2026-12-03 sur un vrai récapitulatif.
RECAP_AMOUNT_COLUMN = "Salarial"

_CENT = Decimal("0.01")


@dataclass(frozen=True)
class Employee:
    nir: str
    lastName: str
    firstName: str
    baseSalary: Decimal


@dataclass(frozen=True)
class Payslip:
    """Paie d'un salarié pour un mois : tout ce que les trois sources reprennent."""

    gross: Decimal
    employee: dict[str, Decimal]  # cotisations salariales, par organisme
    employer: dict[str, Decimal]  # cotisations patronales, par organisme
    netTaxable: Decimal
    withholding: Decimal
    netPaid: Decimal

    @property
    def netBeforeTax(self) -> Decimal:
        return self.netPaid + self.withholding


@dataclass(frozen=True)
class FictiveDossier:
    """Un dossier généré : ses fichiers, ses totaux attendus et ses témoins."""

    directory: Path
    year: int
    dsnFiles: tuple[Path, ...]
    fecFile: Path
    recapFile: Path
    nextFecFile: Path  # janvier de l'exercice suivant, « demandé au client »
    expected: dict[str, Decimal]  # totaux annuels, identiques dans les 3 sources
    witnesses: tuple[str, ...]  # NIR et noms : ne doivent sortir d'aucun lecteur


def generateDossier(
    directory: Path, seed: int = 0, year: int = 2024, employeeCount: int = 6
) -> FictiveDossier:
    """Écrit un dossier fictif cohérent dans `directory` et le décrit."""
    rng = random.Random(seed)
    employees = [_employee(rng, number) for number in range(1, employeeCount + 1)]
    months = range(1, 13)
    slips = {
        month: [_payslip(e.baseSalary + _bonus(rng, month)) for e in employees]
        for month in months
    }

    directory.mkdir(parents=True, exist_ok=True)
    dsnFiles = tuple(
        _writeDsn(
            directory / f"dsn-{year}-{month:02d}.edi",
            year,
            month,
            employees,
            slips[month],
        )
        for month in months
    )
    fecFile = _writeFec(
        directory / f"000000000FEC{year}1231.txt", year, employees, slips
    )
    # Générateur à part : les dossiers de l'exercice restent identiques à ce
    # qu'ils étaient avant l'ajout du FEC suivant (runs comparables).
    nextRng = random.Random(f"exercice-suivant-{seed}")
    january = [e.baseSalary + _bonus(nextRng, 1) for e in employees]
    nextFecFile = _writeNextFec(
        directory / f"000000000FEC{year + 1}-janvier.txt",
        year,
        employees,
        slips[12],
        [_payslip(gross) for gross in january],
    )
    allSlips = [slip for month in months for slip in slips[month]]
    recapFile = _writeRecap(
        directory / f"recap-paie-{year}.xlsx", year, employeeCount, allSlips
    )

    witnesses = tuple(
        value for e in employees for value in (e.nir, e.lastName, e.firstName)
    )
    return FictiveDossier(
        directory=directory,
        year=year,
        dsnFiles=dsnFiles,
        fecFile=fecFile,
        recapFile=recapFile,
        nextFecFile=nextFecFile,
        expected=_expectedTotals(allSlips, employeeCount * 12),
        witnesses=witnesses,
    )


def _employee(rng: random.Random, number: int) -> Employee:
    nir = str(rng.choice((1, 2))) + "".join(str(rng.randrange(10)) for _ in range(12))
    return Employee(
        nir=nir,
        lastName=f"TEMOINNOM{number:02d}",
        firstName=f"Témoinprénom{number:02d}",
        baseSalary=Decimal(rng.randrange(1800, 4500, 50)),
    )


def _bonus(rng: random.Random, month: int) -> Decimal:
    if month == 12:
        return Decimal(rng.randrange(200, 1500, 50))
    return Decimal(rng.choice((0, 0, 0, 50, 120)))


def _round(amount: Decimal) -> Decimal:
    return amount.quantize(_CENT, rounding=ROUND_HALF_UP)


def _payslip(gross: Decimal) -> Payslip:
    employee = {org: _round(gross * rate) for org, rate in EMPLOYEE_RATES.items()}
    employer = {org: _round(gross * rate) for org, rate in EMPLOYER_RATES.items()}
    netBefore = gross - sum(employee.values())
    netTaxable = _round(netBefore + gross * TAXABLE_ADDBACK_RATE)
    withholding = _round(netTaxable * WITHHOLDING_RATE)
    return Payslip(
        gross=gross,
        employee=employee,
        employer=employer,
        netTaxable=netTaxable,
        withholding=withholding,
        netPaid=netBefore - withholding,
    )


def _sum(values) -> Decimal:
    return sum(values, Decimal(0))


def _organismTotal(slips: list[Payslip], organism: str) -> Decimal:
    return _sum(s.employee[organism] + s.employer[organism] for s in slips)


def _expectedTotals(slips: list[Payslip], employeeMonths: int) -> dict[str, Decimal]:
    return {
        "salaire_brut": _sum(s.gross for s in slips),
        "net_imposable": _sum(s.netTaxable for s in slips),
        "pas": _sum(s.withholding for s in slips),
        "net_a_payer": _sum(s.netPaid for s in slips),
        "urssaf": _organismTotal(slips, URSSAF_ID),
        "retraite": _organismTotal(slips, PENSION_ID),
        "prevoyance": _organismTotal(slips, INSURANCE_ID),
        "charges_patronales": _sum(_sum(s.employer.values()) for s in slips),
        "salaries_mois": Decimal(employeeMonths),
    }


def _writeDsn(
    path: Path, year: int, month: int, employees: list[Employee], slips: list[Payslip]
) -> Path:
    lastDay = calendar.monthrange(year, month)[1]
    lines = [
        ("S10.G00.00.001", "LOGICIEL FICTIF"),
        ("S20.G00.05.001", "01"),
        ("S20.G00.05.002", "01"),
        ("S20.G00.05.005", f"01{month:02d}{year}"),
        ("S21.G00.06.001", "000000000"),
        ("S21.G00.11.001", "00011"),
    ]
    for organism in EMPLOYEE_RATES:
        lines += [
            ("S21.G00.20.001", organism),
            ("S21.G00.20.005", _dsnAmount(_organismTotal(slips, organism))),
        ]
    lines += [
        ("S21.G00.23.001", URSSAF_CODE),
        ("S21.G00.23.005", _dsnAmount(_organismTotal(slips, URSSAF_ID))),
    ]
    for employee, slip in zip(employees, slips, strict=True):
        lines += [
            ("S21.G00.30.001", employee.nir),
            ("S21.G00.30.002", employee.lastName),
            ("S21.G00.30.004", employee.firstName),
            ("S21.G00.40.001", "01012020"),
            ("S21.G00.50.001", f"{lastDay}{month:02d}{year}"),
            ("S21.G00.50.002", _dsnAmount(slip.netTaxable)),
            ("S21.G00.50.004", _dsnAmount(slip.netPaid)),
            ("S21.G00.50.009", _dsnAmount(slip.withholding)),
            ("S21.G00.51.001", f"01{month:02d}{year}"),
            ("S21.G00.51.002", f"{lastDay}{month:02d}{year}"),
            ("S21.G00.51.011", "001"),
            ("S21.G00.51.013", _dsnAmount(slip.gross)),
            # Brut chômage : même montant, ne doit pas être compté en plus.
            ("S21.G00.51.011", "002"),
            ("S21.G00.51.013", _dsnAmount(slip.gross)),
        ]
    lines.append(("S90.G00.90.001", str(len(lines) + 1)))
    text = "".join(f"{rubric},'{value}'\n" for rubric, value in lines)
    # Latin-1 : le lecteur doit savoir lire un fichier qui n'est pas en UTF-8.
    path.write_text(text, encoding="latin-1")
    return path


def _dsnAmount(amount: Decimal) -> str:
    """Montant DSN : point décimal, toujours deux décimales."""
    return f"{amount:.2f}"


def _fecAmount(amount: Decimal) -> str:
    # Le côté sans montant porte « 0,00 », comme dans un export réel : une case
    # vide rend la ligne illisible pour l'outil FEC du chatbot (essai du
    # 2026-12-22).
    return f"{amount:.2f}".replace(".", ",")


_JOURNAL_LABELS = {
    PAYROLL_JOURNAL: "Paie",
    BANK_JOURNAL: "Banque",
    OPENING_JOURNAL: "A-nouveaux",
}


def _fecLine(
    rows, journal, number, day, account, debit, credit, aux="", auxLabel="", label=""
):
    rows.append(
        {
            "JournalCode": journal,
            "JournalLib": _JOURNAL_LABELS[journal],
            "EcritureNum": number,
            "EcritureDate": day,
            "CompteNum": account,
            "CompteLib": "",
            "CompAuxNum": aux,
            "CompAuxLib": auxLabel,
            "PieceRef": number,
            "PieceDate": day,
            "EcritureLib": label,
            "Debit": _fecAmount(debit),
            "Credit": _fecAmount(credit),
            "EcritureLet": "",
            "DateLet": "",
            "ValidDate": day,
            "Montantdevise": "",
            "Idevise": "",
        }
    )


def _payrollRows(rows, year, month, employees, monthSlips, number) -> None:
    """L'écriture de paie d'un mois, datée du dernier jour du mois."""
    zero = Decimal(0)
    day = f"{year}{month:02d}{calendar.monthrange(year, month)[1]:02d}"
    _fecLine(
        rows,
        PAYROLL_JOURNAL,
        number,
        day,
        GROSS_ACCOUNT,
        _sum(s.gross for s in monthSlips),
        zero,
        label=f"Salaires {month:02d}/{year}",
    )
    for organism, account in EMPLOYER_ACCOUNTS.items():
        _fecLine(
            rows,
            PAYROLL_JOURNAL,
            number,
            day,
            account,
            _sum(s.employer[organism] for s in monthSlips),
            zero,
            label=f"Charges {month:02d}/{year}",
        )
    for organism, account in ORGANISM_ACCOUNTS.items():
        _fecLine(
            rows,
            PAYROLL_JOURNAL,
            number,
            day,
            account,
            zero,
            _organismTotal(monthSlips, organism),
            label=f"Charges {month:02d}/{year}",
        )
    _fecLine(
        rows,
        PAYROLL_JOURNAL,
        number,
        day,
        WITHHOLDING_ACCOUNT,
        zero,
        _sum(s.withholding for s in monthSlips),
        label=f"PAS {month:02d}/{year}",
    )
    for employee, slip in zip(employees, monthSlips, strict=True):
        fullName = f"{employee.lastName} {employee.firstName}"
        _fecLine(
            rows,
            PAYROLL_JOURNAL,
            number,
            day,
            NET_ACCOUNT,
            zero,
            slip.netPaid,
            aux=f"421{employee.lastName}",
            auxLabel=fullName,
            label=f"Salaire {fullName}",
        )


def _paymentRows(rows, year, month, employees, monthSlips, payDay, payNumber) -> None:
    """Le virement des nets d'un mois : un débit 421 par salarié, crédit 512."""
    zero = Decimal(0)
    for employee, slip in zip(employees, monthSlips, strict=True):
        fullName = f"{employee.lastName} {employee.firstName}"
        _fecLine(
            rows,
            BANK_JOURNAL,
            payNumber,
            payDay,
            NET_ACCOUNT,
            slip.netPaid,
            zero,
            aux=f"421{employee.lastName}",
            auxLabel=fullName,
            label=f"Virement {fullName}",
        )
    _fecLine(
        rows,
        BANK_JOURNAL,
        payNumber,
        payDay,
        BANK_ACCOUNT,
        zero,
        _sum(s.netPaid for s in monthSlips),
        label=f"Virement salaires {month:02d}/{year}",
    )


def _writeRows(path: Path, rows: list[dict[str, str]]) -> Path:
    text = "\t".join(FEC_COLUMNS) + "\n"
    text += "".join(
        "\t".join(row[column] for column in FEC_COLUMNS) + "\n" for row in rows
    )
    path.write_text(text, encoding="utf-8")
    return path


def _writeFec(
    path: Path, year: int, employees: list[Employee], slips: dict[int, list[Payslip]]
) -> Path:
    rows = []
    for month, monthSlips in slips.items():
        _payrollRows(
            rows, year, month, employees, monthSlips, f"{PAYROLL_JOURNAL}{month:02d}"
        )
        if month < 12:  # le virement de décembre tombe sur l'exercice suivant
            _paymentRows(
                rows,
                year,
                month,
                employees,
                monthSlips,
                f"{year}{month + 1:02d}05",
                f"{BANK_JOURNAL}{month:02d}",
            )
    return _writeRows(path, rows)


def _writeNextFec(
    path: Path,
    year: int,
    employees: list[Employee],
    december: list[Payslip],
    january: list[Payslip],
) -> Path:
    """Le FEC de janvier de l'exercice suivant, tel que le client le fournirait.

    À-nouveaux au 1er janvier (dettes de paie de décembre, contre le 890),
    virement des nets de décembre le 5, paie de janvier le 31. C'est ce qui
    permet de voir qu'une paie de décembre a été passée sur l'exercice
    suivant, et non oubliée.
    """
    nextYear = year + 1
    rows = []
    opening = f"{OPENING_JOURNAL}01"
    day = f"{nextYear}0101"
    debts = {NET_ACCOUNT: _sum(s.netPaid for s in december)}
    debts[WITHHOLDING_ACCOUNT] = _sum(s.withholding for s in december)
    for organism, account in ORGANISM_ACCOUNTS.items():
        debts[account] = _organismTotal(december, organism)
    zero = Decimal(0)
    _fecLine(
        rows, OPENING_JOURNAL, opening, day, OPENING_ACCOUNT, _sum(debts.values()), zero
    )
    for account, amount in debts.items():
        _fecLine(rows, OPENING_JOURNAL, opening, day, account, zero, amount)
    _paymentRows(
        rows, year, 12, employees, december, f"{nextYear}0105", f"{BANK_JOURNAL}01"
    )
    _payrollRows(rows, nextYear, 1, employees, january, f"{PAYROLL_JOURNAL}01")
    return _writeRows(path, rows)


def _writeRecap(
    path: Path, year: int, employeeCount: int, slips: list[Payslip]
) -> Path:
    gross = _sum(s.gross for s in slips)
    employeeTotal = _sum(_sum(s.employee.values()) for s in slips)
    employerTotal = _sum(_sum(s.employer.values()) for s in slips)
    urssafEmployer = _sum(s.employer[URSSAF_ID] for s in slips)
    workAccident = _round(urssafEmployer * WORK_ACCIDENT_SHARE)
    accidentWithCode = _round(workAccident / 2)

    def contribution(code, label, organism, employerAmount=None):
        employeeAmount = _sum(s.employee[organism] for s in slips)
        if employerAmount is None:
            employerAmount = _sum(s.employer[organism] for s in slips)
        return {
            "Code": code,
            "Libellé": label,
            "Base S.": gross,
            "Taux S.": EMPLOYEE_RATES[organism] * 100,
            "Salarial": employeeAmount,
            "Base P.": gross,
            "Taux P.": EMPLOYER_RATES[organism] * 100,
            "Patronal": employerAmount,
        }

    def amount(label, value, code=None, **extra):
        return {"Code": code, "Libellé": label, RECAP_AMOUNT_COLUMN: value, **extra}

    lines = [
        amount("Salaire de base", gross, code="1000"),
        amount("Salaire Brut", gross, **{"Nb Salariés": employeeCount}),
        {"Libellé": "  Plafond SS", "Base S.": Decimal(3864 * 12 * employeeCount)},
        {"Libellé": "  Tranche A", "Base S.": gross},
        contribution(
            "2000",
            "Cotisations URSSAF (fictives)",
            URSSAF_ID,
            urssafEmployer - workAccident,
        ),
        {
            "Code": "2100",
            "Libellé": "Accident du travail",
            "Patronal": accidentWithCode,
        },
        {"Libellé": "Accident du travail", "Patronal": workAccident - accidentWithCode},
        contribution("3000", "Retraite complémentaire (fictive)", PENSION_ID),
        contribution("4000", "Prévoyance (fictive)", INSURANCE_ID),
        amount("Total des retenues", employeeTotal, Patronal=employerTotal),
        amount("Net imposable", _sum(s.netTaxable for s in slips)),
        amount(
            "Net à payer avant impôt sur le revenu", _sum(s.netBeforeTax for s in slips)
        ),
        amount(
            "Impôt sur le revenu prélevé à la source - PAS",
            _sum(s.withholding for s in slips),
        ),
        amount("Net à payer", _sum(s.netPaid for s in slips)),
        amount("Coût global", gross + employerTotal),
    ]

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Récapitulatif"
    sheet.append([f"Récapitulatif de paie fictif — exercice {year}"])
    sheet.append([])
    sheet.append(list(RECAP_HEADER))
    for values in lines:
        sheet.append([_cellValue(values.get(column)) for column in RECAP_HEADER])
    workbook.save(path)
    return path


def _cellValue(value: object) -> object:
    # Les montants s'écrivent en nombre, comme dans un export réel.
    return float(value) if isinstance(value, Decimal) else value


def dropFecEntry(fecFile: Path, entryNumber: str) -> None:
    """Anomalie : retire du FEC toutes les lignes d'une écriture (ex. `PA03`)."""
    lines = fecFile.read_text(encoding="utf-8").splitlines(keepends=True)
    numberColumn = FEC_COLUMNS.index("EcritureNum")
    kept = [lines[0]] + [
        line for line in lines[1:] if line.split("\t")[numberColumn] != entryNumber
    ]
    if len(kept) == len(lines):
        raise ValueError(f"Écriture {entryNumber} absente du FEC fictif.")
    fecFile.write_text("".join(kept), encoding="utf-8")
