"""Lecture d'un récapitulatif annuel de paie et de charges sociales (.xlsx).

Le tableau a pour colonnes `Code`, `Libellé`, `Nb Salariés`, `Base S.`,
`Taux S.`, `Salarial`, `Base P.`, `Taux P.`, `Patronal`, `+ CSG`,
`+ FS/Prévoyance`. Il commence après d'éventuelles lignes de titre : la ligne
d'en-tête est la première qui contient une cellule `Libellé`.

Trois particularités à prévoir :

- un même libellé revient plusieurs fois (« Accident du travail »,
  « Exonération cotisation sur HC/HS ») : une ligne se désigne par son code
  quand elle en a un, sinon par son libellé et son rang d'apparition ;
- certaines lignes donnent une base ou un compteur, pas un montant
  (« Plafond SS », « Tranche A ») : elles sont en retrait, et `indent` le
  garde ;
- la colonne qui porte le montant d'une ligne de gain ou de total
  (« Salaire Brut », « Net à payer ») n'est pas fixée ici : toutes les
  colonnes numériques sont gardées, le choix revient à la table de
  correspondance.

Le récapitulatif ne contient aucun nom de salarié : rien n'est écarté.
"""

import unicodedata
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

import openpyxl

from revue_paie.errors import RecapError

# En-têtes normalisés (minuscules, sans accent, espaces réduits)
CODE = "code"
LABEL = "libelle"
HEADCOUNT = "nb salaries"
EMPLOYEE_BASE = "base s."
EMPLOYEE_RATE = "taux s."
EMPLOYEE_AMOUNT = "salarial"
EMPLOYER_BASE = "base p."
EMPLOYER_RATE = "taux p."
EMPLOYER_AMOUNT = "patronal"
CSG = "+ csg"
FS_INSURANCE = "+ fs/prevoyance"

_HEADER_SEARCH_ROWS = 30
_EMPTY_MARKS = {"", "-"}


@dataclass(frozen=True)
class RecapLine:
    """Une ligne du récapitulatif."""

    row: int  # numéro de ligne dans la feuille
    code: str | None
    label: str  # sans les espaces de tête
    indent: int  # espaces de tête : ligne de base ou de détail si > 0
    occurrence: int  # rang de ce libellé parmi les lignes de même libellé
    values: dict[str, Decimal]  # colonnes numériques renseignées


@dataclass(frozen=True)
class Recap:
    """Le tableau lu : feuille, colonnes et lignes."""

    sheet: str
    columns: tuple[str, ...]
    lines: tuple[RecapLine, ...]


def normalize(text: str) -> str:
    """Minuscules, sans accent, espaces réduits : pour comparer en-têtes et libellés."""
    decomposed = unicodedata.normalize("NFKD", text)
    plain = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(plain.lower().split())


def readRecap(path: Path, sheetName: str | None = None) -> Recap:
    """Lit le tableau du récapitulatif (première feuille par défaut).

    Lève `RecapError` si le fichier manque, si aucune ligne d'en-tête n'est
    trouvée, ou si une cellule d'une colonne numérique n'est pas un nombre.
    """
    try:
        workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    except (OSError, ValueError, KeyError) as error:
        raise RecapError(
            f"Récapitulatif illisible : {path.name}. Est-ce bien un .xlsx ?"
        ) from error
    try:
        if sheetName is None:
            sheet = workbook.worksheets[0]
        elif sheetName in workbook.sheetnames:
            sheet = workbook[sheetName]
        else:
            raise RecapError(
                f"{path.name} : pas de feuille « {sheetName} » "
                f"(feuilles : {', '.join(workbook.sheetnames)})."
            )
        rows = list(sheet.iter_rows(values_only=True))
        title = sheet.title
    finally:
        workbook.close()

    headerIndex = _findHeader(rows)
    if headerIndex is None:
        raise RecapError(
            f"{path.name} : aucune ligne d'en-tête avec une colonne « Libellé » "
            f"dans les {_HEADER_SEARCH_ROWS} premières lignes."
        )
    columns = tuple(
        normalize(str(cell)) if cell is not None else "" for cell in rows[headerIndex]
    )
    labelColumn = columns.index(LABEL)
    codeColumn = columns.index(CODE) if CODE in columns else None
    numericColumns = [
        (position, name)
        for position, name in enumerate(columns)
        if name and position not in (labelColumn, codeColumn)
    ]

    lines = []
    seen: dict[str, int] = {}
    for rowIndex in range(headerIndex + 1, len(rows)):
        cells = rows[rowIndex]
        rowNumber = rowIndex + 1
        rawLabel = _cell(cells, labelColumn)
        rawCode = _cell(cells, codeColumn) if codeColumn is not None else None
        label = str(rawLabel).strip() if rawLabel is not None else ""
        code = str(rawCode).strip() if rawCode is not None else ""
        if not label and not code:
            continue
        key = normalize(label)
        seen[key] = seen.get(key, 0) + 1
        values = {}
        for position, name in numericColumns:
            value = _number(_cell(cells, position), path, rowNumber, name)
            if value is not None:
                values[name] = value
        lines.append(
            RecapLine(
                row=rowNumber,
                code=code or None,
                label=label,
                indent=len(str(rawLabel)) - len(str(rawLabel).lstrip())
                if rawLabel
                else 0,
                occurrence=seen[key],
                values=values,
            )
        )
    return Recap(sheet=title, columns=columns, lines=tuple(lines))


def findLine(recap: Recap, label: str, occurrence: int = 1) -> RecapLine:
    """La ligne de ce libellé (comparé sans casse ni accent), à ce rang."""
    key = normalize(label)
    for line in recap.lines:
        if normalize(line.label) == key and line.occurrence == occurrence:
            return line
    raise RecapError(f"Ligne « {label} » (rang {occurrence}) absente du récapitulatif.")


def findCode(recap: Recap, code: str) -> RecapLine:
    """La ligne de ce code. Lève `RecapError` si le code manque ou se répète."""
    matches = [line for line in recap.lines if line.code == code]
    if len(matches) != 1:
        raise RecapError(
            f"Code {code} : {len(matches)} lignes dans le récapitulatif, 1 attendue."
        )
    return matches[0]


def _findHeader(rows: list[tuple]) -> int | None:
    for index, cells in enumerate(rows[:_HEADER_SEARCH_ROWS]):
        if any(cell is not None and normalize(str(cell)) == LABEL for cell in cells):
            return index
    return None


def _cell(cells: tuple, position: int | None) -> object:
    if position is None or position >= len(cells):
        return None
    return cells[position]


def _number(value: object, path: Path, rowNumber: int, column: str) -> Decimal | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise RecapError(f"{path.name}, ligne {rowNumber} : booléen en « {column} ».")
    if isinstance(value, int | float):
        return Decimal(str(value))
    text = str(value).replace(" ", "").replace(" ", "").replace("%", "")
    if text in _EMPTY_MARKS:
        return None
    try:
        return Decimal(text.replace(",", "."))
    except InvalidOperation as error:
        raise RecapError(
            f"{path.name}, ligne {rowNumber} : valeur non numérique en « {column} »."
        ) from error
