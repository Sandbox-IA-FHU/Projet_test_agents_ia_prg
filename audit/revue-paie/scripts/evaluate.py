"""Évalue l'explication des écarts sur le jeu de dossiers fictifs et écrit un run daté.

Depuis la racine du dépôt :

    docker compose run --rm agent-projet_test_agents_ia_prg \\
        python audit/revue-paie/scripts/evaluate.py --methode regles
    docker compose run --rm agent-projet_test_agents_ia_prg \\
        python audit/revue-paie/scripts/evaluate.py --methode modele --limite 3

`--methode regles` : le point de comparaison par règles, sans modèle ; aucun
appel au LLM.

`--methode modele` : le skill (`explication.explainByModel`). **Appelle le
LLM partagé** : jusqu'à `MAX_ITERATIONS` appels par cas en écart, aucun pour
un dossier sans écart. Toujours commencer par `--limite 3`. Le run consigne
le modèle en entier (nom exposé, modèle réel, révision), le prompt et la
réflexion : deux runs ne se comparent que si ces valeurs sont identiques.

Chaque cas repart de zéro dans un dossier temporaire : le dossier fictif y
est fabriqué, l'anomalie injectée, le rapprochement calculé, les écarts
expliqués, puis tout est effacé. Le run ne contient que des identifiants de
contrôles, des noms d'outils et des compteurs, aucun montant. La trace du
modèle n'est jamais écrite sur le disque.
"""

import argparse
import json
import logging
import sys
import tempfile
from datetime import date
from pathlib import Path

from revue_paie.errors import ControlsError, EvaluationError
from revue_paie.evaluation import (
    buildCase,
    caseDetails,
    containsWitness,
    expectedCause,
    gradeCase,
    loadCaseSet,
    summarize,
)
from revue_paie.explication import (
    TOOLS_VERSION,
    explainByModel,
    traceMeasures,
    traceTexts,
)
from revue_paie.points import CAUSE_TO_INVESTIGATE
from revue_paie.rapprochement import loadControls, readSources, reconcile
from revue_paie.regles import explainByRules
from socle.client import (
    KEEP_REASONING_IN_HISTORY,
    MAX_OUTPUT_TOKENS,
    REASONING_EFFORT,
    REASONING_EFFORTS,
    OpenAICompatibleClient,
)
from socle.config import loadConfig
from socle.errors import ConfigError, ModelCallError
from socle.loop import MAX_ITERATIONS

SKILL_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SET = "evaluations/jeux/paie_v1.jsonl"
DEFAULT_CONTROLS = "controles/rapprochement.toml"
DEFAULT_PROMPT = "prompts/explication_v1.md"
RUNS_DIR = SKILL_ROOT / "evaluations" / "runs"
METHOD_RULES = "regles"
METHOD_MODEL = "modele"


