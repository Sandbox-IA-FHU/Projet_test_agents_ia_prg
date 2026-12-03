"""Produit la feuille de travail du cycle personnel, sans modèle.

Lit les DSN mensuelles, le FEC et le récapitulatif annuel de paie, applique
les contrôles de `controles/rapprochement.toml` et écrit un `.xlsx` :
valeurs des trois sources, écarts, statut au regard du seuil, détail
mensuel DSN / FEC.

    python audit/revue-paie/scripts/feuille_de_travail.py \\
        --dsn data/paie/*.edi --fec data/paie/FEC.txt \\
        --recap data/paie/recap.xlsx --seuil 50 \\
        --sortie data/paie/feuille-de-travail.xlsx

    # Sur un dossier fictif, pour voir la feuille sans vraie donnée :
    python audit/revue-paie/scripts/feuille_de_travail.py --demo \\
        --seuil 50 --sortie data/paie/feuille-demo.xlsx

La feuille contient les chiffres du client : dans le dépôt, elle ne s'écrit
que sous `data/`, ignoré par Git. Le terminal n'affiche que les contrôles et
leur statut, aucun montant.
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
from revue_paie.feuille import Workpaper, writeWorkpaper
from revue_paie.fictif import generateDossier
from revue_paie.rapprochement import loadControls, monthlyDetail, readSources, reconcile

SKILL_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SKILL_ROOT.parents[1]
DEFAULT_CONTROLS = SKILL_ROOT / "controles" / "rapprochement.toml"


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
    parser.add_argument("--seuil", type=_threshold, required=True, help="en euros")
    parser.add_argument("--sortie", type=Path, required=True, help="fichier .xlsx")
    parser.add_argument("--controles", type=Path, default=DEFAULT_CONTROLS)
    arguments = parser.parse_args()
    _checkOutput(arguments.sortie)

    with tempfile.TemporaryDirectory() as scratch:
        if arguments.demo:
            dossier = generateDossier(Path(scratch), seed=0)
            dsnPaths, fecPath, recapPath = (
                list(dossier.dsnFiles),
                dossier.fecFile,
                dossier.recapFile,
            )
        elif arguments.dsn and arguments.fec and arguments.recap:
            dsnPaths, fecPath, recapPath = arguments.dsn, arguments.fec, arguments.recap
        else:
            parser.error("donner --dsn, --fec et --recap, ou --demo")

        try:
            controls = loadControls(arguments.controles)
            sources = readSources(dsnPaths, fecPath, recapPath)
            reconciliation = reconcile(controls, sources, arguments.seuil)
            parameters = {
                "Produit le": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "Version du skill": version("revue-paie"),
                "Dossier": "fictif (--demo)" if arguments.demo else "réel",
                "Contrôles": arguments.controles.name,
                "DSN lues": f"{len(dsnPaths)} fichier(s), mois "
                + ", ".join(sources.dsnByMonth),
                "FEC": fecPath.name,
                "Récapitulatif": recapPath.name,
                "Journaux d'à-nouveaux écartés": ", ".join(controls.openingJournals),
                "Avertissement": "Chiffres calculés par le code, sans modèle. "
                "Contrôles d'exemple, à faire valider par un auditeur.",
            }
            path = writeWorkpaper(
                arguments.sortie,
                Workpaper(
                    reconciliation=reconciliation,
                    monthly=monthlyDetail(controls, sources),
                    parameters=parameters,
                    threshold=arguments.seuil,
                ),
            )
        except (ControlsError, DsnError, FecError, RecapError, WorkpaperError) as error:
            sys.exit(f"Erreur : {error}")

    print(f"Feuille écrite : {path}")
    for line in reconciliation:
        print(f"  {line.control.controlId:<22} {line.status}")
    counts = Counter(line.status for line in reconciliation)
    print("Statuts : " + ", ".join(f"{s} {n}" for s, n in counts.items()))


if __name__ == "__main__":
    main()
