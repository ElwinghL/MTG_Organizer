"""Composition de CLAUDE.md : règles génériques (.claude/regles_generiques.md) puis règles du projet."""

import importlib.util
import unittest

from aide import RACINE

# outil de développement hors des sources du programme (.claude/) : importé par son chemin
_spec = importlib.util.spec_from_file_location("maj_claude_md", RACINE / ".claude" / "maj_claude_md.py")
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)


class Composition(unittest.TestCase):
    def test_ordre_et_separation(self):
        out = m.compose("## Approach\n- a\n", "## Projet\n- b\n")
        self.assertEqual(out, m.ENTETE + "## Approach\n- a\n\n## Projet\n- b\n")

    def test_lignes_vides_en_trop_normalisees(self):
        self.assertEqual(m.compose("A\n\n\n", "\n\nB"), m.compose("A", "B"))

    def test_source_vide_ignoree(self):
        self.assertEqual(m.compose("A\n", "  \n"), m.ENTETE + "A\n")
        self.assertEqual(m.compose("", "B\n"), m.ENTETE + "B\n")

    def test_entete_signale_les_sources(self):
        self.assertIn(".claude/regles_projet.md", m.compose("A", "B"))

    def test_fichiers_reels_presents(self):
        self.assertTrue(m.AMONT.exists(), m.AMONT)
        self.assertTrue(m.REGLES.exists(), m.REGLES)


if __name__ == "__main__":
    unittest.main()
