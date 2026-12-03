"""Tests des anomalies injectées : chacune laisse dans la feuille 1a la trace
attendue, et seulement celle-là.

Si une anomalie touchait d'autres contrôles que prévu, le jeu d'évaluation
noterait le skill sur une vérité terrain fausse.
"""

from decimal import Decimal
from pathlib import Path

import pytest

from revue_paie import anomalies
from revue_paie.fec import readFec
from revue_paie.fictif import generateDossier
from revue_paie.rapprochement import (
    STATUS_GAP,
    STATUS_OK,
    loadControls,
    monthlyDetail,
    readSources,
    reconcile,
)

CONTROLS_FILE = Path(__file__).resolve().parents[1] / "controles" / "rapprochement.toml"
WHOLE_MONTH = {
    "salaire-brut",
    "pas",
    "net-a-payer",
    "charges-patronales",
    "organismes-sociaux",
}


def _reconcile(dossier):
    controls = loadControls(CONTROLS_FILE)
    sources = readSources(list(dossier.dsnFiles), dossier.fecFile, dossier.recapFile)
    lines = {
        line.control.controlId: line
        for line in reconcile(controls, sources, Decimal(0))
    }
    monthlyGaps = {
        (line.control.controlId, line.month): line.gap
        for line in monthlyDetail(controls, sources)
        if line.gap
    }
    return lines, monthlyGaps


def _gaps(lines):
    return {cid for cid, line in lines.items() if line.status == STATUS_GAP}


@pytest.mark.parametrize(
    ("inject", "kind", "month"),
    [
        (anomalies.missingMonth, anomalies.KIND_MISSING_MONTH, "2024-03"),
        (anomalies.nextYearDecember, anomalies.KIND_NEXT_YEAR, "2024-12"),
        (anomalies.duplicatedMonth, anomalies.KIND_DUPLICATED_MONTH, "2024-06"),
    ],
)
def test_wholeMonthAnomaliesHitEveryFecControlInOneMonth(tmp_path, inject, kind, month):
    dossier = generateDossier(tmp_path, seed=5)
    anomaly = inject(dossier)
    lines, monthlyGaps = _reconcile(dossier)

    assert anomaly.kind == kind and anomaly.month == month
    assert _gaps(lines) == WHOLE_MONTH
    assert lines["net-imposable"].status == STATUS_OK
    assert {m for (_, m) in monthlyGaps} == {month}
    sign = -1 if kind == anomalies.KIND_DUPLICATED_MONTH else 1
    assert lines["salaire-brut"].dsnMinusFec * sign > 0


def test_outOfScopeAccountOnlyHitsGrossPay(tmp_path):
    dossier = generateDossier(tmp_path, seed=5)
    anomaly = anomalies.outOfScopeAccount(dossier)
    lines, monthlyGaps = _reconcile(dossier)

    assert _gaps(lines) == {"salaire-brut"}
    assert lines["salaire-brut"].dsnMinusFec == anomaly.amount
    assert monthlyGaps == {("salaire-brut", "2024-05"): anomaly.amount}
    moved = [e for e in readFec(dossier.fecFile) if e.account.startswith("648")]
    assert [(e.entryNumber, e.debit) for e in moved] == [("PA05", anomaly.amount)]


def test_miskeyedAmountHitsGrossAndNetInTheSameMonth(tmp_path):
    dossier = generateDossier(tmp_path, seed=5)
    anomaly = anomalies.miskeyedAmount(dossier)
    lines, monthlyGaps = _reconcile(dossier)

    assert _gaps(lines) == {"salaire-brut", "net-a-payer"}
    assert monthlyGaps == {
        ("salaire-brut", "2024-04"): -anomaly.amount,
        ("net-a-payer", "2024-04"): -anomaly.amount,
    }


def test_openingInOdOnlyHitsNetPayInJanuary(tmp_path):
    dossier = generateDossier(tmp_path, seed=5)
    anomaly = anomalies.openingInOd(dossier)
    lines, monthlyGaps = _reconcile(dossier)

    assert _gaps(lines) == {"net-a-payer"}
    assert monthlyGaps == {("net-a-payer", "2024-01"): -anomaly.amount}
    assert anomaly.entries == ("OD01",)


def test_dsnOnlyChangeIsLocatedButHasNoEntry(tmp_path):
    dossier = generateDossier(tmp_path, seed=5)
    anomaly = anomalies.dsnOnly(dossier)
    lines, monthlyGaps = _reconcile(dossier)

    gross = lines["salaire-brut"]
    assert _gaps(lines) == {"salaire-brut"}
    assert gross.recapMinusDsn == -anomaly.amount
    assert gross.dsnMinusFec == anomaly.amount and gross.recapMinusFec == 0
    assert monthlyGaps == {("salaire-brut", "2024-09"): anomaly.amount}
    assert anomaly.entries == ()


def test_recapOnlyChangeCannotBeLocatedInAMonth(tmp_path):
    dossier = generateDossier(tmp_path, seed=5)
    anomaly = anomalies.recapOnly(dossier)
    lines, monthlyGaps = _reconcile(dossier)

    gross = lines["salaire-brut"]
    assert _gaps(lines) == {"salaire-brut"}
    assert gross.recapMinusDsn == anomaly.amount and gross.dsnMinusFec == 0
    assert monthlyGaps == {}
    assert anomaly.month is None


@pytest.mark.parametrize(
    "inject",
    [
        anomalies.duplicatedMonth,
        anomalies.outOfScopeAccount,
        anomalies.miskeyedAmount,
        anomalies.openingInOd,
    ],
)
def test_modifiedFecStaysBalancedAndAddsNoWitness(tmp_path, inject):
    dossier = generateDossier(tmp_path, seed=5)
    before = dossier.fecFile.read_text(encoding="utf-8")
    inject(dossier)
    after = dossier.fecFile.read_text(encoding="utf-8")

    balances: dict[str, Decimal] = {}
    for entry in readFec(dossier.fecFile):
        balances[entry.entryNumber] = (
            balances.get(entry.entryNumber, Decimal(0)) + entry.debit - entry.credit
        )
    assert set(balances.values()) == {Decimal(0)}
    for witness in dossier.witnesses:
        assert after.count(witness) == before.count(witness)
