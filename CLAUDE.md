# Agents pour le chatbot d'IAltonéo — consignes Claude Code

Les règles communes de l'organisation (`CLAUDE.md` du dépôt `.github`)
s'appliquent : français, aucune donnée réelle, aucune clé, aucun nom de
client, chiffres datés. Ce fichier les complète pour ce dépôt.

**Ce dépôt est public.** Tout ce que tu écris dans un fichier, un commit, une
branche ou une PR est lisible par n'importe qui, pour toujours. Aucune donnée
réelle, aucune clé, aucun nom de client, aucune adresse ni nom de serveur
(les adresses du chatbot restent dans `~/CHATBOT-APPEL-API.md`).

## La méthode : le BESOIN.md d'abord, pas le code

On ne construit plus de moteur d'agent. Un agent est un dossier au format du
chatbot (`apps/chatbot/agents/<id>/` : `agent.json`, `prompt.md`,
`BESOIN.md`, `cas.json`, `cas/`, `regles.toml` facultatif), essayé sur
l'instance d'essai, puis remis à Florian. **Le `BESOIN.md` fait foi** : le
Vérificateur agents en tire ses propres cas, que nous ne voyons pas.

Références, à lire avant de travailler sur un agent (dossier personnel) :
`~/GUIDE-AGENTS.md` (format, circuit, outils, méthode d'essai),
`~/CHATBOT-APPEL-API.md` (appels), `~/ACCES-DU-COMPTE.md` (droits du compte).
En cas d'écart entre ce fichier et ces mémos, les mémos l'emportent.

Ce qu'on attend d'une session :

- **Cadrer avant d'écrire** : la fiche `docs/demandes/<pôle>/<id>.md`, puis
  le feu vert de Florian. Vérifier qu'aucun agent officiel (`/v1/agents`) ne
  fait déjà la tâche, et que les outils existent (`/v1/outils`).
- **Une décision métier ou de cadrage ne s'invente pas** : elle s'écrit
  « À trancher » dans le `BESOIN.md`.
- **Une règle métier va dans un fichier de règles lié à un outil**, pas dans
  le prompt, quand un outil sait l'appliquer : le modèle ne peut alors ni la
  voir ni la changer. Une garantie qui repose sur une phrase de prompt n'en
  est pas une.
- **Valider à chaque modification** (`/valider`, gratuit), avant tout essai.
- **Essayer sobrement** (`/essayer`) : une requête à la fois, chaque cas
  3 fois, pas de boucle, 150 recherches par jour. Annoncer la charge avant de
  lancer. Supprimer tous les fichiers déposés et produits.
- **Noter** dans `essais/<id>/RESULTATS.md` : date, `version_chatbot`,
  réussite par cas, durée, `jetons`. Traduire un écart en nombre de cas, ne
  pas conclure sur un tirage.
- **Ne jamais inventer un chiffre** : ce qui n'est pas mesuré dans la session
  se dit comme tel.

## Ce qu'on ne fait pas

- Pas d'appel au modèle brut, pas de moteur d'agent maison. Un outil codé
  seulement s'il est propre à un métier, au chemin
  `apps/documents/moteur/metier/<domaine>/<outil>/` (`SPEC.md`, tests 100 %
  fictifs, Python pur, sans réseau ni sous-processus, aucune dépendance sans
  l'accord de Florian). Sinon, une demande d'outil
  (`docs/demandes/outils/<nom>.md`).
- Dans le dossier d'un agent : rien d'autre que ses éléments ; jamais de
  `domaines.json`, d'`ordre.json`, de version ni d'empreinte écrites à la
  main.
- Pas d'interface web, jamais de GPU, pas de commit dans le dépôt de
  production.
- Pas de donnée réelle sans l'accord écrit de Florian, au cas par cas,
  **hors du dépôt** (jamais commitée ; `data/` est ignoré par Git), effacée
  après l'essai. Les fichiers d'essai du dépôt sont **fictifs** : générateur
  et cas fictifs validés par Florian le 2026-12-21. Claude Code
  ne lit pas les fichiers de `data/`.

## Horaires du serveur de staging

Le serveur est allumé **du lundi au vendredi, de 8h30 à 17h30**, et
s'éteint **net chaque soir à 17h30** et tout le week-end. Une commande en
cours est tuée, et ce qui n'est pas poussé reste bloqué jusqu'au lendemain
(jusqu'au lundi le vendredi).

Avant toute tâche longue (build, tests, série d'essais) : lancer `date`,
estimer la durée haute **commit et push compris**, et ne rien lancer qui
finirait après **17h20**. Si la fin estimée tombe entre 17h00 et 17h20, le
dire et demander. Commiter et pousser ce qui est stable avant de s'arrêter.

## Git

- Branche de travail de l'agent : `agent/<nom>` (revue de paie :
  `agent/skill_revue_paie`). Vérifier la branche avant chaque commit.
- `staging` : ni force-push, ni suppression. `main` : PR `staging` → `main`
  seulement, approuvée et fusionnée par Florian, en merge commit. Ne jamais
  fusionner soi-même.
- Commits en français, à l'impératif, sans préfixe. Passer
  `verificateur-donnees` avant chaque commit.

## Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `docs/demandes/` | Fiches de demande d'agent (`<pôle>/<id>.md`) et d'outil (`outils/<nom>.md`) |
| `apps/chatbot/agents/<id>/` | Les brouillons d'agents, au chemin de production |
| `essais/<id>/` | `RESULTATS.md` : validations et essais |
| `audit/revue-paie/` | Code hérité de l'ancienne méthode (lecteurs, générateur de dossiers fictifs, règles), gardé en référence ; voir plus bas |

### Agents en cours

| Agent | Où en est-il | À lire |
|---|---|---|
| `revue-paie` | Brouillon validé le 2026-12-23 (version `fdd5b49bec47`, chatbot 1.10.13) : 01 2 sur 3, 02, 03 et 04 3 sur 3 (`essais/revue-paie/RESULTATS.md`) ; totaux FEC calculés par Excel depuis l'onglet « Comptes FEC ». Ouvert : ligne des organismes parfois omise, Statut parfois vide, écart d'une ligne « Incomplet », organismes comparés au récapitulatif (« À trancher » dans le `BESOIN.md`), limite d'outils basse et inconnue. Cadrage du 2026-12-21 (Florian) : agent « Revue paie », domaine `audit` ; lecteur DSN gardé comme outil métier `audit_dsn_lire` (code à déplacer, format `.edi` à faire accepter), 10 fichiers par message, noms du FEC non masqués (cloud privé). | `apps/chatbot/agents/revue-paie/BESOIN.md`, `audit/revue-paie/CLAUDE.md` (journal de l'ancienne méthode) |

### Fichiers fictifs des cas

Les fichiers de `apps/chatbot/agents/<id>/cas/` sont inventés et versionnés
(exception dans `.gitignore`). Un FEC fictif se nomme `*.fec.txt` : la
règle `*FEC*.txt` reste là pour arrêter un vrai FEC. Pour la paie, ils se
génèrent avec `audit/revue-paie/src/revue_paie/fictif.py` et `anomalies.py`.
Un nom qui ressemble à un vrai client se remplace.

## Le code hérité

`audit/revue-paie/` vient de l'ancienne méthode. La partie qui appelait le
modèle brut (`explication.py`, son prompt, `evaluate.py`) a été retirée le
2026-12-21 : elle reste dans l'historique Git.

**`socle/` et `droit-des-affaires/relecture-actes/` sont conservés** (remis
le 2026-12-22, commit `efc69b2`) : preuve du travail de l'ancienne méthode, à
garder jusque dans `main` (demande de Florian). On n'y touche pas.

**Tout appel au modèle passe désormais par l'API du
chatbot.** Ce qui reste n'appelle aucun modèle, et sert :

- comme **générateur de dossiers fictifs** (`fictif.py`, `anomalies.py`)
  pour les `cas/` ;
- comme **source métier** du `BESOIN.md` (contrôles
  `controles/rapprochement.toml`, causes d'écart `points.py`, journal et
  décisions dans `audit/revue-paie/CLAUDE.md`) ;
- comme **lecteur DSN** (`dsn.py`), gardé avec l'accord de Florian
  (2026-12-21) : code propre à un agent métier, futur outil
  `apps/documents/moteur/metier/…`.

Tant qu'il est dans le dépôt, ses tests et le lint restent verts (CI) :

```bash
docker compose run --rm agent-projet_test_agents_ia_prg pytest
docker compose run --rm agent-projet_test_agents_ia_prg ruff check .
docker compose run --rm agent-projet_test_agents_ia_prg ruff format --check .
```

Les conventions d'écriture Python sont dans
[CONVENTIONS-PYTHON.md](CONVENTIONS-PYTHON.md).

## Où en est-on

- 2026-12-24 (fin d'après-midi) — passage 8 (`f530e838c15a`, cas 08, 10,
  11 × 3) : signe de chaque cause dans la liste (à faire relire par un
  auditeur, `BESOIN.md`), prompt ramené à 8 178 caractères. Aucune cause
  fausse sur 9 (cas 10 : cause 7 trois fois, contre une cause fausse au
  passage 7) ; 08 et 11 toujours « à investiguer » sans DSN. Détail dans
  `essais/revue-paie/RESULTATS.md`.
- 2026-12-24 (après-midi) — passage 7 (`ab44db26883a`, 12 cas × 3) :
  20 sur 36. Causes 1 et 2 : 6 sur 6 ; 3, 6, 7, 9 : 2 sur 3 (une cause
  fausse au cas 10) ; 4, 5, 8 : 0 sur 3, « à investiguer » faute de
  référence mensuelle sans DSN. `limite_outils` 11 fois sur 30. Détail dans
  `essais/revue-paie/RESULTATS.md`.
- 2026-12-24 (midi) — 8 cas ajoutés (05 à 12), un par cause 2 à 9 de la
  liste fermée, jusque-là jamais essayées ; dossiers Gamma à Kappa générés
  par `generer_cas.py` (graines 3 à 10), vérité terrain relevée par le
  rapprochement de l'ancienne méthode. Prompt : FEC de l'exercice suivant
  (cas 06). Validé `6f4a4ce870f6` (prompt de 9 447 caractères), aucun essai.
- 2026-12-24 — outil métier `audit_dsn_lire` écrit
  (`apps/documents/moteur/metier/audit/audit_dsn_lire/`, `SPEC.md`, 12 tests
  fictifs), repris de `dsn.py` ; refuse un fichier qui déclare plusieurs mois.
  Essayé en local sur les DSN fictives des cas : égal au récapitulatif au
  centime. Prompt complété pour la DSN (onglet « DSN », écarts deux à deux,
  sans DSN lue : contrôles à une source « Incomplet ») ; validé
  `4068e7ff5e94` (avertissement : prompt de 8 845 caractères), aucun essai.
  `agent.json` inchangé tant que l'outil n'est pas intégré. Tests verts (160).
- 2026-12-23 (fin de matinée) — 03 et 04 réussis 3 sur 3 sur
  `abf0a0fed164`. Chiffre faux : il venait de l'addition des sous-comptes
  par le modèle. Un `fec_lire` par contrôle dépasse la limite d'outils
  (`6ea859c97c42`, abandonné) ; retenu : sous-comptes recopiés dans un
  onglet « Comptes FEC », recopie contrôlée par l'outil, somme par Excel
  (`fdd5b49bec47` : 01 2 sur 3, 02, 03 et 04 3 sur 3). Cas 01 et 02 :
  totaux FEC vérifiés dans le classeur.
- 2026-12-23 — cas 02 : un tirage de diagnostic avec `exposer_reflexion`
  ne montre rien (réponse en erreur : ni réflexion, ni `controle`). Étape 5
  allégée d'après le comptage des appels : deux lectures pour tous les
  points, pas deux par point. Écart en formule `=[Récapitulatif]-[FEC]`,
  montant introuvable en case vide. Cas 01 vérifié dans le classeur (ligne
  « Aucun écart au-dessus du seuil » et montants), plus par
  `ne_contient_pas`. Version `abf0a0fed164` : 01 et 02 réussis 3 sur 3
  (chatbot 1.10.13).
- 2026-12-22 — fichiers fictifs des cas générés
  (`audit/revue-paie/scripts/generer_cas.py`) ; le générateur écrit
  désormais `0,00` du côté sans montant d'une ligne de FEC (une case vide
  rendait la ligne illisible pour l'outil FEC du chatbot). Prompt : un seul
  `fec_lire` pour les totaux de l'année (`e17fe7908d72`). Cas 04 : vraie
  demande hors sujet. Trois passages d'essai sur le chatbot 1.10.8 : 03 et
  04 réussis 3 sur 3, 01 juste sur le fond 2 sur 3, 02 0 sur 3
  (`limite_outils`). Détail dans `essais/revue-paie/RESULTATS.md`.
- 2026-12-22 — `socle/` et `droit-des-affaires/relecture-actes/` remis sur
  la branche (commit `efc69b2`), à garder dans `main`.
- 2026-12-21 — agent nommé « Revue paie », domaine `audit` seul ; le
  lecteur DSN devient l'outil métier `audit_dsn_lire` de l'agent.
- 2026-12-21 — décisions de Florian : générateur et cas fictifs gardés
  dans le dépôt, fichiers réels hors du dépôt ; lecteur DSN gardé (futur
  outil métier) ; noms du FEC non masqués (cloud privé). `BESOIN.md`, prompt
  et fiche de demande mis à jour.
- 2026-12-21 — `socle/` retiré (moteur maison interdit), avec
  `explication.py`, son test, son prompt `explication_v1.md` et
  `scripts/evaluate.py` ; `conftest.py` racine retiré (ne servait qu'au
  socle). Variables du modèle brut retirées de `compose.yaml` et
  `.env.example`, remplacées par celles du chatbot. Limite de 10 fichiers par
  message gardée (décision de l'utilisateur). Tests verts (148).
- 2026-12-21 — dépôt adapté à la méthode du chatbot : `docs/demandes/`,
  `apps/chatbot/agents/revue-paie/` (fiche, prompt, `BESOIN.md`, 4 cas),
  `essais/revue-paie/`. Brouillon validé par `/v1/agents/valider` (chatbot
  1.8.11), aucun essai. `droit-des-affaires/relecture-actes/` retiré (dans
  l'historique), ainsi que les commandes `/cadrer`, `/prompt`, `/outil`,
  `/evaluer`, `/avant-pr` et le sous-agent `relecteur-resultats`, remplacés
  par `/besoin`, `/valider`, `/essayer`. `socle/` et `audit/revue-paie/`
  gardés en référence. Tests verts (220).
- 2026-12-04 — dernier état de l'ancienne méthode : voir le journal de
  `audit/revue-paie/CLAUDE.md`.

## Commandes et sous-agents

| | |
|---|---|
| `/besoin <id>` | Écrire ou relire le `BESOIN.md` d'un agent |
| `/valider <id>` | Valider le brouillon (gratuit) et le noter |
| `/essayer <id>` | Faire tourner les cas, noter, supprimer les fichiers |
| `verificateur-donnees` | Le diff contient-il donnée, clé ou nom de client ? |
