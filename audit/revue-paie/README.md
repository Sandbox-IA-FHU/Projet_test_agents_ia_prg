# Revue de paie — skill d'audit du cycle personnel

Prépare, pour l'auditeur, la feuille de travail du cycle personnel : les
valeurs de la **DSN**, du **récapitulatif de paie et de charges sociales** et
du **FEC** côte à côte, les écarts, et pour chaque écart significatif une
explication trouvée dans les écritures ou un point à investiguer.

> **Statut** : étape 0 — lecture des trois sources et dossiers fictifs.
> Pas encore d'agent ni de feuille de travail. Voir `CLAUDE.md`.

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
