"""Configuration de pytest commune à tout le dépôt.

En mode `--import-mode=importlib`, pytest nomme `socle.tests.conftest` le
fichier `socle/tests/conftest.py`, et charge le dossier `socle/` comme module
parent `socle`, qui masquerait le vrai paquet (`socle/src/socle`). Importer le
paquet ici, avant toute collecte, l'inscrit le premier dans `sys.modules`.
"""

import socle  # noqa: F401
