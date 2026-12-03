"""Écriture de la feuille de travail du cycle personnel (.xlsx).

Quatre onglets : Rapprochement (une ligne par contrôle, les trois sources
côte à côte), Détail mensuel (DSN contre FEC), Points (un par écart : cause
proposée par les règles de `regles.py`, ou « à investiguer »), Paramètres
(fichiers lus, seuil, date).

La feuille contient les chiffres de paie du client : elle s'écrit dans
`data/`, jamais ailleurs dans le dépôt, et un fichier existant n'est jamais
écrasé.
"""

from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from revue_paie.errors import WorkpaperError
from revue_paie.points import CAUSES, Point
from revue_paie.rapprochement import (
    STATUS_GAP,
    STATUS_INCOMPLETE,
    MonthlyLine,
    ReconciliationLine,
)

AMOUNT_FORMAT = "#,##0.00;[Red]-#,##0.00"
SHEET_RECONCILIATION = "Rapprochement"
SHEET_MONTHLY = "Détail mensuel"
SHEET_POINTS = "Points"
SHEET_PARAMETERS = "Paramètres"

_HEADER_FONT = Font(bold=True)
_STATUS_FILLS = {
    STATUS_GAP: PatternFill("solid", fgColor="F8CBAD"),
    STATUS_INCOMPLETE: PatternFill("solid", fgColor="FFE699"),
}


@dataclass(frozen=True)
class Workpaper:
    """Ce que la feuille contient. `parameters` : libellé → valeur affichée."""

    reconciliation: list[ReconciliationLine]
    monthly: list[MonthlyLine]
    parameters: dict[str, str]
    threshold: Decimal
    points: list[Point] = field(default_factory=list)


def writeWorkpaper(path: Path, workpaper: Workpaper) -> Path:
    """Écrit la feuille. Lève `WorkpaperError` si le fichier existe déjà."""
    if path.exists():
        raise WorkpaperError(
            f"{path.name} existe déjà : une feuille de travail n'est jamais "
            "écrasée. Choisir un autre nom."
        )
    if path.suffix.lower() != ".xlsx":
        raise WorkpaperError(f"{path.name} : l'extension doit être .xlsx.")

    workbook = openpyxl.Workbook()
    _reconciliationSheet(workbook.active, workpaper)
    _monthlySheet(workbook.create_sheet(SHEET_MONTHLY), workpaper.monthly)
    _pointsSheet(workbook.create_sheet(SHEET_POINTS), workpaper.points)
    _parametersSheet(workbook.create_sheet(SHEET_PARAMETERS), workpaper)

    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)
    return path


def _reconciliationSheet(sheet, workpaper: Workpaper) -> None:
    sheet.title = SHEET_RECONCILIATION
    header = [
        "Contrôle",
        "Libellé",
        "Récapitulatif de paie",
        "DSN",
        "FEC",
        "Écart récap − DSN",
        "Écart DSN − FEC",
        "Écart récap − FEC",
        "Statut",
        "Sources",
    ]
    _header(sheet, header)
    for line in workpaper.reconciliation:
        sheet.append(
            [
                line.control.controlId,
                line.control.label,
                line.recap,
                line.dsn,
                line.fec,
                line.recapMinusDsn,
                line.dsnMinusFec,
                line.recapMinusFec,
                line.status,
                _describeSources(line),
            ]
        )
        row = sheet.max_row
        for column in range(3, 9):
            sheet.cell(row, column).number_format = AMOUNT_FORMAT
        fill = _STATUS_FILLS.get(line.status)
        if fill is not None:
            sheet.cell(row, 9).fill = fill
    _widths(sheet, [22, 38, 18, 18, 18, 18, 18, 18, 14, 60])


def _monthlySheet(sheet, monthly: list[MonthlyLine]) -> None:
    _header(sheet, ["Contrôle", "Mois", "DSN", "FEC", "Écart DSN − FEC"])
    for line in monthly:
        sheet.append([line.control.controlId, line.month, line.dsn, line.fec, line.gap])
        for column in range(3, 6):
            sheet.cell(sheet.max_row, column).number_format = AMOUNT_FORMAT
    _widths(sheet, [22, 10, 18, 18, 18])


POINTS_NOTICE = (
    "Causes proposées par des règles, sans modèle, à partir du journal, de la "
    "date, du compte et des montants du FEC. À vérifier par l'auditeur."
)


def _pointsSheet(sheet, points: list[Point]) -> None:
    _header(sheet, ["Contrôle", "Cause proposée", "Mois", "Écritures citées", "Détail"])
    for point in points:
        sheet.append(
            [
                point.controlId,
                CAUSES[point.cause],
                point.month or "",
                ", ".join(point.entries),
                point.comment,
            ]
        )
    if not points:
        sheet.append(["", "Aucun écart supérieur au seuil.", "", "", ""])
    sheet.append([])
    sheet.append([POINTS_NOTICE])
    sheet.cell(sheet.max_row, 1).font = Font(italic=True)
    _widths(sheet, [22, 52, 10, 22, 70])


def _parametersSheet(sheet, workpaper: Workpaper) -> None:
    _header(sheet, ["Paramètre", "Valeur"])
    sheet.append(["Seuil d'écart (€)", workpaper.threshold])
    sheet.cell(sheet.max_row, 2).number_format = AMOUNT_FORMAT
    for label, value in workpaper.parameters.items():
        sheet.append([label, value])
    for row in sheet.iter_rows(min_row=2, min_col=2, max_col=2):
        row[0].alignment = Alignment(wrap_text=True, vertical="top")
    _widths(sheet, [34, 100])


def _describeSources(line: ReconciliationLine) -> str:
    control = line.control
    parts = []
    if control.recap is not None:
        where = (
            f"code {control.recap.code}"
            if control.recap.code
            else f"« {control.recap.label} »"
            + (
                f" (rang {control.recap.occurrence})"
                if control.recap.occurrence > 1
                else ""
            )
        )
        parts.append(f"récap : {where}, colonne {control.recap.columnLabel}")
    if control.dsnField is not None:
        parts.append(f"DSN : {control.dsnField}")
    if control.fec is not None:
        parts.append(f"FEC : {', '.join(control.fec.accounts)} ({control.fec.side})")
    return " ; ".join(parts)


def _header(sheet, titles: list[str]) -> None:
    sheet.append(titles)
    for cell in sheet[1]:
        cell.font = _HEADER_FONT
    sheet.freeze_panes = "A2"


def _widths(sheet, widths: list[int]) -> None:
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width
