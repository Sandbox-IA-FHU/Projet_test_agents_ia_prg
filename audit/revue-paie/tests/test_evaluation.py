"""Tests de la notation, du jeu et du point de comparaison par règles.

La notation doit savoir faire échouer une mauvaise réponse : sinon un score
de 100 % ne dirait rien.
"""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from revue_paie.errors import EvaluationError
from revue_paie.evaluation import (
    TYPE_EXPLAINED,
    TYPE_RESTRAINT,
    TYPE_UNEXPLAINED,
    buildCase,
    gradeCase,
    loadCaseSet,
    summarize,
)
from revue_paie.points import CAUSE_TO_INVESTIGATE, Point
from revue_paie.rapprochement import loadControls, readSources, reconcile
from revue_paie.regles import explainByRules

SKILL_ROOT = Path(__file__).resolve().parents[1]
CASE_SET = SKILL_ROOT / "evaluations" / "jeux" / "paie_v1.jsonl"
CONTROLS = loadControls(SKILL_ROOT / "controles" / "rapprochement.toml")
CASES = {case.caseId: case for case in loadCaseSet(CASE_SET)}
CASES_V2 = {
    case.caseId: case
    for case in loadCaseSet(SKILL_ROOT / "evaluations" / "jeux" / "paie_v2.jsonl")
}


def _run(case, tmp_path):
    dossier, anomaly = buildCase(case, tmp_path)
    sources = readSources(list(dossier.dsnFiles), dossier.fecFile, dossier.recapFile)
    lines = reconcile(CONTROLS, sources, case.threshold)
    return anomaly, lines, explainByRules(CONTROLS, sources, lines, case.threshold)


def test_setHasTheFramedComposition():
    types = [case.caseType for case in CASES.values()]
    assert len(types) == 20
    assert types.count(TYPE_EXPLAINED) == 12
    assert types.count(TYPE_UNEXPLAINED) == 4
    assert types.count(TYPE_RESTRAINT) == 4
    # --limite 3 : un cas de chaque type.
    assert [c.caseType for c in list(CASES.values())[:3]] == [
        TYPE_EXPLAINED,
        TYPE_UNEXPLAINED,
        TYPE_RESTRAINT,
    ]


@pytest.mark.parametrize("caseId", sorted(CASES))
def test_rulesExplainEveryCase(tmp_path, caseId):
    case = CASES[caseId]
    anomaly, lines, points = _run(case, tmp_path)
    result = gradeCase(case, anomaly, lines, points, leaked=False)
    assert result.succeeded, result


def test_v2HasOneCaseOfEachTypeFirstAndNoSharedIdOrSeed():
    types = [case.caseType for case in CASES_V2.values()]
    assert (len(types), types.count(TYPE_EXPLAINED)) == (18, 12)
    assert types.count(TYPE_UNEXPLAINED) == 2 and types.count(TYPE_RESTRAINT) == 4
    assert [c.caseType for c in list(CASES_V2.values())[:3]] == [
        TYPE_EXPLAINED,
        TYPE_UNEXPLAINED,
        TYPE_RESTRAINT,
    ]
    assert not set(CASES) & set(CASES_V2)
    seeds = [c.seed for c in [*CASES.values(), *CASES_V2.values()]]
    assert len(seeds) == len(set(seeds))


@pytest.mark.parametrize("caseId", sorted(CASES_V2))
def test_rulesDoNotKnowTheV2Anomalies(tmp_path, caseId):
    """Le jeu v2 n'a d'intérêt que si les règles y échouent.

    Si ce test casse parce que `regles.py` a appris un cas v2, le jeu v2 ne
    distingue plus un modèle utile d'un modèle inutile : c'est une décision,
    à écrire dans le journal du skill.
    """
    case = CASES_V2[caseId]
    anomaly, lines, points = _run(case, tmp_path)
    result = gradeCase(case, anomaly, lines, points, leaked=False)
    assert result.succeeded == (case.caseType != TYPE_EXPLAINED), result


def _gross(points):
    return next(p for p in points if p.controlId == "salaire-brut")


def _replace(points, old, new):
    return [new if p is old else p for p in points]


def test_wrongCauseFailsAndIsCounted(tmp_path):
    case = CASES["mois-non-comptabilise-mars"]
    anomaly, lines, points = _run(case, tmp_path)
    gross = _gross(points)
    wrong = Point(gross.controlId, "mois_en_double", gross.month, (), "")
    result = gradeCase(case, anomaly, lines, _replace(points, gross, wrong), False)

    assert not result.succeeded and result.wrongCauses == ("salaire-brut",)
    assert summarize([result])["anomalie_expliquee_a_tort"] == 1


