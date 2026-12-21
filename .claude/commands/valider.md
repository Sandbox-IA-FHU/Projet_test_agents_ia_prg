---
description: Valider le brouillon d'un agent sur l'instance d'essai, sans appel au modèle (gratuit)
---

Agent concerné : $ARGUMENTS (l'`id`, dossier `apps/chatbot/agents/<id>/`).

À faire après **chaque** modification de `agent.json`, `prompt.md`,
`cas.json` ou d'un fichier de règles, avant tout essai.

1. Prends l'adresse du chatbot « depuis ton shell » dans
   `~/CHATBOT-APPEL-API.md`, section 1. Ne l'écris jamais dans le dépôt.
2. Construis le corps `{"agent": …, "prompt": …, "cas": […], "donnees": {…}}`
   (`donnees` seulement si `prive.donnees` lie des fichiers de règles), dans
   le dossier scratchpad de la session, jamais dans le dépôt.
3. `POST /v1/agents/valider`, avec l'en-tête `X-Altoneo-Client` du compte.
4. Rends : `valide`, `fiche.version`, `outils_controles`, `avertissements`,
   `erreur`. Un refus se corrige, il ne se contourne pas.
5. Ajoute une ligne au tableau « Validation » de
   `essais/<id>/RESULTATS.md`, avec la date et la version du chatbot
   (`GET /v1/etat`).
