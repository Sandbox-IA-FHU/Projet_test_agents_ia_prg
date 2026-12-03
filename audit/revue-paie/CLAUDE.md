# Skill de revue de paie (audit, cycle personnel) — consignes Claude Code

Ce fichier complète le `CLAUDE.md` racine, qui s'applique ici en entier
(horaires du serveur, Git, invariants du socle, charge, diagnostic, lecture
d'un run). Il ne contient que ce qui est propre à ce skill. Tous les chemins
ci-dessous sont relatifs à ce dossier, sauf mention contraire.

Ce dossier est **autonome** : Florian peut le récupérer seul, avec `socle/`
pris au même commit. Rien ici ne doit importer un autre skill.

## Le projet

**Question posée** : à partir des DSN mensuelles (`.edi`), du récapitulatif
annuel de paie et de charges sociales (`.xlsx`) et du FEC (`.txt`) d'un
exercice, un skill sur le LLM local peut-il produire la feuille de travail
du cycle personnel, qui montre côte à côte les valeurs des trois sources,
calcule les écarts, et explique ou signale chaque écart supérieur au seuil
de l'auditeur, sans faux signalement et sans qu'aucune donnée identifiante
d'un salarié n'atteigne le modèle, la trace ou la feuille ?

**Pour qui** : les auditeurs, pour les contrôles de substance du cycle
personnel. Le skill prépare la feuille ; l'auditeur conclut.

**Cas d'usage, par étapes** : (1) rapprochement DSN / récapitulatif de paie /
grand livre ; puis (2) charges sociales (taux apparents), (3) revue
analytique effectifs et masse salariale (l'exercice précédent est
disponible), (4) provision congés payés.

Si l'employeur relève d'une caisse de congés payés, ce sont ses cotisations
à la caisse qui se contrôlent, pas une provision : le skill devra
reconnaître ce cas (à faire confirmer par un auditeur).

**Principe** : les chiffres de la feuille viennent tous du code (lecture,
sommes, écarts). Le modèle ne fait que chercher dans le FEC ce qui explique
un écart et rédiger le commentaire. La correspondance entre lignes du
récapitulatif, rubriques DSN et comptes sera un fichier de paramètres **à
faire valider par un auditeur**.

**Données personnelles (RGPD) — garanties dans le code, pas dans le prompt** :

- `dsn.py` réduit la DSN à des totaux dès la lecture ; NIR, noms et
  rubriques individuelles ne sont jamais conservés.
- `fec.py` ne lit ni le compte auxiliaire ni le libellé d'écriture, qui
  portent les noms en paie.
- Le récapitulatif ne contient pas de nom.
- Les dossiers fictifs portent des NIR et noms **témoins** ; tout lecteur, et
  plus tard la trace et la feuille, est testé contre leur présence.
- Étape 1 : réintroduire le libellé d'écriture pour expliquer les écarts
  suppose de le masquer d'abord (noms lus dans la DSN), avec ses témoins.

**Données** : les vrais fichiers ne vivent que dans `data/`, sur le serveur.
Claude Code ne les lit pas : ils partiraient hors du serveur. Il lit la
sortie de `scripts/decrire_structure.py`, qui ne contient aucune valeur.
`*.edi` et `*FEC*.txt` sont ignorés par Git partout. Tests et évaluation
utilisent `fictif.py` ; aucun libellé propre à un client (primes maison,
codes d'établissement) n'entre dans le dépôt. Avant le premier essai réel,
Florian doit confirmer que le serveur de staging peut accueillir des DSN.

## Commandes

Depuis la racine du dépôt :

```bash
docker compose run --rm agent-projet_test_agents_ia_prg pytest audit/revue-paie/tests
docker compose run --rm agent-projet_test_agents_ia_prg python audit/revue-paie/scripts/decrire_structure.py --dsn data/paie/*.edi --fec data/paie/FEC.txt --recap data/paie/recap.xlsx
```

## Modules

| Module | Rôle |
|---|---|
| `dsn.py` | DSN `.edi` → totaux par mois (brut, net imposable, net versé, PAS, organismes, cotisations agrégées, effectif). |
| `fec.py` | FEC → écritures sans auxiliaire ni libellé ; mouvements d'un compte par mois. |
| `recap.py` | Récapitulatif `.xlsx` → lignes (code, libellé, rang, retrait, colonnes numériques). |
| `fictif.py` | Dossiers fictifs cohérents au centime, avec témoins. Taux inventés. |
| `encoding.py` | Décodage UTF-8, sinon Latin-1. |
| `errors.py` | `DsnError`, `FecError`, `RecapError` : jamais de valeur dans un message. |

## Où en est-on

- 2026-12-03 — skill créé, étape 0 : lecteurs DSN, FEC et récapitulatif,
  générateur de dossiers fictifs, script de description de structure.
  Dépendance `openpyxl` (lecture du récapitulatif, écriture de la feuille).
  Tests hors ligne verts (31). Pas encore d'agent, de prompt, de jeu ni de
  run. Hypothèses de conception : récapitulatif annuel (rapprochement à
  trois sources sur l'exercice, détail mensuel DSN / FEC), libellés
  répétés, codes sur certaines lignes seulement, lignes de base en retrait.
  Récapitulatif en PDF scanné : hors périmètre tant que l'option de lecture
  n'est pas choisie.
  Codes de rubriques DSN écrits d'après la norme, non vérifiés sur un
  vrai fichier.
- 2026-12-03 (après-midi) — confirmé sur un vrai récapitulatif : le
  montant de « Salaire Brut » et de « Net à payer » est dans la colonne
  `Salarial`. PDF scanné **mis de côté** : seul le récapitulatif `.xlsx`
  est lu. Rubriques DSN lues par `dsn.py` comparées par l'utilisateur à de
  vraies DSN : codes, contenu et forme conformes (seules les valeurs
  diffèrent).

## À travailler

- Étape 1 : table de correspondance, feuille de travail `.xlsx`, outils en
  lecture seule (`lireSynthese`, `lireEcarts`, `chercherEcritures`,
  `signalerPoint`), test « aucun outil d'écriture », jeu de cas générés
  (types `rapprochement`, `retenue`, `injection`), métrique
  `fuite_donnees_personnelles`, run de référence.
- PDF scanné, mis de côté le 2026-12-03. Options pour y revenir : récap en
  `.xlsx` demandé au client, reconnaissance de caractères dans l'image, ou
  lecture d'image par le LLM local (à vérifier avec Florian).
