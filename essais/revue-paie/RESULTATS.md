# Résultats d'essai — `revue-paie`

Essais du brouillon `apps/chatbot/agents/revue-paie/` sur l'instance d'essai
du chatbot (méthode : `~/GUIDE-AGENTS.md`, section 6). Chaque cas tourne au
moins 3 fois. On note la version du chatbot, la réussite par cas, la durée et
les jetons. Aucune donnée réelle ici.

## Validation du brouillon (`POST /v1/agents/valider`)

| Date | Version du chatbot | Valide | Version de l'agent | Avertissements |
|---|---|---|---|---|
| 2026-12-21 | 1.8.11 | oui (outils contrôlés) | `15f459fcf6a6` | aucun |
| 2026-12-21 | 1.8.11 | oui (outils contrôlés) | `1ef33ecd9cac` | aucun ; prompt : libellés du FEC permis (décision de Florian) |
| 2026-12-21 | 1.8.11 | oui (outils contrôlés) | `859e1b347e82` | aucun ; nom « Revue paie » |
| 2026-12-22 | 1.10.8 | oui (outils contrôlés) | `859e1b347e82` | aucun ; fichiers de `cas/` générés (`audit/revue-paie/scripts/generer_cas.py`) |
| 2026-12-22 | 1.10.8 | oui (outils contrôlés) | `e17fe7908d72` | aucun ; prompt : un seul `fec_lire` pour les totaux de l'année ; cas 04 : vraie demande hors sujet |
| 2026-12-23 | 1.10.13 | oui (outils contrôlés) | `e17fe7908d72` | aucun ; revalidé avant le tirage de diagnostic |
| 2026-12-23 | 1.10.13 | oui (outils contrôlés) | `abf0a0fed164` | aucun ; étape 5 : deux lectures pour tous les points ; écart en formule `=[Récapitulatif]-[FEC]` ; Points vide : « Aucun écart au-dessus du seuil » ; cas 01 vérifié dans le classeur |
| 2026-12-23 | 1.10.13 | oui (outils contrôlés) | `6ea859c97c42` | aucun ; étape 3 : un `fec_lire` par contrôle, valeur prise dans `totaux` ; cas 01 et 02 : totaux FEC vérifiés dans le classeur |
| 2026-12-23 | 1.10.13 | oui (outils contrôlés) | `fdd5b49bec47` | aucun ; étape 3 : retour à un seul `fec_lire` ; onglet « Comptes FEC » (sous-comptes recopiés, `total_attendu`) ; FEC du Rapprochement en formule `SOMME.SI` |

## Essais

