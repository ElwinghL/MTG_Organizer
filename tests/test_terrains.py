"""Classement des terrains : entrée engagée, fetchs, ramp par type, exclusions et candidats.
Les textes sont les textes Oracle réels des cartes citées."""
import unittest

from aide import carte
import manabase as mb

SHOCK = carte("Hallowed Fountain", "Land — Plains Island",
              "({T}: Add {W} or {U}.)\nAs this land enters, you may pay 2 life. If you don't, it enters tapped.", "WU")
TANGO = carte("Prairie Stream", "Land — Plains Island",
              "({T}: Add {W} or {U}.)\nThis land enters tapped unless you control two or more basic lands.", "WU")
TURBULENT = carte("Turbulent Shore", "Land — Plains Island",
                  "({T}: Add {W} or {U}.)\nThis land enters tapped unless your opponents control eight or more lands.", "WU")
CHECK = carte("Glacial Fortress", "Land",
              "This land enters tapped unless you control a Plains or an Island.\n{T}: Add {W} or {U}.", "WU")
TRILAND = carte("Arcane Sanctum", "Land", "This land enters tapped.\n{T}: Add {W}, {U}, or {B}.", "WUB")
DELTA = carte("Polluted Delta", "Land",
              "{T}, Pay 1 life, Sacrifice this land: Search your library for an Island or Swamp card, "
              "put it onto the battlefield, then shuffle.")
WILDS = carte("Evolving Wilds", "Land",
              "{T}, Sacrifice this land: Search your library for a basic land card, "
              "put it onto the battlefield tapped, then shuffle.")
VISTA = carte("Prismatic Vista", "Land",
              "{T}, Pay 1 life, Sacrifice this land: Search your library for a basic land card, "
              "put it onto the battlefield, then shuffle.")
RAINBOW_VALE = carte("Rainbow Vale", "Land",
                     "{T}: Add one mana of any color. An opponent gains control of this land "
                     "at the beginning of the next end step.", "WUBRG")
CITY = carte("City of Brass", "Land",
             "Whenever this land becomes tapped, it deals 1 damage to you.\n{T}: Add one mana of any color.", "WUBRG")

SYN = {"fam": {}, "landfall": None, "lifeloss": None, "lifegain": None}


def ctx():
    return {"cmd": None, "tribal": [], "no_tribal": True, "spells": [],
            "avail_types": set(mb.BASIC_TYPE_COLOR), "families": set(), "lifeloss_on": False}


class EtatGlobal(unittest.TestCase):
    """manabase garde ses réglages dans des variables de module : chaque test repart propre."""

    def setUp(self):
        self._sauve = (mb.NO_BASICS[0], set(mb.IDENTITY), set(mb.BANNED_LANDS), mb.NO_PAIN[0], mb.BI_ENGAGES[0])
        mb.IDENTITY.clear()
        mb.IDENTITY.update("WUBRG")
        mb.NO_BASICS[0] = False
        mb.BANNED_LANDS.clear()
        mb.NO_PAIN[0] = False
        mb.BI_ENGAGES[0] = None

    def tearDown(self):
        mb.NO_BASICS[0], ident, bans, mb.NO_PAIN[0], mb.BI_ENGAGES[0] = self._sauve
        mb.IDENTITY.clear()
        mb.IDENTITY.update(ident)
        mb.BANNED_LANDS.clear()
        mb.BANNED_LANDS.update(bans)


