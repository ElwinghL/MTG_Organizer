import ast
import contextlib
import importlib.util
import io
import re
import unittest

from aide import RACINE

import atelier as at
from controleurs.entrees import ENTREES, PARSEURS


class EntreesDuLanceur(unittest.TestCase):
    def test_aucun_script_lancable_dans_src(self):
        # seule entrée : lanceur.py ; chaque entrée du menu est servie par controleurs/entrees.py

        seuls = [
            p.relative_to(RACINE).as_posix()
            for p in (RACINE / "src").rglob("*.py")
            if '__name__ == "__main__"' in p.read_text(encoding="utf-8")
        ]
        self.assertEqual(seuls, [])
        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)
        self.assertEqual(sorted(s["entree"] for s in la.SCRIPTS if s["entree"] not in ENTREES), [])

    def test_aide_du_menu_lue_dans_les_parseurs(self):
        # l'aide du menu était une copie à la main des options : elle oubliait des options (homogeneise --ecraser)
        # et en gardait de disparues ; elle vient désormais du parseur de chaque entrée

        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)

        # chaque entrée est un outil du menu Outils ou une action de la fiche de deck, sauf doc : lancée par la CI
        self.assertEqual(
            sorted(PARSEURS),
            sorted({s["entree"] for s in la.SCRIPTS} | {e for e, _l in at.ACTIONS.values()} | {"doc"}),
        )
        # --help sans menu doit nommer l'entrée, sinon l'usage affiché (« lanceur.py [-h] ») ne se lance pas
        self.assertEqual(
            {e: f().prog for e, f in PARSEURS.items() if f}, {e: f"lanceur.py {e}" for e, f in PARSEURS.items() if f}
        )
        par = {e: la.options({"entree": e}) for e in PARSEURS}
        for entree, opts in par.items():
            self.assertEqual([o for o, _a, aide, _r in opts if not aide.strip()], [], entree)  # aucune aide vide
        noms = {e: [o for o, *_ in opts] for e, opts in par.items()}
        for e in ("chaine", "manabase"):
            self.assertNotIn("--interactif", noms[e])  # ajouté par l'atelier (atelier.commande)
            self.assertNotIn("--nom", noms[e])  # option interne, masquée
        self.assertIn("--interactif", noms["equilibrage"])
        self.assertEqual(noms["chaine"][: len(noms["manabase"])], noms["manabase"])  # la chaîne les passe à la manabase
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

        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)
        arbre = ast.parse((RACINE / "lanceur.py").read_text(encoding="utf-8"))
        lues = {
            n.slice.value
            for n in ast.walk(arbre)
            if isinstance(n, ast.Subscript)
            and isinstance(n.slice, ast.Constant)
            and isinstance(n.slice.value, str)
            and (
                (isinstance(n.value, ast.Name) and n.value.id in ("s", "script"))
                or (isinstance(n.value, ast.Call) and getattr(n.value.func, "id", "") == "cur")
            )
        }
        self.assertTrue(lues)
        self.assertEqual({(s["entree"], k) for s in la.SCRIPTS for k in lues if k not in s}, set())

    def test_aucun_modele_n_importe_les_vues(self):
        # décision du 2026-12-20 : un modèle ne fabrique jamais de texte de vue, le contrôleur appelle vues/

        fautifs = [
            p.name
            for p in (RACINE / "src").glob("*.py")
            if re.search(r"^\s*(import vues|from vues)\b", p.read_text(encoding="utf-8"), re.MULTILINE)
        ]
        self.assertEqual(fautifs, [])

    def test_erreur_inattendue_retour_au_menu(self):
        # un bug dans une entrée : diagnostic et trace, code 1, le menu reprend (pas de sortie du lanceur)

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


class ModelesSansConsole(unittest.TestCase):
    def test_aucune_entree_sortie_console_dans_les_modeles(self):
        # les modèles (src/*.py) calculent : ils parlent par la fonction dire que le contrôleur leur passe et signalent
        # une entrée refusée par EntreeInvalideError ; console, saisie et couleurs restent aux contrôleurs et à la vue
        interdits = {"print", "input", "sys.exit", "sys.stdout", "sys.stderr"}
        trouves = []
        for p in sorted((RACINE / "src").glob("*.py")):
            for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
                if isinstance(n, (ast.Name, ast.Attribute)) and ast.unparse(n) in interdits:
                    trouves.append(f"{p.name}:{n.lineno} {ast.unparse(n)}")
                elif isinstance(n, ast.Constant) and isinstance(n.value, str) and "\x1b" in n.value:
                    trouves.append(f"{p.name}:{n.lineno} séquence ANSI")
        self.assertEqual(trouves, [])


if __name__ == "__main__":
    unittest.main()
