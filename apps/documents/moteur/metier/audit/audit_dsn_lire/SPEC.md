# `audit_dsn_lire` — totaux mensuels de DSN

Domaine : `audit`. Agent qui s'en sert : `revue-paie` (rapprochement DSN,
récapitulatif de paie, FEC). Code repris du lecteur DSN de l'ancienne revue de
paie (`audit/revue-paie/src/revue_paie/dsn.py`), gardé comme outil métier par
décision de Florian du 2026-12-21.

## Ce qu'il fait

Il lit une ou plusieurs DSN mensuelles (`.edi`, norme NEODES : lignes
`rubrique,'valeur'`) et n'en garde que des **totaux par mois**, tous
établissements réunis : salaire brut, net imposable, impôt prélevé à la
source, net versé, versements aux organismes, effectif. Le résultat est
fait pour être recopié tel quel dans un classeur (`excel_creer`), comme le
`par_compte` de `fec_lire`, avec un total qui sert de contrôle de la recopie.

**Minimisation (RGPD)** : les rubriques de l'individu (NIR, nom, prénoms,
adresse, contrat…) ne sont jamais conservées. Un bloc individu n'est que
compté, pour l'effectif. Aucun message d'erreur ne contient une valeur lue :
seulement un nom de fichier, un numéro de ligne ou un code de rubrique.
Testé (`test_toolKeepsNoPersonalData`, `test_unreadableFileNamesTheLineNotTheValue`).

## Rubriques lues

| Rubrique du résultat | Rubrique DSN | Somme de |
|---|---|---|
| `brut` | `S21.G00.51.013` quand `S21.G00.51.011` = `001` | rémunération brute non plafonnée |
| `net_imposable` | `S21.G00.50.002` | net fiscal de chaque versement |
| `pas` | `S21.G00.50.009` | impôt prélevé à la source |
| `net_verse` | `S21.G00.50.004` | net versé |
| `organismes` | `S21.G00.20.005` | versements à tous les organismes |

Codes de rubrique comparés à de vraies DSN par l'utilisateur le 2026-12-03
(codes, contenu, forme). À revérifier à chaque changement de norme.

## Paramètres

| Nom | Type | Obligatoire | Sens |
|---|---|---|---|
| `fichiers` | liste d'identifiants de fichiers déposés | oui | 1 à 24 DSN `.edi` (12 mois, et au plus un second établissement) |

Code : `readDsnFiles(paths: list[Path]) -> dict` (`tool.py`). L'app documents
résout les identifiants en chemins.

## Résultat

```json
{
  "mois": ["2025-01", "2025-02"],
  "mois_manquants": [],
  "lignes": [
    {"rubrique": "brut", "mois": "2025-01", "montant": 24327.5},
    {"rubrique": "net_imposable", "mois": "2025-01", "montant": 19676.09}
  ],
  "totaux": {"brut": 48655.0, "net_imposable": 39352.18, "pas": 1574.1,
             "net_verse": 36376.8, "organismes": 28949.72},
  "total_lignes": 154907.8,
  "organismes": {"ORGANISME-A": 20921.65, "ORGANISME-B": 6811.7},
  "effectif": {"2025-01": 6, "2025-02": 6},
  "fichiers": [{"fichier": "dsn-2025-01.edi", "mois": "2025-01", "nature": "01",
                "type": "01", "retenu": true}]
}
```

(Montants inventés.)

- `lignes` : une ligne par mois et par rubrique, dans l'ordre `brut`,
  `net_imposable`, `pas`, `net_verse`, `organismes`.
- `totaux` : la somme de chaque rubrique sur tous les mois ;
  `total_lignes` : la somme de tous les `montant` de `lignes`. Les deux
  servent de `total_attendu` à `excel_creer`, qui contrôle la recopie.
- `mois_manquants` : mois absents entre le premier et le dernier mois
  déclarés. L'outil ne connaît pas l'exercice : à l'agent de comparer `mois`
  à la période du FEC.
- `organismes` : versements de l'année par identifiant d'organisme (pas une
  donnée de salarié).
- `effectif` : nombre de blocs individu par mois.
- `fichiers` : chaque DSN lue ; `retenu` est faux pour une DSN d'une autre
  nature que `01` (signalement), lue puis écartée.
- Montants : nombres JSON au centime. Le calcul se fait en `Decimal`.

## Erreurs

| `code` | Cas |
|---|---|
| `trop_de_fichiers` | aucun fichier, ou plus de 24 |
| `dsn_illisible` | fichier absent, ligne hors de la forme `rubrique,'valeur'`, montant illisible, mois déclaré (`S20.G00.05.005`) ou nature (`S20.G00.05.001`) absents, plusieurs mois déclarés dans le même fichier |
| `dsn_en_double` | deux DSN mensuelles pour le même mois et le même établissement (une « annule et remplace » : ne garder que la dernière) |
| `aucune_dsn_mensuelle` | aucune DSN de nature `01` parmi les fichiers |

## Ce qu'il ne fait pas

- Il ne choisit pas entre deux DSN du même mois : les additionner compterait
  deux fois la paie, et le choix est à l'utilisateur.
- Il ne lit qu'une déclaration par fichier : un fichier qui déclare
  plusieurs mois est refusé (`dsn_illisible`), plutôt que de tout additionner
  dans le premier mois.
- Aucun réseau, aucun sous-processus, aucune écriture, aucune dépendance hors
  de la bibliothèque standard.

## Tests

`apps/documents/api/tests/metier/audit/test_audit_dsn_lire.py` : 12 tests,
DSN inventées écrites dans le test, avec NIR, nom, prénom et adresse témoins.
Vérifié aussi le 2026-12-24 sur les dossiers fictifs des cas de l'agent
(générateur `audit/revue-paie/src/revue_paie/fictif.py`) : totaux DSN égaux
au récapitulatif au centime (Alpha, Bêta), écart de 150,00 € sur le brut
quand la DSN de septembre est modifiée.
