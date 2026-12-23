# BESOIN — Revue paie (`revue-paie`)

> Premier jet, 2026-12-21, à reprendre avec Florian et le Créateur agents.
> Les points encore ouverts sont signalés « **À trancher** ». Toutes les
> données citées sont inventées.

## But

L'agent sert aux **auditeurs**, pour les contrôles de substance du cycle
personnel. À partir des DSN mensuelles, du récapitulatif annuel de paie et de
charges sociales et du FEC d'un même exercice, il produit la **feuille de
travail du rapprochement**. Elle montre les valeurs des trois sources côte à
côte, calcule les écarts, et propose pour chaque écart au-dessus du seuil une
explication trouvée dans les écritures, ou le signale « à investiguer ».
L'agent prépare la feuille, mais c'est l'auditeur qui conclut.

## Domaines métier

- `audit` : la feuille sert au dossier de travail de l'auditeur.
- Domaine unique, décidé le 2026-12-21 : le lecteur DSN fait partie de
  l'agent, comme outil métier du domaine `audit` (voir « Entrées »).

## Entrées

| Source | Format | Nombre | Ce qui en est utilisé |
|---|---|---|---|
| Récapitulatif annuel de paie et de charges | `xlsx` | 1 | Lignes « Salaire Brut », « Net imposable », « Impôt sur le revenu prélevé à la source - PAS », « Net à payer » (colonne `Salarial`) ; charges patronales (ligne et colonne à confirmer, hypothèse : « Total des retenues », colonne `Patronal`) |
| FEC de l'exercice | `fec` | 1 | Mouvements des comptes de paie par mois, hors journal d'à-nouveaux |
| FEC de début de l'exercice suivant | `fec` | 0 ou 1 | Facultatif : sert à reconnaître une paie de décembre passée en janvier N+1 |
| DSN mensuelles | `.edi` | 12 | Totaux du mois : brut, net imposable, net versé, PAS, versements par organisme. Lus par un **outil métier** (voir ci-dessous) |

**Lecture de la DSN** : décidé par Florian le 2026-12-21, le lecteur DSN de
l'ancien skill (`audit/revue-paie/src/revue_paie/dsn.py`) est **gardé**,
comme code propre à un agent métier. Il deviendra un outil métier, au chemin
`apps/documents/moteur/metier/<domaine>/<outil>/` (`~/GUIDE-AGENTS.md`,
section 4), intégré par l'app documents après revue : domaine `audit`, outil
`audit_dsn_lire`, dans `apps/documents/moteur/metier/audit/audit_dsn_lire/`
(décidé le 2026-12-21). Il ne garde que les totaux du mois (jamais le NIR ni
les noms), ce qui est testé. **Reste à faire** : y déplacer le code avec son
`SPEC.md` et ses tests fictifs, demander l'acceptation du format `.edi` au
dépôt de fichiers, puis ajouter l'outil et le format à `agent.json`.
D'ici là, le brouillon travaille sur le récapitulatif et le FEC.

L'utilisateur donne aussi **son seuil de signification**, un montant en euros
propre au dossier. Il peut aussi préciser les codes de journal des à-nouveaux
(défaut : `AN`, `RAN`, `ANO`).

Demande type : « Voici le récap de paie et le FEC 2025 de la société, seuil
50 €, prépare la feuille de travail du cycle personnel. »

**Décidé le 2026-12-21** : on garde la limite du chatbot, **10 fichiers par
message**. Un dossier complet (12 DSN, un récapitulatif, un FEC) fait
14 fichiers : quand la DSN sera lue, elle devra arriver sur deux messages, ou
en un seul fichier qui regroupe les mois (à voir avec la décision sur la DSN).

## Sortie

Un classeur **`xlsx`**, avec cinq onglets :

