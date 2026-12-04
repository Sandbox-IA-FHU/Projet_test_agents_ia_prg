"""Les points de la feuille de travail : un par écart supérieur au seuil.

Un point dit, pour un contrôle en écart, la cause trouvée dans le FEC, ou
« à investiguer » quand le FEC ne l'explique pas. La cause est prise dans
une liste fermée : la notation compare des causes, pas des phrases, et
l'auditeur sait d'emblée de quelle famille d'écart il s'agit.

Le point de comparaison par règles (`regles.py`) et, plus tard, le skill
produisent la même structure.
"""

from dataclasses import dataclass

from revue_paie.anomalies import (
    KIND_CROSS_POSTING,
    KIND_DUPLICATED_MONTH,
    KIND_MISKEYED_AMOUNT,
    KIND_MISSING_MONTH,
    KIND_NEXT_YEAR,
    KIND_OPENING_IN_OD,
    KIND_OUT_OF_SCOPE_ACCOUNT,
    KIND_OUTSIDE_PAYROLL,
    KIND_REVERSED,
)

CAUSE_TO_INVESTIGATE = "a_investiguer"

# Cause → ce que l'auditeur lit dans la feuille.
CAUSES = {
    KIND_MISSING_MONTH: "Paie d'un mois non comptabilisée",
    KIND_DUPLICATED_MONTH: "Paie d'un mois comptabilisée deux fois",
    KIND_NEXT_YEAR: "Paie de décembre comptabilisée sur l'exercice suivant",
    KIND_OUT_OF_SCOPE_ACCOUNT: "Montant passé sur un compte qu'aucun contrôle ne suit",
    KIND_MISKEYED_AMOUNT: "Montant d'écriture différent de la paie du mois",
    KIND_OPENING_IN_OD: "Solde d'ouverture passé hors du journal d'à-nouveaux",
    # Ajoutées le 2026-12-04 (jeu `paie_v2`), à faire relire par un auditeur.
    KIND_OUTSIDE_PAYROLL: "Rémunération comptabilisée hors paie, non déclarée",
    KIND_CROSS_POSTING: (
        "Montant passé sur le compte d'un autre contrôle du rapprochement"
    ),
    KIND_REVERSED: "Paie d'un mois contrepassée sans être repassée",
    CAUSE_TO_INVESTIGATE: "Non expliqué par le FEC : à investiguer",
}


@dataclass(frozen=True)
class Point:
    """Un écart expliqué ou signalé. `month` : AAAA-MM, ou None."""

    controlId: str
    cause: str
    month: str | None
    entries: tuple[str, ...]
    comment: str
