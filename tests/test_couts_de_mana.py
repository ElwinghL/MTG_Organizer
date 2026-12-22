"""Symboles de mana (pips), symboles « durs » et besoins Karsten."""

import unittest

import aide  # noqa: F401  (accès à src/)

import manabase as mb


class Pips(unittest.TestCase):
    def test_cout_vide_ou_absent(self):
        zero = dict.fromkeys("WUBRG", 0.0)
        self.assertEqual(mb.pips(""), zero)
        self.assertEqual(mb.pips(None), zero)

    def test_generique_et_x_ignores(self):
        self.assertEqual(sum(mb.pips("{X}{X}{3}{C}").values()), 0)

    def test_symboles_simples_additionnes(self):
        p = mb.pips("{2}{G}{G}{U}")
        self.assertEqual((p["G"], p["U"]), (2, 1))

    def test_hybride_partage_en_deux(self):
        p = mb.pips("{W/U}")
        self.assertEqual((p["W"], p["U"]), (0.5, 0.5))

    def test_hybride_generique_et_phyrexian(self):
        # {2/W} et {G/P} : seule la partie colorée compte, pour sa fraction
        p = mb.pips("{2/W}{G/P}")
        self.assertEqual((p["W"], p["G"]), (0.5, 0.5))


class PipsDurs(unittest.TestCase):
    def test_hors_identite_ignores(self):
        self.assertEqual(mb.hard_pips("{W}{U}{B}", {"W", "B"}), ["W", "B"])

    def test_hybride_jamais_dur(self):
        self.assertEqual(mb.hard_pips("{W/U}{W/U}", {"W", "U"}), [])


class Karsten(unittest.TestCase):
    def setUp(self):
        self.echelle = mb.DECK_SCALE
        mb.DECK_SCALE = 1.0

    def tearDown(self):
        mb.DECK_SCALE = self.echelle

    def test_plus_de_symboles_plus_de_sources(self):
        self.assertLess(mb.karsten_need(1, 3), mb.karsten_need(2, 3))
        self.assertLess(mb.karsten_need(2, 3), mb.karsten_need(3, 3))

    def test_cout_hors_table_borne(self):
        # MV 0 et MV 15 : bornés aux colonnes 1 et 7, sans erreur d'index
        self.assertEqual(mb.karsten_need(1, 0), mb.karsten_need(1, 1))
        self.assertEqual(mb.karsten_need(1, 15), mb.karsten_need(1, 7))

    def test_symbole_fractionnaire_arrondi_au_dessus(self):
        self.assertEqual(mb.karsten_need(1.5, 3), mb.karsten_need(2, 3))

    def test_petit_deck_moins_de_sources(self):
        mb.DECK_SCALE = 0.5
        petit = mb.karsten_need(1, 3)
        mb.DECK_SCALE = 1.0
        self.assertLess(petit, mb.karsten_need(1, 3))


if __name__ == "__main__":
    unittest.main()
