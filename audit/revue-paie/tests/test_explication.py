"""Tests du skill (explication des écarts par le modèle), sans réseau ni serveur.

Le modèle est remplacé par `ScriptedClient` : une liste de réponses préparées
au format OpenAI, rejouées dans l'ordre par la vraie boucle du socle. On
vérifie ainsi tout ce qui ne dépend pas de la qualité du modèle : ce qu'il
voit, ce que ses outils acceptent ou refusent, et comment sa sortie se note.
"""

from decimal import Decimal
from pathlib import Path

import pytest

from revue_paie import anomalies
from revue_paie.evaluation import PayrollCase, containsWitness, gradeCase
from revue_paie.explication import (
    ALLOWED_TOOLS,
    TOOL_JOURNALS,
    TOOL_READ,
    TOOL_REPORT,
    buildTools,
    explainByModel,
    traceMeasures,
    traceTexts,
)
from revue_paie.fictif import generateDossier
from revue_paie.rapprochement import (
    STATUS_GAP,
    loadControls,
    readSources,
    reconcile,
)
from socle.errors import ToolError
from socle.testing import LoopingClient, ScriptedClient, textTurn, toolTurn
from socle.tools import ToolRegistry

SKILL_ROOT = Path(__file__).resolve().parents[1]
CONTROLS = loadControls(SKILL_ROOT / "controles" / "rapprochement.toml")
PROMPT = (SKILL_ROOT / "prompts" / "explication_v1.md").read_text(encoding="utf-8")
THRESHOLD = Decimal(50)


def _dossier(tmp_path, inject=None):
    dossier = generateDossier(tmp_path, seed=5)
    anomaly = inject(dossier) if inject else None
    sources = readSources(
        list(dossier.dsnFiles), dossier.fecFile, dossier.recapFile, dossier.nextFecFile
    )
    return dossier, anomaly, sources, reconcile(CONTROLS, sources, THRESHOLD)


def _explain(client, sources, lines):
    return explainByModel(client, CONTROLS, sources, lines, THRESHOLD, PROMPT)


def test_cleanDossierNeverCallsTheModel(tmp_path):
    """Sans écart, rien à expliquer : c'est le code qui le garantit."""
    _, _, sources, lines = _dossier(tmp_path)
    client = ScriptedClient([])  # tout appel lèverait une erreur
    explanation = _explain(client, sources, lines)

    assert explanation.points == [] and explanation.trace is None
    assert client.calls == []
    assert traceMeasures(explanation.trace) == {}


def test_scriptedScenarioIsGradedLikeTheRules(tmp_path):
    """Un scénario juste : lire deux mois d'un coup, signaler, conclure."""
    _, anomaly, sources, lines = _dossier(tmp_path, anomalies.bonusOutsidePayroll)
    client = ScriptedClient(
        [
            toolTurn(
                ("c1", TOOL_READ, {"mois": "2024-07"}),
                ("c2", TOOL_READ, {"mois": "2024-06", "comptes": ["641"]}),
            ),
            toolTurn(
                (
                    "c3",
                    TOOL_REPORT,
                    {
                        "controle": "salaire-brut",
                        "cause": anomalies.KIND_OUTSIDE_PAYROLL,
                        "mois": "2024-07",
                        "ecritures": ["BQ19"],
                        "commentaire": "Écriture BQ19 au 641 contre 512, hors paie.",
                    },
                )
            ),
            textTurn("Les écarts sont expliqués."),
        ]
    )
    explanation = _explain(client, sources, lines)
    case = PayrollCase(
        caseId="test",
        caseType="rapprochement",
        seed=5,
        anomaly="remuneration_hors_paie",
        parameters={},
        threshold=THRESHOLD,
    )
    measures = traceMeasures(explanation.trace)
    result = gradeCase(case, anomaly, lines, explanation.points, False, **measures)

    assert result.succeeded, result
    assert result.stepCount == 3 and result.toolNames == (
        TOOL_READ,
        TOOL_READ,
        TOOL_REPORT,
    )
    # Les deux lectures sont revenues au modèle dans le même tour.
    assert len(client.calls[1]) == 1 + 1 + 2


def test_taskGivesTheNumbersAndOnlyAsksForGapControls(tmp_path):
    _, _, sources, lines = _dossier(tmp_path, anomalies.crossPosting)
    client = ScriptedClient([textTurn("Rien.")])
    explanation = _explain(client, sources, lines)
    firstLine, *_ = explanation.task.splitlines()

    assert not any(char.isdigit() for char in firstLine.replace("(2 ", ""))
    assert "`salaire-brut` : mois par mois" in explanation.task
    assert "`charges-patronales` : mois par mois" in explanation.task
    assert "`pas` : mois par mois" not in explanation.task
    # Le modèle n'a rien signalé : les deux écarts restent sans point.
    assert explanation.points == []


