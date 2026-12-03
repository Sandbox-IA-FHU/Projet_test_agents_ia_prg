# Audit

Domaine des skills d'audit.

| Skill | Ce qu'il fait | Où en est-il |
|---|---|---|
| [`revue-paie`](revue-paie/) | Rapproche DSN, récapitulatif de paie et FEC pour la feuille de travail du cycle personnel | étape 1a, voir son `CLAUDE.md` |

Chaque skill d'audit est un dossier autonome, `audit/<nom-du-skill>/`, sur le
modèle de `droit-des-affaires/relecture-actes/` : code, prompts, jeux
d'évaluation, runs, tests, scripts, `README.md` et `CLAUDE.md`. Il ne dépend
que de `socle/`, jamais d'un autre skill, pour que Florian puisse le
récupérer seul.

Recette complète (workspace `uv`, `Dockerfile`, tests) : README racine,
« Ajouter un skill ». Avant d'écrire du code : `/cadrer` (question, mesure,
seuil).

Avant de créer un jeu d'évaluation dans un autre format que `.jsonl` (CSV,
par exemple) : le contrôle « données » de la CI de l'organisation n'admet ces
fichiers qu'à la racine, dans `evaluations/jeux/`. À voir avec Florian.
