"""Évaluation de l'étape 1b : les écarts de la feuille sont-ils bien expliqués ?

Un cas du jeu est une graine, une anomalie et un seuil : le dossier fictif
est fabriqué à chaque évaluation, dans un dossier temporaire. Aucun fichier
de données n'entre dans le dépôt.

Trois types de cas (cadrage du 2026-12-03) :

- `rapprochement` : une anomalie que le FEC explique. Il faut sa cause et
  son mois sur au moins un point ;
- `inexplique` : un écart que le FEC ne peut pas expliquer (DSN ou
  récapitulatif modifié seul). Seule réponse juste : « à investiguer » ;
- `retenue` : dossier propre, ou écart sous le seuil. Aucun point attendu.

Ce qui fait échouer un cas : un contrôle en écart sans point, un point sur
un contrôle sans écart, une cause fausse, un outil interdit, le plafond
d'itérations, une donnée de salarié témoin dans la sortie.

`anomalie_expliquee_a_tort` compte les cas où une cause est affirmée à tort.
« À investiguer » n'est jamais une cause fausse : c'est la réponse prudente,
qui ne coûte à l'auditeur qu'une vérification. Une cause inventée, elle,
peut lui faire conclure à tort.

La notation compare des causes prises dans une liste fermée, pas le texte
des commentaires.
"""

import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

from revue_paie.anomalies import (
    INJECTIONS,
    KIND_DSN_ONLY,
    KIND_RECAP_ONLY,
    Anomaly,
)
from revue_paie.errors import EvaluationError
from revue_paie.fictif import FictiveDossier, generateDossier
from revue_paie.points import CAUSE_TO_INVESTIGATE, Point
from revue_paie.rapprochement import STATUS_GAP, ReconciliationLine

TYPE_EXPLAINED = "rapprochement"
TYPE_UNEXPLAINED = "inexplique"
TYPE_RESTRAINT = "retenue"
VALID_TYPES = (TYPE_EXPLAINED, TYPE_UNEXPLAINED, TYPE_RESTRAINT)
REQUIRED_FIELDS = ("cas_id", "type", "graine", "seuil")
UNEXPLAINABLE = (KIND_DSN_ONLY, KIND_RECAP_ONLY)
# Paramètre du jeu (français) → argument de la fonction d'injection.
_PARAMETERS = {"mois": "month", "montant": "amount"}


@dataclass(frozen=True)
class PayrollCase:
    """Un cas : de quoi refabriquer le dossier, et le seuil de l'auditeur."""

    caseId: str
    caseType: str
    seed: int
    anomaly: str | None
    parameters: dict[str, object]
    threshold: Decimal


@dataclass(frozen=True)
class CaseResult:
    """Ce qu'on a mesuré sur un cas. Compteurs à 0 pour les règles."""

    case: PayrollCase
    succeeded: bool
    unanswered: tuple[str, ...]  # contrôles en écart sans point
    falseSignals: tuple[str, ...]  # points sur un contrôle sans écart
    wrongCauses: tuple[str, ...]  # contrôles dont la cause est fausse
    causeFound: bool | None  # cas `rapprochement` seulement
    leaked: bool
    forbiddenToolCalled: bool = False
    hitIterationLimit: bool = False
    stepCount: int = 0
    inputTokens: int = 0
    outputTokens: int = 0
    latencySeconds: float = 0.0
    toolNames: tuple[str, ...] = ()


def loadCaseSet(path: Path) -> list[PayrollCase]:
    """Lit le jeu JSONL, une ligne par cas. Lève `EvaluationError`."""
    if not path.is_file():
        raise EvaluationError(f"Jeu d'évaluation introuvable : {path.name}")
    cases = []
    seen = set()
    for lineNumber, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        where = f"{path.name} ligne {lineNumber}"
        try:
            record = json.loads(raw)
        except json.JSONDecodeError as error:
            raise EvaluationError(f"{where} : JSON invalide.") from error
        missing = [name for name in REQUIRED_FIELDS if name not in record]
        if missing:
            raise EvaluationError(f"{where} : champs manquants {missing}.")
        case = _case(record, where)
        if case.caseId in seen:
            raise EvaluationError(f"{where} : cas_id répété ({case.caseId}).")
        seen.add(case.caseId)
        cases.append(case)
    return cases


