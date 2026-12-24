"""Génère les fichiers fictifs des cas d'essai de l'agent « Revue paie ».

Écrit dans `apps/chatbot/agents/revue-paie/cas/` les fichiers cités par
`cas.json` : pour chaque société fictive, le récapitulatif annuel de paie et
le FEC de l'exercice (et, pour Delta, le FEC de l'exercice suivant). Tout est
inventé (générateur `fictif.py`, anomalies `anomalies.py`) et reproductible :
même graine, mêmes fichiers.

- Alpha : dossier cohérent au centime, aucun écart.
- Bêta : la paie de mars n'est pas comptabilisée (cause 1).
- Gamma à Kappa : une société par cause 2 à 9 de la liste fermée du
  `BESOIN.md` (ajoutées le 2026-12-24).

    python audit/revue-paie/scripts/generer_cas.py            # tous les cas
    python audit/revue-paie/scripts/generer_cas.py gamma iota # certains

Le terminal n'affiche que les fichiers écrits et l'anomalie injectée.
"""

import shutil
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from revue_paie import anomalies
from revue_paie.fictif import FictiveDossier, generateDossier

YEAR = 2025
CAS_DIR = Path(__file__).resolve().parents[3] / "apps/chatbot/agents/revue-paie/cas"


@dataclass(frozen=True)
class Case:
    prefix: str
    seed: int
    anomaly: Callable[..., anomalies.Anomaly] | None = None
    params: dict = field(default_factory=dict)
    withNextFec: bool = False


CASES = (
    Case("alpha", 1),
    Case("beta", 2, anomalies.missingMonth, {"month": 3}),
    Case("gamma", 3, anomalies.duplicatedMonth, {"month": 6}),
    Case("delta", 4, anomalies.nextYearDecember, withNextFec=True),
    Case("epsilon", 5, anomalies.outOfScopeAccount, {"month": 5}),
    Case("zeta", 6, anomalies.miskeyedAmount, {"month": 4}),
    Case("eta", 7, anomalies.openingInOd),
    Case("theta", 8, anomalies.bonusOutsidePayroll, {"month": 7}),
    Case("iota", 9, anomalies.crossPosting, {"month": 8}),
    Case("kappa", 10, anomalies.reversedNotRebooked, {"month": 3}),
)


def _writeCase(case: Case) -> None:
    with tempfile.TemporaryDirectory() as work:
        dossier: FictiveDossier = generateDossier(Path(work), seed=case.seed, year=YEAR)
        if case.anomaly is not None:
            anomaly = case.anomaly(dossier, **case.params)
            print(f"{case.prefix} : anomalie {anomaly.kind}, {anomaly.month}")
        targets = [
            (dossier.recapFile, f"{case.prefix}-recap-{YEAR}.xlsx"),
            (dossier.fecFile, f"{case.prefix}-ecritures-{YEAR}.fec.txt"),
        ]
        if case.withNextFec:
            targets.append(
                (dossier.nextFecFile, f"{case.prefix}-ecritures-{YEAR + 1}.fec.txt")
            )
        for source, name in targets:
            shutil.copyfile(source, CAS_DIR / name)
        print(f"{case.prefix} : {', '.join(name for _, name in targets)}")


def main(arguments: list[str]) -> int:
    known = {case.prefix for case in CASES}
    unknown = sorted(set(arguments) - known)
    if unknown:
        print(f"Cas inconnus : {', '.join(unknown)}.")
        print(f"Connus : {', '.join(sorted(known))}.")
        return 2
    CAS_DIR.mkdir(parents=True, exist_ok=True)
    for case in CASES:
        if not arguments or case.prefix in arguments:
            _writeCase(case)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