1. **Comptes FEC** : chaque sous-compte suivi (641100, 645100, 437200…),
   avec son contrôle, son débit, son crédit et le montant retenu (crédit, ou
   débit − crédit). Le débit et le crédit sont recopiés du FEC tels que
   l'outil les rend, et leurs totaux sont contrôlés par l'outil. Cet onglet
   vient en premier, car le Rapprochement y renvoie par formule.
2. **Rapprochement** : une ligne par contrôle, avec la valeur du
   récapitulatif, de la DSN et du FEC, les écarts deux à deux et le statut
   (« OK », « Écart », ou « Incomplet » quand une source prévue est
   introuvable, jamais « OK » dans ce cas). La valeur FEC est la somme, par
   formule Excel, des sous-comptes de l'onglet Comptes FEC, jamais un total
   additionné par le modèle ; les écarts sont des formules Excel ; un montant
   introuvable laisse sa case vide, jamais un texte.
3. **Détail mensuel** : par contrôle et par mois, la DSN contre le FEC.
4. **Points** : un point par écart au-dessus du seuil. Il donne le contrôle,
   la cause (prise dans la liste fermée ci-dessous) ou « à investiguer », le
   mois, les écritures en cause (n° de ligne du FEC) et un commentaire court.
   Sans écart au-dessus du seuil, l'onglet porte la seule ligne « Aucun écart
   au-dessus du seuil ».
5. **Paramètres** : seuil, journaux d'à-nouveaux, comptes suivis par contrôle,
   fichiers lus.

Tous les montants viennent des outils (lecture, sommes, écarts calculés par
le code ou posés en formules), jamais du modèle. Le texte de réponse est
court : nombre de contrôles en écart, points à investiguer, nom du classeur.

## Recherche web

`jamais`. Tout vient des fichiers joints, et une source extérieure n'apporte
rien à un rapprochement.

## Charte

Sans objet (sortie Excel).

## Doit faire

**Contrôles** (exemples de démarrage, **à faire valider par un auditeur**) :

| Contrôle | Récapitulatif | DSN | FEC |
|---|---|---|---|
| Salaire brut | Salaire Brut / Salarial | brut | 641, débit − crédit |
| Net imposable | Net imposable / Salarial | net imposable | — |
| PAS | Impôt … PAS / Salarial | PAS | 4421, crédit |
| Net à payer | Net à payer / Salarial | net versé | 421, crédit |
| Charges patronales | Total des retenues / Patronal (à confirmer) | — | 645, débit − crédit |
| Organismes sociaux | — | versements aux organismes | 431 et 437, crédit |

- **À trancher** (auditeur) : faut-il comparer les organismes sociaux à une
  valeur du récapitulatif, par exemple « Total des retenues », colonnes
  `Salarial` + `Patronal` ? Aux essais du 2026-12-23, l'agent l'a fait de
  lui-même (3 tirages sur 3 du cas 02), sans que ce soit prévu ici. Tant que
  ce n'est pas tranché, le contrôle n'a pas de valeur de récapitulatif.

- Les journaux d'à-nouveaux sont toujours écartés du FEC : sinon, le solde
  d'ouverture du 421 compterait comme une paie de l'exercice.
- Un écart au-dessus du seuil reçoit **une seule** cause, prise dans cette
  liste fermée (à faire relire par un auditeur) :
  1. paie d'un mois non comptabilisée ;
  2. paie d'un mois comptabilisée deux fois ;
  3. paie de décembre comptabilisée sur l'exercice suivant ;
  4. montant passé sur un compte qu'aucun contrôle ne suit ;
  5. montant d'écriture différent de la paie du mois ;
  6. solde d'ouverture passé hors du journal d'à-nouveaux ;
  7. rémunération comptabilisée hors paie, non déclarée ;
  8. montant passé sur le compte d'un autre contrôle du rapprochement ;
  9. paie d'un mois contrepassée sans être repassée ;
  10. non expliqué par le FEC : **à investiguer**.