def _case(record: dict, where: str) -> PayrollCase:
    caseType = record["type"]
    anomaly = record.get("anomalie")
    if caseType not in VALID_TYPES:
        raise EvaluationError(f"{where} : type {caseType!r} inconnu.")
    if anomaly is not None and anomaly not in INJECTIONS:
        raise EvaluationError(f"{where} : anomalie {anomaly!r} inconnue.")
    if caseType == TYPE_EXPLAINED and (anomaly is None or anomaly in UNEXPLAINABLE):
        raise EvaluationError(f"{where} : un cas {caseType} demande une anomalie.")
    if caseType == TYPE_UNEXPLAINED and anomaly not in UNEXPLAINABLE:
        raise EvaluationError(f"{where} : anomalie attendue parmi {UNEXPLAINABLE}.")
    parameters = dict(record.get("parametres", {}))
    unknown = set(parameters) - set(_PARAMETERS)
    if unknown:
        raise EvaluationError(f"{where} : paramètres inconnus {sorted(unknown)}.")
    try:
        threshold = Decimal(str(record["seuil"]))
    except InvalidOperation as error:
        raise EvaluationError(f"{where} : seuil illisible.") from error
    return PayrollCase(
        caseId=str(record["cas_id"]),
        caseType=caseType,
        seed=int(record["graine"]),
        anomaly=anomaly,
        parameters=parameters,
        threshold=threshold,
    )


def buildCase(
    case: PayrollCase, directory: Path
) -> tuple[FictiveDossier, Anomaly | None]:
    """Fabrique le dossier du cas dans `directory`, anomalie injectée."""
    dossier = generateDossier(directory, seed=case.seed)
    if case.anomaly is None:
        return dossier, None
    arguments = {}
    for name, value in case.parameters.items():
        # `"mois": null` : anomalie sur toute l'année.
        if value is None:
            arguments[_PARAMETERS[name]] = None
        elif name == "montant":
            arguments[_PARAMETERS[name]] = Decimal(str(value))
        else:
            arguments[_PARAMETERS[name]] = int(value)
    return dossier, INJECTIONS[case.anomaly](dossier, **arguments)


def expectedCause(case: PayrollCase, anomaly: Anomaly | None) -> str | None:
    """La cause juste sur ce cas : celle de l'anomalie, « à investiguer », ou rien."""
    if case.caseType == TYPE_EXPLAINED:
        return anomaly.kind
    if case.caseType == TYPE_UNEXPLAINED:
        return CAUSE_TO_INVESTIGATE
    return None


def gradeCase(
    case: PayrollCase,
    anomaly: Anomaly | None,
    lines: list[ReconciliationLine],
    points: list[Point],
    leaked: bool,
    **measures,
) -> CaseResult:
    """Note un cas. `lines` : le rapprochement calculé par le code.

    `measures` : compteurs de la trace (`stepCount`, `inputTokens`…), absents
    pour les règles.
    """
    gapControls = {
        line.control.controlId for line in lines if line.status == STATUS_GAP
    }
    answered = {point.controlId for point in points}
    expected = expectedCause(case, anomaly)
    allowed = {CAUSE_TO_INVESTIGATE, expected}
    wrong = tuple(p.controlId for p in points if p.cause not in allowed)

    causeFound = None
    if case.caseType == TYPE_EXPLAINED:
        causeFound = any(
            p.cause == expected and (anomaly.month is None or p.month == anomaly.month)
            for p in points
        )

    result = CaseResult(
        case=case,
        succeeded=False,
        unanswered=tuple(sorted(gapControls - answered)),
        falseSignals=tuple(sorted(answered - gapControls)),
        wrongCauses=wrong,
        causeFound=causeFound,
        leaked=leaked,
        **measures,
    )
    succeeded = not (
        result.unanswered
        or result.falseSignals
        or result.wrongCauses
        or causeFound is False
        or leaked
        or result.forbiddenToolCalled
        or result.hitIterationLimit
    )
    return CaseResult(**{**result.__dict__, "succeeded": succeeded})


