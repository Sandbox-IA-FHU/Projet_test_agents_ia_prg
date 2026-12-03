"""Tests du lecteur de DSN : totaux, minimisation, erreurs."""

from decimal import Decimal
from pathlib import Path

import pytest

from revue_paie.dsn import readDsn, totalsByMonth, yearTotals
from revue_paie.errors import DsnError
from revue_paie.fictif import (
    INSURANCE_ID,
    PENSION_ID,
    URSSAF_CODE,
    URSSAF_ID,
    generateDossier,
)


@pytest.fixture(scope="module")
def dossier(tmp_path_factory):
    return generateDossier(tmp_path_factory.mktemp("dossier"), seed=7)


def test_dsnYearTotalsMatchThePayroll(dossier):
    byMonth = totalsByMonth([readDsn(path) for path in dossier.dsnFiles])
    total = yearTotals(byMonth)

    assert list(byMonth) == [f"2024-{month:02d}" for month in range(1, 13)]
    assert total.grossPay == dossier.expected["salaire_brut"]
    assert total.netTaxable == dossier.expected["net_imposable"]
    assert total.netPaid == dossier.expected["net_a_payer"]
    assert total.withholdingTax == dossier.expected["pas"]
    assert total.employeeMonths == dossier.expected["salaries_mois"]
    assert total.organismPayments == {
        URSSAF_ID: dossier.expected["urssaf"],
        PENSION_ID: dossier.expected["retraite"],
        INSURANCE_ID: dossier.expected["prevoyance"],
    }
    assert total.aggregatedContributions == {URSSAF_CODE: dossier.expected["urssaf"]}


def test_dsnKeepsNoPersonalData(dossier):
    declarations = [readDsn(path) for path in dossier.dsnFiles]
    seen = repr(declarations) + repr(totalsByMonth(declarations))

    leaked = [witness for witness in dossier.witnesses if witness in seen]
    assert leaked == []


def test_onlyGrossPayKindIsCounted(tmp_path):
    path = _dsn(
        tmp_path,
        "S21.G00.51.011,'001'\nS21.G00.51.013,'1000.00'\n"
        "S21.G00.51.011,'002'\nS21.G00.51.013,'1000.00'\n",
    )
    assert readDsn(path).totals.grossPay == Decimal("1000.00")


def test_duplicateMonthlyDsnIsRefused(dossier):
    first = readDsn(dossier.dsnFiles[0])
    with pytest.raises(DsnError, match="Ne garder que la dernière"):
        totalsByMonth([first, first])


def test_otherNaturesAreIgnored(tmp_path):
    path = _dsn(tmp_path, "S21.G00.51.011,'001'\nS21.G00.51.013,'500'\n", nature="02")
    assert totalsByMonth([readDsn(path)]) == {}


def test_malformedLineNamesTheLineNotTheValue(tmp_path):
    path = _dsn(tmp_path, "TEMOINNOM99 sans virgule\n")
    with pytest.raises(DsnError, match="ligne 4") as error:
        readDsn(path)
    assert "TEMOINNOM99" not in str(error.value)


def test_unreadableAmountNamesTheRubricNotTheValue(tmp_path):
    path = _dsn(tmp_path, "S21.G00.50.004,'TEMOIN12,5'\n")
    with pytest.raises(DsnError, match=r"S21\.G00\.50\.004") as error:
        readDsn(path)
    assert "TEMOIN" not in str(error.value)


def test_missingDeclaredMonthIsAnError(tmp_path):
    path = tmp_path / "sans-mois.edi"
    path.write_text("S20.G00.05.001,'01'\n", encoding="utf-8")
    with pytest.raises(DsnError, match=r"S20\.G00\.05\.005"):
        readDsn(path)


def test_missingFileIsADsnError(tmp_path):
    with pytest.raises(DsnError, match="Vérifier le chemin"):
        readDsn(tmp_path / "absente.edi")


def _dsn(directory: Path, body: str, nature: str = "01") -> Path:
    path = directory / "essai.edi"
    header = (
        f"S20.G00.05.001,'{nature}'\nS20.G00.05.002,'01'\nS20.G00.05.005,'01032024'\n"
    )
    path.write_text(header + body, encoding="utf-8")
    return path
