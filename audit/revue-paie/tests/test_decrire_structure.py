"""Le script de description ne doit afficher aucune valeur des fichiers."""

import importlib.util
from pathlib import Path

from revue_paie.fictif import generateDossier

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "decrire_structure.py"


def _script():
    spec = importlib.util.spec_from_file_location("decrire_structure", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_descriptionShowsNoWitnessAndNoAmount(tmp_path, capsys):
    dossier = generateDossier(tmp_path, seed=5)
    script = _script()

    script.describeDsn(list(dossier.dsnFiles))
    script.describeFec(dossier.fecFile)
    script.describeRecap(dossier.recapFile)
    output = capsys.readouterr().out

    assert [w for w in dossier.witnesses if w in output] == []
    amounts = [str(v) for k, v in dossier.expected.items() if k != "salaries_mois"]
    assert [a for a in amounts if a in output] == []
    assert "S21.G00.30.001" in output  # la rubrique est décrite, pas sa valeur
    assert "chiffres(13)" in output


def test_valueShapeHidesTheValue():
    script = _script()
    assert script.valueShape("1234567890123") == "chiffres(13)"
    assert script.valueShape("2500.00") == "montant"
    assert script.valueShape("TEMOINNOM01") == "texte"
