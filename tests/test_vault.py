"""Vault Obsidian : lecture des decklists, noms de fichiers, et liste des decks de chaque carte
et de chaque mot-clé calculée sur TOUTES les decklists (fixtures/vault_deck_a.txt, vault_deck_b.txt)."""
import unittest

from aide import FIXTURES
import scryfall_bulk as sb
import vault_obsidian as vo

A, B = FIXTURES / "vault_deck_a.txt", FIXTURES / "vault_deck_b.txt"

CARTES = {
    "sol ring": {"name": "Sol Ring", "kw": [], "text": ""},
    "yavimaya, cradle of growth": {"name": "Yavimaya, Cradle of Growth", "kw": [], "text": ""},
    "mist dancer": {"name": "Mist Dancer", "kw": ["Flying"], "text": "Flying"},
    "llanowar elves": {"name": "Llanowar Elves", "kw": [], "text": ""},
}
ALIAS = {"fangorn forest": "yavimaya, cradle of growth"}


def find(n):
    k = n.lower()
    return CARTES.get(k) or CARTES.get(ALIAS.get(k, ""))


class Lecture(unittest.TestCase):
    def test_meme_lecteur_que_les_autres_scripts(self):
        self.assertIs(vo.LINE_RE, sb.LINE_RE)

    def test_deux_marqueurs(self):
        noms = [n for _q, n, _s, _nm in vo.parse_deck(A)]
        self.assertIn("Sol Ring", noms)
        self.assertEqual(vo.parse_deck(A)[0], (1, "Sol Ring", "CMM", "400"))

    def test_commentaires_et_entetes_ignores(self):
        noms = [n for _q, n, _s, _nm in vo.parse_deck(A)]
        self.assertNotIn("COMMANDER:", noms)
        self.assertFalse([n for n in noms if n.startswith("//")])

    def test_sans_set(self):
        self.assertEqual(vo.parse_deck(B)[0], (1, "Sol Ring", None, None))


class NomsDeFichiers(unittest.TestCase):
    def test_caracteres_interdits_remplaces(self):
        self.assertEqual(vo.safe("Fire // Ice"), "Fire -- Ice")
        self.assertEqual(vo.safe('A:B*C?"D<E>F|G#H^I[J]'), "A-B-C--D-E-F-G-H-I-J-")

    def test_nom_normal_inchange(self):
        self.assertEqual(vo.safe("Yavimaya, Cradle of Growth"), "Yavimaya, Cradle of Growth")


class AppartenanceAuxDecks(unittest.TestCase):
    def setUp(self):
        self.cartes, self.kw_cartes, self.kw_decks = vo.deck_membership([A, B], find, ["Flying"])

    def test_carte_commune_liste_les_deux_decks(self):
        self.assertEqual(self.cartes["Sol Ring"], {"vault_deck_a", "vault_deck_b"})

    def test_nom_alternatif_regroupe_sous_le_nom_scryfall(self):
        self.assertEqual(self.cartes["Yavimaya, Cradle of Growth"], {"vault_deck_a", "vault_deck_b"})
        self.assertNotIn("Fangorn Forest", self.cartes)

    def test_carte_d_un_seul_deck(self):
        self.assertEqual(self.cartes["Llanowar Elves"], {"vault_deck_b"})

    def test_carte_introuvable_ignoree(self):
        self.assertNotIn("Carte Inconnue Zzz", self.cartes)

    def test_mots_cles(self):
        self.assertEqual(self.kw_cartes["Flying"], {"Mist Dancer"})
        self.assertEqual(self.kw_decks["Flying"], {"vault_deck_a"})

    def test_ordre_des_decks_sans_effet(self):
        self.assertEqual(vo.deck_membership([B, A], find, ["Flying"])[0], self.cartes)

    def test_aucun_deck(self):
        self.assertEqual(vo.deck_membership([], find, ["Flying"]), ({}, {}, {}))


def sort(name, text, type_line="Sorcery"):
    return {"name": name, "type": type_line, "cost": "", "cmc": 2, "text": text, "kw": [], "gc": False}


# textes Oracle réels
LOAM = sort("Life from the Loam", "Return up to three target land cards from your graveyard to your hand.\n"
            "Dredge 3 (If you would draw a card, you may mill three cards instead. If you do, return this card "
            "from your graveyard to your hand.)")
EPHEMERATE = sort("Ephemerate", "Exile target creature you control, then return it to the battlefield under its "
                  "owner's control.\nRebound (If you cast this spell from your hand, exile it as it resolves.)", "Instant")
