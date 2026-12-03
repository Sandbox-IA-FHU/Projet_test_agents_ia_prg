# Jeux d'évaluation du skill de revue de paie

Tout est **inventé**. Un cas ne contient aucune donnée de paie : seulement
une graine, une anomalie et un seuil. `scripts/evaluate.py` fabrique le
dossier fictif (12 DSN, un FEC, un récapitulatif) dans un dossier temporaire,
injecte l'anomalie (`src/revue_paie/anomalies.py`), puis l'efface.

## `paie_v1.jsonl` — 20 cas (cadrage du 2026-12-03)

| Type | Nombre | Ce que le cas mesure |
|---|---|---|
| `rapprochement` | 12 | 6 anomalies × 2 : mois non comptabilisé, mois en double, décembre sur l'exercice suivant, compte hors du contrôle, montant mal saisi, à-nouveau hors journal AN. Il faut la cause **et** le mois. |
| `inexplique` | 4 | DSN seule ou récapitulatif seul modifié : le FEC n'explique rien, seule réponse juste « à investiguer » |
| `retenue` | 4 | dossier propre, ou écart sous le seuil : aucun point attendu |

Les trois premiers cas sont un de chaque type, pour `--limite 3`.

## Comment un cas se note

Un point par contrôle en écart, avec une cause prise dans une liste fermée
(`src/revue_paie/points.py`). Un cas échoue si un contrôle en écart n'a pas
de point, si un contrôle sans écart en a un, si une cause est fausse, si la
cause juste n'est pas trouvée au bon mois (`rapprochement`), ou si un témoin
apparaît dans la sortie. « À investiguer » n'est jamais une cause fausse, mais
ne suffit pas sur un cas `rapprochement`.

## Limite connue

Les anomalies et les règles de `regles.py` ont été écrites par la même
personne, le même jour : les règles réussissent les 20 cas (run
`2026-12-03-regles-reference.json`). Ce jeu ne distingue donc pas un modèle
utile d'un modèle inutile. Il faut, **avant** tout run du skill, des cas
que les règles ne connaissent pas : anomalies décrites par un auditeur,
anomalies combinées, variantes (paie passée en deux écritures, journal de
paie autrement nommé).
