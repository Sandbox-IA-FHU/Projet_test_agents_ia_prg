"""Produit la feuille de travail du cycle personnel, sans modèle.

Lit les DSN mensuelles, le FEC et le récapitulatif annuel de paie, applique
les contrôles de `controles/rapprochement.toml` et écrit un `.xlsx` :
valeurs des trois sources, écarts, statut au regard du seuil, détail
mensuel DSN / FEC, et un point par écart, dont la cause est proposée par
les règles de `regles.py`.

    python audit/revue-paie/scripts/feuille_de_travail.py \\
        --dsn data/paie/*.edi --fec data/paie/FEC.txt \\
        --recap data/paie/recap.xlsx --seuil 50 \\
        --sortie data/paie/feuille-de-travail.xlsx

    # Sur un dossier fictif, pour voir la feuille sans vraie donnée :
    python audit/revue-paie/scripts/feuille_de_travail.py --demo \\
        --seuil 50 --sortie data/paie/feuille-demo.xlsx

    # Le dossier fictif d'un cas du jeu d'évaluation, anomalie injectée :
    python audit/revue-paie/scripts/feuille_de_travail.py \
        --cas mois-en-double-juin --seuil 50 \
        --sortie data/paie/anomalies/mois-en-double-juin.xlsx

La feuille contient les chiffres du client : dans le dépôt, elle ne s'écrit
que sous `data/`, ignoré par Git. Le terminal n'affiche que les contrôles et
leur statut, et la cause proposée pour chaque écart, aucun montant.
"""

import argparse
import sys
import tempfile
from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation
from importlib.metadata import version
from pathlib import Path

from revue_paie.errors import (
    ControlsError,
    DsnError,
    FecError,
    RecapError,
    WorkpaperError,
)
from revue_paie.evaluation import buildCase, loadCaseSet
from revue_paie.feuille import Workpaper, writeWorkpaper
from revue_paie.fictif import generateDossier
from revue_paie.points import CAUSES
from revue_paie.rapprochement import loadControls, monthlyDetail, readSources, reconcile
from revue_paie.regles import explainByRules

SKILL_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SKILL_ROOT.parents[1]
DEFAULT_CONTROLS = SKILL_ROOT / "controles" / "rapprochement.toml"
CASE_SETS = sorted((SKILL_ROOT / "evaluations" / "jeux").glob("paie_v*.jsonl"))


def _threshold(raw: str) -> Decimal:
    try:
        value = Decimal(raw.replace(",", "."))
    except InvalidOperation as error:
        raise argparse.ArgumentTypeError("seuil : un montant en euros") from error
    if value < 0:
        raise argparse.ArgumentTypeError("seuil : un montant positif ou nul")
    return value


def _checkOutput(path: Path) -> None:
    """Dans le dépôt, la feuille ne s'écrit que sous data/ (ignoré par Git)."""
    resolved = path.resolve()
    if resolved.is_relative_to(REPO_ROOT) and not resolved.is_relative_to(
        REPO_ROOT / "data"
    ):
        sys.exit(
            f"Sortie refusée : {path} est dans le dépôt hors de data/. La feuille "
            "contient les chiffres du client ; l'écrire sous data/."
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dsn", nargs="+", type=Path, default=[])
    parser.add_argument("--fec", type=Path)
    parser.add_argument("--recap", type=Path)
    parser.add_argument("--demo", action="store_true", help="dossier fictif généré")
    parser.add_argument("--cas", help="dossier fictif d'un cas des jeux paie_v*")
    parser.add_argument("--seuil", type=_threshold, required=True, help="en euros")
    parser.add_argument("--sortie", type=Path, required=True, help="fichier .xlsx")
    parser.add_argument("--controles", type=Path, default=DEFAULT_CONTROLS)
    arguments = parser.parse_args()
    _checkOutput(arguments.sortie)

    cases = {c.caseId: c for path in CASE_SETS for c in loadCaseSet(path)}
    if arguments.cas is not None and arguments.cas not in cases:
        parser.error(f"cas inconnu ; cas du jeu : {', '.join(cases)}")

    with tempfile.TemporaryDirectory() as scratch:
        dossierLabel = "réel"
        if arguments.demo or arguments.cas:
            if arguments.cas:
                case = cases[arguments.cas]
                dossier, anomaly = buildCase(case, Path(scratch))
                injected = anomaly.kind if anomaly else "aucune"
                dossierLabel = f"fictif, cas {case.caseId} (anomalie : {injected})"
            else:
                dossier = generateDossier(Path(scratch), seed=0)
                dossierLabel = "fictif (--demo)"
            dsnPaths, fecPath, recapPath = (
                list(dossier.dsnFiles),
                dossier.fecFile,
                dossier.recapFile,
            )
        elif arguments.dsn and arguments.fec and arguments.recap:
            dsnPaths, fecPath, recapPath = arguments.dsn, arguments.fec, arguments.recap
        else:
            parser.error("donner --dsn, --fec et --recap, ou --demo, ou --cas")

        try:
            controls = loadControls(arguments.controles)
            sources = readSources(dsnPaths, fecPath, recapPath)
            reconciliation = reconcile(controls, sources, arguments.seuil)
            points = explainByRules(controls, sources, reconciliation, arguments.seuil)
            parameters = {
                "Produit le": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "Version du skill": version("revue-paie"),
                "Dossier": dossierLabel,
                "Contrôles": arguments.controles.name,
                "DSN lues": f"{len(dsnPaths)} fichier(s), mois "
                + ", ".join(sources.dsnByMonth),
                "FEC": fecPath.name,
                "Récapitulatif": recapPath.name,
                "Journaux d'à-nouveaux écartés": ", ".join(controls.openingJournals),
                "Avertissement": "Chiffres calculés par le code, sans modèle. "
                "Causes des écarts proposées par des règles. Contrôles "
                "d'exemple, à faire valider par un auditeur.",
            }
            path = writeWorkpaper(
                arguments.sortie,
                Workpaper(
                    reconciliation=reconciliation,
                    monthly=monthlyDetail(controls, sources),
                    parameters=parameters,
                    threshold=arguments.seuil,
                    points=points,
                ),
            )
        except (ControlsError, DsnError, FecError, RecapError, WorkpaperError) as error:
            sys.exit(f"Erreur : {error}")

    print(f"Feuille écrite : {path}")
    causes = {point.controlId: CAUSES[point.cause] for point in points}
    for line in reconciliation:
        cause = causes.get(line.control.controlId, "")
        print(f"  {line.control.controlId:<22} {line.status:<14} {cause}".rstrip())
    counts = Counter(line.status for line in reconciliation)
    print("Statuts : " + ", ".join(f"{s} {n}" for s, n in counts.items()))


if __name__ == "__main__":
    main()
