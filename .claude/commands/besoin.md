---
description: Écrire ou relire le BESOIN.md d'un agent, au plan exact des agents officiels
---

Agent concerné : $ARGUMENTS (l'`id`, dossier `apps/chatbot/agents/<id>/`).

Le `BESOIN.md` est la pièce maîtresse du circuit : le Créateur agents en part
pour le `BESOIN.md` final, et le Vérificateur agents en tire **ses propres cas,
cachés**. C'est la description du besoin qui fait foi, pas nos cas d'essai.

1. Lis `~/GUIDE-AGENTS.md` (section 1, « BESOIN.md »), la fiche de demande
   `docs/demandes/<pôle>/<id>.md`, puis `agent.json`, `prompt.md` et
   `cas.json` de l'agent s'ils existent.
2. Écris ou corrige le fichier, **titres exacts et dans cet ordre** : `# BESOIN — <Nom> (`<id>`)`,
   `## But`, `## Domaines métier`, `## Entrées`, `## Sortie`,
   `## Recherche web`, `## Charte`, `## Doit faire`,
   `## Doit refuser ou demander`, `## Exemples de réussite`.
3. Relis-le comme le Vérificateur :
   - chaque règle de « Doit faire » est-elle vérifiable sur un cas ?
   - les entrées, la sortie et le refus sont-ils assez précis pour qu'il
     écrive un cas sans te demander ?
   - le `perimetre` de `agent.json` et le prompt disent-ils la même chose ?
4. Marque « **À trancher** » ce qui attend une décision de Florian, sans
   l'inventer.

Aucune donnée réelle : exemples inventés, nom de société fictif. Rends la
liste des points « À trancher » à la fin.
