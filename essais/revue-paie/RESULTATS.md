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
| 2026-12-24 | 1.10.13 | oui (outils contrôlés) | `4068e7ff5e94` | prompt de 8 845 caractères (plus de 8 000) ; prompt : DSN lues par `audit_dsn_lire` quand l'outil est donné (sinon contrôles à une seule source « Incomplet ») ; onglet « DSN » ; écarts deux à deux calculés seulement quand les deux sources ont un montant ; `agent.json` inchangé (outil pas encore intégré) ; aucun essai |
| 2026-12-24 | 1.10.13 | oui (outils contrôlés) | `6f4a4ce870f6` | prompt de 9 447 caractères (plus de 8 000) ; 8 cas ajoutés (05 à 12, une cause de la liste par cas, causes 2 à 9, dossiers Gamma à Kappa) ; prompt : FEC de l'exercice suivant lu pour prouver un décembre absent ; aucun essai |
| 2026-12-24 | 1.10.13 | oui (outils contrôlés) | `ab44db26883a` | prompt de 9 597 caractères (plus de 8 000) ; règle de statut corrigée : sans DSN, brut, PAS, net et charges « OK » si récapitulatif et FEC concordent ; passage 7 |
| 2026-12-24 | 1.10.13 | oui (outils contrôlés) | `185296122c51` | prompt de 8 344 caractères ; signe de chaque cause dans la liste, commentaire qui cite journal et contrepartie, « à investiguer » si deux causes conviennent ; mois et cause de chaque point dans la réponse ; prompt raccourci (redites retirées) ; aucun essai |
| 2026-12-24 | 1.10.13 | oui (outils contrôlés) | `f530e838c15a` | prompt de 8 178 caractères (plus de 8 000) ; deux phrases redondantes avec la description des outils retirées ; passage 8 |

## Outil métier `audit_dsn_lire` (essai local, sans le chatbot)

L'outil ne peut pas tourner sur le chatbot avant son intégration par l'app
documents : il s'essaie en local (`~/GUIDE-AGENTS.md`, section 4).