class EntreeEngagee(EtatGlobal):
    def test_triland_toujours_engage(self):
        self.assertEqual(mb.land_status(TRILAND), "tapped")

    def test_shock_et_checkland_sous_condition(self):
        self.assertEqual(mb.land_status(SHOCK), "conditional")
        self.assertEqual(mb.land_status(CHECK), "conditional")

    def test_tango_depend_du_mode_sans_basiques(self):
        self.assertEqual(mb.land_status(TANGO), "conditional")
        mb.NO_BASICS[0] = True
        self.assertEqual(mb.land_status(TANGO), "tapped")

    def test_sans_basiques_ne_touche_pas_les_autres_conditions(self):
        mb.NO_BASICS[0] = True
        for c in (SHOCK, TURBULENT, CHECK):
            self.assertEqual(mb.land_status(c), "conditional", c["name"])

    def test_texte_de_rappel_ignore(self):
        # « enters tapped » dans un rappel entre parenthèses ne compte pas pour un fetch
        self.assertIsNone(mb.fetch_spec(carte("X", "Land", "({T}: Add {G}.)")))


class Fetchs(EtatGlobal):
    def test_fetch_type(self):
        fs = mb.fetch_spec(DELTA)
        self.assertEqual((set(fs["colors"]), fs["typed"], fs["tapped"], fs["slow"]), ({"U", "B"}, True, False, False))
        self.assertEqual(mb.land_status(DELTA), "conditional")

    def test_fetch_basique_engage(self):
        fs = mb.fetch_spec(WILDS)
        self.assertEqual((set(fs["colors"]), fs["typed"], fs["tapped"]), (set("WUBRG"), False, True))
        self.assertEqual(mb.land_status(WILDS), "tapped")

    def test_fetch_limitee_aux_basiques(self):
        self.assertEqual((mb.fetch_spec(DELTA)["basic"], mb.fetch_spec(WILDS)["basic"]), (False, True))
        panorama = carte("Esper Panorama", "Land", "{1}, {T}, Sacrifice Esper Panorama: Search your library for a "
                         "basic Plains, Island, or Swamp card, put it onto the battlefield tapped, then shuffle.")
        tout = carte("Tout", "Land", "{T}, Sacrifice Tout: Search your library for a land card, put it onto the "
                     "battlefield tapped, then shuffle.")
        self.assertEqual((mb.fetch_spec(panorama)["basic"], mb.fetch_spec(tout)["basic"]), (True, False))

    def test_fetch_basique_non_engage(self):
        self.assertFalse(mb.fetch_spec(VISTA)["tapped"])

    def test_fiabilite_typee_superieure(self):
        self.assertGreater(mb.source_mult(DELTA), mb.source_mult(VISTA))

    def test_fetch_limite_a_l_identite(self):
        mb.IDENTITY.clear()
        mb.IDENTITY.update("UG")
        self.assertEqual(set(mb.fetch_spec(DELTA)["colors"]), {"U"})

    def test_pas_un_fetch(self):
        for c in (SHOCK, TRILAND, CITY):
            self.assertIsNone(mb.fetch_spec(c), c["name"])


class RampParType(unittest.TestCase):
    def test_farseek_quatre_types(self):
        farseek = carte("Farseek", "Sorcery", "Search your library for a Plains, Island, Swamp, or Mountain card, "
                                              "put it onto the battlefield tapped, then shuffle.")
        self.assertEqual(mb.typed_search_types(farseek), {"Plains", "Island", "Swamp", "Mountain"})

    def test_natures_lore_un_type(self):
        lore = carte("Nature's Lore", "Sorcery", "Search your library for a Forest card, "
                                                 "put that card onto the battlefield, then shuffle.")
        self.assertEqual(mb.typed_search_types(lore), {"Forest"})

    def test_cultivate_cherche_des_basiques_pas_des_types(self):
        cultivate = carte("Cultivate", "Sorcery", "Search your library for up to two basic land cards, reveal those "
                                                  "cards, put one onto the battlefield tapped and the other into your "
                                                  "hand, then shuffle.")
        self.assertEqual(mb.typed_search_types(cultivate), set())
        self.assertTrue(mb.basic_specific_searcher(cultivate))


