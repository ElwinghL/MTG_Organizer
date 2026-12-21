"""Chemins cliquables (OSC 8) : seulement vers un terminal, jamais dans une sortie redirigée."""
import io
import unittest
from pathlib import Path
from unittest import mock

import aide  # noqa: F401  (src/ dans le chemin d'import)

import scryfall_bulk as sb


class FauxTerminal(io.StringIO):
    def isatty(self):
        return True


class Lien(unittest.TestCase):
    def test_sortie_redirigee_texte_seul(self):
        with mock.patch("sys.stdout", io.StringIO()):
            self.assertEqual(sb.lien(Path("rapports/x.txt")), "rapports/x.txt")

    def test_terminal_lien_vers_le_chemin_absolu(self):
        with mock.patch("sys.stdout", FauxTerminal()):
            uri = Path("rapports/x.txt").resolve().as_uri()
            self.assertEqual(sb.lien(Path("rapports/x.txt")),
                             f"\033]8;;{uri}\033\\rapports/x.txt\033]8;;\033\\")


if __name__ == "__main__":
    unittest.main()
