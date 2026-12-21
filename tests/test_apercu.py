"""Page d'aperçu des impressions (apercu_prints.py) et choix du deck (scryfall_bulk.find_deck).
Tout se passe dans des dossiers temporaires : ni decklist/ ni config/ ne sont touchés."""
import json
import tempfile
import unittest
from pathlib import Path

import aide  # noqa: F401
import apercu_prints as ap
from controleurs import apercu as ca
import homogeneise_sets as hs
from controleurs import donnees

CARTES = {"sol ring": {"name": "Sol Ring", "type": "Artifact", "prints": []},
          "fire // ice": {"name": "Fire // Ice", "type": "Instant", "prints": []},
          "island": {"name": "Island", "type": "Basic Land — Island", "prints": []}}


def find(n):
    return CARTES.get(n.lower().replace(" / ", " // "))


CFG = {"favoris": ["sta"], "terrains": "sos", "impressions": {"fire // ice": ["mh2", "290"]}}


class Origine(unittest.TestCase):
    def test_impression_choisie(self):
        self.assertEqual(ap.origin("fire // ice", "MH2", "290", CFG), "choisi")

    def test_impression_imposee_par_le_code(self):
        s, n = hs.FORCED_PRINTS["sol ring"]
        self.assertEqual(ap.origin("sol ring", s.upper(), n, CFG), "force")

    def test_terrain_de_base_dans_le_set_des_terrains(self):
        self.assertEqual(ap.origin("island", "SOS", "280", CFG), "force")

    def test_set_favori(self):
        self.assertEqual(ap.origin("fire // ice", "STA", "1", CFG), "prefere")

    def test_algo_et_sans_set(self):
        self.assertEqual(ap.origin("fire // ice", "MH2", "1", CFG), "algo")
        self.assertEqual(ap.origin("fire // ice", None, None, CFG), "aucune")


