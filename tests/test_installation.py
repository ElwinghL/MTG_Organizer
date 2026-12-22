"""Scripts d'installation (installer.sh, installer.ps1) et requirements.txt."""

import contextlib
import importlib.util
import io
import shutil
import subprocess
import tempfile
import unittest
from importlib.metadata import PackageNotFoundError
from pathlib import Path
from unittest import mock

RACINE = Path(__file__).resolve().parent.parent


def lanceur():
    spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
    la = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(la)
    return la


class VerificationDuLanceur(unittest.TestCase):
    def test_paquets_manquants(self):
        # version() remplacée : le test ne dépend pas des paquets installés dans le Python qui le lance ;
        # stricte, pour qu'une ligne d'option (-r) prise pour un paquet apparaisse dans les manquants
        def version(nom):
            if nom != "prompt_toolkit":
                raise PackageNotFoundError(nom)
            return "1.0"

        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "requirements.txt"
            f.write_text(
                "# commentaire\n\n-r autre.txt\nprompt_toolkit>=1.0  # présent\npaquet-absent-mtg==1.2\n",
                encoding="utf-8",
            )
            with mock.patch("importlib.metadata.version", side_effect=version):
                self.assertEqual(lanceur().paquets_manquants(f), ["paquet-absent-mtg"])

    def test_hors_du_venv_sans_venv_refuse(self):
        # le projet ne se lance jamais avec un autre Python que celui de .venv
        la = lanceur()
        err = io.StringIO()
        with (
            mock.patch.object(la, "in_venv", return_value=False),
            mock.patch.object(la, "venv_python", return_value=RACINE / "absent" / "python"),
            mock.patch.object(la, "_reexec") as reexec,
            contextlib.redirect_stderr(err),
        ):
            self.assertFalse(la.verifier_installation())
        reexec.assert_not_called()
        self.assertIn("installer", err.getvalue())

    def test_dans_le_venv_paquet_manquant_refuse(self):
        la = lanceur()
        with (
            mock.patch.object(la, "in_venv", return_value=True),
            mock.patch.object(la, "paquets_manquants", return_value=["ruff"]),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            self.assertFalse(la.verifier_installation())
        with (
            mock.patch.object(la, "in_venv", return_value=True),
            mock.patch.object(la, "paquets_manquants", return_value=[]),
        ):
            self.assertTrue(la.verifier_installation())


class Scripts(unittest.TestCase):
    @unittest.skipUnless(shutil.which("sh"), "sh absent")
    def test_installer_sh_syntaxe(self):
        r = subprocess.run(["sh", "-n", str(RACINE / "installer.sh")], capture_output=True, text=True, check=False)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_commande_de_lancement_affichee(self):
        self.assertIn(".venv/bin/python lanceur.py", (RACINE / "installer.sh").read_text(encoding="utf-8"))
        self.assertIn(r".venv\Scripts\python.exe lanceur.py", (RACINE / "installer.ps1").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
