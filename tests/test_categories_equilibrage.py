"""Écran des catégories de l'équilibrage : catégorie désactivée (--sans-categorie) dans le bilan et le rapport,
choix mémorisé dans la fiche du deck, écran au clavier."""

import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from aide import AVEC_PT, carte
from test_equilibrage import PIOCHE, TERRAIN, nouvelle_session, opts, oracle_de

import equilibrage as eq
import fiche
import vues.terminal as vterm
import vues.texte as vt
from controleurs import config as cf
from controleurs import deck as ctrl


class RetraitsDuTheme(unittest.TestCase):
    def test_carte_du_seul_theme_rangee_avec_le_coeur(self):
        # Panharmonicon chez Ayula (--style etb) : entrée dans le thème, elle partait avant Bosco, du cœur
        th = eq.theme_patterns(opts(style=["landfall"]))
        texte = "Landfall — Whenever a land you control enters, gain 1 life."
        theme = [carte(f"L{i}", "Creature — Elemental", texte, edhrec=100 + i) for i in range(13)]  # 13, plancher 12
        coeur = [carte(f"Ours{i}", "Creature — Bear", "", edhrec=9000 + i) for i in range(31)]  # 31, plancher 30
        deck = [(1, c) for c in theme + coeur]
        cuts = eq.suggest_cuts(eq.bilan(deck, [], th), deck, [], th, 1)
        self.assertEqual([c["name"] for c in cuts], ["Ours30"])  # le moins bon rang des deux, pas la carte du thème


class Bilan(unittest.TestCase):
    def test_desactivee_sans_bornes_ni_plancher_fourchette_gardee(self):
        b = eq.bilan([], [], [], sans=["pioche", "coeur"])
        self.assertEqual((b["pioche"]["min"], b["pioche"]["max"], b["pioche"]["off"]), (None, None, True))
        self.assertEqual(b["pioche"]["bornes"], (10, 12))
        self.assertIsNone(b["coeur"]["floor"])
        self.assertEqual(b["ramp"]["min"], 10)  # les autres gardent leurs bornes
        # aucun ajout pour un manque de pioche, même deck vide
        self.assertNotIn("pioche", eq._deficits(b))
        self.assertIn("ramp", eq._deficits(b))

    def test_rapport_texte_dit_desactivee(self):
        b = eq.bilan([], [], [], sans=["mass"])
        lignes = vt.equilibrage_lignes(eq.report_data("D", b, [], [], [], 0, 99))
        self.assertTrue(any(ligne.startswith("  Mass removal") and "(désactivée)" in ligne for ligne in lignes))


class Fiche(unittest.TestCase):
    def test_remplace_les_anciennes_garde_le_reste(self):
        f = {"commandant": ["X"], "buts": [], "options": ["--sans-categorie", "ramp", "--bracket", "4"]}
        self.assertEqual(
            fiche.avec_sans_categories(f, ["mass", "pioche"])["options"],
            ["--bracket", "4", "--sans-categorie", "mass", "--sans-categorie", "pioche"],
        )
        self.assertEqual(fiche.avec_sans_categories(f, [])["options"], ["--bracket", "4"])


class Session(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        for p in (
            mock.patch.object(cf, "CONFIG_FILE", self.tmp / "sets_config.json"),
            mock.patch.object(cf, "DECKS_FILE", self.tmp / "decks.json"),
        ):
            p.start()
            self.addCleanup(p.stop)
        self.liste = self.tmp / "X.txt"
        self.liste.write_text("1 Chef\n1 Ours\n1 Forest\n", encoding="utf-8")
        self.cmd = carte("Chef", "Legendary Creature — Human", "", "G", edhrec=50)
        self.oracle = oracle_de(
            self.cmd,
            carte("Ours", "Creature — Bear", "", "G", edhrec=500),
            TERRAIN,
            carte("Pioche Verte", "Sorcery", PIOCHE, "G", edhrec=3),
        )

    def session(self):
        return nouvelle_session(self.liste, "X", [self.cmd], self.oracle, {}, opts(), 2)

    def test_pioche_desactivee_plus_d_ajout_et_fiche_ecrite(self):
        cf.save_decks({"X": {"commandant": ["Chef"], "buts": [], "options": ["--bracket", "3"]}})
        s = self.session()
        self.assertIn("Pioche Verte", [a["name"] for a in s.screen()["adds"]])
        self.assertTrue(next(r for r in s.categories() if r["cle"] == "pioche")["actif"])
        self.assertIsNone(s.set_categories(["pioche"]))
        self.assertNotIn("Pioche Verte", [a["name"] for a in s.screen()["adds"]])
        rang = next(r for r in s.categories() if r["cle"] == "pioche")
        self.assertEqual((rang["actif"], rang["min"]), (False, 1))  # fourchette d'origine (taille 2) affichée
        self.assertEqual(
            json.loads(cf.DECKS_FILE.read_text(encoding="utf-8"))["X"]["options"],
            ["--bracket", "3", "--sans-categorie", "pioche"],
        )

    def test_deck_sans_fiche_signale_rien_ecrit(self):
        msg = self.session().set_categories(["ramp"])
        self.assertIn("n'a pas de fiche", msg)
        self.assertFalse(cf.DECKS_FILE.exists())

    def test_choix_inchange_rien_ecrit(self):
        self.assertIsNone(self.session().set_categories([]))
        self.assertFalse(cf.DECKS_FILE.exists())

    def test_ecran_avant_le_rapport(self):
        # l'écran des catégories passe avant le rapport : celui-ci suit le choix
        cf.save_decks({"X": {"commandant": ["Chef"], "buts": [], "options": []}})
        stubs = {
            "choose_categories": lambda *a, **k: ["pioche"],
            "choose": lambda *a, **k: None,
            "choose_deck": lambda *a, **k: [],
        }
        for nom, fn in stubs.items():
            self.addCleanup(setattr, vterm, nom, getattr(vterm, nom))
            setattr(vterm, nom, fn)
        with mock.patch.object(ctrl.donnees, "reports_dir", return_value=self.tmp), redirect_stdout(io.StringIO()):
            ctrl.equilibrer(self.liste, "X", [self.cmd], self.oracle, {}, opts(), 2, interactive=True)
        self.assertIn("(désactivée)", (self.tmp / "X.equilibrage.txt").read_text(encoding="utf-8"))


class Ecran(unittest.TestCase):
    ROWS = [
        {"cle": "ramp", "n": 3, "min": 10, "max": 12, "actif": True},
        {"cle": "pioche", "n": 1, "min": 10, "max": 12, "actif": False},
        {"cle": "mass", "n": 0, "min": None, "max": 3, "actif": True},
    ]

    def clavier(self, touches):
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output import DummyOutput

        with create_pipe_input() as inp:
            inp.send_text(touches)
            return vterm.choose_categories(self.ROWS, pt_input=inp, pt_output=DummyOutput())

    @AVEC_PT
    def test_espace_bascule_entree_valide(self):
        # Espace sur Ramp : désactivée ; ↓ Pioche, Espace : réactivée ; Entrée
        self.assertEqual(self.clavier(" \x1b[B \r\x1b"), ["ramp"])

    @AVEC_PT
    def test_echap_choix_inchange(self):
        self.assertIsNone(self.clavier(" \x1b"))


if __name__ == "__main__":
    unittest.main()
