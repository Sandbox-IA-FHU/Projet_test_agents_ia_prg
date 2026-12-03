"""Tests du lecteur de récapitulatif de paie : en-tête, doublons, retraits."""

from decimal import Decimal

import openpyxl
import pytest

from revue_paie.errors import RecapError
from revue_paie.fictif import RECAP_AMOUNT_COLUMN, generateDossier
from revue_paie.recap import (
    EMPLOYER_AMOUNT,
    HEADCOUNT,
    findCode,
    findLine,
    normalize,
    readRecap,
)

AMOUNT = normalize(RECAP_AMOUNT_COLUMN)


@pytest.fixture(scope="module")
def recap(tmp_path_factory):
    dossier = generateDossier(tmp_path_factory.mktemp("dossier"), seed=7)
    return dossier, readRecap(dossier.recapFile)


def test_totalLinesMatchThePayroll(recap):
    dossier, table = recap

    assert (
        findLine(table, "Salaire Brut").values[AMOUNT]
        == dossier.expected["salaire_brut"]
    )
    assert findLine(table, "salaire brut").values[HEADCOUNT] == Decimal(6)
    assert (
        findLine(table, "NET A PAYER").values[AMOUNT] == dossier.expected["net_a_payer"]
    )
    total = findLine(table, "Total des retenues")
    assert total.values[EMPLOYER_AMOUNT] == dossier.expected["charges_patronales"]


def test_titleRowsBeforeTheHeaderAreSkipped(recap):
    _, table = recap
    assert table.lines[0].label == "Salaire de base"
    assert table.lines[0].row == 4


def test_repeatedLabelsAreNumbered(recap):
    _, table = recap
    first = findLine(table, "Accident du travail")
    second = findLine(table, "Accident du travail", occurrence=2)

    assert (first.code, second.code) == ("2100", None)
    assert findCode(table, "2100") == first


def test_indentedBaseLinesKeepTheirIndent(recap):
    _, table = recap
    assert findLine(table, "Plafond SS").indent == 2
    assert findLine(table, "Salaire Brut").indent == 0


def test_textNumbersAreRead(tmp_path):
    path = _workbook(
        tmp_path,
        [
            ["Code", "Libellé", "Taux S.", "Salarial"],
            ["", "Ligne", "7,30 %", "1 234,56"],
        ],
    )
    line = readRecap(path).lines[0]
    assert line.values == {"taux s.": Decimal("7.30"), "salarial": Decimal("1234.56")}


def test_missingHeaderIsAnError(tmp_path):
    path = _workbook(tmp_path, [["Rubrique", "Montant"]])
    with pytest.raises(RecapError, match="Libellé"):
        readRecap(path)


def test_nonNumericCellNamesTheRowNotTheValue(tmp_path):
    path = _workbook(tmp_path, [["Libellé", "Salarial"], ["Ligne", "TEMOIN"]])
    with pytest.raises(RecapError, match="ligne 2") as error:
        readRecap(path)
    assert "TEMOIN" not in str(error.value)


def test_unknownLabelIsAnError(recap):
    _, table = recap
    with pytest.raises(RecapError, match="absente"):
        findLine(table, "Ligne qui n'existe pas")


def _workbook(directory, rows):
    workbook = openpyxl.Workbook()
    for row in rows:
        workbook.active.append(row)
    path = directory / "recap.xlsx"
    workbook.save(path)
    return path