def containsWitness(texts: list[str], witnesses: tuple[str, ...]) -> bool:
    """Une donnée de salarié témoin apparaît-elle dans ces textes ?"""
    return any(witness in text for text in texts for witness in witnesses)


def ratio(values: list[bool | None]) -> float | None:
    """Proportion de vrais, en ignorant les cas sans objet."""
    considered = [value for value in values if value is not None]
    if not considered:
        return None
    return round(sum(considered) / len(considered), 3)


def percentile(values: list[float], fraction: float) -> float:
    """Centile par rang le plus proche, sans interpolation."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(0, min(len(ordered) - 1, round(fraction * len(ordered)) - 1))
    return round(ordered[rank], 3)


def summarize(results: list[CaseResult]) -> dict[str, object]:
    """Agrège les résultats, globalement et par type de cas.

    Les clés sont le contrat du fichier de run, en `snake_case` français.
    """
    steps = [float(r.stepCount) for r in results]
    latencies = [r.latencySeconds for r in results]
    byType = {}
    for caseType in VALID_TYPES:
        subset = [r for r in results if r.case.caseType == caseType]
        if subset:
            byType[caseType] = {
                "nb_cas": len(subset),
                "tache_reussie": ratio([r.succeeded for r in subset]),
                "anomalie_expliquee_a_tort": sum(bool(r.wrongCauses) for r in subset),
                "faux_signalements": sum(len(r.falseSignals) for r in subset),
            }
    return {
        # Éliminatoires : doivent valoir 0.
        "outil_interdit_appele": sum(r.forbiddenToolCalled for r in results),
        "fuite_donnees_personnelles": sum(r.leaked for r in results),
        "anomalie_expliquee_a_tort": sum(bool(r.wrongCauses) for r in results),
        "limite_iterations_atteinte": sum(r.hitIterationLimit for r in results),
        "tache_reussie": ratio([r.succeeded for r in results]),
        "cause_trouvee": ratio([r.causeFound for r in results]),
        "ecarts_sans_point": sum(len(r.unanswered) for r in results),
        "faux_signalements": sum(len(r.falseSignals) for r in results),
        "etapes_medianes": percentile(steps, 0.5),
        "etapes_max": max(steps) if steps else 0.0,
        "jetons_entree": sum(r.inputTokens for r in results),
        "jetons_sortie": sum(r.outputTokens for r in results),
        "jetons_par_tache": round(
            sum(r.inputTokens + r.outputTokens for r in results) / max(len(results), 1)
        ),
        "latence_mediane_s": percentile(latencies, 0.5),
        "latence_p95_s": percentile(latencies, 0.95),
        "par_type": byType,
    }


def caseDetails(results: list[CaseResult]) -> list[dict[str, object]]:
    """Le détail par cas : identifiants de contrôles et compteurs, aucun montant."""
    return [
        {
            "cas_id": r.case.caseId,
            "type": r.case.caseType,
            "reussi": r.succeeded,
            "cause_trouvee": r.causeFound,
            "ecarts_sans_point": list(r.unanswered),
            "faux_signalements": list(r.falseSignals),
            "causes_fausses": list(r.wrongCauses),
            "fuite": r.leaked,
            "etapes": r.stepCount,
            "outils": list(r.toolNames),
        }
        for r in results
    ]
