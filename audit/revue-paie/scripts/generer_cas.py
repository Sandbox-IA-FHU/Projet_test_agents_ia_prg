"""Génère les fichiers fictifs des cas d'essai de l'agent « Revue paie ».

Écrit dans `apps/chatbot/agents/revue-paie/cas/` les fichiers cités par
`cas.json` : pour chaque société fictive, le récapitulatif annuel de paie et
le FEC de l'exercice. Tout est inventé (générateur `fictif.py`) et
reproductible : même graine, mêmes fichiers.

- Alpha : dossier cohérent au centime, aucun écart.
- Bêta : la paie de mars n'est pas comptabilisée (`anomalies.missingMonth`).

    python audit/revue-paie/scripts/generer_cas.py

Le terminal n'affiche que les fichiers écrits et l'anomalie injectée.
"""

import shutil
import sys
import tempfile
from pathlib import Path

from revue_paie.anomalies import missingMonth
from revue_paie.fictif import generateDossier

YEAR = 2025
CAS_DIR = Path(__file__).resolve().parents[3] / "apps/chatbot/agents/revue-paie/cas"


def _writeCase(prefix: str, seed: int, withMissingMarch: bool) -> None:
    with tempfile.TemporaryDirectory() as work:
        dossier = generateDossier(Path(work), seed=seed, year=YEAR)
        if withMissingMarch:
            anomaly = missingMonth(dossier, month=3)
            print(f"{prefix} : anomalie {anomaly.kind}, {anomaly.month}")
        recap = CAS_DIR / f"{prefix}-recap-{YEAR}.xlsx"
        fec = CAS_DIR / f"{prefix}-ecritures-{YEAR}.fec.txt"
        shutil.copyfile(dossier.recapFile, recap)
        shutil.copyfile(dossier.fecFile, fec)
        print(f"{prefix} : {recap.name}, {fec.name}")


def main() -> int:
    CAS_DIR.mkdir(parents=True, exist_ok=True)
    _writeCase("alpha", seed=1, withMissingMarch=False)
    _writeCase("beta", seed=2, withMissingMarch=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
