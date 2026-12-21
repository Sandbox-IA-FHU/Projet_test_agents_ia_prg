# Skill de revue de paie (audit, cycle personnel) — consignes Claude Code

> **Ancienne méthode, plus développée (2026-12-21).** L'agent se construit
> désormais au format du chatbot : `apps/chatbot/agents/revue-paie/` (voir son
> `BESOIN.md`). Ce dossier reste comme générateur de cas fictifs et comme
> référence ; le modèle brut qu'il appelait n'est plus joignable.

Ce fichier complète le `CLAUDE.md` racine, qui s'applique ici en entier
(horaires du serveur, Git, invariants du socle, charge, diagnostic, lecture
d'un run). Il ne contient que ce qui est propre à ce skill. Tous les chemins
ci-dessous sont relatifs à ce dossier, sauf mention contraire.

Ce dossier est **autonome** : Florian peut le récupérer seul, avec `socle/`
pris au même commit. Rien ici ne doit importer un autre skill.

## Le projet

**Question posée** : à partir des DSN mensuelles (`.edi`), du récapitulatif
annuel de paie et de charges sociales (`.xlsx`) et du FEC (`.txt`) d'un
exercice, un skill sur le LLM local peut-il produire la feuille de travail
du cycle personnel, qui montre côte à côte les valeurs des trois sources,
calcule les écarts, et explique ou signale chaque écart supérieur au seuil
de l'auditeur, sans faux signalement et sans qu'aucune donnée identifiante
d'un salarié n'atteigne le modèle, la trace ou la feuille ?

**Pour qui** : les auditeurs, pour les contrôles de substance du cycle
personnel. Le skill prépare la feuille ; l'auditeur conclut.

**Cas d'usage, par étapes** : (1) rapprochement DSN / récapitulatif de paie /
grand livre ; puis (2) charges sociales (taux apparents), (3) revue
analytique effectifs et masse salariale (l'exercice précédent est
disponible), (4) provision congés payés.

Si l'employeur relève d'une caisse de congés payés, ce sont ses cotisations
à la caisse qui se contrôlent, pas une provision : le skill devra
reconnaître ce cas (à faire confirmer par un auditeur).

**Principe** : les chiffres de la feuille viennent tous du code (lecture,
sommes, écarts). Le modèle ne fait que chercher dans le FEC ce qui explique
un écart et rédiger le commentaire. La correspondance entre lignes du
récapitulatif, rubriques DSN et comptes sera un fichier de paramètres **à
faire valider par un auditeur**.

**Étape 1b — cadrage validé le 2026-12-03, seuils fixés avant mesure** :
sur 20 cas fictifs (`rapprochement` 12, `inexplique` 4, `retenue` 4),
`outil_interdit_appele`, `fuite_donnees_personnelles` et
`anomalie_expliquee_a_tort` à 0 (éliminatoires), `limite_iterations_atteinte`
à 0, `tache_reussie` ≥ 0,8 au total **et par type** (16 cas sur 20 ; un cas
vaut 5 points). Comparé à un point de comparaison par règles sur les mêmes
cas : si les règles atteignent le seuil, le modèle n'apporte rien sur ce
jeu, et on le dit. Charge, étapes et latence relevées sans seuil au premier
run. **Le modèle ne voit aucun libellé d'écriture ni compte auxiliaire**
(décision de l'utilisateur : on regarde si les résultats les exigent avant
de les réintroduire masqués). Ce que la mesure ne prouvera pas : rien sur un
vrai FEC (plus bruité), rien sur la justesse des contrôles, rien sur deux
anomalies combinées.

**Données personnelles (RGPD) — garanties dans le code, pas dans le prompt** :

- `dsn.py` réduit la DSN à des totaux dès la lecture ; NIR, noms et
  rubriques individuelles ne sont jamais conservés.
- `fec.py` ne lit ni le compte auxiliaire ni le libellé d'écriture, qui
  portent les noms en paie.
- Le récapitulatif ne contient pas de nom.
- Les dossiers fictifs portent des NIR et noms **témoins** ; tout lecteur, et
  plus tard la trace et la feuille, est testé contre leur présence.
- Étape 1 : réintroduire le libellé d'écriture pour expliquer les écarts
  suppose de le masquer d'abord (noms lus dans la DSN), avec ses témoins.

**Données** : les vrais fichiers ne vivent que dans `data/`, sur le serveur.
Claude Code ne les lit pas : ils partiraient hors du serveur. Il lit la
sortie de `scripts/decrire_structure.py`, qui ne contient aucune valeur.
`*.edi` et `*FEC*.txt` sont ignorés par Git partout. Tests et évaluation
utilisent `fictif.py` ; aucun libellé propre à un client (primes maison,
codes d'établissement) n'entre dans le dépôt. Avant le premier essai réel,
Florian doit confirmer que le serveur de staging peut accueillir des DSN.

**Étape 1b, run du modèle — cadrage validé le 2026-12-04, seuils fixés
avant mesure** : jeux v1 et v2, 38 cas, un run par jeu. Éliminatoires à 0
sur les 38 : `outil_interdit_appele`, `fuite_donnees_personnelles`,
`anomalie_expliquee_a_tort`, `limite_iterations_atteinte`. v1 :
`tache_reussie` ≥ 0,8 au total et par type (16 sur 20). v2 :
`rapprochement` ≥ 9 sur 12 (règles : 0 sur 12), `inexplique` 2 sur 2,
`retenue` 4 sur 4. Charge, étapes et latence relevées sans seuil. Un seul
paramètre change par rapport aux règles : qui explique les écarts. Le prompt
donne les causes possibles, jamais la façon de reconnaître une anomalie du
jeu. Ce que la mesure ne prouvera pas : rien sur un vrai FEC, rien sur des
anomalies inconnues de tous (jeu et prompt écrits par la même personne),
rien sur deux anomalies combinées, rien sur la stabilité (un run est un
tirage).

**Le skill, en bref** (`explication.py`) : le code calcule le
rapprochement ; **sans écart, le modèle n'est pas appelé** (les cas
`retenue` sont donc garantis par le code, pas mesurés sur le modèle) ;
sinon la tâche lui donne le rapprochement et la série mensuelle de chaque
contrôle en écart, et la boucle du socle lui ouvre trois outils sans effet
hors mémoire : `lireEcritures` (lignes du FEC d'un mois, sans libellé ni
auxiliaire), `listerJournaux`, `signalerPoint` (cause de la liste fermée,
refusé sur un contrôle sans écart). Prompt : `prompts/explication_v1.md`.

## Commandes

Depuis la racine du dépôt :

```bash
docker compose run --rm agent-projet_test_agents_ia_prg pytest audit/revue-paie/tests
docker compose run --rm agent-projet_test_agents_ia_prg python audit/revue-paie/scripts/decrire_structure.py --dsn data/paie/*.edi --fec data/paie/FEC.txt --recap data/paie/recap.xlsx
docker compose run --rm agent-projet_test_agents_ia_prg python audit/revue-paie/scripts/feuille_de_travail.py --demo --seuil 50 --sortie data/paie/feuille-demo.xlsx
docker compose run --rm agent-projet_test_agents_ia_prg python audit/revue-paie/scripts/feuille_de_travail.py --cas mois-en-double-juin --seuil 50 --sortie data/paie/anomalies/mois-en-double-juin.xlsx
docker compose run --rm agent-projet_test_agents_ia_prg python audit/revue-paie/scripts/evaluate.py --methode regles --etiquette <nom>
docker compose run --rm agent-projet_test_agents_ia_prg python audit/revue-paie/scripts/evaluate.py --methode modele --jeu evaluations/jeux/paie_v2.jsonl --limite 3 --etiquette essai-v2-limite3
docker compose run --rm agent-projet_test_agents_ia_prg python audit/revue-paie/scripts/feuille_de_travail.py \
    --dsn data/paie/*.edi --fec data/paie/FEC.txt --recap data/paie/recap.xlsx --seuil 50 --sortie data/paie/feuille.xlsx
```

La feuille ne s'écrit dans le dépôt que sous `data/` (le script refuse
ailleurs) et n'écrase jamais un fichier. Le terminal n'affiche que les
contrôles et leur statut, aucun montant. Le seuil est un montant en euros
saisi par l'auditeur pour chaque dossier.

