"""Tests du générateur : déterminisme et cohérence des trois sources.

Un dossier fictif sans anomalie doit se rapprocher au centime : sans quoi
une anomalie injectée plus tard serait indiscernable d'un défaut du
générateur.
"""

from revue_paie.dsn import readDsn, totalsByMonth, yearTotals
from revue_paie.fec import movementsByMonth, readFec, totalMovement
from revue_paie.fictif import (
    EMPLOYER_ACCOUNTS,
    ORGANISM_ACCOUNTS,
    RECAP_AMOUNT_COLUMN,
    URSSAF_ID,
    WITHHOLDING_ACCOUNT,
    generateDossier,
)
from revue_paie.recap import findLine, normalize, readRecap


def test_sameSeedGivesSameDossier(tmp_path):
    first = generateDossier(tmp_path / "a", seed=3)
    second = generateDossier(tmp_path / "b", seed=3)

    assert first.expected == second.expected
    assert first.fecFile.read_bytes() == second.fecFile.read_bytes()
    assert [p.read_bytes() for p in first.dsnFiles] == [
        p.read_bytes() for p in second.dsnFiles
    ]


def test_differentSeedsGiveDifferentPayrolls(tmp_path):
    first = generateDossier(tmp_path / "a", seed=3)
    second = generateDossier(tmp_path / "b", seed=4)
    assert first.expected != second.expected


def test_threeSourcesAgreeOnEveryReconciledTotal(tmp_path):
    dossier = generateDossier(tmp_path, seed=11)
    dsn = yearTotals(totalsByMonth([readDsn(p) for p in dossier.dsnFiles]))
    entries = readFec(dossier.fecFile)
    recap = readRecap(dossier.recapFile)
    amount = normalize(RECAP_AMOUNT_COLUMN)

    def credit(account: str):
        return totalMovement(movementsByMonth(entries, account)).credit

    employerDebit = sum(
        totalMovement(movementsByMonth(entries, account)).debit
        for account in EMPLOYER_ACCOUNTS.values()
    )

    assert dsn.grossPay == findLine(recap, "Salaire Brut").values[amount]
    assert dsn.netPaid == findLine(recap, "Net à payer").values[amount]
    pasLine = findLine(recap, "Impôt sur le revenu prélevé à la source - PAS")
    assert dsn.withholdingTax == pasLine.values[amount] == credit(WITHHOLDING_ACCOUNT)
    assert dsn.organismPayments[URSSAF_ID] == credit(ORGANISM_ACCOUNTS[URSSAF_ID])
    assert employerDebit == dossier.expected["charges_patronales"]


def test_fecEntriesAreBalanced(tmp_path):
    dossier = generateDossier(tmp_path, seed=11)
    entries = readFec(dossier.fecFile)
    byEntry: dict[str, int] = {}
    for entry in entries:
        cents = int((entry.debit - entry.credit) * 100)
        byEntry[entry.entryNumber] = byEntry.get(entry.entryNumber, 0) + cents

    assert all(balance == 0 for balance in byEntry.values())


def test_nextFecIsBalancedAndOpensWithDecemberDebts(tmp_path):
    from decimal import Decimal

    from revue_paie.fec import readFec

    dossier = generateDossier(tmp_path, seed=3)
    entries = readFec(dossier.nextFecFile)
    balances: dict[str, Decimal] = {}
    for entry in entries:
        balances[entry.entryNumber] = (
            balances.get(entry.entryNumber, Decimal(0)) + entry.debit - entry.credit
        )
    assert set(balances.values()) == {Decimal(0)}
    assert {e.entryDate.strftime("%Y-%m") for e in entries} == {"2025-01"}
    assert {e.journal for e in entries} == {"AN", "BQ", "PA"}
    # Les à-nouveaux du 421 sont soldés par le virement de décembre.
    net = [e for e in entries if e.account == "421000" and e.journal != "PA"]
    assert sum(e.credit - e.debit for e in net) == 0
