"""Scripts d'installation (installer.sh, installer.ps1) et requirements.txt."""
import ast
import re
import shutil
import subprocess
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def noms_requis():
    lignes = (RACINE / "requirements.txt").read_text(encoding="utf-8").splitlines()
    return {re.split(r"[<>=!~ ;\[]", l.strip(), maxsplit=1)[0].lower()
            for l in lignes if l.strip() and not l.lstrip().startswith("#")}


class Requirements(unittest.TestCase):
    def test_contient_les_paquets_du_lanceur(self):
        # Tant que le lanceur a sa propre liste, les deux doivent installer les mêmes paquets.
        arbre = ast.parse((RACINE / "lanceur.py").read_text(encoding="utf-8"))
        listes = [ast.literal_eval(n.value) for n in arbre.body if isinstance(n, ast.Assign)
                  and any(getattr(c, "id", None) == "VENV_PACKAGES" for c in n.targets)]
        if not listes:
            self.skipTest("lanceur.py n'a plus VENV_PACKAGES")
        self.assertLessEqual({p.lower() for p in listes[0]}, noms_requis())


class Scripts(unittest.TestCase):
    @unittest.skipUnless(shutil.which("sh"), "sh absent")
    def test_installer_sh_syntaxe(self):
        r = subprocess.run(["sh", "-n", str(RACINE / "installer.sh")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_commande_de_lancement_affichee(self):
        self.assertIn(".venv/bin/python lanceur.py", (RACINE / "installer.sh").read_text(encoding="utf-8"))
        self.assertIn(r".venv\Scripts\python.exe lanceur.py", (RACINE / "installer.ps1").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