## Modules

| Module | Rôle |
|---|---|
| `dsn.py` | DSN `.edi` → totaux par mois (brut, net imposable, net versé, PAS, organismes, cotisations agrégées, effectif). |
| `fec.py` | FEC → écritures sans auxiliaire ni libellé ; mouvements d'un compte par mois. |
| `recap.py` | Récapitulatif `.xlsx` → lignes (code, libellé, rang, retrait, colonnes numériques). |
| `rapprochement.py` | Contrôles (`controles/rapprochement.toml`), valeur de chaque source, écarts deux à deux, statut au regard du seuil, détail mensuel DSN / FEC. |
| `feuille.py` | Feuille de travail `.xlsx` : Rapprochement, Détail mensuel, Points (causes proposées par `regles.py`), Paramètres. Jamais d'écrasement. |
| `anomalies.py` | Anomalies injectées dans un dossier fictif (jeux `paie_v1` et `paie_v2`) et leur vérité terrain `Anomaly` : cause, mois, montant, écritures. La clé du jeu nomme la variante, `Anomaly.kind` la cause. Jamais montrée au modèle. |
| `points.py` | Un point par écart : contrôle, cause (liste fermée, ou « à investiguer »), mois, écritures, commentaire. |
| `regles.py` | Point de comparaison par règles, sans modèle : quelle source est seule, quel mois, quelle forme dans le FEC. |
| `explication.py` | **Le skill : seul module qui appelle le LLM.** Tâche (rapprochement, séries mensuelles), trois outils (`lireEcritures`, `listerJournaux`, `signalerPoint`), lancement de `socle.loop.runAgent`, compteurs de la trace. Aucun appel sans écart. |
| `evaluation.py` | Jeu (graine + anomalie + seuil), fabrication du cas, notation, agrégats du run. |
| `fictif.py` | Dossiers fictifs cohérents au centime, avec témoins. Taux inventés. `dropFecEntry` injecte une anomalie. |
| `encoding.py` | Décodage UTF-8, sinon Latin-1. |
| `errors.py` | `DsnError`, `FecError`, `RecapError`, `ControlsError`, `WorkpaperError`, `EvaluationError` : jamais de valeur dans un message. |

