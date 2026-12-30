"""Index partagé (scryfall_bulk.build_shared) : légalité en Commander des cartes lues dans le bulk Scryfall, cartes
homonymes."""

import unittest

import aide

import scryfall_bulk as sb


def impression(name, type_line, layout="normal", **extra):
    return {
        "name": name,
        "set": "tst",
        "lang": "en",
        "layout": layout,
        "type_line": type_line,
        "legalities": {"commander": "legal"},
        **extra,
    }


class CartesHorsDes99(unittest.TestCase):
    def test_scryfall_legale_mais_hors_du_deck(self):
        # Scryfall dit légales les feuilles de Stickers, les Attractions et le résultat d'une fusion : elles
        # remontaient dans les suggestions (Cursed Firebreathing Yogurt, Urza, Planeswalker)
        fusion = [
            {"name": "Urza, Planeswalker", "component": "meld_result"},
            {"name": "Urza, Lord Protector", "component": "meld_part"},
        ]
        oracle, _ = sb.build_shared(
            [
                impression("Ours", "Creature — Bear"),
                impression("Yaourt", "Stickers"),
                impression("Manège", "Artifact — Attraction"),
                impression("Urza, Lord Protector", "Legendary Creature — Human Artificer", "meld", all_parts=fusion),
                impression("Urza, Planeswalker", "Legendary Planeswalker — Urza", "meld", all_parts=fusion),
            ]
        )
        legales = {k for k, c in oracle.items() if c["legal"]}
        self.assertEqual(legales, {"ours", "urza, lord protector"})
        self.assertEqual(len(oracle), 5)  # toujours dans l'index : une liste qui les nomme les retrouve

    def test_non_legale_reste_non_legale(self):
        oracle, _ = sb.build_shared([dict(impression("Bannie", "Sorcery"), legalities={"commander": "banned"})])
        self.assertFalse(oracle["bannie"]["legal"])


class Homonymes(unittest.TestCase):
    """Une carte memorabilia ou funny (autre oracle_id) porte le nom d'une vraie carte : l'ordre du bulk décidait
    laquelle l'index gardait (terrain du deck dit « non légal », de type « Card »)."""

    def setUp(self):
        self.souvenir = dict(
            impression("Terre", "Card", oracle_id="b", oracle_text="(Theme color: {G})"),
            set="fmsc",
            legalities={"commander": "not_legal"},
        )
        self.vraies = [
            dict(impression("Terre", "Land", oracle_id="a", oracle_text="{T}: Add {G}."), set=s) for s in ("ncc", "cmm")
        ]

    def verifier_vraie_carte(self, oracle):
        terre = oracle["terre"]
        self.assertTrue(terre["legal"])
        self.assertEqual((terre["type"], terre["text"], terre["oid"]), ("Land", "{T}: Add {G}.", "a"))
        self.assertEqual([p["set"] for p in terre["prints"]], ["ncc", "cmm"])

    def test_homonyme_non_legal_lu_en_premier(self):
        oracle, _ = sb.build_shared([self.souvenir, *self.vraies])
        self.verifier_vraie_carte(oracle)

    def test_homonyme_non_legal_lu_apres(self):
        oracle, _ = sb.build_shared([self.vraies[0], self.souvenir, self.vraies[1]])
        self.verifier_vraie_carte(oracle)

    def test_homonymes_tous_non_legaux_premier_garde(self):
        autre = dict(self.souvenir, oracle_id="c", oracle_text="Autre texte", set="unk")
        oracle, _ = sb.build_shared([self.souvenir, autre])
        terre = oracle["terre"]
        self.assertFalse(terre["legal"])
        self.assertEqual((terre["oid"], [p["set"] for p in terre["prints"]]), ("b", ["fmsc"]))
