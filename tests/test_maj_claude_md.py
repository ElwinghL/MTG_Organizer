"""Composition de CLAUDE.md : règles génériques (sous-module) puis règles du projet."""
import unittest

import aide  # noqa: F401
import maj_claude_md as m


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
        # le sous-module doit être initialisé (git submodule update --init)
        self.assertTrue(m.AMONT.exists(), m.AMONT)
        self.assertTrue(m.REGLES.exists(), m.REGLES)


if __name__ == "__main__":
    unittest.main()