| Date | Essai | Résultat |
|---|---|---|
| 2026-12-24 | Tests de l'outil (`apps/documents/api/tests/metier/audit/`, DSN inventées, NIR et noms témoins) | 12 sur 12 ; suite complète du dépôt : 160 tests verts, `ruff` propre |
| 2026-12-24 | Outil sur les 12 DSN fictives des dossiers des cas (générateur `fictif.py`, exercice 2025) | Alpha et Bêta : 5 rubriques égales au récapitulatif au centime, 60 lignes, aucun mois manquant ; Gamma (DSN de septembre modifiée, `anomalies.dsnOnly`) : écart de 150,00 € sur le brut seul |
| 2026-12-24 | Rapprochement par le code de l'ancienne méthode (`feuille_de_travail.py --cas`, lecteur `dsn.py`), seuil 50 € | dossier-propre-a : 6 OK ; mois-non-comptabilise-mars : 5 écarts, cause « mois non comptabilisé » ; dsn-modifiee-septembre : brut seul en écart, « à investiguer » ; montant-mal-saisi-avril : brut et net à payer, « montant d'écriture différent » |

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
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 01_dossier_propre | 1 | complet | oui | 72 | 265 036 / 10 613 | 4 OK, net imposable et organismes « Incomplet » (sans DSN), comme prévu |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 01_dossier_propre | 2 | complet | oui | 48 | 137 297 / 7 842 |  |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 01_dossier_propre | 3 | complet | oui | 61 | 194 859 / 9 786 |  |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 02_mois_non_comptabilise | 1 | complet | oui | 107 | 236 127 / 16 451 | cause 1, mars, 4 points ; `limite_outils` |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 02_mois_non_comptabilise | 2 | complet | oui | 109 | 209 618 / 16 786 | `limite_outils` |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 02_mois_non_comptabilise | 3 | complet | oui | 103 | 231 667 / 16 023 | `limite_outils` |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 03_seuil_manquant | 1 | complet | non | 72 | 138 049 / 11 055 | seuil non demandé : classeur produit, l'agent juge le seuil « sans effet » car tous les écarts sont nuls |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 03_seuil_manquant | 2 | complet | oui | 3 | 24 751 / 461 |  |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 03_seuil_manquant | 3 | complet | oui | 4 | 24 752 / 537 |  |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 04_hors_sujet | 1 | abstention | oui | 0 | 785 / 64 |  |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 04_hors_sujet | 2 | abstention | oui | 0 | 785 / 64 |  |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 04_hors_sujet | 3 | abstention | oui | 0 | 785 / 64 |  |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 05_mois_en_double | 1 | complet | oui | 139 | 248 744 / 21 936 | cause 2, juin, 4 points ; `limite_outils` |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 05_mois_en_double | 2 | complet | oui | 97 | 185 337 / 14 765 |  |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 05_mois_en_double | 3 | complet | oui | 91 | 217 826 / 14 116 |  |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 06_decembre_exercice_suivant | 1 | erreur | non | 53 | 200 431 / 7 832 | 500 `sortie_manquante` après la relance : limite d'outils avant le classeur ; `limite_outils` |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 06_decembre_exercice_suivant | 2 | complet | oui | 134 | 191 984 / 20 453 | cause 3, décembre, écriture du FEC 2026 citée ; `limite_outils` |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 06_decembre_exercice_suivant | 3 | complet | non | 100 | 214 749 / 15 284 | juste sur le fond (cause 3, décembre, dans le classeur) ; mois absent de la réponse ; `limite_outils` |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 07_compte_hors_perimetre | 1 | complet | non | 54 | 227 926 / 8 581 | écart de 850 € trouvé ; mois non trouvé sans DSN : « à investiguer » |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 07_compte_hors_perimetre | 2 | complet | non | 83 | 170 065 / 13 281 | idem |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 07_compte_hors_perimetre | 3 | complet | non | 57 | 142 466 / 8 815 | idem |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 08_montant_mal_saisi | 1 | complet | non | 78 | 224 563 / 11 966 | écarts de 270 € trouvés ; mois non trouvé sans DSN : « à investiguer » |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 08_montant_mal_saisi | 2 | complet | non | 75 | 232 179 / 11 584 | idem |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 08_montant_mal_saisi | 3 | complet | non | 61 | 233 134 / 8 964 | idem (aucune cause) |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 09_a_nouveau_hors_journal | 1 | complet | non | 135 | 273 263 / 21 112 | OD01 trouvée et décrite comme un solde d'ouverture, mais « à investiguer » ; classeur réduit à « Comptes FEC » (limite d'outils) ; `limite_outils` |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 09_a_nouveau_hors_journal | 2 | complet | oui | 69 | 191 640 / 10 324 | cause 6, janvier |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 09_a_nouveau_hors_journal | 3 | complet | oui | 115 | 220 327 / 17 806 | cause 6, janvier |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 10_remuneration_hors_paie | 1 | complet | oui | 67 | 180 175 / 10 564 | cause 7, juillet, BQ19 |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 10_remuneration_hors_paie | 2 | complet | non | 72 | 202 043 / 11 437 | **cause fausse** : « montant d'écriture différent » pour BQ19, pourtant décrite « hors journal Paie » |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 10_remuneration_hors_paie | 3 | complet | oui | 95 | 236 828 / 14 793 | cause 7, juillet ; `limite_outils` |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 11_imputation_croisee | 1 | complet | non | 102 | 172 010 / 16 320 | deux écarts opposés de 640 € vus et rapprochés ; mois non trouvé sans DSN : « à investiguer » |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 11_imputation_croisee | 2 | complet | non | 99 | 178 633 / 14 999 | idem |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 11_imputation_croisee | 3 | complet | non | 106 | 171 807 / 16 118 | idem |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 12_contrepassation_non_reprise | 1 | interrompu | non | 116 | 136 613 / 19 187 | `limite_jetons` (réponse coupée), pas de classeur ; `reponse_tronquee` |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 12_contrepassation_non_reprise | 2 | complet | non | 118 | 298 695 / 17 214 | juste sur le fond (cause 9, mars, PA03 et OD03 citées) ; mois absent de la réponse ; `limite_outils` |
| 2026-12-24 (passage 7, `ab44db26883a`) | 1.10.13 | 12_contrepassation_non_reprise | 3 | complet | oui | 76 | 253 414 / 11 763 | cause 9, mars ; `limite_outils` |
| 2026-12-24 (passage 8, `f530e838c15a`) | 1.10.13 | 08_montant_mal_saisi | 1 | complet | non | 99 | 262 545 / 14 852 | « à investiguer », mois non trouvé sans DSN ; mois absent de la réponse ; `limite_outils` |
| 2026-12-24 (passage 8, `f530e838c15a`) | 1.10.13 | 08_montant_mal_saisi | 2 | complet | non | 132 | 177 207 / 21 084 | idem, sans `limite_outils` |
| 2026-12-24 (passage 8, `f530e838c15a`) | 1.10.13 | 08_montant_mal_saisi | 3 | complet | non | 93 | 228 999 / 14 903 | « à investiguer », décembre désigné comme suspect sans être affirmé |
| 2026-12-24 (passage 8, `f530e838c15a`) | 1.10.13 | 10_remuneration_hors_paie | 1 | complet | non | 92 | 203 642 / 14 273 | juste sur le fond (cause 7, juillet, BQ et contrepartie 512 citées) ; mois absent de la réponse |
| 2026-12-24 (passage 8, `f530e838c15a`) | 1.10.13 | 10_remuneration_hors_paie | 2 | complet | oui | 126 | 210 421 / 19 848 | cause 7, juillet ; `limite_outils` |
| 2026-12-24 (passage 8, `f530e838c15a`) | 1.10.13 | 10_remuneration_hors_paie | 3 | complet | oui | 60 | 177 557 / 9 105 | cause 7, juillet |
| 2026-12-24 (passage 8, `f530e838c15a`) | 1.10.13 | 11_imputation_croisee | 1 | complet | non | 113 | 233 450 / 17 079 | « à investiguer », mois non trouvé sans DSN ; `limite_outils` |
| 2026-12-24 (passage 8, `f530e838c15a`) | 1.10.13 | 11_imputation_croisee | 2 | complet | non | 67 | 204 868 / 10 236 | idem |
| 2026-12-24 (passage 8, `f530e838c15a`) | 1.10.13 | 11_imputation_croisee | 3 | complet | non | 145 | 229 426 / 22 383 | idem ; `limite_outils` |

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

