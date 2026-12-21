import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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
        self.assertIn("--illustration", {o for o, *_ in la.options(hs)})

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


    def test_aide_du_menu_lue_dans_les_parseurs(self):
        # l'aide du menu était une copie à la main des options : elle oubliait des options (homogeneise --ecraser)
        # et en gardait de disparues ; elle vient désormais du parseur de chaque entrée
        from controleurs.entrees import PARSEURS
        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)
        self.assertEqual(sorted(PARSEURS), sorted(s["entree"] for s in la.SCRIPTS))
        # --help sans menu doit nommer l'entrée, sinon l'usage affiché (« lanceur.py [-h] ») ne se lance pas
        self.assertEqual({e: f().prog for e, f in PARSEURS.items() if f},
                         {e: f"lanceur.py {e}" for e, f in PARSEURS.items() if f})
        par = {s["entree"]: la.options(s) for s in la.SCRIPTS}
        for entree, opts in par.items():
            self.assertEqual([o for o, _a, aide, _r in opts if not aide.strip()], [], entree)   # aucune aide vide
        noms = {e: [o for o, *_ in opts] for e, opts in par.items()}
        for e in ("chaine", "manabase"):
            self.assertNotIn("--interactif", noms[e])      # ajouté par build_command
            self.assertNotIn("--nom", noms[e])             # option interne, masquée
        self.assertIn("--interactif", noms["equilibrage"])
        self.assertEqual(noms["chaine"][:len(noms["manabase"])], noms["manabase"])    # la chaîne les passe à la manabase
        self.assertTrue({"--sans-equilibrage", "--no-vault", "--no-clipboard"} <= set(noms["chaine"]))
        self.assertIn("--ecraser", noms["homogeneise"])
        sets = {o: arg for o, arg, *_ in par["sets"]}
        self.assertEqual(sets["favori ajouter"], "CODE... [--position N]")
        self.assertEqual(sets["terrains"], "CODE")
        self.assertIn("reinitialiser", sets)
        self.assertEqual(par["cartes-custom"], [])
        biland = next(x for x in par["manabase"] if x[0] == "--biland")
        self.assertEqual((biland[1], biland[3]), ("NOM...", True))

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

class EtatDuLanceur(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        self.la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.la)

    def test_echec_d_ecriture_averti_sans_arret(self):
        # avant : except Exception: pass, les options mémorisées se perdaient sans un mot
        from controleurs import donnees
        err = io.StringIO()
        with mock.patch.object(donnees, "ecrire_texte", side_effect=OSError("disque plein")), \
                contextlib.redirect_stderr(err):
            self.la.save_state({"deck": "X", "_cache": 1})
        self.assertIn("non enregistré", err.getvalue())
        self.assertIn("disque plein", err.getvalue())

    def charger(self, etat, ancien):
        with tempfile.TemporaryDirectory() as d:
            nouveau_p, ancien_p = Path(d) / "lanceur.json", Path(d) / "ancien.json"
            for p, texte in ((nouveau_p, etat), (ancien_p, ancien)):
                if texte is not None:
                    p.write_text(texte, encoding="utf-8")
            err = io.StringIO()
            with mock.patch.object(self.la, "STATE_FILE", nouveau_p), \
                    mock.patch.object(self.la, "_OLD_STATE_FILE", ancien_p), contextlib.redirect_stderr(err):
                return self.la.load_state(), err.getvalue()

    def test_etat_illisible_averti_sans_lire_l_ancien(self):
        # avant : un lanceur.json cassé faisait relire l'ancien ~/.mtg_lanceur.json, sans un mot
        for texte in ("{coupé", "[]"):
            with self.subTest(texte):
                etat, err = self.charger(texte, '{"deck": "Ancien"}')
                self.assertEqual(etat, {})
                self.assertIn("illisible", err)

    def test_ancien_emplacement_lu_si_l_etat_manque(self):
        self.assertEqual(self.charger(None, '{"deck": "Ancien"}'), ({"deck": "Ancien"}, ""))
        self.assertEqual(self.charger(None, None), ({}, ""))


if __name__ == "__main__":
    unittest.main()
