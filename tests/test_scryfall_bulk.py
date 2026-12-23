"""Index partagé (scryfall_bulk.build_shared) : légalité en Commander des cartes lues dans le bulk Scryfall."""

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