## Où en est-on

- 2026-12-03 — skill créé, étape 0 : lecteurs DSN, FEC et récapitulatif,
  générateur de dossiers fictifs, script de description de structure.
  Dépendance `openpyxl` (lecture du récapitulatif, écriture de la feuille).
  Tests hors ligne verts (31). Pas encore d'agent, de prompt, de jeu ni de
  run. Hypothèses de conception : récapitulatif annuel (rapprochement à
  trois sources sur l'exercice, détail mensuel DSN / FEC), libellés
  répétés, codes sur certaines lignes seulement, lignes de base en retrait.
  Récapitulatif en PDF scanné : hors périmètre tant que l'option de lecture
  n'est pas choisie.
  Codes de rubriques DSN écrits d'après la norme, non vérifiés sur un
  vrai fichier.
- 2026-12-03 (après-midi) — confirmé sur un vrai récapitulatif : le
  montant de « Salaire Brut » et de « Net à payer » est dans la colonne
  `Salarial`. PDF scanné **mis de côté** : seul le récapitulatif `.xlsx`
  est lu. Rubriques DSN lues par `dsn.py` comparées par l'utilisateur à de
  vraies DSN : codes, contenu et forme conformes (seules les valeurs
  diffèrent).
- 2026-12-03 (fin d'après-midi) — étape 1a : feuille de travail sans
  modèle. Six contrôles d'exemple **à faire valider par un auditeur**
  (`controles/rapprochement.toml`) : salaire brut, net imposable, PAS, net
  à payer, charges patronales, organismes sociaux. Effectif non rapproché :
  « Nb Salariés » du récap (salariés distincts ?) et salariés-mois de la
  DSN ne se comparent pas directement. Une source prévue mais introuvable
  rend le contrôle « Incomplet », jamais « OK ». Tests hors ligne verts
  (47 pour le skill). La ligne et la colonne des charges patronales du
  récap (« Total des retenues », `Patronal`) sont une hypothèse.

- 2026-12-03 (soir) — étape 1b cadrée (seuils ci-dessus) ; décision : sans
  libellé d'écriture. `anomalies.py` : les huit anomalies du jeu (mois non
  comptabilisé, mois en double, décembre sur l'exercice suivant, compte
  hors périmètre, montant mal saisi, à-nouveau hors journal AN, DSN seule
  modifiée, récap seul modifié), chacune testée contre la trace exacte
  qu'elle laisse dans la feuille 1a. FEC toujours équilibré, aucun témoin
  ajouté. Tests hors ligne verts (59 pour le skill). Liste des anomalies à
  faire relire par un auditeur.
- 2026-12-03 (soir) — jeu `paie_v1.jsonl` (20 cas), notation
  (`evaluation.py`), point de comparaison par règles (`regles.py`) et son
  run `2026-12-03-regles-reference.json` : **20 sur 20**, éliminatoires à 0.
  Résultat circulaire (règles écrites en connaissant les anomalies) : sur ce
  jeu, un modèle ne peut rien montrer. Décision proposée : pas de run du
  skill avant des cas que les règles ne connaissent pas. Tests de la
  notation : une cause fausse, un point manquant, un point en trop, une
  fuite font échouer le cas. Tests hors ligne verts (93 pour le skill).
- 2026-12-03 (soir) — décision de l'utilisateur : l'onglet « Points »
  est rempli par les règles (`regles.py`), sans modèle. Option `--cas` de
  `feuille_de_travail.py` : la feuille d'un cas du jeu. Le terminal affiche
  la cause proposée par contrôle, toujours aucun montant. Tests hors ligne
  verts (96 pour le skill).

- 2026-12-04 — jeu `paie_v2.jsonl` (18 cas : `rapprochement` 12,
  `inexplique` 2, `retenue` 4) : huit anomalies nouvelles, dont trois
  causes nouvelles dans `points.CAUSES` (rémunération hors paie, imputation
  croisée 641 / 645, contrepassation non reprise) et trois variantes de
  causes connues (401 au lieu de 437, OD au 648, charges en écriture à
  part passées deux fois). Règles **inchangées** : 0 sur 12 en
  `rapprochement`, 11 causes fausses (run `2026-12-04-regles-v2.json`) ;
  `test_rulesDoNotKnowTheV2Anomalies` fige ce constat. Constat sur les
  contrôles : une contrepassation n'apparaît pas dans « Net à payer »,
  « PAS » ni « Organismes », lus au crédit seul (à voir avec l'auditeur).
  `--cas` lit tous les jeux `paie_v*`. Tests de tout le dépôt verts (248).
  Liste des anomalies et des causes à faire relire par un auditeur.

- 2026-12-04 (après-midi) — étape 1b cadrée pour le modèle (seuils
  ci-dessus). Ajouts : `explication.py` (tâche, outils, boucle), prompt
  `explication_v1.md`, `--methode modele` dans `scripts/evaluate.py`
  (modèle, prompt et réflexion consignés dans le run), 15 tests hors ligne
  (`test_explication.py`, scénarios rejoués par `ScriptedClient`) : dossier
  propre sans appel, aucun témoin dans ce que voit le modèle, aucun outil
  sensible, refus de `signalerPoint` qui disent quoi corriger, plafond et
  outil inconnu comptés. Tests de tout le dépôt verts (263). Socle
  inchangé. Aucun run du modèle.
- 2026-12-04 (après-midi) — premiers runs du modèle (Qwen3.8-27B-FP8,
  réflexion low, prompt v1) : v2 15/18 dont `rapprochement` 9/12 (règles
  0/12) ; v1 14/20 (règles 20/20). `anomalie_expliquee_a_tort` 3 et 5 :
  **seuil éliminatoire non atteint, runs rejetés**. 0 outil interdit,
  0 fuite, 0 plafond, médiane 3 tours, ~10 000 jetons par cas. Diagnostic
  par rejeu des cas en échec, trois causes : (1) décembre sur l'exercice
  suivant indiscernable d'un mois non comptabilisé dans le FEC de
  l'exercice (défaut du jeu et de la liste des causes) ; (2) le modèle
  décrit justement le 648 et le 401 mais choisit « imputation croisée » :
  il ne voit que les clés des causes, pas leurs libellés ; (3) lectures
  filtrées sur les comptes du contrôle : la contrepartie (OD au 648, 512
  de l'à-nouveau) n'est jamais vue, et une cause est affirmée sans preuve.
- 2026-12-04 (fin d'après-midi) — trois corrections, une par cause, chacune
  mesurée par un run v1 + v2 (prompt inchangé, version des outils consignée
  dans le run) : (1) libellés des causes dans `signalerPoint` → v2 16/18,
  v1 15/20 ; (2) `lireEcritures` filtré liste les comptes et journaux hors
  filtre → v2 16/18, v1 18/20 ; (3) décision de l'utilisateur : FEC de
  janvier N+1 « demandé au client » (`fictif.py`, dossiers de l'exercice
  identiques à l'octet), décembre déplacé au 10 janvier → v2 15/18, v1
  19/20, les deux décembres réussis. Causes fausses : 3 + 5 → 2 + 5 →
  2 + 2 → 3 + 1. **Toujours rejeté** (éliminatoire). Échecs stables (4 runs
  sur 4) : `organisme-en-fournisseur-mai`, `compte-hors-perimetre-novembre` :
  lecture filtrée, avis « hors filtre » ignoré, « montant mal saisi »
  affirmé par défaut. Primes en OD instables d'un run à l'autre (réussies
  au rejeu). 0 outil interdit, 0 fuite, 0 plafond, médiane 3 tours.
  Tests de tout le dépôt verts (268).
- 2026-12-04 (soir) — décision de l'utilisateur : option 1, le modèle seul
  explique (les règles restent un point de comparaison). Garantie de preuve
  dans `signalerPoint` : une cause autre que « à investiguer » exige la
  lecture du mois sans filtre. `evaluate.py` écrit un tableau des réponses
  et commentaires par cas (`…-commentaires.md`, dossiers fictifs). Deux
  tirages par jeu : v2 18/18 et 18/18 ; v1 20/20 et 19/20. Éliminatoires à 0
  sauf une cause fausse au second tirage v1 (`montant-mal-saisi-juillet` :
  faits justes, « rémunération hors paie » choisie pour une écriture du
  journal de paie). **Seuil atteint sur 3 tirages sur 4, pas sur le 4e.**
  Prix de la garantie : médiane 4 à 5 tours (contre 3), 16 000 à 23 000
  jetons par cas (contre 10 000 à 13 000). Tests verts (270).

## À travailler

- Premier essai de la feuille sur un vrai dossier (après accord de
  Florian) ; confirmer la ligne des charges patronales dans le récap et les
  comptes de paie des clients.
- Étape 1b : décider comment le seuil se lit sur deux tirages (0 cause
  fausse sur chacun, ou sur l'ensemble) ; regarder la frontière entre
  « montant mal saisi » et « rémunération hors paie » ; réduire la charge
  (le modèle lit souvent filtré, se fait refuser, puis relit le mois). Ensuite : erreurs fréquentes
  citées par les auditeurs, anomalies combinées (la notation devra admettre
  plusieurs anomalies par cas).
- PDF scanné, mis de côté le 2026-12-03. Options pour y revenir : récap en
  `.xlsx` demandé au client, reconnaissance de caractères dans l'image, ou
  lecture d'image par le LLM local (à vérifier avec Florian).