class Bonus(EtatGlobal):
    def test_shock_pas_derriere_un_turbulent(self):
        self.assertGreaterEqual(mb.land_bonus(SHOCK, SYN), mb.land_bonus(TURBULENT, SYN))

    def test_pas_de_bonus_multicolore_pour_une_fetch(self):
        # 5 couleurs : une fetch ne pose qu'un terrain d'une couleur ; le shock garde son bonus
        self.assertEqual(mb.land_bonus(WILDS, SYN), 0.0)
        self.assertGreater(mb.land_bonus(SHOCK, SYN), 0.0)

    def test_city_of_brass_garde_son_malus(self):
        sans_malus = carte("Ideal Land", "Land", "{T}: Add one mana of any color.", "WUBRG")
        self.assertLess(mb.land_bonus(CITY, SYN), mb.land_bonus(sans_malus, SYN))


class Exclusions(EtatGlobal):
    def test_terrain_banni(self):
        mb.BANNED_LANDS.add("arcane sanctum")
        self.assertTrue(mb.land_exclusion(TRILAND, ctx(), True).startswith("interdit"))

    def test_banni_meme_si_toujours_autorise(self):
        bog = carte("Bojuka Bog", "Land", "This land enters tapped.\nWhen this land enters, exile target "
                                          "player's graveyard.\n{T}: Add {B}.", "B")
        self.assertIsNone(mb.land_exclusion(bog, ctx(), True))
        mb.BANNED_LANDS.add("bojuka bog")
        self.assertIsNotNone(mb.land_exclusion(bog, ctx(), True))

    def test_donne_le_terrain_a_l_adversaire(self):
        self.assertIn("adversaire", mb.land_exclusion(RAINBOW_VALE, ctx(), True))

    def test_sans_degats(self):
        self.assertIsNone(mb.land_exclusion(CITY, ctx(), True))
        mb.NO_PAIN[0] = True
        self.assertIn("--sans-degats", mb.land_exclusion(CITY, ctx(), True))

    def test_fetch_de_basiques_inutile_sans_basiques(self):
        self.assertIsNone(mb.land_exclusion(WILDS, ctx(), True))
        mb.NO_BASICS[0] = True
        self.assertIsNotNone(mb.land_exclusion(WILDS, ctx(), True))
        self.assertIsNone(mb.land_exclusion(DELTA, ctx(), True))      # fetch typé : garde son intérêt


class Candidats(EtatGlobal):
    def candidats(self, *cartes, identite="WUBRG", dans_le_deck=()):
        cards = {c["name"].lower(): c for c in cartes}
        return mb.candidate_lands(cards, set(dans_le_deck), set(identite), ctx(), SYN, False, False)

    def test_banni_jamais_propose(self):
        mb.BANNED_LANDS.add("turbulent shore")
        cands, excl = self.candidats(SHOCK, TURBULENT)
        self.assertEqual([c["name"] for c in cands], ["Hallowed Fountain"])
        self.assertEqual(excl["interdit"], 1)

    def test_deja_dans_le_deck_pas_repropose(self):
        cands, _ = self.candidats(SHOCK, dans_le_deck={"hallowed fountain"})
        self.assertEqual(cands, [])

    def test_hors_identite(self):
        cands, _ = self.candidats(SHOCK, identite="WB")
        self.assertEqual(cands, [])

    def test_illegal_et_game_changer(self):
        illegal = carte("Old Land", "Land", "{T}: Add {W} or {U}.", "WU", legal=False)
        gc = carte("Fancy Land", "Land", "{T}: Add {W} or {U}.", "WU", gc=True)
        cands, _ = self.candidats(illegal, gc)
        self.assertEqual(cands, [])

    def test_meme_carte_sous_deux_cles_comptee_une_fois(self):
        cands, _ = mb.candidate_lands({"a": SHOCK, "b": SHOCK}, set(), set("WUBRG"), ctx(), SYN, False, False)
        self.assertEqual(len(cands), 1)

    def test_monocolore_non_propose(self):
        mono = carte("Mono Land", "Land", "{T}: Add {W}.", "W")
        cands, _ = self.candidats(mono)
        self.assertEqual(cands, [])


if __name__ == "__main__":
    unittest.main()
