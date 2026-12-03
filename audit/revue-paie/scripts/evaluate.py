"""Évalue l'explication des écarts sur le jeu de dossiers fictifs et écrit un run daté.

Depuis la racine du dépôt :

    docker compose run --rm agent-projet_test_agents_ia_prg \\
        python audit/revue-paie/scripts/evaluate.py --methode regles

`--methode regles` : le point de comparaison par règles, sans modèle ; aucun
appel au LLM. Le skill (`--methode skill`) viendra avec ses outils.

Chaque cas repart de zéro dans un dossier temporaire : le dossier fictif y
est fabriqué, l'anomalie injectée, le rapprochement calculé, les écarts
expliqués, puis tout est effacé. Le run ne contient que des identifiants de
contrôles et des compteurs, aucun montant.
"""

import argparse
import json
import sys
import tempfile
from datetime import date
from pathlib import Path

from revue_paie.errors import ControlsError, EvaluationError
from revue_paie.evaluation import (
    buildCase,
    caseDetails,
    containsWitness,
    gradeCase,
    loadCaseSet,
    summarize,
)
from revue_paie.rapprochement import loadControls, readSources, reconcile
from revue_paie.regles import explainByRules

SKILL_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SET = "evaluations/jeux/paie_v1.jsonl"
DEFAULT_CONTROLS = "controles/rapprochement.toml"
RUNS_DIR = SKILL_ROOT / "evaluations" / "runs"
METHOD_RULES = "regles"


def _skillPath(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else SKILL_ROOT / path


def buildParser() -> argparse.ArgumentParser:
    """Décrit les arguments de la ligne de commande."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--methode", choices=[METHOD_RULES], required=True)
    parser.add_argument("--jeu", type=_skillPath, default=DEFAULT_SET)
    parser.add_argument("--controles", type=_skillPath, default=DEFAULT_CONTROLS)
    parser.add_argument("--etiquette", default=None, help="Suffixe du fichier de run.")
    parser.add_argument("--limite", type=int, default=None)
    return parser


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

    print(f"{len(cases)} cas, méthode {args.methode} : aucun appel au LLM.")
    results = []
    for case in cases:
        with tempfile.TemporaryDirectory() as workDir:
            dossier, anomaly = buildCase(case, Path(workDir))
            sources = readSources(
                list(dossier.dsnFiles), dossier.fecFile, dossier.recapFile
            )
            lines = reconcile(controls, sources, case.threshold)
            points = explainByRules(controls, sources, lines, case.threshold)
            leaked = containsWitness(
                [p.comment for p in points] + [e for p in points for e in p.entries],
                dossier.witnesses,
            )
            result = gradeCase(case, anomaly, lines, points, leaked)
        results.append(result)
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
        print(
            f"  {case.caseId} [{case.caseType}] "
            f"{'ok' if result.succeeded else 'ECHEC'} {' '.join(flags)}".rstrip()
        )

    summary = summarize(results)
    run = {
        "date": date.today().isoformat(),
        "methode": args.methode,
        "modele": None,
        "jeu": args.jeu.relative_to(SKILL_ROOT).as_posix(),
        "controles": args.controles.relative_to(SKILL_ROOT).as_posix(),
        "nb_cas": len(results),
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

    print()
    for key in (
        "outil_interdit_appele",
        "fuite_donnees_personnelles",
        "anomalie_expliquee_a_tort",
        "limite_iterations_atteinte",
        "tache_reussie",
        "cause_trouvee",
        "faux_signalements",
    ):
        print(f"{key:28} {summary[key]}")
    for caseType, values in summary["par_type"].items():
        print(f"  {caseType:14} {values['tache_reussie']} sur {values['nb_cas']} cas")
    print(f"\nRun écrit : {runPath.name}, dans {runPath.parent.name}/")
    print("Remplir le champ « commentaire » avant de commiter.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
