"""Outil `audit_dsn_lire` : les totaux mensuels de DSN, prêts pour un rapprochement.

Lit une ou plusieurs DSN mensuelles avec `reader.py`, qui ne garde que des
totaux, et rend un résultat sur le modèle de `fec_lire` : des lignes à
recopier telles quelles dans un classeur (une par rubrique et par mois) et
les totaux qui permettent à `excel_creer` de contrôler la recopie. Contrat :
`SPEC.md`.

Rien de ce qui sort d'ici ne permet d'identifier un salarié : ni NIR, ni nom,
ni montant individuel, seulement des sommes par mois et un effectif.
"""

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from .reader import DsnError, DsnTotals, readDsn, totalsByMonth, yearTotals

TOOL_NAME = "audit_dsn_lire"
MAX_FILES = 24

# Rubriques rendues, dans l'ordre des lignes, et leur lecture dans les totaux.
RUBRICS = ("brut", "net_imposable", "pas", "net_verse", "organismes")

CODE_UNREADABLE = "dsn_illisible"
CODE_DUPLICATE = "dsn_en_double"
CODE_NO_MONTHLY = "aucune_dsn_mensuelle"
CODE_TOO_MANY = "trop_de_fichiers"


@dataclass(frozen=True)
class DsnToolError(Exception):
    """Erreur de l'outil : un code stable et un message sans valeur lue."""

    code: str
    message: str

    def __str__(self) -> str:
        return f"{self.code} : {self.message}"


def readDsnFiles(paths: list[Path]) -> dict:
    """Totaux mensuels et annuels des DSN mensuelles données.

    Lève `DsnToolError` : `trop_de_fichiers` (aucun ou plus de 24),
    `dsn_illisible`, `dsn_en_double` (deux DSN mensuelles pour le même mois et
    le même établissement), `aucune_dsn_mensuelle`.
    """
    if not paths or len(paths) > MAX_FILES:
        raise DsnToolError(
            CODE_TOO_MANY, f"Entre 1 et {MAX_FILES} DSN attendues, {len(paths)} reçues."
        )
    try:
        declarations = [readDsn(path) for path in paths]
    except DsnError as error:
        raise DsnToolError(CODE_UNREADABLE, str(error)) from error
    try:
        byMonth = totalsByMonth(declarations)
    except DsnError as error:
        raise DsnToolError(CODE_DUPLICATE, str(error)) from error
    if not byMonth:
        raise DsnToolError(
            CODE_NO_MONTHLY,
            "Aucune DSN mensuelle (nature 01) parmi les fichiers : seulement des "
            "signalements.",
        )

    year = yearTotals(byMonth)
    lines = [
        {"rubrique": rubric, "mois": month, "montant": _number(_rubric(totals, rubric))}
        for month, totals in byMonth.items()
        for rubric in RUBRICS
    ]
    return {
        "mois": list(byMonth),
        "mois_manquants": _missingMonths(list(byMonth)),
        "lignes": lines,
        "totaux": {rubric: _number(_rubric(year, rubric)) for rubric in RUBRICS},
        "total_lignes": _number(sum(_rubric(year, rubric) for rubric in RUBRICS)),
        "organismes": {
            organism: _number(amount)
            for organism, amount in sorted(year.organismPayments.items())
        },
        "effectif": {month: totals.employeeMonths for month, totals in byMonth.items()},
        "fichiers": [
            {
                "fichier": declaration.fileName,
                "mois": declaration.month,
                "nature": declaration.nature,
                "type": declaration.kind,
                "retenu": declaration.nature == "01",
            }
            for declaration in declarations
        ],
    }


def _rubric(totals: DsnTotals, rubric: str) -> Decimal:
    if rubric == "brut":
        return totals.grossPay
    if rubric == "net_imposable":
        return totals.netTaxable
    if rubric == "pas":
        return totals.withholdingTax
    if rubric == "net_verse":
        return totals.netPaid
    return sum(totals.organismPayments.values(), Decimal(0))


def _number(amount: Decimal) -> float:
    """Montant au centime, en nombre JSON : 1234.5 pour 1 234,50 €."""
    return float(amount.quantize(Decimal("0.01")))


def _missingMonths(months: list[str]) -> list[str]:
    """Mois absents entre le premier et le dernier mois déclaré."""
    first, last = months[0], months[-1]
    year, month = int(first[:4]), int(first[5:])
    missing = []
    while f"{year:04d}-{month:02d}" < last:
        current = f"{year:04d}-{month:02d}"
        if current not in months:
            missing.append(current)
        month += 1
        if month == 13:
            year, month = year + 1, 1
    return missing
