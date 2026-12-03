"""Tests du lecteur de FEC : colonnes retenues, formats admis, erreurs."""

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from revue_paie.errors import FecError
from revue_paie.fec import movementsByMonth, readFec, totalMovement
from revue_paie.fictif import GROSS_ACCOUNT, NET_ACCOUNT, generateDossier


@pytest.fixture(scope="module")
def dossier(tmp_path_factory):
    return generateDossier(tmp_path_factory.mktemp("dossier"), seed=7)


def test_fecGrossAndNetMatchThePayroll(dossier):
    entries = readFec(dossier.fecFile)

    gross = totalMovement(movementsByMonth(entries, GROSS_ACCOUNT))
    net = totalMovement(movementsByMonth(entries, NET_ACCOUNT))

    assert gross.debit == dossier.expected["salaire_brut"]
    assert net.credit == dossier.expected["net_a_payer"]


def test_fecKeepsNoAuxiliaryOrLabel(dossier):
    seen = repr(readFec(dossier.fecFile))

    leaked = [witness for witness in dossier.witnesses if witness in seen]
    assert leaked == []


def test_pipeSeparatorAndAmountSideAreRead(tmp_path):
    path = tmp_path / "fec.txt"
    path.write_text(
        "JournalCode|EcritureNum|EcritureDate|CompteNum|Montant|Sens\n"
        "PA|1|20240131|641100|1 234,50|D\n"
        "PA|1|20240131|421000|1234,50|C\n",
        encoding="utf-8",
    )
    first, second = readFec(path)

    assert (first.debit, first.credit) == (Decimal("1234.50"), Decimal(0))
    assert (second.debit, second.credit) == (Decimal(0), Decimal("1234.50"))
    assert first.entryDate == date(2024, 1, 31)


def test_movementsAreGroupedByMonth(tmp_path):
    path = _fec(
        tmp_path,
        "PA\t1\t20240131\t641100\t100,00\t\n"
        "PA\t2\t20240229\t641200\t50,00\t\n"
        "PA\t3\t20240229\t645100\t70,00\t\n",
    )
    byMonth = movementsByMonth(readFec(path), "641")

    assert {month: m.debit for month, m in byMonth.items()} == {
        "2024-01": Decimal("100.00"),
        "2024-02": Decimal("50.00"),
    }


def test_missingColumnsAreListed(tmp_path):
    path = tmp_path / "fec.txt"
    path.write_text("JournalCode\tCompteNum\tDebit\tCredit\n", encoding="utf-8")
    with pytest.raises(FecError, match="ecriturenum, ecrituredate"):
        readFec(path)


def test_unreadableAmountNamesTheLineNotTheValue(tmp_path):
    path = _fec(tmp_path, "PA\t1\t20240131\t641100\tTEMOIN\t\n")
    with pytest.raises(FecError, match="ligne 2") as error:
        readFec(path)
    assert "TEMOIN" not in str(error.value)


def test_badDateIsAnError(tmp_path):
    path = _fec(tmp_path, "PA\t1\t31/01/2024\t641100\t1,00\t\n")
    with pytest.raises(FecError, match="AAAAMMJJ"):
        readFec(path)


def test_unknownSeparatorIsAnError(tmp_path):
    path = tmp_path / "fec.txt"
    path.write_text("JournalCode;CompteNum\n", encoding="utf-8")
    with pytest.raises(FecError, match="séparateur"):
        readFec(path)


def _fec(directory: Path, body: str) -> Path:
    path = directory / "fec.txt"
    header = "JournalCode\tEcritureNum\tEcritureDate\tCompteNum\tDebit\tCredit\n"
    path.write_text(header + body, encoding="utf-8")
    return path
