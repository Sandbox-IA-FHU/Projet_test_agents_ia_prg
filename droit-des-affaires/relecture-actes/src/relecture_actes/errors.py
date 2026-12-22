"""Exceptions propres à la relecture d'actes.

Même règle que `socle.errors` : un message ne contient jamais le texte de
l'acte, seulement des identifiants et des compteurs.
"""


class ActeError(Exception):
    """Acte Word introuvable ou illisible."""


class ReviewInputError(Exception):
    """Fiche société, liste de contrôles ou jeu d'évaluation invalide."""