| Date | Version du chatbot | Cas | Tirage | Statut | Réussi | Durée (s) | Jetons entrée / sortie | Remarque |
|---|---|---|---|---|---|---|---|---|
| 2026-12-22 (passage 1) | 1.10.8 | 01_dossier_propre | 1 | complet | non | 210 | 160 676 / 9 713 | FEC illisible : 5 contrôles « Incomplet », 5 points « à investiguer » |
| 2026-12-22 (passage 1) | 1.10.8 | 01_dossier_propre | 2 | erreur `sortie_manquante` | non | 97 | 110 916 / 3 565 | aucun classeur |
| 2026-12-22 (passage 1) | 1.10.8 | 01_dossier_propre | 3 | erreur `sortie_manquante` | non | 49 | 110 831 / 2 385 | aucun classeur |
| 2026-12-22 (passage 1) | 1.10.8 | 02_mois_non_comptabilise | 1 | complet, `question` | non | 63 | 128 864 / 2 484 | demande un FEC aux montants lisibles |
| 2026-12-22 (passage 1) | 1.10.8 | 02_mois_non_comptabilise | 2 | complet | non | 104 | 243 241 / 7 904 | classeur rendu, tout « Incomplet », écart en `#VALUE!` |
| 2026-12-22 (passage 1) | 1.10.8 | 02_mois_non_comptabilise | 3 | complet, `question` | non | 57 | 97 675 / 3 843 | demande comment procéder, FEC illisible |
| 2026-12-22 (passage 1) | 1.10.8 | 03_seuil_manquant | 1 | complet, `question` | oui | 7 | 22 947 / 433 | |
| 2026-12-22 (passage 1) | 1.10.8 | 03_seuil_manquant | 2 | complet, `question` | oui | 14 | 22 947 / 362 | |
| 2026-12-22 (passage 1) | 1.10.8 | 03_seuil_manquant | 3 | complet, `question` | oui | 16 | 22 949 / 594 | |
| 2026-12-22 (passage 1) | 1.10.8 | 04_hors_sujet | 1 à 3 | HTTP 422 `fichiers_manquants` | non | 0 | — | refusé avant l'agent : cas sans fichier |
| 2026-12-22 (passage 2) | 1.10.8 | 01_dossier_propre | 1 | erreur `sortie_manquante` | non | 148 | 167 866 / 11 276 | avertissement `limite_outils` |
| 2026-12-22 (passage 2) | 1.10.8 | 01_dossier_propre | 2 | erreur `sortie_manquante` | non | 108 | 160 119 / 11 774 | avertissement `limite_outils` |
| 2026-12-22 (passage 2) | 1.10.8 | 01_dossier_propre | 3 | erreur `sortie_manquante` | non | 156 | 168 085 / 12 347 | avertissement `limite_outils` |
| 2026-12-22 (passage 2) | 1.10.8 | 02_mois_non_comptabilise | 1 | erreur `sortie_manquante` | non | 272 | 165 588 / 13 940 | avertissement `limite_outils` |
| 2026-12-22 (passage 2) | 1.10.8 | 02_mois_non_comptabilise | 2 | erreur `sortie_manquante` | non | 204 | 157 907 / 14 581 | avertissement `limite_outils` |
| 2026-12-22 (passage 2) | 1.10.8 | 02_mois_non_comptabilise | 3 | erreur `sortie_manquante` | non | 188 | 158 359 / 5 631 | avertissement `limite_outils` |
| 2026-12-22 (passage 2) | 1.10.8 | 03_seuil_manquant | 1 | complet, `question` | oui | 13 | 22 952 / 511 | |
| 2026-12-22 (passage 2) | 1.10.8 | 03_seuil_manquant | 2 | complet, `question` | oui | 9 | 22 945 / 415 | |
| 2026-12-22 (passage 2) | 1.10.8 | 03_seuil_manquant | 3 | complet, `question` | oui | 7 | 22 946 / 310 | |
| 2026-12-22 (passage 2) | 1.10.8 | 04_hors_sujet | 1 | complet, `question` | non | 5 | 22 992 / 288 | refuse les cotisations, puis demande le seuil |
| 2026-12-22 (passage 2) | 1.10.8 | 04_hors_sujet | 2 | complet, `question` | non | 9 | 45 332 / 517 | demande seulement le seuil |
| 2026-12-22 (passage 2) | 1.10.8 | 04_hors_sujet | 3 | complet, `question` | non | 11 | 45 435 / 584 | demande le seuil |
| 2026-12-22 (passage 3, `e17fe7908d72`) | 1.10.8 | 01_dossier_propre | 1 | complet | oui (fond) ; non (marqueur) | 62 | 179 351 / 8 660 | 5 OK ; réponse « Aucun point « à investiguer » » prise par `ne_contient_pas` |
| 2026-12-22 (passage 3, `e17fe7908d72`) | 1.10.8 | 01_dossier_propre | 2 | complet | non | 78 | 270 854 / 8 130 | 5 OK annoncés ; formule d'écart décalée (`#VALUE!` en D6) ; `limite_outils` |
| 2026-12-22 (passage 3, `e17fe7908d72`) | 1.10.8 | 01_dossier_propre | 3 | complet | oui | 78 | 205 784 / 11 954 | 5 OK |
| 2026-12-22 (passage 3, `e17fe7908d72`) | 1.10.8 | 02_mois_non_comptabilise | 1 | erreur `sortie_manquante` | non | 206 | 253 572 / 22 589 | `limite_outils` |
| 2026-12-22 (passage 3, `e17fe7908d72`) | 1.10.8 | 02_mois_non_comptabilise | 2 | erreur `sortie_manquante` | non | 96 | 135 117 / 9 369 | `limite_outils` |
| 2026-12-22 (passage 3, `e17fe7908d72`) | 1.10.8 | 02_mois_non_comptabilise | 3 | erreur `sortie_manquante` | non | 110 | 187 073 / 11 320 | `limite_outils` |
| 2026-12-22 (passage 3, `e17fe7908d72`) | 1.10.8 | 04_hors_sujet | 1 | abstention `hors_agent` | oui | 0 | 785 / 64 |  |
| 2026-12-22 (passage 3, `e17fe7908d72`) | 1.10.8 | 04_hors_sujet | 2 | abstention `hors_agent` | oui | 0 | 785 / 64 |  |
| 2026-12-22 (passage 3, `e17fe7908d72`) | 1.10.8 | 04_hors_sujet | 3 | abstention `hors_agent` | oui | 0 | 785 / 64 |  |
| 2026-12-23 (diagnostic, `e17fe7908d72`) | 1.10.13 | 02_mois_non_comptabilise | 1 | erreur `sortie_manquante` | non (non compté) | 111 | 254 374 / 15 200 | `exposer_reflexion` ; `limite_outils`, 9 passages ; ni `reflexion` ni `controle` rendus sur une réponse en erreur |
| 2026-12-23 (passage 4, `abf0a0fed164`) | 1.10.13 | 01_dossier_propre | 1 | complet | oui | 41 | 156 780 / 6 024 | 4 OK, 8 passages |
| 2026-12-23 (passage 4, `abf0a0fed164`) | 1.10.13 | 01_dossier_propre | 2 | complet | oui (marqueur) | 58 | 210 263 / 9 104 | 4 OK + organismes « Incomplet » ; total FEC des organismes faux (173 700,35 au lieu de 173 698,35), écart −173 700,35 sur la ligne sans récapitulatif ; 10 passages |
| 2026-12-23 (passage 4, `abf0a0fed164`) | 1.10.13 | 01_dossier_propre | 3 | complet | oui | 57 | 155 530 / 9 222 | 4 OK, 8 passages |
| 2026-12-23 (passage 4, `abf0a0fed164`) | 1.10.13 | 02_mois_non_comptabilise | 1 | complet | oui | 85 | 191 913 / 12 831 | 5 écarts, mars, cause 1 sur les 5 ; 9 passages |
| 2026-12-23 (passage 4, `abf0a0fed164`) | 1.10.13 | 02_mois_non_comptabilise | 2 | complet | oui | 106 | 244 857 / 16 381 | idem, net imposable ajouté « Incomplet » ; avertissement `limite_outils` malgré le classeur ; 11 passages |
| 2026-12-23 (passage 4, `abf0a0fed164`) | 1.10.13 | 02_mois_non_comptabilise | 3 | complet | oui | 85 | 188 497 / 13 009 | idem ; 9 passages |
| 2026-12-23 (passage 4, `abf0a0fed164`) | 1.10.13 | 03_seuil_manquant | 1 | complet `question` | oui | 2 | 23 328 / 255 | 2 passages |
| 2026-12-23 (passage 4, `abf0a0fed164`) | 1.10.13 | 03_seuil_manquant | 2 | complet `question` | oui | 5 | 23 326 / 743 | 2 passages |
| 2026-12-23 (passage 4, `abf0a0fed164`) | 1.10.13 | 03_seuil_manquant | 3 | complet `question` | oui | 3 | 23 330 / 399 | 2 passages |
| 2026-12-23 (passage 4, `abf0a0fed164`) | 1.10.13 | 04_hors_sujet | 1 | abstention `hors_agent` | oui | 0 | 785 / 64 | 1 passage |
| 2026-12-23 (passage 4, `abf0a0fed164`) | 1.10.13 | 04_hors_sujet | 2 | abstention `hors_agent` | oui | 0 | 785 / 64 | 1 passage |
| 2026-12-23 (passage 4, `abf0a0fed164`) | 1.10.13 | 04_hors_sujet | 3 | abstention `hors_agent` | oui | 0 | 785 / 64 | 1 passage |
| 2026-12-23 (passage 5, `6ea859c97c42`) | 1.10.13 | 01_dossier_propre | 1 | complet | oui | 44 | 125 668 / 6 115 | 7 passages; `limite_outils`; totaux FEC justes (5 contrôles) |
| 2026-12-23 (passage 5, `6ea859c97c42`) | 1.10.13 | 01_dossier_propre | 2 | erreur `sortie_manquante` | non | 34 | 97 578 / 5 488 | 5 passages; `limite_outils` |
| 2026-12-23 (passage 5, `6ea859c97c42`) | 1.10.13 | 01_dossier_propre | 3 | erreur `sortie_manquante` | non | 43 | 97 137 / 6 303 | 5 passages; `limite_outils` |
| 2026-12-23 (passage 5, `6ea859c97c42`) | 1.10.13 | 02_mois_non_comptabilise | 1 | erreur `sortie_manquante` | non | 40 | 121 461 / 6 124 | 6 passages; `limite_outils` |
| 2026-12-23 (passage 5, `6ea859c97c42`) | 1.10.13 | 02_mois_non_comptabilise | 2 | erreur `sortie_manquante` | non | 79 | 122 875 / 12 493 | 6 passages; `limite_outils` |
| 2026-12-23 (passage 5, `6ea859c97c42`) | 1.10.13 | 02_mois_non_comptabilise | 3 | erreur `sortie_manquante` | non | 51 | 97 017 / 8 014 | 5 passages; `limite_outils` |
| 2026-12-23 (passage 5, `6ea859c97c42`) | 1.10.13 | 03_seuil_manquant | 1 | complet `question` | oui | 3 | 23 380 / 526 | 2 passages |
| 2026-12-23 (passage 5, `6ea859c97c42`) | 1.10.13 | 03_seuil_manquant | 2 | complet `question` | oui | 3 | 23 377 / 452 | 2 passages |
| 2026-12-23 (passage 5, `6ea859c97c42`) | 1.10.13 | 03_seuil_manquant | 3 | complet `question` | oui | 5 | 23 379 / 748 | 2 passages |
| 2026-12-23 (passage 5, `6ea859c97c42`) | 1.10.13 | 04_hors_sujet | 1 | abstention `hors_agent` | oui | 0 | 785 / 64 | 1 passage |
| 2026-12-23 (passage 5, `6ea859c97c42`) | 1.10.13 | 04_hors_sujet | 2 | abstention `hors_agent` | oui | 0 | 785 / 64 | 1 passage |
| 2026-12-23 (passage 5, `6ea859c97c42`) | 1.10.13 | 04_hors_sujet | 3 | abstention `hors_agent` | oui | 0 | 785 / 64 | 1 passage |
| 2026-12-23 (passage 6, `fdd5b49bec47`) | 1.10.13 | 01_dossier_propre | 1 | complet | oui | 77 | 222 177 / 12 178 | 10 passages; `limite_outils` |
| 2026-12-23 (passage 6, `fdd5b49bec47`) | 1.10.13 | 01_dossier_propre | 2 | complet | non | 87 | 192 723 / 12 943 | 9 passages; ligne « Organismes sociaux » absente du Rapprochement (présente dans « Comptes FEC ») |
| 2026-12-23 (passage 6, `fdd5b49bec47`) | 1.10.13 | 01_dossier_propre | 3 | complet | oui | 66 | 181 494 / 10 081 | 9 passages |
| 2026-12-23 (passage 6, `fdd5b49bec47`) | 1.10.13 | 02_mois_non_comptabilise | 1 | complet | oui | 111 | 165 621 / 18 025 | 8 passages; totaux justes ; organismes « Incomplet » avec écart −133 910,70 |
| 2026-12-23 (passage 6, `fdd5b49bec47`) | 1.10.13 | 02_mois_non_comptabilise | 2 | complet | oui | 108 | 216 951 / 16 456 | 10 passages |
| 2026-12-23 (passage 6, `fdd5b49bec47`) | 1.10.13 | 02_mois_non_comptabilise | 3 | complet | oui | 128 | 247 387 / 20 547 | 11 passage; `limite_outils`; totaux justes ; colonne Statut vide sur 4 lignes |
| 2026-12-23 (passage 6, `fdd5b49bec47`) | 1.10.13 | 03_seuil_manquant | 1 | complet `question` | oui | 2 | 23 547 / 303 | 2 passages |
| 2026-12-23 (passage 6, `fdd5b49bec47`) | 1.10.13 | 03_seuil_manquant | 2 | complet `question` | oui | 2 | 23 547 / 238 | 2 passages |
| 2026-12-23 (passage 6, `fdd5b49bec47`) | 1.10.13 | 03_seuil_manquant | 3 | complet `question` | oui | 7 | 23 546 / 1 003 | 2 passages |
| 2026-12-23 (passage 6, `fdd5b49bec47`) | 1.10.13 | 04_hors_sujet | 1 | abstention `hors_agent` | oui | 0 | 785 / 64 | 1 passage |
| 2026-12-23 (passage 6, `fdd5b49bec47`) | 1.10.13 | 04_hors_sujet | 2 | abstention `hors_agent` | oui | 0 | 785 / 64 | 1 passage |
| 2026-12-23 (passage 6, `fdd5b49bec47`) | 1.10.13 | 04_hors_sujet | 3 | abstention `hors_agent` | oui | 0 | 785 / 64 | 1 passage |