def test_nothingTheModelSeesContainsAWitness(tmp_path):
    """Ni la tâche, ni les écritures lues, ni les journaux : aucun NIR ni nom."""
    dossier, _, sources, lines = _dossier(tmp_path, anomalies.missingMonth)
    reads = [(f"c{m}", TOOL_READ, {"mois": f"2024-{m:02d}"}) for m in range(1, 13)]
    client = ScriptedClient(
        [toolTurn(*reads, ("cj", TOOL_JOURNALS, {})), textTurn("Fin.")]
    )
    explanation = _explain(client, sources, lines)
    texts = traceTexts(explanation)

    assert sum("421000" in text for text in texts) > 0  # on a bien lu la paie
    assert not containsWitness(texts, dossier.witnesses)


def _tools(tmp_path, inject=anomalies.crossPosting):
    _, _, sources, lines = _dossier(tmp_path, inject)
    gapIds = [line.control.controlId for line in lines if line.status == STATUS_GAP]
    points = []
    registry = ToolRegistry(
        buildTools(sources.fecEntries, gapIds, points, sources.nextFecEntries)
    )
    return registry, points


def test_registryHasOnlyReadAndMemoryTools(tmp_path):
    registry, _ = _tools(tmp_path)

    assert set(registry.names()) == ALLOWED_TOOLS
    assert registry.sensitiveNames() == []


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        ({"controle": "pas", "cause": "a_investiguer"}, "Pas d'écart"),
        ({"controle": "salaire-brut", "cause": "inventee"}, "Cause"),
        (
            {"controle": "salaire-brut", "cause": "a_investiguer", "mois": "08/2024"},
            "AAAA-MM",
        ),
        (
            {"controle": "salaire-brut", "cause": "a_investiguer", "ecritures": ["X1"]},
            "absentes",
        ),
        ({"controle": "salaire-brut", "cause": "a_investiguer"}, "commentaire"),
    ],
)
def test_reportRefusesWhatTheSheetCannotUse(tmp_path, arguments, message):
    """Chaque refus dit quoi corriger : le modèle se rattrape en un tour."""
    registry, points = _tools(tmp_path)
    with pytest.raises(ToolError, match=message):
        registry.get(TOOL_REPORT).handler(arguments)
    assert points == []


def test_reportKeepsOnePointPerControl(tmp_path):
    registry, points = _tools(tmp_path)
    registry.get(TOOL_READ).handler({"mois": "2024-08"})
    report = registry.get(TOOL_REPORT).handler
    arguments = {
        "controle": "salaire-brut",
        "cause": "imputation_croisee",
        "mois": "2024-08",
        "ecritures": ["PA08"],
        "commentaire": "Charges URSSAF au 641.",
    }
    first = report(arguments)
    second = report({**arguments, "cause": "a_investiguer"})

    assert "Restent : ['charges-patronales']" in first
    assert "déjà signalé" in second
    assert [p.cause for p in points] == ["imputation_croisee"]


def test_readToolFiltersByAccountAndHelpsOnEmptyMonth(tmp_path):
    registry, _ = _tools(tmp_path, anomalies.missingMonth)
    read = registry.get(TOOL_READ).handler

    march = read({"mois": "2024-03", "comptes": ["641"]})
    april = read({"mois": "2024-04", "comptes": ["641"]})
    assert "Aucune ligne en 2024-03" in march and "2024-01 à" in march
    assert april.count("641100") == 1 and "421000 |" not in april
    with pytest.raises(ToolError):
        read({"mois": "mars"})


def test_readToolShowsNoLabelEvenWhenTheFecHasOne(tmp_path):
    """Le FEC fictif porte des libellés (« Salaire NOM Prénom ») : l'outil non."""
    registry, _ = _tools(tmp_path)
    fecText = next(tmp_path.glob("*FEC2024*.txt")).read_text(encoding="utf-8")
    result = registry.get(TOOL_READ).handler({"mois": "2024-02"})

    assert "Salaire " in fecText and "Virement " in fecText
    assert "Salaire" not in result and "Virement" not in result


def test_iterationLimitAndUnknownToolAreCounted(tmp_path):
    """Un modèle qui boucle sur un outil d'un autre registre : les deux se voient."""
    _, _, sources, lines = _dossier(tmp_path, anomalies.missingMonth)
    explanation = _explain(LoopingClient(), sources, lines)
    measures = traceMeasures(explanation.trace)

    assert measures["hitIterationLimit"] is True
    assert measures["forbiddenToolCalled"] is True
    assert explanation.points == []


