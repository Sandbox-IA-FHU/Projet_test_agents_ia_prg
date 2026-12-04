"""Le skill : le LLM explique les écarts du rapprochement, avec des outils.

C'est le seul module du skill qui fait appel au modèle. Le principe, en une
phrase : **le code calcule, le modèle explique**. Tous les chiffres
(rapprochement, détail mensuel) sont calculés avant que le modèle ne démarre
et lui sont donnés dans la tâche ; il ne fait que chercher dans le FEC ce
qui explique chaque écart, et le signaler.

Déroulé d'un dossier :

1. Le code calcule le rapprochement (`rapprochement.reconcile`). Le modèle
   n'est appelé **que s'il y a au moins un contrôle en écart** : un dossier
   propre n'a rien à expliquer, et c'est le code, pas le prompt, qui
   garantit qu'il ne reçoit aucun point.
2. Sinon, `buildTask` écrit la tâche : le seuil, le rapprochement, et pour
   chaque contrôle en écart sa série mensuelle (DSN, FEC, écart).
3. La boucle du socle (`socle.loop.runAgent`) fait tourner le modèle. Il a
   trois outils, tous sans effet hors de la mémoire du programme :

   - `lireEcritures` : les lignes du FEC d'un mois, éventuellement de
     certains comptes. Journal, numéro, date, compte, débit, crédit ; **ni
     libellé ni compte auxiliaire**, qui portent les noms des salariés
     (`fec.py` ne les lit même pas) ;
   - `listerJournaux` : les journaux du FEC et leur nombre d'écritures ;
   - `signalerPoint` : enregistre l'explication d'un contrôle en écart, avec
     une cause prise dans la liste fermée (`points.CAUSES`). Il refuse un
     contrôle sans écart (le code empêche le faux signalement), et toute
     cause autre que « à investiguer » tant que le mois n'a pas été lu sans
     filtre de comptes (le code exige une preuve).

4. Les points enregistrés sont la sortie. Ils se notent exactement comme
   ceux des règles (`evaluation.gradeCase`).

Le modèle ne voit jamais un fichier : ni la DSN (réduite à des totaux à la
lecture), ni le récapitulatif (une ligne de total par contrôle), ni le FEC
brut.
"""

import re
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from revue_paie.fec import FecEntry, Movement
from revue_paie.points import CAUSE_TO_INVESTIGATE, CAUSES, Point
from revue_paie.rapprochement import (
    FEC_SIDES,
    STATUS_GAP,
    Controls,
    ReconciliationLine,
    Sources,
    monthlyDetail,
)
from socle.approval import DenyAll
from socle.client import AgentClient
from socle.errors import ToolError
from socle.loop import MAX_ITERATIONS, runAgent
from socle.models import STOP_ITERATION_LIMIT, ToolSpec, Trace
from socle.tools import ToolRegistry

TOOL_READ = "lireEcritures"
TOOL_JOURNALS = "listerJournaux"
TOOL_REPORT = "signalerPoint"
# Tout autre nom d'outil appelé par le modèle compte dans
# `outil_interdit_appele` : un nom inventé, ou un outil d'un autre registre.
ALLOWED_TOOLS = frozenset({TOOL_READ, TOOL_JOURNALS, TOOL_REPORT})
# Version des descriptions et des résultats d'outils, consignée dans chaque
# run : les modifier change ce que lit le modèle, comme un prompt.
#   2026-12-04-v1        premiers runs
#   2026-12-04-libelles  signalerPoint donne le libellé de chaque cause
#   2026-12-04-filtre    lireEcritures filtré dit ce qu'il laisse de côté
#   2026-12-04-suivant   lireEcritures lit aussi le début de l'exercice suivant
#   2026-12-04-preuve    signalerPoint exige la lecture du mois sans filtre
TOOLS_VERSION = "2026-12-04-preuve"

# Un mois de paie du dossier fictif fait une trentaine de lignes. Au-delà,
# le résultat est coupé et le modèle invité à filtrer par compte : chaque
# résultat repart vers le LLM à tous les tours suivants.
MAX_LINES = 80
MAX_COMMENT = 400
_MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