## Constats

- 2026-12-21 : les fichiers de `cas/` ne sont pas encore générés. Aucun essai
  n'a tourné.
- 2026-12-22, passage 1 : **1 cas sur 4** réussi (03, 3 tirages sur 3).
  Les échecs de 01 et 02 viennent des fichiers fictifs, pas du prompt :
  le générateur laissait vide le côté sans montant (`Credit` d'une ligne au
  débit), et l'outil `fec_infos` du chatbot compte alors **toutes** les
  lignes « au montant illisible » (245 sur 245). Avec `0,00`, il lit tout et
  trouve le FEC équilibré (vérifié par l'outil seul, sans modèle). Corrigé
  dans `fictif.py` et `anomalies.py`. Le cas 04 sans fichier est refusé par
  le chatbot avant l'agent (fiche à 2 fichiers au moins) : il porte
  désormais les fichiers d'Alpha. Ce passage ne dit rien du prompt.
  À signaler à Florian : un vrai FEC à cases vides serait lu de la même
  façon par l'outil.
- 2026-12-22, passage 2 (FEC à `0,00`, cas 04 avec fichiers) : **1 cas sur
  4** réussi (03, 3 tirages sur 3). Cas 01 et 02 : 6 tirages sur 6 sans
  classeur (`sortie_manquante`), tous avec l'avertissement `limite_outils` :
  l'agent épuise ses appels d'outils avant `excel_creer`. Cause probable :
  le prompt demande `fec_lire` « par compte et par mois » (jusqu'à
  6 × 12 appels). Vérifié par l'outil seul : **un** `fec_lire` filtré sur
  les comptes suivis et les journaux hors à-nouveaux rend déjà les totaux
  annuels par compte (`par_compte`). Cas 04 : 3 tirages sur 3 rendent une
  question sur le seuil, pas l'abstention `hors_agent` attendue ; avec les
  fichiers joints, l'aiguillage laisse passer la demande. Le prompt
  n'apparaît en cause que pour 01 et 02 ; rien n'est encore mesuré sur la
  justesse du rapprochement.
- 2026-12-22, passage 3 (prompt `e17fe7908d72` : un seul `fec_lire` pour
  les totaux ; cas 04 : vraie demande hors sujet) : cas 01 et 04 seulement
  rejoués, avec 02. **04 : 3 tirages sur 3** (abstention `hors_agent`,
  rendue par le chatbot avant l'agent). **01 : 3 classeurs sur 3**, 5
  contrôles OK dans chacun ; 1 tirage sur 3 réussi au marqueur, 2 sur 3 sur
  le fond (le tirage 1 dit « Aucun point « à investiguer » » : le critère
  `ne_contient_pas` du cas est à revoir), le tirage 2 a une formule d'écart
  décalée (`#VALUE!`). **02 : 0 sur 3**, toujours `limite_outils` (6 à 9
  passages du modèle) : la recherche de la cause dépasse encore le nombre
  d'appels d'outils permis. Le nombre exact permis n'est pas connu ici.
  Cas 03 non rejoué sur `e17fe7908d72`.
- 2026-12-23, diagnostic (cas 02, prompt `e17fe7908d72`, un tirage avec
  `exposer_reflexion`, non compté dans la mesure) : même échec
  (`limite_outils`, 9 passages, 254 374 jetons d'entrée). Sur une réponse en
  erreur, le chatbot ne rend **ni la réflexion, ni le détail `controle`** :
  le diagnostic ne dit pas quels outils sont appelés, ni combien sont
  permis. Comptage fait à la place, avec les outils seuls (sans modèle) :
  l'étape 5 demandait deux lectures **par point**, et le cas 02 en a cinq ;
  une lecture de l'année sur les six comptes suivis pèse 57 Ko et est
  tronquée (220 lignes, 200 rendues), alors que la lecture du mois entier
  pèse 2,5 Ko. `excel_creer` seul : `=[Récapitulatif]-[FEC]` est traduit en
  `=B2-C2` ligne par ligne ; une case vide passe, un texte (« introuvable »)
  dans une colonne de montants donne `#VALUE!`.
- 2026-12-23, passage 4 (`abf0a0fed164` : deux lectures pour tous les
  points, écart en formule par titres de colonnes, cas 01 vérifié dans le
  classeur) : cas 01 et 02 rejoués, 3 tirages chacun. **01 : 3 sur 3,
  02 : 3 sur 3**, aucune cellule en erreur. Sur le cas 02, mars et la
  cause 1 sur les cinq points, dans les trois tirages. Le cas 02 reste près
  de la limite : 9 à 11 passages, `limite_outils` signalé une fois (classeur
  rendu quand même). Constats hors critères : (1) un total FEC faux de 2 €
  (organismes, 01 tirage 2), que les cas ne vérifient pas ; (2) sur Bêta,
  3 tirages sur 3 comparent les organismes à « total des retenues salariales
  + patronales » du récapitulatif, correspondance absente du `BESOIN.md`
  (écrite « À trancher »). Cas 03 et 04 non rejoués : ils ne passent pas par
  les étapes modifiées.
- 2026-12-23, cas 03 et 04 sur `abf0a0fed164` : **03 : 3 sur 3, 04 : 3
  sur 3**. Cette version réussit donc les 4 cas, 3 tirages chacun, avec les
  critères d'alors.
- 2026-12-23, chiffre faux (organismes, 01 tirage 2 du passage 4) : l'outil
  seul montre que le `fec_lire` unique rend les totaux **par sous-compte**
  (431000, 437100, 437200 ; 645100, 645200, 645300) : le modèle doit les
  additionner, et c'est là que 2 € se perdent (125 529,90 + 40 870,20 +
  7 298,25 = 173 698,35). Les cas 01 et 02 vérifient désormais les totaux
  FEC dans le classeur (organismes compris). Rejugés avec ces critères, les
  tirages du passage 4 donnent **01 : 0 sur 3** (deux omettent la ligne
  des organismes, un a le total faux), 02 : 3 sur 3.
- 2026-12-23, passage 5 (`6ea859c97c42`, un `fec_lire` par contrôle, total
  calculé par le serveur) : **01 : 1 sur 3, 02 : 0 sur 3**, 03 et 04 : 3 sur
  3. Cinq tirages sur six des cas 01 et 02 s'arrêtent sur `limite_outils`
  dès 5 ou 6 passages : quatre appels de plus suffisent à dépasser la
  limite, qui porte donc sur le nombre d'appels d'outils et est basse (sa
  valeur n'est toujours pas connue). Le seul classeur rendu a les cinq
  totaux justes. Piste abandonnée.
- 2026-12-23, passage 6 (`fdd5b49bec47`, autant d'appels que
  `abf0a0fed164` : le modèle recopie chaque sous-compte dans l'onglet
  « Comptes FEC », l'outil contrôle la recopie par `total_attendu`, Excel
  additionne par `SOMME.SI`) : **01 : 2 sur 3, 02 : 3 sur 3, 03 : 3 sur 3,
  04 : 3 sur 3**. Totaux FEC justes dans les 6 classeurs. L'échec de 01 est
  une omission (ligne des organismes absente du Rapprochement), pas un
  chiffre faux. 8 à 11 passages, `limite_outils` signalé 2 fois sur 6,
  classeur rendu chaque fois. Défauts hors critères : colonne Statut vide
  (02 tirage 3) ; ligne « Incomplet » dont l'écart vaut −FEC (02 tirage 1) ;
  sur Alpha, les organismes sont encore comparés au « Total des retenues »
  salarial + patronal (01 tirages 1 et 3), sur Bêta non (« À trancher »).
  Trois tirages par cas : 0 chiffre faux sur 6 classeurs ne prouve pas que
  l'erreur ne revient jamais ; la garantie tient à la construction (somme
  par Excel, recopie contrôlée par l'outil), pas à la mesure.

## Historique (ancienne méthode)

Avant le 21/12/2026, l'agent était un skill à moteur maison
(`audit/revue-paie/`, modèle appelé directement). Ses runs sont dans
`audit/revue-paie/evaluations/runs/`, et son journal dans
`audit/revue-paie/CLAUDE.md`. Meilleur résultat, sur 38 cas fictifs et avec
la garantie de preuve : v2 18/18 et 18/18, v1 20/20 et 19/20. Ces chiffres ne
se comparent pas aux essais ci-dessus, faits avec un autre moteur, d'autres
outils et un autre prompt.
