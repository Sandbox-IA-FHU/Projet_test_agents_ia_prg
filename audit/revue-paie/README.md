# Revue de paie — skill d'audit du cycle personnel

> **Ancienne méthode, plus développée (2026-12-21).** L'agent se construit
> désormais au format du chatbot : `apps/chatbot/agents/revue-paie/` (voir son
> `BESOIN.md`). Ce dossier reste comme générateur de cas fictifs et comme
> référence ; son moteur maison et ses appels au modèle ont été retirés le
> 2026-12-21.

Prépare, pour l'auditeur, la feuille de travail du cycle personnel : les
valeurs de la **DSN**, du **récapitulatif de paie et de charges sociales** et
du **FEC** côte à côte, les écarts, et pour chaque écart significatif une
explication trouvée dans les écritures ou un point à investiguer.

> **Statut** : la feuille de travail est produite par le code, sans
> modèle ; la cause de chaque écart est proposée par des règles
> (`regles.py`). Un modèle n'interviendra que sur ce que les règles ne
> savent pas expliquer. Voir `CLAUDE.md`.

## Produire la feuille de travail

```bash
docker compose run --rm agent-projet_test_agents_ia_prg \
    python audit/revue-paie/scripts/feuille_de_travail.py \
    --dsn data/paie/*.edi --fec data/paie/FEC.txt --recap data/paie/recap.xlsx \
    --seuil 50 --sortie data/paie/feuille.xlsx
```

`--demo` à la place des trois sources produit la feuille d'un dossier
fictif ; `--cas <cas_id>`, celle d'un cas du jeu d'évaluation, anomalie
injectée. Onglets : **Rapprochement** (récap / DSN / FEC, écarts, statut),
**Détail mensuel** (DSN contre FEC), **Points** (un par écart : cause
proposée par les règles, ou « à investiguer »), **Paramètres**. Les contrôles sont dans `controles/rapprochement.toml`
(exemples à faire valider par un auditeur).

## Ce que le skill lit

| Source | Format | Ce qui en est gardé |
|---|---|---|
| DSN mensuelles | `.edi` | Totaux du mois : brut, net imposable, net versé, PAS, versements par organisme, cotisations agrégées, effectif |
| Récapitulatif annuel | `.xlsx` | Chaque ligne : code, libellé, colonnes numériques |
| FEC | `.txt` | Journal, date, compte général, débit, crédit |

Aucun NIR, aucun nom, aucun compte auxiliaire ni libellé d'écriture n'est
conservé : la minimisation est faite par les lecteurs, et testée.

## Vrais fichiers

Ils restent dans `data/`, sur le serveur, et ne sont jamais commités. Pour
transmettre leur structure sans leurs valeurs :

```bash
docker compose run --rm agent-projet_test_agents_ia_prg \
    python audit/revue-paie/scripts/decrire_structure.py \
    --dsn data/paie/*.edi --fec data/paie/FEC.txt --recap data/paie/recap.xlsx
```

Relire la sortie avant de la transmettre.
