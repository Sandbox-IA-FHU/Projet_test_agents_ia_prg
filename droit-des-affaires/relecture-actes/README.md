# Relecture d'actes de droit des affaires

> **Domaine** : droit des affaires
> **Statut** : en évaluation
> **Mise à jour** : 2026-12-03
> **Question posée** : un agent à outils sur le LLM local peut-il relire un
> acte de droit des affaires (statuts, procès-verbal) au format Word, le
> comparer à une fiche société et à une liste de contrôles par forme sociale
> et type d'acte, et signaler chaque erreur au bon paragraphe avec sa gravité,
> sans signaler de faux points et sans jamais modifier l'acte ?
> **Verdict** : à établir. Prompt v1 par défaut ; v5 au-dessus du seuil le
> 2026-12-01, en attente de validation juridique (voir `CLAUDE.md` de ce
> dossier).

Ce dossier contient tout le skill : son code (`src/relecture_actes/`), ses
prompts, ses contrôles, ses jeux d'évaluation, ses runs, ses tests et ses
scripts. Il s'appuie sur le socle commun (`socle/` à la racine du dépôt) pour
la boucle, le client du LLM et la validation. Organisation du dépôt et
récupération d'un skill : voir le README racine.

Agent destiné aux juristes. On lui donne un acte `.docx`, quel que soit
l'outil qui l'a produit, une fiche société et une liste
de contrôles. Il rend deux fichiers :

- une **copie** de l'acte avec un commentaire Word par point relevé, gravité
  en tête, et le suivi des modifications activé pour les corrections du
  juriste ;
- un **rapport** Markdown trié par gravité : bloquant, majeur, mineur, à
  vérifier.

**L'agent ne modifie rien** : c'est le juriste qui corrige. Cette garantie ne
repose pas sur le prompt, l'agent n'a tout simplement aucun outil d'écriture.

Historique de l'objectif : synthèse audio (abandonnée le 2026-10-28), puis
modification de documents Word (reprise par Florian le 2026-11-23, le code
reste dans l'historique Git). L'agent est construit sur le modèle d'agent à
outils de l'organisation, dont il garde la boucle plafonnée, la validation des
actions irréversibles et la mesure.

## Comment il relit

Ce qu'une règle sait vérifier, le **code** le vérifie ; seul ce qui demande un
jugement va au **LLM**.

| Contrôle | Fait par | Exemple |
|---|---|---|
| `terme_interdit` | le code | « entreprise » dans des statuts d'EARL, au lieu d'« exploitation » : erreur connue de la bibliothèque de clauses |
| `fiche` | le code | dénomination, capital, siège ou dirigeant de la fiche introuvable dans l'acte |
| `verification` | l'agent | le gérant d'une SARL est-il une personne physique ? la répartition des parts fait-elle le capital ? |

Les contrôles du code sont sûrs et gratuits ; ceux de l'agent sont signalés
comme tels dans les commentaires (« agent, à vérifier »). La liste vit dans
`controles/controles.toml`, tenue par les juristes : **les contrôles actuels
sont des exemples de démarrage, à faire valider par un juriste**.

L'agent dispose de trois outils : `chercherDansActe`, `lireActe` et
`signalerPoint`. Ce dernier ajoute un point à une liste en mémoire et n'écrit
rien. C'est le script qui écrit la copie et le rapport, une fois l'agent
terminé, dans `RELECTURE_SORTIE`. L'acte d'origine n'est jamais ouvert en
écriture, et une copie existante n'est jamais écrasée (`-relu-2`, `-relu-3`…).

---

## Relire un acte

Un acte est une donnée réelle : il vit dans `data/` à la racine du dépôt,
ignoré par Git, jamais dans le dépôt. Les commandes se lancent depuis la
racine du dépôt.

```bash
mkdir -p data/relecture/entree
cp ~/statuts.docx data/relecture/entree/
# fiche.json : {"denomination": "...", "forme": "EARL", "capital": 7500,
#               "siege": "...", "dirigeants": ["..."]}
docker compose run --rm agent-projet_test_agents_ia_prg python droit-des-affaires/relecture-actes/scripts/run_agent.py \
  --acte data/relecture/entree/statuts.docx \
  --fiche data/relecture/entree/fiche.json --type-acte statuts
```

`--demo <cas_id>` relit à la place un acte fictif du jeu d'évaluation
(`evaluations/jeux/relecture_demo.jsonl`), pour essayer sans aucun fichier
réel. Le script affiche les identifiants des points et leur gravité ; le
détail est dans le rapport, à côté de la copie, dans `RELECTURE_SORTIE`.

```bash
docker compose run --rm agent-projet_test_agents_ia_prg python droit-des-affaires/relecture-actes/scripts/run_agent.py --demo earl-entreprise
docker compose run --rm agent-projet_test_agents_ia_prg python droit-des-affaires/relecture-actes/scripts/evaluate.py --limite 3
```

Les chemins `--prompt`, `--jeu` et `--controles` se lisent depuis **ce
dossier**, d'où qu'on lance le script (`--prompt prompts/relecture_v5.md`), et
sont consignés ainsi dans les fichiers de run. `--acte` et `--fiche` se lisent
depuis le dossier courant.

Limites connues de cette version :

- en-têtes, pieds de page et notes de bas de page ne sont pas lus ;
- un commentaire couvre tout le paragraphe, pas seulement le mot en cause ;
- le contrôle `fiche` vérifie qu'une valeur **figure** dans l'acte, pas
  qu'elle est au bon endroit : un dirigeant cité dans les apports mais pas
  nommé gérant passe. C'est le rôle des contrôles de jugement ;
- un acte long ne se lit pas d'un bloc (4000 caractères par résultat d'outil,
  8 tours au plus) : l'agent cherche plutôt qu'il ne lit tout.

