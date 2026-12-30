"""Menu Outils du lanceur (lanceur.run_menu) : complétion du champ d'options, aide de l'outil, écran au clavier."""

import importlib.util
import unittest

from aide import AVEC_PT, RACINE

F5 = "\x1b[15~"


def _lanceur():
    spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
    la = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(la)
    return la


class CompletionDuMenu(unittest.TestCase):
    def setUp(self):
        self.la = _lanceur()

    def textes(self, entree, avant, sets=()):
        return [c["text"] for c in self.la.completions_outil({"entree": entree}, avant, [], {}, list(sets))]

    def test_outil_sets_commande_puis_sous_commande_puis_codes(self):
        self.assertEqual(self.textes("sets", ""), ["liste", "favori", "interdit", "banni", "terrains", "reinitialiser"])
        self.assertEqual(self.textes("sets", "fa"), ["favori"])
        self.assertEqual(self.textes("sets", "banni "), ["ajouter", "retirer"])
        # un code déjà donné n'est plus proposé ; --position suit les codes
        self.assertEqual(self.textes("sets", "favori ajouter mh3 ", ["mh3", "ltr"]), ["ltr", "--position"])
        self.assertEqual(self.textes("sets", "terrains l", ["mh3", "ltr"]), ["ltr"])
        self.assertEqual(self.textes("sets", "liste x"), [])

    def test_mot_en_cours_remplace(self):
        (c,) = self.la.completions_outil({"entree": "sets"}, "favori aj", [], {}, [])
        self.assertEqual((c["text"], c["start_position"]), ("ajouter", -2))

    def test_option_deja_donnee_plus_proposee(self):
        self.assertIn("--dry", self.textes("relance", ""))
        self.assertNotIn("--dry", self.textes("relance", "--dry "))
        self.assertEqual(self.textes("relance", "--dry --se"), ["--seulement"])
        self.assertEqual(self.textes("relance", "--dry deck"), [])  # valeur libre en cours : rien à proposer


class AideDuMenu(unittest.TestCase):
    def test_options_cochees_et_commande(self):
        la = _lanceur()
        relance = next(s for s in la.SCRIPTS if s["entree"] == "relance")
        texte = "".join(t for _, t in la.aide_outil(relance, "--dry"))
        self.assertIn(" ✔ --dry\n", texte)
        self.assertIn("\n   --stop\n", texte)
        self.assertTrue(texte.endswith(" lanceur.py relance --dry\n"))

    def test_defilement_borne(self):
        d = _lanceur()._Defilement()
        d.compter([("", "a\nb\nc\n")])
        d.bouger(8)
        self.assertEqual(d.y, 2)
        d.bouger(-8)
        self.assertEqual(d.y, 0)
        d.y = 5
        d.compter([("", "a\n")])  # aide plus courte (autre outil) : la ligne gardée revient dedans
        self.assertEqual((d.n, d.y), (1, 0))


@AVEC_PT
class EcranDuMenu(unittest.TestCase):
    def menu(self, touches, state=None):
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output import DummyOutput

        state = {} if state is None else state
        with create_pipe_input() as inp:
            inp.send_text(touches)
            return _lanceur().run_menu(state, [], [], pt_input=inp, pt_output=DummyOutput()), state

    def test_outil_choisi_options_puis_f5(self):
        cmd, state = self.menu("\x1b[B\t--dry" + F5)
        self.assertEqual(cmd, ["relance", "--dry"])
        self.assertEqual(state, {"script": 1, "args": "--dry"})

    def test_entree_passe_au_champ_puis_lance(self):
        cmd, _ = self.menu("\r\x1b[A\r")  # ↑ dans le champ ne change pas d'outil
        self.assertEqual(cmd, ["vault"])

    def test_changer_d_outil_vide_les_options(self):
        cmd, state = self.menu("\x1b[A" + F5, {"script": 1, "args": "--dry"})
        self.assertEqual(cmd, ["vault"])
        self.assertEqual(state, {"script": 0, "args": ""})

    def test_echap_garde_le_choix_sans_lancer(self):
        cmd, state = self.menu("\x1b[B\t--stop\x1b")
        self.assertIsNone(cmd)
        self.assertEqual(state, {"script": 1, "args": "--stop"})


if __name__ == "__main__":
    unittest.main()