SWORDS = sort("Swords to Plowshares", "Exile target creature. Its controller gains life equal to its power.", "Instant")
DIVINATION = sort("Divination", "Draw two cards.")
GREAVES = sort("Lightning Greaves", "Equipped creature has haste and shroud. (It can't be the target of spells or "
               "abilities.)\nEquip {0}", "Artifact — Equipment")
PARIAH = sort("Pariah", "Enchant creature\nAll damage that would be dealt to you is dealt to enchanted creature "
              "instead.", "Enchantment — Aura")
HIDDEN_CRUELTY = sort("Go-Shintai of Hidden Cruelty", "Deathtouch\nAt the beginning of your end step, you may pay {1}. "
                      "When you do, destroy target creature with toughness X or less, where X is the number of "
                      "Shrines you control.", "Legendary Enchantment Creature — Shrine")
SKYCOACH = sort("Skycoach Conductor // All Aboard", "Flash\nFlying, vigilance\nThis creature enters prepared.\n"
                "Exile target non-Pilot creature you control, then return that card to the battlefield under its "
                "owner's control.", "Creature — Human Pilot")
GLASSWRIGHT = sort("Goblin Glasswright // Craft with Pride", "This creature enters prepared.\nCreate a Treasure token. "
                   "(It's an artifact with \"{T}, Sacrifice this token: Add one mana of any color.\")", "Creature — Goblin")
SHREDDER = sort("Ledger Shredder", "Flying\nWhenever a player casts their second spell each turn, this creature "
                "connives. (Draw a card, then discard a card.)", "Creature — Bird Advisor")
SPLITTER = sort("Bonesplitter", "Equipped creature gets +2/+0.\nEquip {1}", "Artifact — Equipment")


class Roles(unittest.TestCase):
    def roles(self, *cartes):
        return dict(vo.detect_roles([(1, c["name"], c) for c in cartes]))

    def test_exil_de_sa_propre_creature_n_est_pas_une_suppression(self):
        r = self.roles(EPHEMERATE, SWORDS)
        self.assertEqual(r["Suppression ciblée"], ["Swords to Plowshares"])

    def test_exil_de_sa_propre_creature_avec_adjectif(self):
        self.assertNotIn("Suppression ciblée", self.roles(SKYCOACH))

    def test_you_control_ailleurs_dans_la_phrase_reste_une_suppression(self):
        self.assertEqual(self.roles(HIDDEN_CRUELTY)["Suppression ciblée"], ["Go-Shintai of Hidden Cruelty"])

    def test_pioche(self):
        self.assertEqual(self.roles(DIVINATION)["Pioche"], ["Divination"])

    def test_pioche_du_rappel_de_dredge_ignoree(self):
        self.assertNotIn("Pioche", self.roles(LOAM))

    def test_rappel_utile_conserve(self):
        # Treasure et connive ne disent « Add » / « Draw » que dans leur rappel : ils restent ramp / pioche
        self.assertEqual(self.roles(GLASSWRIGHT)["Ramp"], ["Goblin Glasswright // Craft with Pride"])
        self.assertEqual(self.roles(SHREDDER)["Pioche"], ["Ledger Shredder"])


class Presentation(unittest.TestCase):
    def setUp(self):
        import argparse
        import tempfile
        self._args = getattr(vo, "ARGS", None)
        vo.ARGS = argparse.Namespace(cartes=False)
        self._cfg = tempfile.TemporaryDirectory()

    def tearDown(self):
        vo.ARGS = self._args
        self._cfg.cleanup()

    def bloc(self, *cartes):
        groups = {"Sorcery": [(1, c["name"], c, None, None) for c in cartes]}
        return "\n".join(vo.presentation_block("test", None, groups, {}, self._cfg.name))

    def test_texte_de_rappel_ignore_pour_la_pioche(self):
        self.assertNotIn("<summary>Pioche", self.bloc(LOAM, SWORDS))
        self.assertIn("<summary>Pioche (1)</summary>\n\nDivination\n", self.bloc(LOAM, DIVINATION))

    def test_carte_d_origine_non_modifiee(self):
        self.bloc(LOAM)
        self.assertIn("Dredge 3 (If you would draw a card", LOAM["text"])


class Voltron(unittest.TestCase):
    def test_protection_seule_pas_voltron(self):
        allc = [(1, c["name"], c) for c in (GREAVES, PARIAH, SPLITTER)]
        self.assertEqual(vo.voltron_pieces(allc), ["Bonesplitter"])


if __name__ == "__main__":
    unittest.main()
