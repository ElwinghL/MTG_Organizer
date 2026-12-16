"""Lecture des decklists (format Moxfield) : les deux lecteurs (manabase, homogeneise) doivent
lire les mêmes lignes de la même façon, y compris les lignes tordues de fixtures/deck_cas_limites.txt."""
import unittest

from aide import FIXTURES
import manabase as mb
import homogeneise_sets as hs

DECK = FIXTURES / "deck_cas_limites.txt"


class LectureManabase(unittest.TestCase):
    def setUp(self):
        self.entries = mb.parse_deck(DECK)
        self.cartes = [(e["qty"], e["name"]) for e in self.entries if e["name"]]

    def test_lignes_vides_et_blancs_ignores(self):
        self.assertFalse(any(not e["raw"].strip() for e in self.entries))

    def test_fin_de_ligne_windows(self):
        self.assertIn((1, "Sol Ring"), self.cartes)

    def test_quantite_avec_x(self):
        self.assertIn((1, "Arcane Signet"), self.cartes)

    def test_quantite_a_deux_chiffres(self):
        self.assertIn((10, "Island"), self.cartes)

    def test_sans_set_et_set_sans_numero(self):
        self.assertIn((1, "Command Tower"), self.cartes)
        self.assertIn((1, "Counterspell"), self.cartes)

    def test_marqueurs_foil_et_etched_retires(self):
        self.assertIn((1, "Fire / Ice"), self.cartes)

    def test_carte_double_avec_double_barre(self):
        self.assertIn((1, "Brazen Borrower // Petty Theft"), self.cartes)

    def test_parentheses_dans_le_nom(self):
        self.assertIn((1, "Erase (Not the Urza's Legacy One)"), self.cartes)

    def test_espaces_en_fin_de_ligne(self):
        self.assertIn((1, "Tarnished Citadel"), self.cartes)

    def test_lignes_non_cartes_gardees_telles_quelles(self):
        # gardées (qty 0, name None) pour être réécrites à l'identique dans la liste proposée
        bruts = [e["raw"] for e in self.entries if e["name"] is None]
        self.assertEqual(bruts, ["// commentaire", "SIDEBOARD:", "x Sol Ring", "1 Lightning Bolt (M10) 146"])

    def test_sideboard_hors_du_deck(self):
        self.assertNotIn("Lightning Bolt", [n for _, n in self.cartes])

    def test_maybeboard_sans_deux_points(self):
        import tempfile, os
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("1 Sol Ring\nMaybeboard\n1 Mana Crypt\n")
        try:
            self.assertEqual([e["name"] for e in mb.parse_deck(f.name) if e["name"]], ["Sol Ring"])
        finally:
            os.unlink(f.name)


class LectureHomogeneise(unittest.TestCase):
    def setUp(self):
        self.lignes = hs.parse_deck(DECK)
        self.par_nom = {l["name"]: l for l in self.lignes if l["parsed"]}

    def test_set_mis_en_majuscules(self):
        self.assertEqual(self.par_nom["Counterspell"]["set"], "SLD")
        self.assertEqual(self.par_nom["Counterspell"]["num"], "")

    def test_set_et_numero(self):
        self.assertEqual((self.par_nom["Fire / Ice"]["set"], self.par_nom["Fire / Ice"]["num"]),
                         ("MH2", "290"))
        self.assertEqual(self.par_nom["Erase (Not the Urza's Legacy One)"]["set"], "UNH")

    def test_sans_set(self):
        self.assertEqual(self.par_nom["Command Tower"]["set"], "")

    def test_meme_lecture_que_manabase_hors_sideboard(self):
        # homogeneise lit aussi le sideboard (ses impressions sont harmonisées), pas manabase
        a = [(int(l["qty"]), l["name"]) for l in self.lignes if l["parsed"]]
        b = [(e["qty"], e["name"]) for e in mb.parse_deck(DECK) if e["name"]]
        self.assertEqual(a, b + [(1, "Lightning Bolt")])


class MarqueursMoxfield(unittest.TestCase):
    def test_retire_plusieurs_marqueurs(self):
        self.assertEqual(hs._strip_markers("1 Fire / Ice (MH2) 290 *F* *E*"), "1 Fire / Ice (MH2) 290")

    def test_ne_touche_pas_une_ligne_sans_marqueur(self):
        self.assertEqual(hs._strip_markers("1 Sol Ring (CMM) 400"), "1 Sol Ring (CMM) 400")

    def test_etoile_dans_le_nom_conservee(self):
        # seul un marqueur en FIN de ligne est retiré
        self.assertEqual(hs._strip_markers("1 *Fake* Card (X) 1"), "1 *Fake* Card (X) 1")


if __name__ == "__main__":
    unittest.main()
