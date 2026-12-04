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
        anomalies.organismAsSupplier,
        anomalies.outOfScopeInSeparateEntry,
        anomalies.duplicatedChargesEntry,
        anomalies.bonusOutsidePayroll,
        anomalies.crossPosting,
        anomalies.reversedNotRebooked,
        anomalies.bookedNextMonth,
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


# --- Jeu `paie_v2` ---------------------------------------------------------


def test_organismAsSupplierOnlyHitsOrganismsInItsMonth(tmp_path):
    dossier = generateDossier(tmp_path, seed=5)
    anomaly = anomalies.organismAsSupplier(dossier)
    lines, monthlyGaps = _reconcile(dossier)

    assert anomaly.kind == anomalies.KIND_OUT_OF_SCOPE_ACCOUNT
    assert _gaps(lines) == {"organismes-sociaux"}
    assert monthlyGaps == {("organismes-sociaux", "2024-05"): anomaly.amount}
    moved = [e for e in readFec(dossier.fecFile) if e.account.startswith("401")]
    assert [(e.entryNumber, e.credit) for e in moved] == [("PA05", anomaly.amount)]


def test_organismAsSupplierAllYearHasNoMonth(tmp_path):
    dossier = generateDossier(tmp_path, seed=5)
    anomaly = anomalies.organismAsSupplier(dossier, month=None)
    lines, monthlyGaps = _reconcile(dossier)

    assert anomaly.month is None and len(anomaly.entries) == 12
    assert _gaps(lines) == {"organismes-sociaux"}
    assert {month for (_, month) in monthlyGaps} == {
        f"2024-{m:02d}" for m in range(1, 13)
    }
    assert lines["organismes-sociaux"].dsnMinusFec == anomaly.amount


def test_outOfScopeInSeparateEntryKeepsNetPayWhole(tmp_path):
    dossier = generateDossier(tmp_path, seed=5)
    anomaly = anomalies.outOfScopeInSeparateEntry(dossier)
    lines, monthlyGaps = _reconcile(dossier)

    assert _gaps(lines) == {"salaire-brut"}
    assert monthlyGaps == {("salaire-brut", "2024-05"): anomaly.amount}
    moved = [e for e in readFec(dossier.fecFile) if e.account.startswith("648")]
    assert [(e.entryNumber, e.debit) for e in moved] == [("OD05", anomaly.amount)]


def test_duplicatedChargesEntryHitsOnlyEmployerSide(tmp_path):
    dossier = generateDossier(tmp_path, seed=5)
    anomaly = anomalies.duplicatedChargesEntry(dossier)
    lines, monthlyGaps = _reconcile(dossier)

    assert anomaly.kind == anomalies.KIND_DUPLICATED_MONTH
    assert anomaly.entries == ("PA18", "PA25")
    assert _gaps(lines) == {"charges-patronales", "organismes-sociaux"}
    assert monthlyGaps == {("organismes-sociaux", "2024-06"): -anomaly.amount}
    # Chaque mois : une écriture de salaires et une de charges.
    payroll = {e.entryNumber for e in readFec(dossier.fecFile) if e.journal == "PA"}
    assert len(payroll) == 25


def test_bonusOutsidePayrollOnlyHitsGrossPay(tmp_path):
    dossier = generateDossier(tmp_path, seed=5)
    anomaly = anomalies.bonusOutsidePayroll(dossier)
    lines, monthlyGaps = _reconcile(dossier)

    assert _gaps(lines) == {"salaire-brut"}
    assert monthlyGaps == {("salaire-brut", "2024-07"): -anomaly.amount}
    assert anomaly.entries == ("BQ19",)


def test_crossPostingMovesAmountBetweenTwoControls(tmp_path):
    dossier = generateDossier(tmp_path, seed=5)
    anomaly = anomalies.crossPosting(dossier)
    lines, monthlyGaps = _reconcile(dossier)

    assert _gaps(lines) == {"salaire-brut", "charges-patronales"}
    assert lines["salaire-brut"].dsnMinusFec == -anomaly.amount
    assert lines["charges-patronales"].recapMinusFec == anomaly.amount
    assert monthlyGaps == {("salaire-brut", "2024-08"): -anomaly.amount}


def test_reversedEntryOnlyHitsDebitControls(tmp_path):
    """Les contrôles lus au crédit seul ne voient pas une contrepassation."""
    dossier = generateDossier(tmp_path, seed=5)
    anomaly = anomalies.reversedNotRebooked(dossier)
    lines, monthlyGaps = _reconcile(dossier)

    assert anomaly.entries == ("PA03", "OD03")
    assert _gaps(lines) == {"salaire-brut", "charges-patronales"}
    assert set(monthlyGaps) == {("salaire-brut", "2024-03")}


@pytest.mark.parametrize(
    ("inject", "months"),
    [
        (anomalies.bookedNextMonth, {"2024-03", "2024-04"}),
        (anomalies.dsnRegularisedLater, {"2024-04", "2024-06"}),
    ],
)
def test_shiftedMonthsLeaveNoGapOnTheYear(tmp_path, inject, months):
    dossier = generateDossier(tmp_path, seed=5)
    inject(dossier)
    lines, monthlyGaps = _reconcile(dossier)

    assert _gaps(lines) == set()
    assert {month for (_, month) in monthlyGaps} == months
    gross = [gap for (cid, _), gap in monthlyGaps.items() if cid == "salaire-brut"]
    assert len(gross) == 2 and sum(gross) == 0


def test_shiftedMonthsRefuseToLeaveTheYear(tmp_path):
    dossier = generateDossier(tmp_path, seed=5)
    with pytest.raises(ValueError):
        anomalies.bookedNextMonth(dossier, month=12)
    with pytest.raises(ValueError):
        anomalies.dsnRegularisedLater(dossier, month=11)


@pytest.mark.parametrize("name", sorted(anomalies.INJECTIONS))
def test_everyExplainableAnomalyHasACause(tmp_path, name):
    """Sans cause dans la liste fermée, ni règles ni skill ne pourraient la donner."""
    from revue_paie.points import CAUSES

    anomaly = anomalies.INJECTIONS[name](generateDossier(tmp_path, seed=5))
    noCause = {
        anomalies.KIND_DSN_ONLY,
        anomalies.KIND_RECAP_ONLY,
        anomalies.KIND_BOOKED_NEXT_MONTH,
        anomalies.KIND_DSN_REGULARISED,
    }
    assert (anomaly.kind in CAUSES) != (anomaly.kind in noCause)
