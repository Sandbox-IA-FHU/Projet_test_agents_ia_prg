"""Tests du rapprochement : écarts, statuts, détail mensuel, contrôles."""

from decimal import Decimal
from pathlib import Path

import pytest

from revue_paie.errors import ControlsError
from revue_paie.fictif import dropFecEntry, generateDossier
from revue_paie.rapprochement import (
    STATUS_GAP,
    STATUS_INCOMPLETE,
    STATUS_OK,
    loadControls,
    monthlyDetail,
    readSources,
    reconcile,
)

CONTROLS_FILE = Path(__file__).resolve().parents[1] / "controles" / "rapprochement.toml"


def _sources(dossier):
    return readSources(list(dossier.dsnFiles), dossier.fecFile, dossier.recapFile)


def _byId(lines):
    return {line.control.controlId: line for line in lines}


def test_consistentDossierHasNoGapAtZeroThreshold(tmp_path):
    dossier = generateDossier(tmp_path, seed=1)
    lines = reconcile(loadControls(CONTROLS_FILE), _sources(dossier), Decimal(0))

    assert {line.control.controlId: line.status for line in lines} == {
        "salaire-brut": STATUS_OK,
        "net-imposable": STATUS_OK,
        "pas": STATUS_OK,
        "net-a-payer": STATUS_OK,
        "charges-patronales": STATUS_OK,
        "organismes-sociaux": STATUS_OK,
    }
    gross = _byId(lines)["salaire-brut"]
    assert gross.recap == gross.dsn == gross.fec == dossier.expected["salaire_brut"]


def test_unrecordedPayrollMonthIsFlaggedAndLocated(tmp_path):
    dossier = generateDossier(tmp_path, seed=1)
    before = _byId(
        reconcile(loadControls(CONTROLS_FILE), _sources(dossier), Decimal(0))
    )
    dropFecEntry(dossier.fecFile, "PA03")
    controls = loadControls(CONTROLS_FILE)
    sources = _sources(dossier)

    lines = _byId(reconcile(controls, sources, Decimal(0)))
    gross = lines["salaire-brut"]
    assert gross.status == STATUS_GAP
    assert gross.recapMinusDsn == 0
    assert gross.dsnMinusFec == gross.recapMinusFec > 0
    assert lines["net-imposable"].status == STATUS_OK  # pas de FEC dans ce contrôle
    assert gross.fec == before["salaire-brut"].fec - gross.dsnMinusFec

    monthlyGaps = {
        line.month: line.gap
        for line in monthlyDetail(controls, sources)
        if line.control.controlId == "salaire-brut" and line.gap != 0
    }
    assert monthlyGaps == {"2024-03": gross.dsnMinusFec}


def test_gapWithinThresholdIsOk(tmp_path):
    dossier = generateDossier(tmp_path, seed=1)
    dropFecEntry(dossier.fecFile, "PA03")
    controls = loadControls(CONTROLS_FILE)
    sources = _sources(dossier)
    gap = _byId(reconcile(controls, sources, Decimal(0)))["salaire-brut"].dsnMinusFec

    assert _byId(reconcile(controls, sources, gap))["salaire-brut"].status == STATUS_OK
    below = gap - Decimal("0.01")
    assert (
        _byId(reconcile(controls, sources, below))["salaire-brut"].status == STATUS_GAP
    )


def test_openingEntriesAreLeftOut(tmp_path):
    dossier = generateDossier(tmp_path, seed=1)
    with dossier.fecFile.open("a", encoding="utf-8") as fec:
        fields = ["AN", "A nouveaux", "AN1", "20240101", "421000"] + [""] * 6
        fields += ["", "5000,00"] + [""] * 5
        fec.write("\t".join(fields) + "\n")

    lines = _byId(reconcile(loadControls(CONTROLS_FILE), _sources(dossier), Decimal(0)))
    assert lines["net-a-payer"].status == STATUS_OK


HEAD = '[[controle]]\nid = "x"\n'
FEC_641 = 'fec = { comptes = ["641"], sens = "debit" }\n'
PAS_CONTROL = HEAD + 'dsn = "pas"\nfec = { comptes = ["4421"], sens = "credit" }\n'


def test_missingRecapLineMakesTheControlIncomplete(tmp_path):
    dossier = generateDossier(tmp_path, seed=1)
    controlsFile = tmp_path / "controles.toml"
    absent = 'recap = { ligne = "Ligne absente", colonne = "Salarial" }\n'
    controlsFile.write_text(
        HEAD + absent + 'dsn = "brut"\n' + FEC_641, encoding="utf-8"
    )
    (line,) = reconcile(loadControls(controlsFile), _sources(dossier), Decimal(0))

    assert line.status == STATUS_INCOMPLETE
    assert line.recap is None and line.recapMinusDsn is None
    assert line.dsnMinusFec == 0


@pytest.mark.parametrize(
    ("body", "message"),
    [
        (HEAD + 'dsn = "brut"\n', "deux sources"),
        (HEAD + 'dsn = "inconnu"\n' + FEC_641, "dsn inconnu"),
        (HEAD + 'dsn = "brut"\n' + FEC_641.replace("debit", "autre"), "sens"),
        (HEAD + 'dsn = "brut"\nrecap = { ligne = "Salaire Brut" }\n', "colonne"),
        (PAS_CONTROL + PAS_CONTROL, "répété"),
        ("journaux_a_nouveaux = []\n", "aucun contrôle"),
    ],
)
def test_invalidControlsAreRefused(tmp_path, body, message):
    path = tmp_path / "controles.toml"
    path.write_text(body, encoding="utf-8")
    with pytest.raises(ControlsError, match=message):
        loadControls(path)
