import importlib.util
import unittest

from aide import RACINE


class DossiersDesDecks(unittest.TestCase):
    def test_dossiers_proposes_par_script(self):
        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)
        dirs = {s["entree"]: la.deck_dirs(s) for s in la.SCRIPTS if s["deck"]}
        self.assertEqual(dirs["vault"], ("decklist",))
        self.assertEqual(dirs["homogeneise"], ("decklist", "originaux"))
        self.assertEqual(dirs["manabase"], ("originaux", "decklist"))
        self.assertEqual(dirs["chaine"], ("originaux",))
        hs = next(s for s in la.SCRIPTS if s["entree"] == "homogeneise")
        self.assertIn("--illustration", {o for o, *_ in hs["options"]})

    def test_aucun_script_lancable_dans_src(self):
        # seule entrée : lanceur.py ; chaque entrée du menu est servie par controleurs/entrees.py
        from controleurs.entrees import ENTREES
        seuls = [p.relative_to(RACINE).as_posix() for p in (RACINE / "src").rglob("*.py")
                 if '__name__ == "__main__"' in p.read_text(encoding="utf-8")]
        self.assertEqual(seuls, [])
        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)
        self.assertEqual(sorted(s["entree"] for s in la.SCRIPTS if s["entree"] not in ENTREES), [])


    def test_cles_lues_par_le_menu_presentes(self):
        # « file » retiré des entrées par la refonte, mais encore lu par le menu : KeyError dès l'affichage
        import ast
        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)
        arbre = ast.parse((RACINE / "lanceur.py").read_text(encoding="utf-8"))
        lues = {n.slice.value for n in ast.walk(arbre)
                if isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str)
                and ((isinstance(n.value, ast.Name) and n.value.id in ("s", "script"))
                     or (isinstance(n.value, ast.Call) and getattr(n.value.func, "id", "") == "cur"))}
        self.assertTrue(lues)
        self.assertEqual({(s["entree"], k) for s in la.SCRIPTS for k in lues if k not in s}, set())

    def test_aucun_modele_n_importe_les_vues(self):
        # décision du 2026-12-20 : un modèle ne fabrique jamais de texte de vue, le contrôleur appelle vues/
        import re
        fautifs = [p.name for p in (RACINE / "src").glob("*.py")
                   if re.search(r"^\s*(import vues|from vues)\b", p.read_text(encoding="utf-8"), re.M)]
        self.assertEqual(fautifs, [])

    def test_erreur_inattendue_retour_au_menu(self):
        # un bug dans une entrée : diagnostic et trace, code 1, le menu reprend (pas de sortie du lanceur)
        import contextlib
        import io
        from controleurs.entrees import ENTREES
        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)

        def bug(argv):
            raise KeyError("prints")
        vraie = ENTREES["tts"]
        self.addCleanup(ENTREES.__setitem__, "tts", vraie)
        ENTREES["tts"] = bug
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(la.run_entry(["tts", "Deck"]), 1)
        self.assertIn("Entrée « tts » : erreur inattendue, KeyError : 'prints'", err.getvalue())
        self.assertIn("Traceback", err.getvalue())

if __name__ == "__main__":
    unittest.main()
