# Audit — code hérité de l'ancienne méthode

Ce dossier contient l'ancien skill de revue de paie, construit sur le moteur
maison `socle/`. **Il n'est plus développé** : l'agent se construit
désormais au format du chatbot, dans `apps/chatbot/agents/revue-paie/`
(voir son `BESOIN.md`).

| Dossier | Ce qui sert encore |
|---|---|
| [`revue-paie`](revue-paie/) | Générateur de dossiers fictifs (`fictif.py`, `anomalies.py`) pour les fichiers de `cas/` ; contrôles, causes d'écart et journal (`CLAUDE.md`) comme source du `BESOIN.md` ; lecteur DSN (`dsn.py`), base possible d'un outil métier si Florian le décide |
