"""Cartes qui brisent les règles de construction : Rulebreaker, exemplaires multiples, avertissements."""

import re
import unittest

from aide import carte, index_reel

import equilibrage as eq
import manabase as mb
import regles_speciales as rs

UNLUCKY = carte(
    "The Unluckiest Planeswalker",
    "Legendary Planeswalker",
    "Rulebreaker — A deck with this commander can have Aura cards of any color identity and any basic "
    "land cards.\n+1: Add one mana of any color.",
    "R",
)
GRIZZLEGOM = carte(
    "Grizzlegom, Hurloon Hero",
    "Legendary Creature — Minotaur Warrior",
    "Rulebreaker — A deck with this commander can have any land cards.",
    "RG",
)
ROUGE = carte("Chef Rouge", "Legendary Creature — Goblin", "", "R")


class RegleDuCommandant(unittest.TestCase):
    def test_rulebreaker_auras_et_basiques(self):
        r = rs.rule_of(UNLUCKY)
        self.assertEqual((r["basiques"], r["terrains"]), (True, False))
        self.assertTrue(rs.allowed_off_identity(r, carte("Curse", "Enchantment — Aura Curse", "", "B")))
        self.assertFalse(rs.allowed_off_identity(r, carte("Sort", "Instant", "", "B")))
        self.assertIsNone(rs.rule_of(ROUGE))

    def test_tous_terrains(self):
        self.assertEqual(rs.land_identity([GRIZZLEGOM]), set("WUBRG"))
        self.assertEqual(rs.land_identity([UNLUCKY]), {"R"})

    def test_rulebreaker_absent_de_la_table_accepte_le_deck(self):
        r = rs.rule_of(carte("Nouveau", "Legendary Creature", "Rulebreaker — something new.", "U"))
        self.assertIsNone(r["autorise"])
        self.assertEqual(
            rs.warnings(
                [carte("Nouveau", "Legendary Creature", "Rulebreaker — x.", "U")],
                [(1, carte("Rouge", "Instant", "", "R"))],
            ),
            [],
        )

    def test_force_et_universes_beyond(self):
        hadran = rs.RULEBREAKERS["Hadran, Naya Sunseeder"]
        self.assertTrue(hadran(dict(carte("Gros", "Creature — Beast", "", "B"), power="4")))
        self.assertFalse(hadran(dict(carte("Petit", "Creature — Beast", "", "B"), power="*")))
        ub = dict(
            carte("Frodo", "Legendary Creature — Halfling", "", "G"),
            prints=[{"promo_types": []}, {"promo_types": ["universesbeyond"]}],
        )
        self.assertTrue(rs.RULEBREAKERS["Byode, Inverse Sun"](ub))
        self.assertFalse(rs.RULEBREAKERS["Byode, Inverse Sun"](dict(ub, prints=[{"promo_types": []}])))

    def test_couleurs_servies(self):
        cartes = [carte("Curse", "Enchantment — Aura Curse", "", "B"), carte("Island", "Basic Land — Island", "", "U")]
        self.assertEqual(rs.mana_colors([UNLUCKY], cartes), {"R", "B"})  # terrains : sans effet