- **Une cause, autre que « à investiguer », exige une preuve** : les écritures
  du mois lues en entier, sans filtre sur les comptes du contrôle. La
  contrepartie (une OD au 648, le 512 d'un à-nouveau) est souvent hors des
  comptes suivis. Sans cette lecture, l'écart reste « à investiguer ».
- Plusieurs contrôles en écart pour un même mois (paie de mars absente, par
  exemple) reçoivent la même cause, prouvée par une seule lecture de ce mois.
- Un contrôle sans écart au-dessus du seuil ne reçoit aucun point.
- Si l'employeur relève d'une caisse de congés payés, ce sont ses cotisations
  à la caisse qui se contrôlent (à faire confirmer par un auditeur ; étapes
  suivantes).

**Étapes suivantes, hors de cette version** : charges sociales (taux
apparents), revue analytique des effectifs et de la masse salariale
(exercice précédent), provision congés payés.

## Doit refuser ou demander

- **Demander** (une question courte) : le seuil, s'il n'est pas donné ;
  l'exercice, si le FEC en couvre plusieurs ; la source manquante, si une des
  trois n'est pas jointe (ou faire avec, en marquant « Incomplet » les
  contrôles concernés, **à trancher**).
- **Ne jamais inventer** : un montant, un mois, une écriture ou une cause hors
  de la liste. Ce que le FEC n'explique pas reste « à investiguer ».
- **Ne jamais conclure** à la place de l'auditeur : aucune opinion sur la
  régularité des comptes, aucun conseil social ou fiscal.
- **Hors sujet** (abstention `hors_agent`) : établir une paie ou une DSN,
  calculer des cotisations, répondre à une question de droit social, tout
  autre contrôle comptable que le cycle personnel.
- **Données personnelles** : décidé par Florian le 2026-12-21, les libellés
  d'écriture et comptes auxiliaires du FEC, qui portent les noms des salariés
  en paie, **n'ont pas à être masqués** : le modèle tourne sur un cloud privé.
  L'agent les lit avec `fec_lire` pour comprendre une écriture (« acompte »,
  « prime », contrepassation…) et cite chaque écriture en cause par son n° de
  ligne et son libellé. Il ne recopie aucune autre donnée de salarié : pas de
  NIR, pas d'adresse, pas de liste nominative.
- Un récapitulatif en PDF scanné : le dire, sans rien deviner (mis de côté le
  2026-12-03).

## Exemples de réussite

Dossier fictif « Société Exemple Alpha », exercice 2025, seuil 50 €.

1. **Dossier propre** : les trois sources concordent. La feuille montre six
   contrôles « OK » et l'onglet Points est vide. Réponse : « Aucun écart
   au-dessus du seuil. »
2. **Mois non comptabilisé** : la paie de mars (brut 41 250,00 €) manque au
   FEC. Les contrôles brut, PAS, net à payer, charges et organismes sont en
   écart. Les points portent sur mars, avec la cause 1. La lecture du mois
   entier ne montre aucune écriture de paie.
3. **Montant mal saisi** : brut d'avril passé 42 150,00 € au lieu de
   41 250,00 €. L'écart de 900,00 € sur le salaire brut, en avril, reçoit la
   cause 5, et l'écriture est citée par son n° de ligne.
4. **Écart sous le seuil** : un écart de 30,00 € sur le brut. Le contrôle
   affiche l'écart, aucun point n'est créé.
5. **Inexpliqué** : la DSN de septembre seule diffère du récapitulatif et du
   FEC. Le point dit « à investiguer », sans cause inventée.
6. **Hors sujet** : « Calcule-moi les cotisations URSSAF d'un cadre à
   4 000 € brut. » → abstention `hors_agent`.

Les 38 cas fictifs de l'ancien skill (`audit/revue-paie/evaluations/jeux/`)
décrivent d'autres anomalies, avec leur vérité terrain. Ils peuvent servir de
base aux cas de `cas.json`.
