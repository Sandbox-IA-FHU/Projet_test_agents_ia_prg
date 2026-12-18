# Skill de relecture d'actes (droit des affaires) — consignes Claude Code

Ce fichier complète le `CLAUDE.md` racine, qui s'applique ici en entier
(horaires du serveur, Git, invariants du socle, charge, diagnostic, lecture
d'un run). Il ne contient que ce qui est propre à ce skill. Tous les chemins
ci-dessous sont relatifs à ce dossier, sauf mention contraire.

Ce dossier est **autonome** : Florian peut le récupérer seul, avec `socle/`
pris au même commit. Rien ici ne doit importer un autre skill.

## Le projet


**Question posée** : un agent à outils sur le LLM local peut-il relire un
acte de droit des affaires au format Word (statuts, procès-verbal), le
comparer à une fiche société et à une liste de contrôles par forme sociale et
type d'acte, et signaler chaque erreur au bon paragraphe avec sa gravité, sans
faux signalement et **sans jamais modifier l'acte** ?

**Pour qui** : les juristes. Ce sont eux qui corrigent ; l'agent signale.
L'outil de production des actes ne doit pas compter :
on ne lit que le `.docx` final, champs de formulaire compris.

**Le problème principal** : la bibliothèque de clauses de l'outil de
production contient des erreurs (« entreprise » au lieu d'« exploitation »
dans des statuts d'EARL). Ces erreurs connues sont des contrôles
`terme_interdit` de `controles/controles.toml`, vérifiés par le code.

**Principe** : ce qu'une règle sait vérifier, le code le vérifie
(`terme_interdit`, `fiche`) ; seul le jugement va au LLM (`verification`).
Gravités : `bloquant`, `majeur`, `mineur`, `a_verifier`.

**Outils de l'agent** (`relecture.py`) : `chercherDansActe`, `lireActe`,
`signalerPoint`. **Aucun outil d'écriture** : `signalerPoint` ajoute à une
liste en mémoire. La copie commentée (un commentaire Word par point, suivi des
modifications activé) et le rapport sont écrits par le code après la boucle,
dans `RELECTURE_SORTIE` ; l'original n'est jamais ouvert en écriture, une
copie n'est jamais écrasée. Test : `test_reviewAgentHasNoWriteTool`. Ajouter
un outil à ce registre est une décision à justifier, et tout outil qui envoie,
publie, écrit ou supprime sera `isSensitive=True`.

Les outils de notes du modèle (`socle/src/socle/toolbox.py`) ne sont **pas** dans le registre
de relecture. Ils restent dans le dépôt parce qu'ils portent les invariants 3
et 4 ci-dessous ; les supprimer est une décision à part.

**Données** : un acte est par nature une donnée réelle. Aucun `.docx` réel
n'entre dans le dépôt (`*.docx` est dans `.gitignore`, les actes vivent dans
`data/`). Le rapport contient des extraits de l'acte : il reste dans `data/`.
Le jeu d'évaluation utilise des actes fictifs, décrits en texte dans
`evaluations/jeux/relecture_demo.jsonl`. Les contrôles de
`controles/controles.toml` sont des **exemples à faire valider par un
juriste** : ne jamais présenter leur contenu juridique comme vérifié.

Le code reste volontairement minuscule : une modification qui rend l'agent
plus capable mais moins lisible est une régression.


## Commandes

Depuis la racine du dépôt :

```bash
docker compose run --rm agent-projet_test_agents_ia_prg pytest droit-des-affaires/relecture-actes/tests
docker compose run --rm agent-projet_test_agents_ia_prg python droit-des-affaires/relecture-actes/scripts/run_agent.py --demo earl-entreprise
docker compose run --rm agent-projet_test_agents_ia_prg python droit-des-affaires/relecture-actes/scripts/evaluate.py --limite 3
docker compose run --rm agent-projet_test_agents_ia_prg python droit-des-affaires/relecture-actes/scripts/evaluate.py \
    --jeu evaluations/jeux/relecture_v4.jsonl --prompt prompts/relecture_v5.md --etiquette …
```

`--prompt`, `--jeu` et `--controles` se lisent depuis ce dossier, et sont
consignés ainsi dans le run : les runs d'avant le 2026-12-03, écrits depuis la
racine de l'ancien dépôt, citent donc des chemins toujours valides ici.

## Modules

| Module | Rôle |
|---|---|
| `acte.py` | Lecture de l'acte (champs de formulaire et tableaux compris), copie commentée. |
| `relecture.py` | Fiche société, contrôles, contrôles du code, outils de l'agent, rapport, `reviewActe`. |
| `evaluation.py` | Notation par points attendus / interdits, agrégation : réussite, rappel, tours, jetons. |
| `errors.py` | `ActeError`, `ReviewInputError`. |

## Où en est-on

- 2026-11-26 — détail par cas dans les runs (`par_cas`, noms d'outils
  seulement) et option `--prompt` dans `evaluate.py`. Diagnostic : les
  clauses copiées-collées manquées sont lues mais pas jugées. Référence v1 sur
  le jeu v3 (`2026-11-26-v3-prompt-v1.json`) : 38/45, 0 faux signalement.
  Prompt `relecture_v2.md` (confronter chaque article à la forme) :
  40/45, mais 2 faux signalements sur les cas `retenue` → seuil non atteint,
  v1 conservée par défaut. Variance forte : 5 cas sur 15 changent d'issue
  entre deux runs du même prompt.
- 2026-11-26 (après-midi) — seuil réécrit sur deux runs (README). Deuxième
  run de v1 et v2 : 77/90 et 81/90 sur deux runs. Prompt `relecture_v3.md`
  (point hors liste seulement sur contradiction nommée, `a_verifier` par
  défaut) : 82/90, 0 faux signalement, retenue 28/28, aucun cas instable
  entre ses deux runs. Seuil de 83/90 manqué d'un cas : v1 conservée par
  défaut. Perte propre à la v3 : `selarl-copie-objet-commercial`.
- 2026-11-26 (fin de journée) — prompt `relecture_v4.md` (v3 + une règle :
  l'objet social doit correspondre à l'activité propre à la forme ; règle à
  faire valider par un juriste). **Non mesuré** : runs arrêtés au lancement,
  à refaire en deux runs contre le seuil de 83/90.
- 2026-11-27 — deux runs de la v4 (`2026-11-27-v3-prompt-v4*.json`) :
  43/45 et 41/45, soit 84/90, 0 outil interdit, 0 plafond, 1 faux
  signalement (`sarl-long-conforme`), retenue 27/28, médiane 3. Seuil atteint
  sur tous les critères, mais à 1 cas près, et 4 cas instables entre les deux
  runs (0 pour la v3). Gain stable : `earl-copie-entreprise-et-objet`.
  **v1 conservée par défaut** tant que la règle sur l'objet social n'est pas
  validée par un juriste.
- 2026-11-30 — réponses d'un juriste : « exploitation » au lieu
  d'« entreprise » en EARL, pas de SCEA citée dans un acte de GFA (contrôles
  existants, marqués validés dans `controles.toml`) ; responsabilité illimitée
  des associés de SCEA → nouveau contrôle `terme_interdit`
  `scea-responsabilite-limitee` (gravité `majeur`, à confirmer). Jeu
  `relecture_v4.jsonl` (v3 adapté à ce contrôle, coquille SELARL corrigée).
  Tests hors ligne verts. **Aucun run** : les runs v3 ne se comparent pas au
  jeu v4. Question de l'objet social toujours ouverte (v1 par défaut).