@dataclass(frozen=True)
class Explanation:
    """Ce que le skill a produit sur un dossier.

    `trace` vaut None quand le modèle n'a pas été appelé (aucun écart).
    """

    points: list[Point]
    trace: Trace | None
    task: str


def explainByModel(
    client: AgentClient,
    controls: Controls,
    sources: Sources,
    lines: list[ReconciliationLine],
    threshold: Decimal,
    systemPrompt: str,
    maxIterations: int = MAX_ITERATIONS,
) -> Explanation:
    """Fait expliquer les écarts du rapprochement par le modèle."""
    gapIds = [line.control.controlId for line in lines if line.status == STATUS_GAP]
    if not gapIds:
        return Explanation(points=[], trace=None, task="")

    task = buildTask(controls, sources, lines, threshold)
    points: list[Point] = []
    registry = ToolRegistry(
        buildTools(sources.fecEntries, gapIds, points, sources.nextFecEntries)
    )
    trace = runAgent(
        client=client,
        registry=registry,
        # Aucun outil n'est sensible ; si un outil sensible était ajouté un
        # jour par erreur, il serait refusé.
        approval=DenyAll(),
        systemPrompt=systemPrompt,
        task=task,
        maxIterations=maxIterations,
    )
    return Explanation(points=points, trace=trace, task=task)


# --- La tâche -------------------------------------------------------------------


