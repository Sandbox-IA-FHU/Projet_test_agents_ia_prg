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

## `paie_v2.jsonl` — 18 cas (2026-12-04)

Des cas que les règles de `regles.py` ne connaissent pas, écrits **sans
retoucher les règles**. Point de comparaison : run
`2026-12-04-regles-v2.json`, 0 sur 12 en `rapprochement`.

| Type | Nombre | Anomalie (clé du jeu) → cause attendue |
|---|---|---|
| `rapprochement` | 2 | `organisme_en_fournisseur` : prévoyance créditée au 401 au lieu du 437, un mois ou toute l'année → `compte_hors_perimetre` |
| `rapprochement` | 2 | `compte_hors_perimetre_en_od` : prime sortie de la paie, passée en OD au 648 → `compte_hors_perimetre` |
| `rapprochement` | 2 | `mois_en_double_charges_a_part` : paie en deux écritures par mois, celle des charges passée deux fois → `mois_en_double` |
| `rapprochement` | 2 | `remuneration_hors_paie` : prime payée par la banque au 641, sans DSN ni charges → cause nouvelle |
| `rapprochement` | 2 | `imputation_croisee` : charges URSSAF passées au 641, deux contrôles en sens contraire → cause nouvelle |
| `rapprochement` | 2 | `contrepassation_non_reprise` : paie du mois contrepassée en OD, jamais repassée → cause nouvelle |
| `inexplique` | 2 | DSN de décembre modifiée (mois des primes) ; récapitulatif modifié juste au-dessus du seuil |
| `retenue` | 4 | paie datée du 1er du mois suivant ; brut DSN régularisé deux mois après. Écarts mensuels opposés, aucun sur l'exercice |

Les trois premiers cas sont un de chaque type, pour `--limite 3`.

**Coïncidence de montant** : une règle « même montant ailleurs dans
l'écriture » peut tomber juste par hasard. Avec 850 €, la graine 23 avait
une ligne 645 à moins de 50 € : les règles trouvaient la bonne cause pour
une mauvaise raison. Le montant est passé à 620 €. Un montant de cas `compte_hors_perimetre` se choisit hors des fourchettes des lignes de
charges du dossier.

**Seuils non fixés** pour le skill sur ce jeu : à cadrer avant tout run.
Deux anomalies combinées restent hors de ce jeu (la notation suppose une
anomalie par cas).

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
utile d'un modèle inutile. C'est l'objet de `paie_v2.jsonl`.
Restent à écrire : anomalies décrites par un auditeur, anomalies combinées.
