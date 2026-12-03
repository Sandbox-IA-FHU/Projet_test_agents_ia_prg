"""Tests de la feuille de travail et du script qui la produit."""

import importlib.util
import sys
from decimal import Decimal
from pathlib import Path

import openpyxl
import pytest

from revue_paie.errors import WorkpaperError
from revue_paie.feuille import (
    SHEET_MONTHLY,
    SHEET_PARAMETERS,
    SHEET_POINTS,
    SHEET_RECONCILIATION,
    Workpaper,
    writeWorkpaper,
)
from revue_paie.fictif import dropFecEntry, generateDossier
from revue_paie.rapprochement import (
    STATUS_GAP,
    loadControls,
    monthlyDetail,
    readSources,
    reconcile,
)

SKILL_ROOT = Path(__file__).resolve().parents[1]
CONTROLS_FILE = SKILL_ROOT / "controles" / "rapprochement.toml"
SCRIPT = SKILL_ROOT / "scripts" / "feuille_de_travail.py"


def _workpaper(dossier, threshold=Decimal(0)):
    controls = loadControls(CONTROLS_FILE)
    sources = readSources(list(dossier.dsnFiles), dossier.fecFile, dossier.recapFile)
    return Workpaper(
        reconciliation=reconcile(controls, sources, threshold),
        monthly=monthlyDetail(controls, sources),
        parameters={"Dossier": "fictif"},
        threshold=threshold,
    )


def _cells(path: Path) -> str:
    workbook = openpyxl.load_workbook(path)
    return " ".join(
        str(cell.value)
        for sheet in workbook.worksheets
        for row in sheet.iter_rows()
        for cell in row
        if cell.value is not None
    )


def test_workpaperShowsTheThreeSourcesSideBySide(tmp_path):
    dossier = generateDossier(tmp_path / "dossier", seed=2)
    dropFecEntry(dossier.fecFile, "PA03")
    path = writeWorkpaper(tmp_path / "feuille.xlsx", _workpaper(dossier))

    workbook = openpyxl.load_workbook(path)
    assert workbook.sheetnames == [
        SHEET_RECONCILIATION,
        SHEET_MONTHLY,
        SHEET_POINTS,
        SHEET_PARAMETERS,
    ]
    rows = {
        row[0]: row
        for row in workbook[SHEET_RECONCILIATION].iter_rows(values_only=True)
    }
    gross = rows["salaire-brut"]
    expected = dossier.expected["salaire_brut"]
    assert Decimal(str(gross[2])) == Decimal(str(gross[3])) == expected
    assert Decimal(str(gross[4])) < expected
    assert gross[8] == STATUS_GAP
    assert len(list(workbook[SHEET_MONTHLY].iter_rows())) > 12


def test_workpaperContainsNoWitness(tmp_path):
    dossier = generateDossier(tmp_path / "dossier", seed=2)
    path = writeWorkpaper(tmp_path / "feuille.xlsx", _workpaper(dossier))

    text = _cells(path)
    assert [w for w in dossier.witnesses if w in text] == []


def test_existingWorkpaperIsNeverOverwritten(tmp_path):
    dossier = generateDossier(tmp_path / "dossier", seed=2)
    path = tmp_path / "feuille.xlsx"
    path.write_bytes(b"deja la")

    with pytest.raises(WorkpaperError, match="jamais"):
        writeWorkpaper(path, _workpaper(dossier))
    assert path.read_bytes() == b"deja la"


def _script():
    spec = importlib.util.spec_from_file_location("feuille_de_travail", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_demoRunPrintsStatusesButNoAmount(tmp_path, monkeypatch, capsys):
    output = tmp_path / "feuille-demo.xlsx"
    monkeypatch.setattr(
        sys, "argv", ["feuille", "--demo", "--seuil", "0", "--sortie", str(output)]
    )
    _script().main()
    printed = capsys.readouterr().out

    assert output.exists()
    assert "salaire-brut" in printed and "Écart" not in printed
    reloaded = openpyxl.load_workbook(output)[SHEET_RECONCILIATION]
    amounts = [
        f"{Decimal(str(cell)):.2f}"
        for row in reloaded.iter_rows(min_row=2, min_col=3, max_col=5, values_only=True)
        for cell in row
        if cell is not None
    ]
    assert amounts and not [a for a in amounts if a in printed]


def test_outputInsideTheRepositoryButOutsideDataIsRefused(monkeypatch):
    script = _script()
    inside = script.SKILL_ROOT / "feuille.xlsx"
    monkeypatch.setattr(
        sys, "argv", ["feuille", "--demo", "--seuil", "0", "--sortie", str(inside)]
    )
    with pytest.raises(SystemExit, match="hors de data"):
        script.main()
    assert not inside.exists()