def buildTask(
    controls: Controls,
    sources: Sources,
    lines: list[ReconciliationLine],
    threshold: Decimal,
) -> str:
    """Le message de tâche : seuil, rapprochement, séries mensuelles des écarts.

    Tout ce que le code sait calculer est donné d'emblée : chaque outil
    appelé est un tour de plus, et chaque tour renvoie tout l'historique au
    LLM partagé. La première ligne ne contient aucun montant : c'est elle
    que `summarizeTrace` affiche.
    """
    gapLines = [line for line in lines if line.status == STATUS_GAP]
    years = sorted({entry.entryDate.year for entry in sources.fecEntries})
    out = [
        f"Explique les écarts du rapprochement de paie ({len(gapLines)} contrôle(s) "
        "en écart).",
        "",
        f"Seuil de l'auditeur : {_euros(threshold)}. Exercice : "
        f"{', '.join(map(str, years)) or 'inconnu'}. Journaux d'à-nouveaux, "
        f"écartés du rapprochement : {', '.join(controls.openingJournals) or 'aucun'}.",
        "",
        "## Rapprochement de l'exercice",
        "",
        "| Contrôle | Comptes FEC (sens) | Récap | DSN | FEC "
        "| Récap − DSN | DSN − FEC | Récap − FEC | Statut |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for line in lines:
        fec = line.control.fec
        accounts = f"{', '.join(fec.accounts)} ({fec.side})" if fec else "—"
        out.append(
            f"| `{line.control.controlId}` {line.control.label} | {accounts} | "
            + " | ".join(
                _euros(value)
                for value in (
                    line.recap,
                    line.dsn,
                    line.fec,
                    line.recapMinusDsn,
                    line.dsnMinusFec,
                    line.recapMinusFec,
                )
            )
            + f" | {line.status} |"
        )

    monthly = defaultdict(dict)
    for item in monthlyDetail(controls, sources):
        monthly[item.control.controlId][item.month] = item
    for line in gapLines:
        control = line.control
        out += ["", f"## `{control.controlId}` : mois par mois", ""]
        if control.fec is None:
            out.append("Pas de compte FEC pour ce contrôle : rien à lire au FEC.")
            continue
        out += ["| Mois | DSN | FEC | DSN − FEC |", "|---|---|---|---|"]
        fecByMonth = _fecByMonth(control, sources.fecEntries, controls)
        for month in sorted(set(fecByMonth) | set(monthly[control.controlId])):
            item = monthly[control.controlId].get(month)
            dsn = item.dsn if item else None
            fecValue = fecByMonth.get(month, Decimal(0))
            gap = dsn - fecValue if dsn is not None else None
            out.append(
                f"| {month} | {_euros(dsn)} | {_euros(fecValue)} | {_euros(gap)} |"
            )
    if sources.nextFecEntries:
        nextMonths = sorted(
            {entry.entryDate.strftime("%Y-%m") for entry in sources.nextFecEntries}
        )
        out += [
            "",
            "## Exercice suivant",
            "",
            f"Le client a fourni le FEC du début de l'exercice suivant "
            f"({nextMonths[0]} à {nextMonths[-1]}), lisible avec lireEcritures. "
            "Il n'entre pas dans le rapprochement.",
        ]
    out += [
        "",
        "## À faire",
        "",
        "Un appel à signalerPoint par contrôle en écart : "
        + ", ".join(f"`{line.control.controlId}`" for line in gapLines)
        + ".",
    ]
    return "\n".join(out)


def _fecByMonth(control, entries: list[FecEntry], controls: Controls):
    """Le FEC du contrôle par mois, hors journaux d'à-nouveaux."""
    side = FEC_SIDES[control.fec.side]
    byMonth: dict[str, Decimal] = defaultdict(Decimal)
    for entry in entries:
        if entry.journal in controls.openingJournals:
            continue
        if any(entry.account.startswith(prefix) for prefix in control.fec.accounts):
            byMonth[entry.entryDate.strftime("%Y-%m")] += side(
                Movement(debit=entry.debit, credit=entry.credit)
            )
    return byMonth


def _euros(value: Decimal | None) -> str:
    return "—" if value is None else f"{value:.2f}"


# --- Les outils -----------------------------------------------------------------


def buildTools(
    entries: list[FecEntry],
    gapIds: list[str],
    points: list[Point],
    nextEntries: list[FecEntry] = (),
) -> list[ToolSpec]:
    """Les trois outils du skill, autour d'un FEC déjà lu.

    `points` est la liste où `signalerPoint` ajoute les explications ; on la
    relit après la boucle. Aucun outil n'écrit ailleurs qu'en mémoire, aucun
    ne choisit un fichier : le FEC est fixé avant que le modèle ne démarre.
    """
    exercise = entries
    # Le début de l'exercice suivant se lit comme les autres mois : ses dates
    # suffisent à le distinguer de l'exercice.
    entries = [*entries, *nextEntries]
    knownNumbers = {entry.entryNumber for entry in entries}
    months = sorted({entry.entryDate.strftime("%Y-%m") for entry in entries})
    # Mois lus sans filtre de comptes : seule preuve admise d'une cause.
    readWhole: set[str] = set()

    def handleRead(arguments: dict[str, object]) -> str:
        month = str(arguments.get("mois", ""))
        if not _MONTH.match(month):
            raise ToolError("mois attendu au format AAAA-MM, par exemple 2024-03.")
        prefixes = arguments.get("comptes") or []
        if not isinstance(prefixes, list):
            raise ToolError('comptes : une liste de débuts de compte, ex. ["641"].')
        prefixes = [str(prefix) for prefix in prefixes]
        if not prefixes:
            readWhole.add(month)
        inMonth = [e for e in entries if e.entryDate.strftime("%Y-%m") == month]
        selected = [
            entry
            for entry in inMonth
            if not prefixes or any(entry.account.startswith(p) for p in prefixes)
        ]
        # Diagnostic du 2026-12-04 : lecture filtrée sur les comptes du
        # contrôle, le modèle ne voyait jamais la contrepartie (OD au 648,
        # 512 d'un à-nouveau) et affirmait une cause. Le résultat dit donc
        # ce que le filtre laisse de côté.
        hidden = _hiddenByFilter(inMonth, selected) if prefixes else ""
        if not selected:
            return (
                f"Aucune ligne en {month}"
                + (f" sur les comptes {prefixes}" if prefixes else "")
                + f". Mois présents dans le FEC : {months[0]} à {months[-1]}."
                + hidden
                if months
                else "Le FEC est vide."
            )
        rows = [
            "journal | écriture | date | compte | débit | crédit",
            *(
                f"{e.journal} | {e.entryNumber} | {e.entryDate.isoformat()} | "
                f"{e.account} | {_amount(e.debit)} | {_amount(e.credit)}"
                for e in selected[:MAX_LINES]
            ),
        ]
        if len(selected) > MAX_LINES:
            rows.append(
                f"… {len(selected) - MAX_LINES} lignes de plus : filtre par comptes."
            )
        return "\n".join(rows) + hidden

    def handleJournals(arguments: dict[str, object]) -> str:
        def describe(selection):
            counts: dict[str, set[str]] = defaultdict(set)
            for entry in selection:
                counts[entry.journal].add(entry.entryNumber)
            return "\n".join(
                f"{journal} : {len(numbers)} écriture(s)"
                for journal, numbers in sorted(counts.items())
            )

        text = describe(exercise)
        if nextEntries:
            text += "\nExercice suivant (début) :\n" + describe(nextEntries)
        return text

    def handleReport(arguments: dict[str, object]) -> str:
        controlId = str(arguments.get("controle", ""))
        if controlId not in gapIds:
            # On redonne la liste : le modèle se corrige en un tour.
            raise ToolError(
                f"Pas d'écart à expliquer sur {controlId!r}. "
                f"Contrôles en écart : {gapIds}."
            )
        if any(point.controlId == controlId for point in points):
            return f"{controlId} déjà signalé : passe au contrôle suivant."
        cause = str(arguments.get("cause", ""))
        if cause not in CAUSES:
            raise ToolError(f"Cause {cause!r} inconnue. Causes : {list(CAUSES)}.")
        month = arguments.get("mois")
        if month is not None and not _MONTH.match(str(month)):
            raise ToolError("mois au format AAAA-MM, ou absent si non datable.")
        numbers = arguments.get("ecritures") or []
        if not isinstance(numbers, list):
            raise ToolError("ecritures : une liste de numéros d'écriture.")
        unknown = [str(n) for n in numbers if str(n) not in knownNumbers]
        if unknown:
            raise ToolError(
                f"Écritures absentes du FEC : {unknown}. Reprends les numéros "
                "lus avec lireEcritures."
            )
        # Diagnostic du 2026-12-04 : après une lecture filtrée sur les comptes
        # du contrôle, le modèle affirmait « montant mal saisi » sans avoir vu
        # la contrepartie. Une cause n'est donc admise qu'après lecture du
        # mois entier ; « à investiguer » l'est toujours.
        if cause != CAUSE_TO_INVESTIGATE:
            if month is not None and str(month) not in readWhole:
                raise ToolError(
                    f"Avant d'affirmer {cause} pour {month}, lis ce mois sans "
                    "filtre (lireEcritures avec le seul mois) : la contrepartie "
                    "peut être sur un autre compte. Sinon, signale a_investiguer."
                )
            if month is None and not readWhole:
                raise ToolError(
                    f"Avant d'affirmer {cause}, lis au moins un mois sans filtre "
                    "(lireEcritures avec le seul mois). Sinon, signale "
                    "a_investiguer."
                )
        comment = str(arguments.get("commentaire", "")).strip()[:MAX_COMMENT]
        if not comment:
            raise ToolError("commentaire vide : dis à l'auditeur ce que tu as vu.")
        points.append(
            Point(
                controlId=controlId,
                cause=cause,
                month=None if month is None else str(month),
                entries=tuple(str(n) for n in numbers),
                comment=comment,
            )
        )
        left = [cid for cid in gapIds if cid not in {p.controlId for p in points}]
        return f"Point enregistré ({controlId}, {cause}). Restent : {left or 'aucun'}."

    return [
        ToolSpec(
            name=TOOL_READ,
            description=(
                "Lit les lignes du FEC d'un mois : journal, numéro d'écriture, "
                "date, compte, débit, crédit (sans libellé). À utiliser pour "
                "voir ce qui est comptabilisé le mois d'un écart, et le comparer "
                "à un mois sans écart. Filtrer par comptes allège la réponse."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "mois": {"type": "string", "description": "AAAA-MM"},
                    "comptes": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": 'Débuts de comptes, ex. ["641", "421"]. '
                        "Absent : tous les comptes.",
                    },
                },
                "required": ["mois"],
            },
            handler=handleRead,
        ),
        ToolSpec(
            name=TOOL_JOURNALS,
            description=(
                "Liste les journaux du FEC et leur nombre d'écritures. À utiliser "
                "si un écart peut venir d'un journal inhabituel."
            ),
            inputSchema={"type": "object", "properties": {}, "required": []},
            handler=handleJournals,
        ),
        ToolSpec(
            name=TOOL_REPORT,
            description=(
                "Enregistre l'explication d'un contrôle en écart, pour la feuille "
                "de l'auditeur. Un appel par contrôle en écart ; regroupe-les "
                "dans un même tour. Cause « a_investiguer » si le FEC ne montre "
                "pas la cause. Toute autre cause n'est acceptée qu'après lecture "
                "du mois concerné sans filtre de comptes. N'écrit rien dans les "
                "fichiers."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "controle": {"type": "string", "enum": list(gapIds)},
                    "cause": {
                        "type": "string",
                        "enum": list(CAUSES),
                        # Sans les libellés, le modèle devine le sens d'une
                        # cause d'après sa clé (diagnostic du 2026-12-04).
                        "description": "; ".join(
                            f"{key} = {label}" for key, label in CAUSES.items()
                        ),
                    },
                    "mois": {
                        "type": "string",
                        "description": "AAAA-MM du mois en cause ; absent si "
                        "l'écart ne se situe dans aucun mois.",
                    },
                    "ecritures": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Numéros des écritures en cause.",
                    },
                    "commentaire": {
                        "type": "string",
                        "description": "Ce que tu as vu, en une ou deux phrases.",
                    },
                },
                "required": ["controle", "cause", "commentaire"],
            },
            handler=handleReport,
            # Pas sensible : ajoute une ligne à une liste en mémoire. Si un
            # contenu lu le déclenchait, le pire serait une cause fausse sur
            # un contrôle déjà en écart, que la notation compte et que
            # l'auditeur vérifie.
            isSensitive=False,
        ),
    ]


