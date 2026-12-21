# Projet_test_agents_ia_prg — agents pour le chatbot d'IAltonéo

> **Statut** : brouillons d'agents, au format du chatbot
> **Mise à jour** : 2026-12-21
> **Objet** : concevoir des agents pour IAltonéo (fiche, prompt, description
> du besoin, cas d'essai fictifs) et les essayer sur l'instance d'essai du
> chatbot, avant leur remise au Créateur agents.

| Pôle | Agent | Ce qu'il fait | Où en est-il |
|---|---|---|---|
| Audit | [`revue-paie`](apps/chatbot/agents/revue-paie/) | Rapproche récapitulatif de paie, DSN et FEC dans une feuille de travail du cycle personnel | brouillon validé, cadrage avec Florian à faire, fichiers de cas à générer |

> **Ce dépôt est public.** Aucune donnée réelle, aucune clé, aucun nom de
> client, aucune adresse de serveur, nulle part : ni dans un fichier, ni
> dans un commit, ni dans un nom de branche.

---

## La méthode

Depuis décembre 2026, on n'écrit plus de moteur d'agent : un agent
d'IAltonéo est **un dossier au format exact du chatbot**. Le moteur, les
outils (PDF, Word, Excel, PowerPoint, FEC…), la recherche sourcée et la sortie
garantie sont ceux du chatbot. Le travail, c'est **comprendre le besoin
métier, cadrer, écrire le prompt et les cas, mesurer**, et d'abord écrire le
`BESOIN.md`.

```
demande métier → cadrage avec Florian → brouillon + BESOIN.md + cas fictifs (ce dépôt)
   → essais sur l'instance d'essai → remise au Créateur agents
   → BESOIN.md final, validé par Florian → Vérificateur agents (cas cachés)
   → intégration par le chatbot → mise en service (feu vert de Florian)
```

Les références sont dans le dossier personnel, sur le serveur :

| Mémo | Contenu |
|---|---|
| `~/GUIDE-AGENTS.md` | Circuit, format d'un agent, `BESOIN.md`, outils, méthode d'essai |
| `~/CHATBOT-APPEL-API.md` | Adresses, requêtes, fichiers, erreurs, validation et essai d'un brouillon |
| `~/ACCES-DU-COMPTE.md` | Ce que le compte peut et ne peut pas faire |
| `~/README.md` | Démarrer sur le serveur : horaires, GitHub, Docker |

## Arborescence

```
docs/demandes/<pôle>/<id>.md        la fiche de demande : qui, besoin, outil actuel, problème
docs/demandes/outils/<nom>.md       une demande d'outil pour l'app documents (si besoin)
apps/chatbot/agents/<id>/           l'agent, au même chemin qu'en production
  agent.json                        la fiche (publique + bloc « prive »)
  prompt.md                         les consignes de l'agent
  BESOIN.md                         la description du besoin, qui fait foi
  cas.json                          3 à 5 cas d'essai fictifs et leurs résultats attendus
  cas/                              les fichiers fictifs de ces cas
  regles.toml                       facultatif : règles liées à un outil
essais/<id>/RESULTATS.md            validations et essais, jamais dans le dossier de l'agent
apps/documents/moteur/metier/…      outil métier codé, seulement s'il est propre à un métier
```

Le dossier d'un agent ne contient **rien d'autre** que ces éléments : il est
copié tel quel à l'intégration. Jamais de `domaines.json` ni d'`ordre.json`.

### Code hérité de l'ancienne méthode

| Dossier | Ce que c'est |
|---|---|
| `socle/` | Ancien moteur d'agent maison (boucle, client du LLM, outils). Plus utilisé pour un nouvel agent. |
| `audit/revue-paie/` | Ancien skill de revue de paie sur ce moteur : lecteurs DSN, FEC et récapitulatif, générateur de dossiers fictifs, 38 cas mesurés. Sert à générer les fichiers de `cas/` et de référence pour le `BESOIN.md`. Son `CLAUDE.md` garde le journal. |

Ce code reste testé (`pytest`, `ruff`) tant qu'il est dans le dépôt. Le
modèle brut qu'il appelait n'est plus joignable : ses scripts d'évaluation ne
tournent plus.

---

## Travailler

1. **Fiche de demande** dans `docs/demandes/<pôle>/<id>.md`, puis cadrage avec
   Florian. Rien ne se construit sans son feu vert.
2. **Brouillon** dans `apps/chatbot/agents/<id>/`, avec `BESOIN.md` et 3 à 5
   cas fictifs, dont un hors sujet.
3. **Validation** (gratuite, sans le modèle) à chaque modification : `/valider`.
4. **Essais**, chaque cas 3 fois, une requête à la fois : `/essayer`. Résultats
   dans `essais/<id>/RESULTATS.md`, avec la version du chatbot.
5. **Remise** à Florian.

Le serveur de staging s'éteint **net à 17h30**, du lundi au vendredi :
pousser avant **17h20**.

### Branches

| Branche | Rôle |
|---|---|
| `agent/<nom>` | branche de travail d'un agent |
| `staging` | intégration ; ni force-push, ni suppression |
| `main` | version validée : PR `staging` → `main`, approuvée et fusionnée par Florian (merge commit) |

### Le code hérité, en conteneur

```bash
docker compose run --rm agent-projet_test_agents_ia_prg pytest
docker compose run --rm agent-projet_test_agents_ia_prg ruff check .
docker compose run --rm agent-projet_test_agents_ia_prg ruff format --check .
```

Après un changement de `pyproject.toml` :
`docker compose run --rm agent-projet_test_agents_ia_prg uv lock`, puis
`docker compose build`. Jamais de GPU, jamais de port exposé.

---

## Travailler avec Claude Code ici

| Commande | Ce qu'elle fait |
|---|---|
| `/besoin <id>` | Écrit ou relit le `BESOIN.md` au plan des agents officiels |
| `/valider <id>` | Valide le brouillon sur l'instance d'essai (gratuit) et le note |
| `/essayer <id>` | Fait tourner les cas, note les résultats, supprime les fichiers |

Sous-agent : `verificateur-donnees`, avant chaque commit.
