"""Exceptions propres à la revue de paie.

Un message ne contient jamais une valeur lue dans un fichier source (NIR,
nom, montant, libellé d'écriture) : seulement un nom de fichier, un numéro de
ligne, un code de rubrique ou un nom de colonne.
"""


class DsnError(Exception):
    """DSN introuvable, illisible ou incohérente."""


class FecError(Exception):
    """FEC introuvable ou hors du format de l'article A47 A-1 du LPF."""


class RecapError(Exception):
    """Récapitulatif de paie introuvable ou sans tableau reconnaissable."""


class ControlsError(Exception):
    """Fichier de contrôles du rapprochement invalide."""


class WorkpaperError(Exception):
    """Feuille de travail impossible à écrire."""


class EvaluationError(Exception):
    """Jeu d'évaluation illisible ou incohérent."""
