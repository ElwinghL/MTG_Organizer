"""Vue des messages des modèles (vues/messages.py) : couleur par niveau seulement vers un terminal."""

import contextlib
import io
import unittest
from unittest import mock

import aide

from vues import messages as vm


class Messages(unittest.TestCase):
    def test_couleur_du_niveau_vers_un_terminal(self):
        with mock.patch.object(vm, "USE_COLOR", True), contextlib.redirect_stdout(io.StringIO()) as out:
            vm.dire("warn", "Attention")
        self.assertEqual(out.getvalue(), "\033[33mAttention\033[0m\n")

    def test_texte_nu_hors_terminal(self):
        with mock.patch.object(vm, "USE_COLOR", False), contextlib.redirect_stdout(io.StringIO()) as out:
            vm.dire("error", "Identité vide")
        self.assertEqual(out.getvalue(), "Identité vide\n")

    def test_niveau_inconnu_refuse(self):
        with self.assertRaises(KeyError):
            vm.dire("avertissement", "x")


if __name__ == "__main__":
    unittest.main()