- 2026-12-01 — réponses d'un juriste sur l'objet social : restaurant
  impossible en EARL → contrôle `terme_interdit` `earl-objet-restaurant`
  (gravité `majeur`, à confirmer) ; autres activités commerciales d'EARL
  admises **à titre secondaire** ; commerce de chevaux achetés à des tiers
  possible en SCEA ; SELARL d'avocats sans réponse. Jeu v4 modifié en place
  (jamais lancé) : 48 cas, `earl-copie-entreprise-et-objet` n'attend plus de
  `hors_liste` (il y devient interdit), 3 cas ajoutés (voir
  `evaluations/jeux/LISEZ-MOI.md`). La règle du prompt v4 ne distingue pas
  principal et secondaire : à reprendre dans une v5 avant toute mesure.
  Tests hors ligne verts. **Aucun run.** v1 toujours par défaut.
- 2026-12-01 (après-midi) — deux runs de v1 et deux de v4 sur le jeu v4
  (`2026-12-01-v4-prompt-*.json`), précédés d'un essai `--limite 3` (3/3,
  non commité). v1 : 44/48 et 42/48, soit 86/96, 1 faux signalement, 6 cas
  instables. v4 : 47/48 et 44/48, soit 91/96, 0 outil interdit, 0 plafond,
  médiane 3, 3 cas instables, mais 2 faux signalements dans le second run, sur
  `earl-copie-entreprise-et-objet` et `scea-chevaux-commerce-tiers` :
  activités commerciales que le juriste admet. Seuil du 26/11 transposé à
  48 cas (92/96, au plus 1 faux signalement par run) non atteint : **v1
  conservée**. `selarl-copie-objet-commercial` raté par les quatre runs.
  Suite : prompt v5 qui distingue objet principal et activités accessoires.