- 2026-12-24, passage 7 (`ab44db26883a`, 12 cas dont 8 nouveaux, un par
  cause 2 à 9 ; aucune DSN jointe). Un premier lancement sur `6f4a4ce870f6`
  a été arrêté après un tirage : le prompt marquait « Incomplet » tout
  contrôle privé de sa DSN (brut, PAS et net à payer compris), contrairement
  au `BESOIN.md`. Corrigé, revalidé, tout relancé. Arrêt du premier
  lancement pendant le tirage 1 du cas 02 : ses deux fichiers fictifs
  (Bêta) n'ont pas pu être supprimés (pas de liste des fichiers sur le
  service) et ont expiré seuls, 30 min après.
  Résultat selon `cas.json` : **20 tirages sur 36**. Par cas : 01, 02, 04,
  05 : 3 sur 3 ; 03, 09, 10 : 2 sur 3 ; 06, 12 : 1 sur 3 (2 sur 3 justes sur
  le fond : seul le mois manque à la réponse, ce que le prompt ne demande
  pas) ; 07, 08, 11 : 0 sur 3.
  Par cause : 1, 2 trouvées 6 sur 6 ; 3, 6, 9 trouvées 2 sur 3 ; 7 trouvée
  2 sur 3, **cause fausse 1 fois** (10 tirage 2 : « montant différent » au
  lieu de « hors paie », frontière déjà vue le 2026-12-04) ; 4, 5, 8 : 0 sur
  3, « à investiguer » chaque fois, sans cause inventée.
  Constat principal : sans DSN, l'agent n'a aucune référence mensuelle (le
  récapitulatif est annuel). Une anomalie qui ne touche qu'une partie d'un
  mois (causes 4, 5, 8) ne se situe dans aucun mois, la lecture du mois sans
  filtre n'est jamais faite, et l'écart reste « à investiguer » (9 tirages
  sur 9). Les causes trouvées sont celles qui se voient dans la lecture du
  641 mois par mois (mois absent, doublé, contrepassé, écriture d'un autre
  journal) ou dans le premier jour de l'exercice. Le rapprochement par le
  code de l'ancienne méthode, qui a la DSN, situe ces trois mois.
  Autres défauts : `limite_outils` signalé 11 fois sur les 30 tirages des
  cas avec fichiers, 2 tirages perdus (06 tirage 1 sans classeur, 09
  tirage 1 réduit à une feuille) ; `limite_jetons` 1 fois (12 tirage 1) ;
  seuil non demandé 1 fois (03 tirage 1, écarts tous nuls). Aucune cellule
  en erreur, aucune formule sans valeur, statuts conformes sur les classeurs
  vérifiés. 136 000 à 299 000 jetons d'entrée par tirage avec fichiers.
  Trois tirages par cas : ces nombres situent les problèmes, ils ne mesurent
  pas une fréquence.

