"""Relecture d'actes de droit des affaires au format Word.

Point d'entrée : `relecture_actes.relecture.reviewActe`. La boucle, le client
et la validation viennent de `socle`.
"""

from pathlib import Path

# Dossier du skill : prompts/, controles/ et evaluations/ y vivent. Les
# chemins de ces fichiers, dans la ligne de commande comme dans les fichiers
# de run, sont relatifs à ce dossier, d'où que l'on lance les scripts.
SKILL_DIR = Path(__file__).resolve().parents[2]


def skillPath(value: str) -> Path:
    """Un chemin relatif est lu depuis le dossier du skill."""
    path = Path(value)
    return path if path.is_absolute() else SKILL_DIR / path


def skillRelative(path: Path) -> str:
    """Le chemin tel qu'on le consigne dans un run : relatif au skill."""
    try:
        return path.resolve().relative_to(SKILL_DIR).as_posix()
    except ValueError:
        return path.as_posix()
