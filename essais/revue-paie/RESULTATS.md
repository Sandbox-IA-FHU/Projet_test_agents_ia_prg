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

## Historique (ancienne méthode)

Avant le 21/12/2026, l'agent était un skill à moteur maison
(`audit/revue-paie/`, modèle appelé directement). Ses runs sont dans
`audit/revue-paie/evaluations/runs/`, et son journal dans
`audit/revue-paie/CLAUDE.md`. Meilleur résultat, sur 38 cas fictifs et avec
la garantie de preuve : v2 18/18 et 18/18, v1 20/20 et 19/20. Ces chiffres ne
se comparent pas aux essais ci-dessus, faits avec un autre moteur, d'autres
outils et un autre prompt.