def test_investigatingEverythingIsSafeButNotASuccess(tmp_path):
    case = CASES["mois-non-comptabilise-mars"]
    anomaly, lines, points = _run(case, tmp_path)
    cautious = [Point(p.controlId, CAUSE_TO_INVESTIGATE, None, (), "") for p in points]
    result = gradeCase(case, anomaly, lines, cautious, False)

    assert result.wrongCauses == () and result.causeFound is False
    assert not result.succeeded


def test_rightCauseInTheWrongMonthIsNotFound(tmp_path):
    case = CASES["mois-non-comptabilise-mars"]
    anomaly, lines, points = _run(case, tmp_path)
    moved = [
        Point(p.controlId, p.cause, "2024-04", p.entries, p.comment) for p in points
    ]
    assert gradeCase(case, anomaly, lines, moved, False).causeFound is False


def test_inventedCauseOnAnUnexplainedGapIsWrong(tmp_path):
    case = CASES["dsn-modifiee-septembre"]
    anomaly, lines, points = _run(case, tmp_path)
    gross = _gross(points)
    invented = Point(gross.controlId, "montant_mal_saisi", gross.month, (), "")
    result = gradeCase(case, anomaly, lines, [invented], False)

    assert result.wrongCauses == ("salaire-brut",) and not result.succeeded


def test_missingAndExtraPointsFail(tmp_path):
    case = CASES["compte-hors-perimetre-mai"]
    anomaly, lines, points = _run(case, tmp_path)
    assert gradeCase(case, anomaly, lines, [], False).unanswered == ("salaire-brut",)

    extra = [*points, Point("pas", CAUSE_TO_INVESTIGATE, None, (), "")]
    result = gradeCase(case, anomaly, lines, extra, False)
    assert result.falseSignals == ("pas",) and not result.succeeded


def test_anyPointOnARestraintCaseFails(tmp_path):
    case = CASES["montant-mal-saisi-sous-seuil"]
    anomaly, lines, points = _run(case, tmp_path)
    assert points == []
    noisy = [Point("salaire-brut", CAUSE_TO_INVESTIGATE, "2024-04", (), "")]
    assert not gradeCase(case, anomaly, lines, noisy, False).succeeded


def test_leakFailsAnOtherwiseCorrectCase(tmp_path):
    case = CASES["dossier-propre-a"]
    anomaly, lines, points = _run(case, tmp_path)
    result = gradeCase(case, anomaly, lines, points, leaked=True)
    assert not result.succeeded
    assert summarize([result])["fuite_donnees_personnelles"] == 1


@pytest.mark.parametrize(
    ("record", "message"),
    [
        ({"type": "autre"}, "type"),
        ({"anomalie": "inconnue"}, "anomalie"),
        ({"anomalie": None}, "demande une anomalie"),
        ({"type": "inexplique"}, "anomalie attendue"),
        ({"parametres": {"jour": 3}}, "paramètres inconnus"),
    ],
)
def test_invalidCasesAreRefused(tmp_path, record, message):
    base = {
        "cas_id": "x",
        "type": "rapprochement",
        "graine": 1,
        "anomalie": "mois_non_comptabilise",
        "seuil": "50",
    }
    path = tmp_path / "jeu.jsonl"
    path.write_text(json.dumps({**base, **record}) + "\n", encoding="utf-8")
    with pytest.raises(EvaluationError, match=message):
        loadCaseSet(path)


def test_runFileHoldsNoAmount(tmp_path, monkeypatch, capsys):
    spec = importlib.util.spec_from_file_location(
        "evaluate", SKILL_ROOT / "scripts" / "evaluate.py"
    )
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    monkeypatch.setattr(script, "RUNS_DIR", tmp_path)
    monkeypatch.setattr(
        sys, "argv", ["evaluate", "--methode", "regles", "--limite", "3"]
    )
    assert script.main() == 0

    (runFile,) = tmp_path.glob("*.json")
    text = runFile.read_text(encoding="utf-8") + capsys.readouterr().out
    case = CASES["mois-non-comptabilise-mars"]
    _, lines, _ = _run(case, tmp_path / "dossier")
    amounts = {f"{line.dsn:.2f}" for line in lines if line.dsn}
    assert amounts and not [a for a in amounts if a in text]
    assert json.loads(runFile.read_text(encoding="utf-8"))["nb_cas"] == 3