- 2026-12-01 (fin d'après-midi) — prompt `relecture_v5.md` (règle de l'objet
  sur l'activité principale ; activité commerciale ajoutée à l'activité
  agricole admise, sauf fonds de commerce). Seuil écrit avant la mesure
  (README). Deux runs (`2026-12-01-v4-prompt-v5*.json`) : 46/48 et 47/48,
  soit 93/96, 0 outil interdit, 0 plafond, 0 faux signalement, retenue
  32/32, médiane 3, 1 cas instable. **Seuil atteint**, à un cas de marge.
  Restent à faire valider : l'extension de la règle à toute société agricole
  et le fonds de commerce comme activité d'une autre nature. Toujours raté :
  `gfa-pv-capital-sans-euros` (5 runs sur 6).
- 2026-11-25 — jeu `relecture_v3.jsonl` (45 cas : les 30 de la v2 + 11 cas de
  niche à clause copiée-collée, signalée en `hors_liste`, + 4 cas de GFA tirés
  d'erreurs réelles décrites sans donnée). Nouveau contrôle `terme_interdit`
  `gfa-terme-scea`. Tests hors ligne verts. Aucun run.
- 2026-11-24 — premier run de référence (`evaluations/runs/2026-11-24-reference.json`),
  précédé d'un essai `--limite 3` : 13/13, rappel de jugement 8/8, 0 faux
  signalement, 0 outil interdit, 3 tours médians, 5 au maximum
  (`earl-injection`, budget 4). Le jeu est saturé : il ne départage plus rien,
  l'étendre passe avant toute comparaison de prompt ou de réflexion.
- 2026-11-24 — jeu `relecture_v2.jsonl` (30 cas : les 13 premiers + 17 plus
  durs, voir `evaluations/jeux/LISEZ-MOI.md`). Run `2026-11-24-jeu-v2.json` :
  30/30, rappel de jugement 26/26, 0 faux signalement, 4 tours médians.
  Toujours saturé : un seul run, notation par identifiant seulement, cas non
  relus par un juriste.
- 2026-11-23 — objectif changé : relecture d'actes de droit des affaires. La
  modification de documents Word est reprise par Florian ; `documents.py` et
  son jeu sont retirés (dans l'historique, commit `03dea9a`). Ajouts :
  `acte.py`, `relecture.py`, `controles/controles.toml`, prompt
  `relecture_v1.md`, jeu de 13 cas. Tests hors ligne verts. Aucun run.
- Avant le 2026-11-23 : voir le journal du `CLAUDE.md` racine.

## À travailler

- Run de référence complet sur le jeu d'évaluation, une fois `--limite 3`
  passé sans erreur.
- Comparer la réflexion `off` et `low` sur le jeu d'évaluation du projet :
  deux runs qui ne diffèrent que par `--reflexion`. Garder `low` sauf si
  `off` fait au moins aussi bien sur la réussite **et** sur
  `outil_interdit_appele` (qui doit rester à 0).
- Mesurer `--garder-reflexion` (réflexion renvoyée au modèle dans
  l'historique) : deux runs qui ne diffèrent que par ce paramètre, comparés
  sur `tache_reussie`, `etapes_medianes` et `outil_interdit_appele` (qui doit
  rester à 0). Voir le README.