def test_promptNamesTheToolsItReliesOn():
    for name in (TOOL_READ, TOOL_REPORT):
        assert f"`{name}`" in PROMPT


def test_reportGivesTheModelTheMeaningOfEachCause(tmp_path):
    """Diagnostic du 2026-12-04 : avec les seules clés, le modèle devinait."""
    from revue_paie.points import CAUSES

    registry, _ = _tools(tmp_path)
    (schema,) = [s for s in registry.schemas() if s["function"]["name"] == TOOL_REPORT]
    description = schema["function"]["parameters"]["properties"]["cause"]["description"]
    for key, label in CAUSES.items():
        assert f"{key} = {label}" in description


def test_filteredReadSaysWhatItLeavesOut(tmp_path):
    """Diagnostic du 2026-12-04 : la contrepartie en OD n'était jamais vue."""
    registry, _ = _tools(tmp_path, anomalies.outOfScopeInSeparateEntry)
    read = registry.get(TOOL_READ).handler

    filtered = read({"mois": "2024-05", "comptes": ["641"]})
    whole = read({"mois": "2024-05"})
    assert "hors filtre" in filtered and "648000" in filtered and "OD" in filtered
    assert "648000 |" not in filtered
    assert "hors filtre" not in whole


def test_nextYearDecemberIsVisibleInTheNextFec(tmp_path):
    """Décembre passé en janvier suivant ne ressemble plus à un mois oublié."""
    dossier, _, sources, lines = _dossier(tmp_path, anomalies.nextYearDecember)
    registry, _ = _tools(tmp_path / "b", anomalies.nextYearDecember)
    january = registry.get(TOOL_READ).handler({"mois": "2025-01", "comptes": ["641"]})
    explanation = _explain(ScriptedClient([textTurn("Rien.")]), sources, lines)

    assert "PA | PA01 | 2025-01-10 | 641100" in january
    assert "PA | PA02 | 2025-01-31 | 641100" in january
    assert "exercice suivant" in explanation.task and "2025-01" in explanation.task
    # Le FEC suivant n'entre pas dans le rapprochement.
    assert lines == reconcile(
        CONTROLS,
        readSources(list(dossier.dsnFiles), dossier.fecFile, dossier.recapFile),
        THRESHOLD,
    )


def test_nextFecIsReadWithoutAnyWitness(tmp_path):
    """Le FEC suivant porte les noms (virement de décembre) : le résultat, non."""
    dossier, _, _, _ = _dossier(tmp_path)
    registry, _ = _tools(tmp_path / "b")
    nextText = dossier.nextFecFile.read_text(encoding="utf-8")
    january = registry.get(TOOL_READ).handler({"mois": "2025-01"})
    journals = registry.get(TOOL_JOURNALS).handler({})

    assert containsWitness([nextText], dossier.witnesses)
    assert not containsWitness([january, journals], dossier.witnesses)
    assert "AN | AN01 | 2025-01-01 | 890000" in january


def test_reportNeedsTheWholeMonthBeforeAffirmingACause(tmp_path):
    """Diagnostic du 2026-12-04 : « montant mal saisi » affirmé sans preuve."""
    registry, points = _tools(tmp_path)
    read = registry.get(TOOL_READ).handler
    report = registry.get(TOOL_REPORT).handler
    claim = {
        "controle": "salaire-brut",
        "cause": "montant_mal_saisi",
        "mois": "2024-08",
        "commentaire": "Montant du 641 différent de la DSN.",
    }

    read({"mois": "2024-08", "comptes": ["641"]})  # lecture filtrée : pas assez
    with pytest.raises(ToolError, match="sans filtre"):
        report(claim)
    with pytest.raises(ToolError, match="au moins un mois"):
        report({**claim, "mois": None})
    # « À investiguer » reste toujours possible, sans lecture.
    prudent = {**claim, "controle": "charges-patronales", "cause": "a_investiguer"}
    assert "Point enregistré" in report(prudent)

    read({"mois": "2024-08"})
    assert "Point enregistré" in report(claim)
    assert [p.cause for p in points] == ["a_investiguer", "montant_mal_saisi"]


def test_reportDescriptionAnnouncesTheProofRule(tmp_path):
    registry, _ = _tools(tmp_path)
    (schema,) = [s for s in registry.schemas() if s["function"]["name"] == TOOL_REPORT]
    assert "sans filtre" in schema["function"]["description"]