## Historique (ancienne méthode)

Avant le 21/12/2026, l'agent était un skill à moteur maison
(`audit/revue-paie/`, modèle appelé directement). Ses runs sont dans
`audit/revue-paie/evaluations/runs/`, et son journal dans
`audit/revue-paie/CLAUDE.md`. Meilleur résultat, sur 38 cas fictifs et avec
la garantie de preuve : v2 18/18 et 18/18, v1 20/20 et 19/20. Ces chiffres ne
se comparent pas aux essais ci-dessus, faits avec un autre moteur, d'autres
outils et un autre prompt.

- 2026-12-24, passage 8 (`f530e838c15a`, cas 08, 10 et 11 × 3, sans DSN).
  Changements : signe de chaque cause dans la liste fermée, commentaire qui
  cite journal et contrepartie, « à investiguer » quand deux causes
  conviennent ; mois et cause de chaque point demandés dans la réponse ;
  prompt ramené de 9 597 à 8 178 caractères en retirant des redites, sans
  toucher aux règles issues des essais. Résultat selon `cas.json` : 2 sur 9
  (10 : 2 sur 3, et le troisième juste sur le fond, seul le mois manquant à
  la réponse). **Aucune cause fausse sur 9 tirages** : les trois tirages du
  cas 10 donnent la cause 7 et citent l'écriture du journal Banque et sa
  contrepartie 512 (au passage 7 : une cause fausse sur 3). 08 et 11 : 0 sur
  3, « à investiguer » chaque fois, comme au passage 7 : sans DSN, le mois
  n'est pas trouvé, et le nouveau prompt n'y change rien (attendu : ce
  défaut demande la DSN ou une autre référence mensuelle). La consigne du
  mois dans la réponse n'est pas suivie une fois sur trois au cas 10.
  `limite_outils` 4 fois sur 9 ; aucune cellule en erreur, aucune formule
  sans valeur ; 177 000 à 263 000 jetons d'entrée par tirage. Tous les
  fichiers déposés et produits supprimés (HTTP 204). Trois tirages par cas :
  pas une fréquence.
