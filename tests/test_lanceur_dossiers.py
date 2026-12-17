import importlib.util
import unittest

from aide import RACINE


class DossiersDesDecks(unittest.TestCase):
    def test_dossiers_proposes_par_script(self):
        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)
        dirs = {s["file"]: la.deck_dirs(s) for s in la.SCRIPTS if s["deck"]}
        self.assertEqual(dirs["vault_obsidian.py"], ("decklist",))
        self.assertEqual(dirs["homogeneise_sets.py"], ("decklist", "originaux"))
        self.assertEqual(dirs["manabase.py"], ("originaux", "decklist"))
        self.assertEqual(dirs["chaine.py"], ("originaux",))
        hs = next(s for s in la.SCRIPTS if s["file"] == "homogeneise_sets.py")
        self.assertIn("--illustration", {o for o, *_ in hs["options"]})


if __name__ == "__main__":
    unittest.main()