class ReecritureDeLaDecklist(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.deck = Path(self._d.name) / "deck.txt"

    def tearDown(self):
        self._d.cleanup()

    def test_toutes_les_lignes_de_la_carte_changent_le_reste_non(self):
        self.deck.write_text("1 Sol Ring (CMM) 1\n1 Fire / Ice (MH2) 1 *F*\n\nSIDEBOARD:\n2 Fire / Ice\n",
                             encoding="utf-8")
        self.assertEqual(ca.rewrite_line(self.deck, "fire // ice", "mh2", "290", find), 2)
        self.assertEqual(self.deck.read_text(encoding="utf-8"),
                         "1 Sol Ring (CMM) 1\n1 Fire / Ice (MH2) 290\n\nSIDEBOARD:\n2 Fire / Ice (MH2) 290\n")

    def test_sans_saut_de_ligne_final_conserve(self):
        self.deck.write_text("1 Sol Ring (CMM) 1", encoding="utf-8")
        ca.rewrite_line(self.deck, "sol ring", "sld", "1494", find)
        self.assertEqual(self.deck.read_text(encoding="utf-8"), "1 Sol Ring (SLD) 1494")

    def test_carte_absente_fichier_intact(self):
        self.deck.write_text("1 Sol Ring (CMM) 1\n", encoding="utf-8")
        self.assertEqual(ca.rewrite_line(self.deck, "island", "sos", "1", find), 0)
        self.assertEqual(self.deck.read_text(encoding="utf-8"), "1 Sol Ring (CMM) 1\n")


class CartesDuDeck(unittest.TestCase):
    def test_deck_puis_sideboard_sans_doublon(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "deck.txt"
            p.write_text("1 Sol Ring (CMM) 1\n\nSIDEBOARD:\n1 Sol Ring (TDC) 106\n1 Fire / Ice\n", encoding="utf-8")
            self.assertEqual([(q, n, s) for q, n, s, _nm, _c in ca.deck_cards(p, find)],
                             [(1, "Sol Ring", "CMM"), (1, "Fire / Ice", None)])


class ImpressionsDUnJeton(unittest.TestCase):
    def test_groupees_par_set(self):
        prints = {"k": {"name": "Treasure", "prints": [("tkhm", "19"), ("tsnc", "17"), ("tkhm", "20")],
                        "img": {("tkhm", "19"): "u"}}}
        sets = ap.token_prints("k", prints)
        self.assertEqual([(s["code"], [p["num"] for p in s["prints"]]) for s in sets],
                         [("tkhm", ["19", "20"]), ("tsnc", ["17"])])
        self.assertEqual(sets[0]["prints"][0]["img"], "u")


class ChoixDuDeck(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.files = [Path(self._d.name) / f"{n}.txt" for n in ("Kenrith", "Kenrith_v2", "Arzakon")]

    def tearDown(self):
        self._d.cleanup()

    def test_nom_exact_prioritaire(self):
        self.assertEqual(donnees.find_deck("kenrith", self.files), self.files[0])

    def test_debut_de_nom(self):
        self.assertEqual(donnees.find_deck("arz", self.files), self.files[2])

    def test_ambigu_ou_absent(self):
        with self.assertRaises(ValueError):
            donnees.find_deck("ken", self.files)
        with self.assertRaises(ValueError):
            donnees.find_deck("zzz", self.files)


if __name__ == "__main__":
    unittest.main()


class PageDuDeckTriee(unittest.TestCase):
    def test_commandant_types_sideboard_puis_jetons(self):
        cartes = [(1, "Island", None, None, find("Island")), (1, "Fire / Ice", None, None, find("Fire / Ice")),
                  (1, "Krav", None, None, {"name": "Krav", "type": "Creature"}),
                  (1, "Sol Ring", None, None, find("Sol Ring")),
                  (1, "Kenrith", None, None, {"name": "Kenrith", "type": "Legendary Creature"})]
        page = ap.deck_page(Path("d.txt"), cartes, {}, {}, commander="kenrith", side={"krav"},
                            tokens=[("k", "Treasure", "tcmm", "9")], tprints={"k": {"img": {}}})
        self.assertEqual([(s["titre"], [c["name"] for c in s["cartes"]]) for s in page["sections"]],
                         [("Commandant", ["Kenrith"]), ("Artefacts", ["Sol Ring"]), ("Éphémères", ["Fire / Ice"]),
                          ("Terrains", ["Island"]), ("Sideboard", ["Krav"])])
        self.assertEqual([(j["key"], j["name"], j["origine"]) for j in page["jetons"]], [("k", "Treasure", "algo")])
        json.dumps(page)                                   # servi tel quel par /api/deck

    def test_image_du_commandant_maison(self):
        cartes = [(1, "Chat", None, None, {"name": "Chat", "type": "Legendary Creature", "custom": True}),
                  (1, "Island", None, None, find("Island"))]
        page = ap.deck_page(Path("d.txt"), cartes, {}, {}, commander="chat", commander_img="/img_commandant?deck=d")
        chat = page["sections"][0]["cartes"][0]
        self.assertEqual((chat["img"], chat["hors"]), ("/img_commandant?deck=d", "carte personnalisée"))
        self.assertEqual(page["sections"][1]["cartes"][0]["hors"], None)


class ModeJetons(unittest.TestCase):
    def test_force_ou_le_plus_choisi(self):
        tokens = {"a": {"name": "Treasure", "decks": {"X": ("tcmm", "9"), "Y": ("tcmm", "9"), "Z": ("tafr", "1")}},
                  "b": {"name": "Bear", "decks": {"X": ("tm19", "2")}}}
        prints = {"a": {"img": {("tcmm", "9"): "u9", ("tsnc", "3"): "u3"}}, "b": {"img": {}}}
        out = ap.tokens_page(tokens, prints, {"jetons": {"b": ["tsnc", "3", "Bear"]}})
        bear, tres = out                                   # triés par nom
        self.assertEqual((bear["origine"], bear["set"], bear["variantes"]), ("choisi", "tsnc", 0))
        self.assertEqual((tres["origine"], tres["set"], tres["img"], tres["variantes"], tres["decks"]),
                         ("algo", "tcmm", "u9", 2, ["X", "Y", "Z"]))


class FichiersStatiques(unittest.TestCase):
    def test_servis_et_sans_html_dans_le_code(self):
        for fichier, _ctype in ca.STATIC.values():
            self.assertTrue((ca.WEB / fichier).is_file(), fichier)
        self.assertNotIn("innerHTML", (ca.WEB / "apercu.js").read_text(encoding="utf-8"))
        for module in (ap, ca):
            source = Path(module.__file__).read_text(encoding="utf-8")
            for balise in ("<div", "<html", "<style", "<script"):
                self.assertNotIn(balise, source)
