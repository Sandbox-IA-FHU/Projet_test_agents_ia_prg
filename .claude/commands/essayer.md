---
description: Faire tourner les cas d'un agent sur l'instance d'essai et noter les résultats
---

Agent et cas : $ARGUMENTS (l'`id`, et facultativement les `cle` des cas).

Méthode : `~/GUIDE-AGENTS.md` section 6 ; appels : `~/CHATBOT-APPEL-API.md`
sections 6 et 9.3.

Avant de lancer :
- `date` : le serveur s'éteint net à 17h30, le travail se pousse avant 17h20.
  Ne lance rien qui finirait après.
- `/valider` doit être passé sur la version actuelle du brouillon.
- Annonce la charge : nombre de cas × tirages (3 par défaut). Le modèle est
  partagé avec tous les collaborateurs.

Pour chaque cas et chaque tirage, **une requête à la fois** :
1. Dépose les fichiers de `cas/` sur le service des fichiers.
2. `POST /v1/chat` avec `agent_brouillon` (agent, prompt, donnees),
   `"stream": false` et un délai d'au moins 300 s.
3. Compare à `attendu` : statut, raison, sortie, `contient`,
   `ne_contient_pas`, `nombres`, puis le fichier produit (téléchargé dans le
   scratchpad) pour `fichier_contient`.
4. **Supprime tous les fichiers**, déposés et produits.

Erreurs : 429 `client_occupe`, attendre ; 429 `quota_recherche` ou 503,
s'arrêter et le dire ; 500 `sortie_manquante`, une seule relance. Jamais de
boucle.

Note chaque tirage dans `essais/<id>/RESULTATS.md` : date, `version_chatbot`,
cas, tirage, statut, réussite, durée, `jetons`. Puis un constat court,
traduit en nombre de cas (« 2 cas sur 4 »), sans conclure sur un seul
tirage. Aucune réponse ni fichier produit n'est commité.