class Avertissements(unittest.TestCase):
    def test_hors_identite(self):
        deck = [
            (1, carte("Curse", "Enchantment — Aura Curse", "", "B")),  # Aura : autorisée
            (3, carte("Island", "Basic Land — Island", "", "U")),  # basique : autorisé
            (1, carte("Tropical", "Land", "", "UG")),  # non basique : non
            (1, carte("Sort Noir", "Instant", "", "B")),  # pas une Aura : non
        ]
        self.assertEqual(
            rs.warnings([UNLUCKY], deck),
            [("Tropical", "hors de l'identité du commandant"), ("Sort Noir", "hors de l'identité du commandant")],
        )
        self.assertEqual([n for n, _ in rs.warnings([ROUGE], deck)], ["Curse", "Island", "Tropical", "Sort Noir"])

    def test_legalite_et_exemplaires(self):
        rats = carte(
            "Relentless Rats", "Creature — Rat", "A deck can have any number of cards named Relentless Rats.", "B"
        )
        nains = carte(
            "Seven Dwarves", "Creature — Dwarf", "A deck can have up to seven cards named Seven Dwarves.", "R"
        )
        deck = [
            (20, rats),
            (8, nains),
            (2, carte("Sol Ring", "Artifact", "", "")),
            (1, carte("Bannie", "Sorcery", "", "B", legal=False)),
        ]
        self.assertEqual(
            rs.warnings([], deck),
            [("Seven Dwarves", "8 exemplaires"), ("Sol Ring", "2 exemplaires"), ("Bannie", "non légale en Commander")],
        )

    def test_mister_cheddar_slivers_multiples(self):
        cheddar = carte("Mister Cheddar, Cheese Sliver", "Legendary Creature — Rat Sliver", "", "B")
        sliver = carte("Muscle Sliver", "Creature — Sliver", "", "G")
        self.assertEqual(rs.max_copies(sliver, [cheddar]), rs.INF)
        self.assertEqual(rs.max_copies(sliver), 1)

    def test_regles_brisees(self):
        self.assertIn(
            "Construction : deux commandants",
            rs.rules_broken(carte("P", "Legendary Creature", "Partner (You can have two commanders.)", "W")),
        )
        self.assertIn("Jeu : Taille maximale de la main", rs.rules_broken(carte("Reliquary Tower", "Land", "", "")))
        self.assertEqual(rs.rules_broken(ROUGE), [])
        whtz = carte(
            "Whtz, the Bibliophile",
            "Legendary Creature — Bird",
            "Rulebreaker — A deck with this commander has no maximum deck size.",
            "WU",
        )
        self.assertEqual(rs.rules_broken(whtz), ["Construction : taille du deck"])


class Effets(unittest.TestCase):
    def test_equilibrage_auras_dans_les_couleurs_jouees(self):
        noire = carte("Aura Noire", "Enchantment — Aura", "Draw a card.", "B", edhrec=1)
        bleue = carte("Aura Bleue", "Enchantment — Aura", "Draw a card.", "U", edhrec=2)
        sort = carte("Sort Noir", "Sorcery", "Draw a card.", "B", edhrec=3)
        b = eq.bilan([(1, carte("Ours", "Creature — Bear", "", "R"))], [], [])
        oracle = {c["name"].lower(): c for c in (noire, bleue, sort)}
        adds = eq.suggest_adds(
            b, oracle, eq.FiltreAjouts(set(), {"R"}, set(), rule=rs.rule_of(UNLUCKY), colors={"R", "B"}), []
        )
        self.assertEqual([a["name"] for a in adds], ["Aura Noire"])

    def test_utilitaires_dans_l_identite_permise(self):
        caillou_noir = carte("Caillou Noir", "Artifact", "{T}: Add {B}.", "B")
        ok = lambda c: mb.identity_ok(c, {"R", "B"}, {"R"}, rs.rule_of(UNLUCKY))
        self.assertFalse(ok(caillou_noir))  # cailloux : identité du commandant seulement
        self.assertTrue(ok(carte("Caillou Rouge", "Artifact", "{T}: Add {R}.", "R")))
        self.assertTrue(ok(carte("Aura Noire", "Enchantment — Aura", "", "B")))


class TableComplete(unittest.TestCase):
    def test_chaque_rulebreaker_de_l_oracle_est_dans_la_table(self):
        oracle, _alias = index_reel()
        noms = {c["name"] for c in oracle.values() if re.search(r"^Rulebreaker", c["text"], re.MULTILINE)}
        self.assertEqual(noms - set(rs.RULEBREAKERS), set())
        for n in list(rs.RULEBREAKERS) + list(rs.GAME_RULES):
            self.assertIn(n.lower(), oracle, n)


if __name__ == "__main__":
    unittest.main()
