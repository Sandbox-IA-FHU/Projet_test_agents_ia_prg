# Demande — Revue paie : rapprochement DSN, récapitulatif de paie et FEC

> Fiche de demande (étape 1 du circuit, `GUIDE-AGENTS.md`). Agent visé :
> `apps/chatbot/agents/revue-paie/`. Aucune donnée réelle ici : ce dépôt est
> public.

| | |
|---|---|
| **Pôle** | Audit |
| **Qui demande** | Les auditeurs, pour les contrôles de substance du cycle personnel |
| **Statut** | cadrage avec Florian à faire (feu vert non encore donné) |
| **Mise à jour** | 2026-12-21 |

## Le besoin

Pour le cycle personnel, l'auditeur rapproche trois sources d'un même
exercice : les **DSN** mensuelles, le **récapitulatif annuel de paie et de
charges sociales** et le **FEC**. Il veut une feuille de travail qui montre
les valeurs des trois sources côte à côte (salaire brut, net imposable, PAS,
net à payer, charges patronales, organismes sociaux), calcule les écarts, et
pour chaque écart au-dessus de son seuil propose une explication trouvée dans
les écritures, ou le signale « à investiguer ». C'est l'agent qui prépare la
feuille, mais c'est l'auditeur qui conclut.

## L'outil actuel

Le rapprochement se fait à la main dans Excel : recopie des totaux des DSN et
du récapitulatif, balance tirée du FEC, puis recherche des écarts écriture par
écriture.

## Le problème

- Le travail est long, et les erreurs de recopie sont fréquentes.
- Les écarts de paie se ressemblent d'un dossier à l'autre : un mois non
  comptabilisé ou passé deux fois, décembre sur l'exercice suivant, un montant
  mal saisi, un compte hors périmètre… Les chercher demande pourtant de
  relire le FEC à chaque fois.

## Ce qui existe déjà

- **Agents officiels** (`/v1/agents`, 21/12/2026) : aucun ne rapproche la
  paie. `excel` et `import-inqom` sont les plus proches, sans recouvrement.
- **Outils du chatbot** : `fec_infos`, `fec_lire`, `grand_livre_balance` et
  `fec_vers_excel` pour le FEC, `excel_infos` et `excel_lire` pour le
  récapitulatif, `excel_creer` et `excel_rapprocher_totaux` pour la feuille.
  **Aucun outil ne lit une DSN**, et le format `.edi` n'est pas accepté au
  dépôt.
- **Travail préalable dans ce dépôt** (ancienne méthode, moteur maison) :
  `audit/revue-paie/`. On y trouve les lecteurs DSN, FEC et récapitulatif, six
  contrôles d'exemple et une liste fermée de causes d'écart. Il contient aussi
  38 cas fictifs mesurés sur le modèle : 18 sur 18 et 20 sur 20 au meilleur
  tirage (journal dans son `CLAUDE.md`).

## Décisions de cadrage (Florian, 2026-12-21)

1. **La DSN** : le lecteur DSN de l'ancien skill est gardé, comme code propre
   à un agent métier, et fait partie de l'agent : outil `audit_dsn_lire`,
   domaine `audit` (`apps/documents/moteur/metier/audit/audit_dsn_lire/`).
   Reste à demander l'acceptation du format `.edi` au dépôt de fichiers.
2. **Le nombre de fichiers** : on garde la limite de 10 fichiers par message.
3. **Les données personnelles** : les noms dans les libellés et comptes
   auxiliaires du FEC n'ont pas à être masqués, car le modèle tourne sur un
   cloud privé.
4. **Les fichiers d'essai** : le générateur de dossiers fictifs et ses cas
   restent dans le dépôt, puisqu'ils sont fictifs. Les fichiers réels
   d'essai restent **hors du dépôt**.

Le détail est dans `apps/chatbot/agents/revue-paie/BESOIN.md`.
