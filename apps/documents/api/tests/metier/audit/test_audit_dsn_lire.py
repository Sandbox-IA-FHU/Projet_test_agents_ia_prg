"""Tests de l'outil `audit_dsn_lire` : totaux, minimisation, erreurs.

Toutes les DSN sont écrites ici, inventées. Les rubriques individu portent des
valeurs témoins (NIR, nom, prénom, adresse) qui ne doivent jamais ressortir.
"""

from pathlib import Path

import pytest

from moteur.metier.audit.audit_dsn_lire import DsnToolError, readDsnFiles

WITNESS_NIR = "1999999999999"
WITNESS_NAME = "TEMOINNOMDSN"
WITNESS_FIRST_NAME = "TEMOINPRENOM"
WITNESS_STREET = "TEMOINRUE"
WITNESSES = (WITNESS_NIR, WITNESS_NAME, WITNESS_FIRST_NAME, WITNESS_STREET)


def _employee(gross: str, netTaxable: str, netPaid: str, tax: str) -> str:
    return (
        f"S21.G00.30.001,'{WITNESS_NIR}'\n"
        f"S21.G00.30.002,'{WITNESS_NAME}'\n"
        f"S21.G00.30.004,'{WITNESS_FIRST_NAME}'\n"
        f"S21.G00.30.008,'{WITNESS_STREET}'\n"
        f"S21.G00.50.002,'{netTaxable}'\n"
        f"S21.G00.50.004,'{netPaid}'\n"
        f"S21.G00.50.009,'{tax}'\n"
        "S21.G00.51.011,'001'\n"
        f"S21.G00.51.013,'{gross}'\n"
        "S21.G00.51.011,'002'\n"
        f"S21.G00.51.013,'{gross}'\n"
    )


def _dsn(
    directory: Path,
    month: int,
    *,
    nature: str = "01",
    nic: str = "00011",
    employees: int = 2,
    name: str | None = None,
) -> Path:
    body = (
        f"S20.G00.05.001,'{nature}'\n"
        "S20.G00.05.002,'01'\n"
        f"S20.G00.05.005,'01{month:02d}2025'\n"
        "S21.G00.06.001,'999999999'\n"
        f"S21.G00.11.001,'{nic}'\n"
        "S21.G00.20.001,'ORGANISME-A'\n"
        "S21.G00.20.005,'1500.00'\n"
        "S21.G00.20.001,'ORGANISME-B'\n"
        "S21.G00.20.005,'300.50'\n"
        "S21.G00.23.001,'100'\n"
        "S21.G00.23.005,'1500.00'\n"
    )
    body += "".join(
        _employee("2000.00", "1600.00", "1520.25", "79.75") for _ in range(employees)
    )
    path = directory / (name or f"dsn-2025-{month:02d}-{nic}.edi")
    path.write_text(body, encoding="utf-8")
    return path


@pytest.fixture
def year(tmp_path):
    return [_dsn(tmp_path, month) for month in range(1, 13)]


def test_monthlyLinesAndTotals(year):
    result = readDsnFiles(year)

    assert result["mois"] == [f"2025-{month:02d}" for month in range(1, 13)]
    assert result["mois_manquants"] == []
    assert len(result["lignes"]) == 12 * 5
    assert result["lignes"][:5] == [
        {"rubrique": "brut", "mois": "2025-01", "montant": 4000.0},
        {"rubrique": "net_imposable", "mois": "2025-01", "montant": 3200.0},
        {"rubrique": "pas", "mois": "2025-01", "montant": 159.5},
        {"rubrique": "net_verse", "mois": "2025-01", "montant": 3040.5},
        {"rubrique": "organismes", "mois": "2025-01", "montant": 1800.5},
    ]
    assert result["totaux"] == {
        "brut": 48000.0,
        "net_imposable": 38400.0,
        "pas": 1914.0,
        "net_verse": 36486.0,
        "organismes": 21606.0,
    }
    assert result["total_lignes"] == 146406.0
    assert result["organismes"] == {"ORGANISME-A": 18000.0, "ORGANISME-B": 3606.0}
    assert result["effectif"]["2025-06"] == 2


def test_totalLinesEqualsTheSumOfLines(year):
    result = readDsnFiles(year)
    assert (
        round(sum(line["montant"] for line in result["lignes"]), 2)
        == (result["total_lignes"])
    )


def test_toolKeepsNoPersonalData(year):
    seen = repr(readDsnFiles(year))
    assert [witness for witness in WITNESSES if witness in seen] == []


def test_twoEstablishmentsAreAddedByMonth(tmp_path):
    paths = [_dsn(tmp_path, 1), _dsn(tmp_path, 1, nic="00022", employees=1)]
    result = readDsnFiles(paths)
    assert result["totaux"]["brut"] == 6000.0
    assert result["effectif"] == {"2025-01": 3}


def test_missingMonthIsListed(tmp_path):
    paths = [_dsn(tmp_path, month) for month in (1, 2, 4, 5)]
    assert readDsnFiles(paths)["mois_manquants"] == ["2025-03"]


def test_signalementIsReadButNotKept(tmp_path):
    paths = [_dsn(tmp_path, 1), _dsn(tmp_path, 1, nature="02", name="signal.edi")]
    result = readDsnFiles(paths)
    assert result["totaux"]["brut"] == 4000.0
    assert [f["retenu"] for f in result["fichiers"]] == [True, False]


def test_duplicateMonthIsRefused(tmp_path):
    paths = [_dsn(tmp_path, 3), _dsn(tmp_path, 3, name="dsn-mars-bis.edi")]
    with pytest.raises(DsnToolError) as error:
        readDsnFiles(paths)
    assert error.value.code == "dsn_en_double"


def test_onlySignalementsIsAnError(tmp_path):
    with pytest.raises(DsnToolError) as error:
        readDsnFiles([_dsn(tmp_path, 1, nature="02")])
    assert error.value.code == "aucune_dsn_mensuelle"


def test_noFileIsAnError():
    with pytest.raises(DsnToolError) as error:
        readDsnFiles([])
    assert error.value.code == "trop_de_fichiers"


def test_unreadableFileNamesTheLineNotTheValue(tmp_path):
    path = tmp_path / "pas-une-dsn.edi"
    path.write_text(f"{WITNESS_NAME} sans virgule\n", encoding="utf-8")
    with pytest.raises(DsnToolError) as error:
        readDsnFiles([path])
    assert error.value.code == "dsn_illisible"
    assert "ligne 1" in error.value.message
    assert WITNESS_NAME not in str(error.value)


def test_latin1FileIsRead(tmp_path):
    path = _dsn(tmp_path, 1)
    text = path.read_text(encoding="utf-8") + "S21.G00.30.006,'Témoin'\n"
    path.write_bytes(text.encode("latin-1"))
    assert readDsnFiles([path])["totaux"]["brut"] == 4000.0


def test_severalMonthsInOneFileAreRefused(tmp_path):
    january = _dsn(tmp_path, 1).read_text(encoding="utf-8")
    february = _dsn(tmp_path, 2).read_text(encoding="utf-8")
    grouped = tmp_path / "dsn-groupees.edi"
    grouped.write_text(january + february, encoding="utf-8")
    with pytest.raises(DsnToolError) as error:
        readDsnFiles([grouped])
    assert error.value.code == "dsn_illisible"
    assert "plusieurs mois" in error.value.message