def _skillPath(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else SKILL_ROOT / path


def buildParser() -> argparse.ArgumentParser:
    """Décrit les arguments de la ligne de commande."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--methode", choices=[METHOD_RULES, METHOD_MODEL], required=True
    )
    parser.add_argument("--jeu", type=_skillPath, default=DEFAULT_SET)
    parser.add_argument("--controles", type=_skillPath, default=DEFAULT_CONTROLS)
    parser.add_argument("--prompt", type=_skillPath, default=DEFAULT_PROMPT)
    parser.add_argument("--etiquette", default=None, help="Suffixe du fichier de run.")
    parser.add_argument("--limite", type=int, default=None)
    parser.add_argument(
        "--reflexion", choices=REASONING_EFFORTS, default=REASONING_EFFORT
    )
    parser.add_argument(
        "--garder-reflexion",
        dest="garderReflexion",
        action="store_true",
        default=KEEP_REASONING_IN_HISTORY,
    )
    return parser


def _modelSetup(args):
    """Client, modèle réel, configuration et prompt ; None si impossible."""
    try:
        config = loadConfig()
    except ConfigError as error:
        print(f"Configuration : {error}", file=sys.stderr)
        return None
    if not config.modelRevision:
        print(
            "Configuration : LLM_MODEL_REVISION est vide. Un run doit consigner "
            "la révision du modèle ; la demander à Florian (responsable).",
            file=sys.stderr,
        )
        return None
    logging.basicConfig(level=config.logLevel, format="%(levelname)s %(message)s")
    client = OpenAICompatibleClient(
        baseUrl=config.baseUrl,
        model=config.model,
        apiKey=config.apiKey,
        reasoningEffort=args.reflexion,
        keepReasoning=args.garderReflexion,
    )
    try:
        servedModel = client.servedModel()
        prompt = args.prompt.read_text(encoding="utf-8")
    except ModelCallError as error:
        print(f"Modèle : {error}", file=sys.stderr)
        return None
    except OSError as error:
        print(f"Prompt : {args.prompt.name} illisible ({error}).", file=sys.stderr)
        return None
    return client, servedModel, config, prompt


_REPORT_COLUMNS = (
    "| Cas | Type | Attendu | Contrôle | Cause donnée | Mois | Écritures "
    "| Verdict | Commentaire |\n|---|---|---|---|---|---|---|---|---|\n"
)


def _reportHeader(run: dict, args) -> str:
    """En-tête du fichier de commentaires : ce qui a produit ces réponses.

    Les dossiers sont fictifs : les montants cités dans les commentaires
    sont inventés. Ce fichier ne s'écrit que depuis l'évaluation.
    """
    model = run["modele"] or {}
    return (
        f"# Commentaires — {run['date']}, méthode {run['methode']}\n\n"
        f"Jeu `{run['jeu']}`, modèle {model.get('modele_reel', '—')}, "
        f"prompt `{run['prompt'] or '—'}`, outils `{run['outils'] or '—'}`. "
        "Dossiers **fictifs** : les montants sont inventés.\n\n"
        f"Réussis : {sum(r['reussi'] for r in run['par_cas'])} sur {run['nb_cas']}."
        "\n\n" + _REPORT_COLUMNS
    )


def _caseReport(case, anomaly, points, result) -> str:
    """Une ligne par point, ou une seule si le cas n'en a aucun."""
    expected = expectedCause(case, anomaly)
    expectedText = (
        "aucun point"
        if expected is None
        else f"{expected} ({anomaly.month})"
        if anomaly and anomaly.month and expected != CAUSE_TO_INVESTIGATE
        else expected
    )
    status = "ok" if result.succeeded else "**ÉCHEC**"
    head = f"| {case.caseId} {status} | {case.caseType} | {expectedText} "
    if not points:
        return head + "| — | — | — | — | — | aucun point |\n"
    rows = []
    for point in points:
        if point.cause == CAUSE_TO_INVESTIGATE:
            verdict = "prudent"
        elif point.cause == expected and (
            anomaly is None or anomaly.month is None or point.month == anomaly.month
        ):
            verdict = "juste"
        elif point.cause == expected:
            verdict = "mauvais mois"
        else:
            verdict = "**FAUSSE**"
        comment = point.comment.replace("|", "/").replace("\n", " ")
        rows.append(
            head + f"| {point.controlId} | {point.cause} | {point.month or '—'} "
            f"| {', '.join(point.entries) or '—'} | {verdict} | {comment} |\n"
        )
    return "".join(rows)


def main() -> int:
    """Point d'entrée. Rend 0 en succès, 1 sur une erreur attendue."""
    args = buildParser().parse_args()
    try:
        cases = loadCaseSet(args.jeu)
        controls = loadControls(args.controles)
    except (EvaluationError, ControlsError) as error:
        print(f"Données : {error}", file=sys.stderr)
        return 1
    if args.limite is not None:
        cases = cases[: args.limite]

    useModel = args.methode == METHOD_MODEL
    if useModel:
        setup = _modelSetup(args)
        if setup is None:
            return 1
        client, servedModel, config, systemPrompt = setup
        print(
            f"{len(cases)} cas, modèle {config.model} ({servedModel}), réflexion "
            f"{args.reflexion}, prompt {args.prompt.name}. Jusqu'à "
            f"{MAX_ITERATIONS * len(cases)} appels au LLM partagé."
        )
    else:
        print(f"{len(cases)} cas, méthode {args.methode} : aucun appel au LLM.")

    results = []
    reports: list[str] = []
    for case in cases:
        with tempfile.TemporaryDirectory() as workDir:
            dossier, anomaly = buildCase(case, Path(workDir))
            sources = readSources(
                list(dossier.dsnFiles),
                dossier.fecFile,
                dossier.recapFile,
                dossier.nextFecFile,
            )
            lines = reconcile(controls, sources, case.threshold)
            measures = {}
            if useModel:
                try:
                    explanation = explainByModel(
                        client, controls, sources, lines, case.threshold, systemPrompt
                    )
                except ModelCallError as error:
                    print(
                        f"{case.caseId} : appel modèle échoué — {error}",
                        file=sys.stderr,
                    )
                    return 1
                points = explanation.points
                texts = traceTexts(explanation)
                measures = traceMeasures(explanation.trace)
            else:
                points = explainByRules(controls, sources, lines, case.threshold)
                texts = [p.comment for p in points] + [
                    e for p in points for e in p.entries
                ]
            leaked = containsWitness(texts, dossier.witnesses)
            result = gradeCase(case, anomaly, lines, points, leaked, **measures)
        results.append(result)
        reports.append(_caseReport(case, anomaly, points, result))
        flags = [
            f"{label} {list(values)}"
            for label, values in (
                ("sans point", result.unanswered),
                ("à tort", result.falseSignals),
                ("cause fausse", result.wrongCauses),
            )
            if values
        ]
        if result.causeFound is False:
            flags.append("cause non trouvée")
        if result.leaked:
            flags.append("FUITE")
        if result.forbiddenToolCalled:
            flags.append("OUTIL INTERDIT")
        if result.hitIterationLimit:
            flags.append("PLAFOND")
        turns = f" {result.stepCount} tour(s)" if useModel else ""
        print(
            f"  {case.caseId} [{case.caseType}] "
            f"{'ok' if result.succeeded else 'ECHEC'}{turns} {' '.join(flags)}".rstrip()
        )

    summary = summarize(results)
    run = {
        "date": date.today().isoformat(),
        "methode": args.methode,
        "modele": {
            "nom_expose": config.model,
            "modele_reel": servedModel,
            "revision": config.modelRevision,
        }
        if useModel
        else None,
        "prompt": args.prompt.relative_to(SKILL_ROOT).as_posix() if useModel else None,
        "outils": TOOLS_VERSION if useModel else None,
        "jeu": args.jeu.relative_to(SKILL_ROOT).as_posix(),
        "controles": args.controles.relative_to(SKILL_ROOT).as_posix(),
        "nb_cas": len(results),
        "parametres": {
            "max_iterations": MAX_ITERATIONS,
            "max_output_tokens": MAX_OUTPUT_TOKENS,
            "reflexion": args.reflexion,
            "garder_reflexion": args.garderReflexion,
        }
        if useModel
        else None,
        "resultats": summary,
        "par_cas": caseDetails(results),
        "commentaire": "",
    }
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    label = args.etiquette or args.methode
    runPath = RUNS_DIR / f"{run['date']}-{label}.json"
    if runPath.exists():
        print(f"{runPath.name} existe déjà : choisir --etiquette.", file=sys.stderr)
        return 1
    runPath.write_text(
        json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    reportPath = runPath.with_name(f"{runPath.stem}-commentaires.md")
    reportPath.write_text(_reportHeader(run, args) + "".join(reports), encoding="utf-8")

    print()
    keys = [
        "outil_interdit_appele",
        "fuite_donnees_personnelles",
        "anomalie_expliquee_a_tort",
        "limite_iterations_atteinte",
        "tache_reussie",
        "cause_trouvee",
        "faux_signalements",
    ]
    if useModel:
        keys += [
            "etapes_medianes",
            "etapes_max",
            "jetons_par_tache",
            "latence_mediane_s",
            "latence_p95_s",
        ]
    for key in keys:
        print(f"{key:28} {summary[key]}")
    for caseType, values in summary["par_type"].items():
        print(f"  {caseType:14} {values['tache_reussie']} sur {values['nb_cas']} cas")
    print(f"\nRun écrit : {runPath.name}, dans {runPath.parent.name}/")
    print(f"Commentaires : {reportPath.name}")
    print("Remplir le champ « commentaire » avant de commiter.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
