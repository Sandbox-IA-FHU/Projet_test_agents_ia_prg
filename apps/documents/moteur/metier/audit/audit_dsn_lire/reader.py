"""Lit une DSN .edi et n'en garde que les totaux du mois
(brut, net, impôt prélevé à la source, cotisations, effectif).
Le NIR et les noms sont jetés dès la lecture.

Repris du lecteur de la revue de paie
(`audit/revue-paie/src/revue_paie/dsn.py`, dépôt de l'agent). Deux écarts :
la lecture de l'encodage et l'exception sont recopiées ici, pour que l'outil
ne dépende d'aucun autre paquet ; un fichier qui déclare plusieurs mois est
refusé, au lieu d'être additionné dans le premier mois.

Minimisation (RGPD) : le fichier est lu ligne à ligne et seules les rubriques
de montant listées ici sont retenues. Les rubriques de l'individu (NIR, nom,
prénoms, adresse, contrat…) ne sont jamais conservées : on compte seulement
les blocs individu, pour l'effectif. Rien de ce qui sort de ce module ne
permet d'identifier un salarié. Test : `test_toolKeepsNoPersonalData`.

Une DSN est une suite de lignes `rubrique,'valeur'`, par exemple
`S21.G00.51.013,'2500.00'`. Les codes de rubriques ci-dessous sont ceux de la
norme DSN (cahier technique NEODES). Le 2026-12-03, l'utilisateur les a
comparés à de vraies DSN : codes, contenu et forme conformes. À revérifier à
chaque changement de norme : `audit/revue-paie/scripts/decrire_structure.py` liste les
rubriques d'un vrai fichier sans en afficher les valeurs.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path


class DsnError(Exception):
    """DSN introuvable, illisible ou incohérente.

    Le message ne contient jamais une valeur lue dans le fichier : seulement
    un nom de fichier, un numéro de ligne ou un code de rubrique.
    """


def readSourceText(path: Path) -> str:
    """Contenu du fichier, décodé en UTF-8 si possible, en Latin-1 sinon.

    Une DSN vient du logiciel de paie du client, dans l'un ou l'autre
    encodage. Latin-1 décode tout octet : un fichier mal décodé donne des
    accents faux, jamais une erreur, ce qui ne touche ni les codes ni les
    montants.
    """
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


# Déclaration
DECLARATION_NATURE = "S20.G00.05.001"  # 01 : DSN mensuelle
DECLARATION_KIND = "S20.G00.05.002"  # 01 normale, 03 annule et remplace…
DECLARED_MONTH = "S20.G00.05.005"  # JJMMAAAA : premier jour du mois déclaré
COMPANY_SIREN = "S21.G00.06.001"
ESTABLISHMENT_NIC = "S21.G00.11.001"
# Versement à un organisme : identifiant, puis montant
ORGANISM_ID = "S21.G00.20.001"
ORGANISM_PAYMENT = "S21.G00.20.005"
# Cotisation agrégée URSSAF : code de cotisation, puis montant
AGGREGATED_CODE = "S21.G00.23.001"
AGGREGATED_AMOUNT = "S21.G00.23.005"
# Début d'un bloc individu : seule sa présence est lue, jamais sa valeur
INDIVIDUAL_START = "S21.G00.30.001"
# Versement individu
NET_TAXABLE = "S21.G00.50.002"
NET_PAID = "S21.G00.50.004"
WITHHOLDING_TAX = "S21.G00.50.009"
# Rémunération : type, puis montant
PAY_KIND = "S21.G00.51.011"
PAY_AMOUNT = "S21.G00.51.013"

GROSS_PAY_KIND = "001"  # rémunération brute non plafonnée
MONTHLY_NATURE = "01"

_DECLARATION_RUBRICS = {
    DECLARATION_NATURE,
    DECLARATION_KIND,
    DECLARED_MONTH,
    COMPANY_SIREN,
    ESTABLISHMENT_NIC,
}
_IDENTIFYING_RUBRICS = _DECLARATION_RUBRICS | {ORGANISM_ID, AGGREGATED_CODE, PAY_KIND}
_AMOUNT_RUBRICS = {
    ORGANISM_PAYMENT,
    AGGREGATED_AMOUNT,
    NET_TAXABLE,
    NET_PAID,
    WITHHOLDING_TAX,
    PAY_AMOUNT,
}


@dataclass(frozen=True)
class DsnTotals:
    """Totaux d'une DSN, ou d'une somme de DSN. Aucune donnée individuelle.

    `employeeMonths` est le nombre de blocs individu : l'effectif déclaré pour
    un mois, le nombre de salariés-mois pour une somme de mois.
    """

    employeeMonths: int = 0
    grossPay: Decimal = Decimal(0)
    netTaxable: Decimal = Decimal(0)
    netPaid: Decimal = Decimal(0)
    withholdingTax: Decimal = Decimal(0)
    organismPayments: dict[str, Decimal] = field(default_factory=dict)
    aggregatedContributions: dict[str, Decimal] = field(default_factory=dict)


@dataclass(frozen=True)
class DsnDeclaration:
    """Une DSN lue : son identification et ses totaux."""

    fileName: str
    month: str  # AAAA-MM
    siret: str
    nature: str
    kind: str
    totals: DsnTotals


def readDsn(path: Path) -> DsnDeclaration:
    """Lit une DSN et n'en garde que des totaux.

    Lève `DsnError` si le fichier manque, si une ligne n'a pas la forme
    `rubrique,'valeur'`, si un montant est illisible ou si le mois déclaré
    est absent. Le message donne le fichier, la ligne et la rubrique, jamais
    la valeur.
    """
    try:
        text = readSourceText(path)
    except OSError as error:
        raise DsnError(f"DSN illisible : {path.name}. Vérifier le chemin.") from error

    header: dict[str, str] = {}
    employeeMonths = 0
    gross = netTaxable = netPaid = withholding = Decimal(0)
    organisms: dict[str, Decimal] = defaultdict(Decimal)
    aggregated: dict[str, Decimal] = defaultdict(Decimal)
    currentOrganism = currentAggregate = currentPayKind = None

    for lineNumber, line in enumerate(text.splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        rubric, separator, rawValue = line.partition(",")
        if not separator or not rubric.startswith("S"):
            raise DsnError(
                f"{path.name}, ligne {lineNumber} : forme inattendue "
                "(rubrique,'valeur' attendu). Le fichier est-il bien une DSN ?"
            )
        if rubric == INDIVIDUAL_START:
            employeeMonths += 1
            continue
        if rubric in _IDENTIFYING_RUBRICS:
            value = _unquote(rawValue)
            if rubric in _DECLARATION_RUBRICS:
                if rubric == DECLARED_MONTH and header.get(rubric, value) != value:
                    # Un envoi qui regroupe plusieurs mois : les additionner
                    # dans le premier mois fausserait tous les totaux.
                    raise DsnError(
                        f"{path.name}, ligne {lineNumber} : plusieurs mois "
                        "déclarés dans le même fichier. Une DSN par fichier."
                    )
                header.setdefault(rubric, value)
            elif rubric == ORGANISM_ID:
                currentOrganism = value
            elif rubric == AGGREGATED_CODE:
                currentAggregate = value
            elif rubric == PAY_KIND:
                currentPayKind = value
            continue
        if rubric not in _AMOUNT_RUBRICS:
            continue

        amount = _amount(rawValue, path, lineNumber, rubric)
        if rubric == ORGANISM_PAYMENT:
            organisms[_required(currentOrganism, path, lineNumber, rubric)] += amount
        elif rubric == AGGREGATED_AMOUNT:
            aggregated[_required(currentAggregate, path, lineNumber, rubric)] += amount
        elif rubric == NET_TAXABLE:
            netTaxable += amount
        elif rubric == NET_PAID:
            netPaid += amount
        elif rubric == WITHHOLDING_TAX:
            withholding += amount
        elif rubric == PAY_AMOUNT and currentPayKind == GROSS_PAY_KIND:
            gross += amount

    for mandatory in (DECLARATION_NATURE, DECLARED_MONTH):
        if mandatory not in header:
            raise DsnError(f"{path.name} : rubrique {mandatory} absente.")

    return DsnDeclaration(
        fileName=path.name,
        month=_month(header[DECLARED_MONTH], path),
        siret=header.get(COMPANY_SIREN, "") + header.get(ESTABLISHMENT_NIC, ""),
        nature=header[DECLARATION_NATURE],
        kind=header.get(DECLARATION_KIND, ""),
        totals=DsnTotals(
            employeeMonths=employeeMonths,
            grossPay=gross,
            netTaxable=netTaxable,
            netPaid=netPaid,
            withholdingTax=withholding,
            organismPayments=dict(organisms),
            aggregatedContributions=dict(aggregated),
        ),
    )


def totalsByMonth(declarations: list[DsnDeclaration]) -> dict[str, DsnTotals]:
    """Totaux des DSN mensuelles, par mois, tous établissements réunis.

    Les DSN d'une autre nature (signalements) sont écartées. Deux DSN
    mensuelles pour le même mois et le même établissement lèvent `DsnError` :
    les additionner compterait deux fois la paie, et choisir laquelle garder
    (annule et remplace) est à faire à la main, en ne laissant que la
    dernière dans le dossier.
    """
    monthly = [d for d in declarations if d.nature == MONTHLY_NATURE]
    seen: dict[tuple[str, str], str] = {}
    for declaration in monthly:
        key = (declaration.month, declaration.siret)
        if key in seen:
            raise DsnError(
                f"Deux DSN mensuelles pour {declaration.month} et le même "
                f"établissement : {seen[key]} et {declaration.fileName}. "
                "Ne garder que la dernière dans le dossier."
            )
        seen[key] = declaration.fileName

    byMonth: dict[str, DsnTotals] = {}
    for declaration in sorted(monthly, key=lambda d: d.month):
        previous = byMonth.get(declaration.month, DsnTotals())
        byMonth[declaration.month] = addTotals(previous, declaration.totals)
    return byMonth


def addTotals(left: DsnTotals, right: DsnTotals) -> DsnTotals:
    """Somme de deux totaux, organisme par organisme et code par code."""
    return DsnTotals(
        employeeMonths=left.employeeMonths + right.employeeMonths,
        grossPay=left.grossPay + right.grossPay,
        netTaxable=left.netTaxable + right.netTaxable,
        netPaid=left.netPaid + right.netPaid,
        withholdingTax=left.withholdingTax + right.withholdingTax,
        organismPayments=_addMaps(left.organismPayments, right.organismPayments),
        aggregatedContributions=_addMaps(
            left.aggregatedContributions, right.aggregatedContributions
        ),
    )


def yearTotals(byMonth: dict[str, DsnTotals]) -> DsnTotals:
    """Somme de tous les mois : `employeeMonths` y compte des salariés-mois."""
    total = DsnTotals()
    for monthTotals in byMonth.values():
        total = addTotals(total, monthTotals)
    return total


def _addMaps(left: dict[str, Decimal], right: dict[str, Decimal]) -> dict[str, Decimal]:
    merged = dict(left)
    for key, amount in right.items():
        merged[key] = merged.get(key, Decimal(0)) + amount
    return merged


def _unquote(rawValue: str) -> str:
    value = rawValue.strip()
    if len(value) >= 2 and value[0] == value[-1] == "'":
        value = value[1:-1].replace("''", "'")
    return value


def _amount(rawValue: str, path: Path, lineNumber: int, rubric: str) -> Decimal:
    try:
        return Decimal(_unquote(rawValue))
    except InvalidOperation as error:
        raise DsnError(
            f"{path.name}, ligne {lineNumber} : montant illisible dans {rubric}."
        ) from error


def _required(key: str | None, path: Path, lineNumber: int, rubric: str) -> str:
    if key is None:
        raise DsnError(
            f"{path.name}, ligne {lineNumber} : {rubric} sans la rubrique "
            "d'identification qui doit la précéder."
        )
    return key


def _month(value: str, path: Path) -> str:
    if len(value) != 8 or not value.isdigit():
        raise DsnError(
            f"{path.name} : {DECLARED_MONTH} n'a pas la forme JJMMAAAA attendue."
        )
    return f"{value[4:]}-{value[2:4]}"