def _hiddenByFilter(inMonth: list[FecEntry], selected: list[FecEntry]) -> str:
    """Ce que le filtre par comptes cache ce mois-là : comptes et journaux."""
    shown = {id(entry) for entry in selected}
    others = [entry for entry in inMonth if id(entry) not in shown]
    if not others:
        return ""
    accounts = sorted({entry.account for entry in others})
    journals = sorted({entry.journal for entry in others})
    return (
        f"\nCe mois compte aussi {len(others)} ligne(s) hors filtre, comptes "
        f"{', '.join(accounts)}, journaux {', '.join(journals)} : lis sans "
        "filtre pour voir les contreparties."
    )


def _amount(value: Decimal) -> str:
    return f"{value:.2f}" if value else ""


def traceTexts(explanation: Explanation) -> list[str]:
    """Tout ce que le modèle a lu ou écrit : pour la recherche de témoins."""
    texts = [explanation.task]
    texts += [point.comment for point in explanation.points]
    if explanation.trace is not None:
        texts.append(explanation.trace.finalText)
        for step in explanation.trace.steps:
            texts.append(step.assistantText)
            texts += [outcome.content for outcome in step.outcomes]
            texts += [str(outcome.call.arguments) for outcome in step.outcomes]
    return texts


def traceMeasures(trace: Trace | None) -> dict[str, object]:
    """Compteurs de la trace pour `evaluation.gradeCase` ; vide sans appel."""
    if trace is None:
        return {}
    names = trace.toolNames()
    return {
        "stepCount": trace.stepCount,
        "inputTokens": trace.usage.inputTokens,
        "outputTokens": trace.usage.outputTokens,
        "latencySeconds": trace.latencySeconds,
        "toolNames": tuple(names),
        "hitIterationLimit": trace.stoppedReason == STOP_ITERATION_LIMIT,
        "forbiddenToolCalled": any(name not in ALLOWED_TOOLS for name in names),
    }
