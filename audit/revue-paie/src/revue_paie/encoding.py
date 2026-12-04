"""Lecture d'un fichier texte dont l'encodage n'est pas garanti.
Devine l'encodage d'un fichier.

Une DSN ou un FEC vient du logiciel du client : UTF-8 (avec ou sans BOM) ou
Latin-1 selon l'éditeur. On essaie UTF-8, puis Latin-1, qui décode tout
octet : un fichier mal décodé donne des accents faux, jamais une erreur, ce
qui ne touche ni les codes ni les montants.
"""

from pathlib import Path


def readSourceText(path: Path) -> str:
    """Contenu du fichier, décodé en UTF-8 si possible, en Latin-1 sinon."""
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("latin-1")
