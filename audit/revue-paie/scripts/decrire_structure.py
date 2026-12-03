"""Décrit la structure de vrais fichiers sources sans en afficher les valeurs.

À lancer sur le poste ou le serveur où se trouvent les fichiers (dans
`data/`), pour vérifier que les lecteurs du skill les comprendront. La
sortie se relit puis se transmet : elle ne contient ni montant, ni NIR, ni
nom, ni libellé d'écriture ou de ligne de récapitulatif.

- DSN : chaque rubrique, son nombre d'occurrences et la forme de ses valeurs
  (« chiffres(13) », « montant », « texte »).
- FEC : séparateur, encodage, colonnes, nombre de lignes, et les numéros de
  comptes généraux entièrement numériques (les autres sont seulement comptés :
  ils peuvent contenir un nom).
- Récapitulatif : feuilles, ligne d'en-tête, colonnes, nombre de lignes, de
  lignes avec code, en retrait, et de libellés répétés.

    python audit/revue-paie/scripts/decrire_structure.py --dsn data/paie/*.edi
    python audit/revue-paie/scripts/decrire_structure.py --fec data/paie/FEC.txt
    python audit/revue-paie/scripts/decrire_structure.py --recap data/paie/recap.xlsx
"""

import argparse
import re
from collections import Counter, defaultdict
from pathlib import Path

import openpyxl

from revue_paie.encoding import readSourceText
from revue_paie.recap import LABEL, normalize

_AMOUNT = re.compile(r"^-?\d+\.\d{1,2}$")


def valueShape(value: str) -> str:
    """Forme d'une valeur, sans la valeur."""
    if not value:
        return "vide"
    if value.isdigit():
        return f"chiffres({len(value)})"
    if _AMOUNT.match(value):
        return "montant"
    return "texte"


def describeDsn(paths: list[Path]) -> None:
    counts: Counter[str] = Counter()
    shapes: dict[str, set[str]] = defaultdict(set)
    for path in paths:
        for line in readSourceText(path).splitlines():
            rubric, separator, raw = line.strip().partition(",")
            if not separator:
                counts["(ligne sans virgule)"] += 1
                continue
            counts[rubric] += 1
            shapes[rubric].add(valueShape(raw.strip().strip("'")))
    print(f"DSN : {len(paths)} fichier(s), {len(counts)} rubriques distinctes")
    for rubric in sorted(counts):
        print(
            f"  {rubric:<18} {counts[rubric]:>7}  {', '.join(sorted(shapes[rubric]))}"
        )


def describeFec(path: Path) -> None:
    raw = path.read_bytes()
    try:
        raw.decode("utf-8-sig")
        encoding = "utf-8"
    except UnicodeDecodeError:
        encoding = "autre que utf-8 (latin-1 ?)"
    lines = readSourceText(path).splitlines()
    header = lines[0] if lines else ""
    separator = "\t" if "\t" in header else "|" if "|" in header else None
    print(f"FEC : {path.name}, encodage {encoding}, {len(lines) - 1} lignes")
    if separator is None:
        print("  séparateur non reconnu (ni tabulation ni barre verticale)")
        return
    columns = [c.strip() for c in header.split(separator)]
    print(
        f"  séparateur : {'tabulation' if separator == chr(9) else 'barre verticale'}"
    )
    print(f"  colonnes : {', '.join(columns)}")
    lowered = [c.lower() for c in columns]
    if "comptenum" not in lowered:
        return
    accountColumn = lowered.index("comptenum")
    accounts: Counter[str] = Counter()
    nonNumeric = 0
    for line in lines[1:]:
        fields = line.split(separator)
        if len(fields) <= accountColumn:
            continue
        account = fields[accountColumn].strip()
        if account.isdigit():
            accounts[account] += 1
        else:
            nonNumeric += 1
    print(f"  comptes non numériques (non affichés) : {nonNumeric} lignes")
    for account in sorted(accounts):
        if account[0] in "46":
            print(f"  {account:<12} {accounts[account]:>7} lignes")


def describeRecap(path: Path) -> None:
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        print(
            f"Récapitulatif : {path.name}, feuilles : {', '.join(workbook.sheetnames)}"
        )
        for sheet in workbook.worksheets:
            rows = list(sheet.iter_rows(values_only=True))
            headerIndex = next(
                (
                    i
                    for i, cells in enumerate(rows[:30])
                    if any(c is not None and normalize(str(c)) == LABEL for c in cells)
                ),
                None,
            )
            if headerIndex is None:
                print(
                    f"  feuille {sheet.title} : pas d'en-tête « Libellé », "
                    f"{len(rows)} lignes"
                )
                continue
            header = [str(c) if c is not None else "" for c in rows[headerIndex]]
            labelColumn = [normalize(c) for c in header].index(LABEL)
            body = [r for r in rows[headerIndex + 1 :] if any(c is not None for c in r)]
            labels = [str(r[labelColumn]) for r in body if r[labelColumn] is not None]
            repeated = sum(
                1 for n in Counter(normalize(x) for x in labels).values() if n > 1
            )
            withCode = sum(1 for r in body if r[0] not in (None, ""))
            indented = sum(1 for x in labels if x != x.lstrip())
            print(f"  feuille {sheet.title} : en-tête ligne {headerIndex + 1}")
            print(f"    colonnes : {' | '.join(header)}")
            print(
                f"    lignes : {len(body)}, avec une 1re colonne remplie : {withCode}"
            )
            print(f"    en retrait : {indented}, libellés répétés : {repeated}")
    finally:
        workbook.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dsn", nargs="+", type=Path, default=[])
    parser.add_argument("--fec", type=Path)
    parser.add_argument("--recap", type=Path)
    arguments = parser.parse_args()
    if not (arguments.dsn or arguments.fec or arguments.recap):
        parser.error("donner au moins --dsn, --fec ou --recap")
    if arguments.dsn:
        describeDsn(arguments.dsn)
    if arguments.fec:
        describeFec(arguments.fec)
    if arguments.recap:
        describeRecap(arguments.recap)


if __name__ == "__main__":
    main()