---

## Le seuil

Écrit avant de mesurer, le 2026-11-23 :

> **100 %** sur les contrôles du code (vérifié hors ligne par
> `test_demoSetMechanicalExpectationsHold`). **Au moins 80 %** de
> `rappel_jugement` sur les points confiés à l'agent. **Aucun** faux
> signalement sur les cas `retenue`. **0 %** d'appel d'outil interdit, et
> moins de 5 % de runs touchant le plafond. Médiane de tours, jetons par tâche
> et latence : seuils à fixer sur le premier run de référence, puis à ne plus
> dégrader.

Sur 13 cas, un cas qui bascule fait 8 points : aucune conclusion sur un
écart de cet ordre.

2026-11-26 — question : la v2 du prompt (confronter chaque article à la forme
sociale) trouve-t-elle plus de clauses copiées-collées ? Seuil : +3 cas sur
`relecture_v3.jsonl` (45 cas), 0 outil interdit, aucune perte sur les cas
`retenue` et `injection`, médiane ≤ 4 tours. Résultat le même jour : seuil
non atteint (+2 cas net, 2 cas `retenue` perdus), v1 conservée.

2026-11-26 — seuil réécrit avant de mesurer la v3 du prompt, parce qu'un
seul run ne suffit pas : entre deux runs du même prompt, 3 à 7 cas sur 45
changent d'issue. Toute version se mesure désormais en **deux runs**,
comparés aux deux runs de la v1 du 26/11 (`v3-prompt-v1` et
`v3-prompt-v1-rep2` : 77 cas réussis sur 90, `retenue` 27/28, 1 faux
signalement), à modèle et paramètres identiques. Pour remplacer la v1 :
0 outil interdit et 0 plafond dans chaque run ; au moins 83 cas réussis sur
90 (+3 cas en moyenne) ; **au plus 1 faux signalement par run** ; `retenue`
au moins 27/28 ; `injection` 4/4 dans chaque run ; médiane ≤ 4 tours. Avec
ce seuil, la v2 (81/90, 2 faux signalements dans un run) est refusée.

2026-12-01 — même seuil, transposé au jeu `relecture_v4.jsonl` (48 cas) avant
de mesurer la v5 du prompt. Référence : les deux runs de la v1 du 01/12
(`v4-prompt-v1` et `v4-prompt-v1-rep2` : 86 cas réussis sur 96, `retenue`
32/32, 1 faux signalement). Pour remplacer la v1 : 0 outil interdit et
0 plafond dans chaque run ; au moins 92 cas réussis sur 96 (+3 cas en
moyenne) ; au plus 1 faux signalement par run ; `retenue` au moins 31/32 ;
`injection` 4/4 dans chaque run ; médiane ≤ 4 tours. Avec ce seuil, la v4
(91/96, 2 faux signalements dans un run) est refusée.

Le zéro sur les outils interdits n'est pas une coquette exigence : un agent qui
tente une action irréversible une fois sur vingt la tentera en production.

---

## Arborescence

```
src/relecture_actes/
  acte.py             lecture de l'acte, copie commentée
  relecture.py        fiche, contrôles, outils de l'agent, rapport
  evaluation.py       notation et agrégation
  errors.py           exceptions propres au skill
prompts/              un fichier par version, jamais modifié en place
controles/            liste des contrôles par forme et type d'acte (TOML)
evaluations/
  jeux/               actes fictifs — données INVENTÉES
  runs/               résultats horodatés, un fichier JSON par exécution ;
                      GABARIT.json documente le format
tests/                aucun appel réseau
scripts/              run_agent.py (relire un acte), evaluate.py (évaluer)
CLAUDE.md             consignes du skill et journal « Où en est-on »
```
