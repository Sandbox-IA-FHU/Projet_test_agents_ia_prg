# Résultats d'essai — `revue-paie`

Essais du brouillon `apps/chatbot/agents/revue-paie/` sur l'instance d'essai
du chatbot (méthode : `~/GUIDE-AGENTS.md`, section 6). Chaque cas tourne au
moins 3 fois. On note la version du chatbot, la réussite par cas, la durée et
les jetons. Aucune donnée réelle ici.

## Validation du brouillon (`POST /v1/agents/valider`)

| Date | Version du chatbot | Valide | Version de l'agent | Avertissements |
|---|---|---|---|---|
| 2026-12-21 | 1.8.11 | oui (outils contrôlés) | `15f459fcf6a6` | aucun |
| 2026-12-21 | 1.8.11 | oui (outils contrôlés) | `1ef33ecd9cac` | aucun ; prompt : libellés du FEC permis (décision de Florian) |
| 2026-12-21 | 1.8.11 | oui (outils contrôlés) | `859e1b347e82` | aucun ; nom « Revue paie » |

## Essais

| Date | Version du chatbot | Cas | Tirage | Statut | Réussi | Durée (s) | Jetons entrée / sortie | Remarque |
|---|---|---|---|---|---|---|---|---|

## Constats

- 2026-12-21 : les fichiers de `cas/` ne sont pas encore générés. Aucun essai
  n'a tourné.

## Historique (ancienne méthode)

Avant le 21/12/2026, l'agent était un skill à moteur maison
(`audit/revue-paie/`, modèle appelé directement). Ses runs sont dans
`audit/revue-paie/evaluations/runs/`, et son journal dans
`audit/revue-paie/CLAUDE.md`. Meilleur résultat, sur 38 cas fictifs et avec
la garantie de preuve : v2 18/18 et 18/18, v1 20/20 et 19/20. Ces chiffres ne
se comparent pas aux essais ci-dessus, faits avec un autre moteur, d'autres
outils et un autre prompt.
