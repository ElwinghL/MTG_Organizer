"""Classement des terrains : entrée engagée, fetchs, ramp par type, exclusions et candidats.
Les textes sont les textes Oracle réels des cartes citées."""

import argparse
import contextlib
import io
import unittest

from aide import carte

import manabase as mb
from erreurs import EntreeInvalideError

SHOCK = carte(
    "Hallowed Fountain",
    "Land — Plains Island",
    "({T}: Add {W} or {U}.)\nAs this land enters, you may pay 2 life. If you don't, it enters tapped.",
    "WU",
)
TANGO = carte(
    "Prairie Stream",
    "Land — Plains Island",
    "({T}: Add {W} or {U}.)\nThis land enters tapped unless you control two or more basic lands.",
    "WU",
)
TURBULENT = carte(
    "Turbulent Shore",
    "Land — Plains Island",
    "({T}: Add {W} or {U}.)\nThis land enters tapped unless your opponents control eight or more lands.",
    "WU",
)
CHECK = carte(
    "Glacial Fortress",
    "Land",
    "This land enters tapped unless you control a Plains or an Island.\n{T}: Add {W} or {U}.",
    "WU",
)
TRILAND = carte("Arcane Sanctum", "Land", "This land enters tapped.\n{T}: Add {W}, {U}, or {B}.", "WUB")
DELTA = carte(
    "Polluted Delta",
    "Land",
    "{T}, Pay 1 life, Sacrifice this land: Search your library for an Island or Swamp card, "
    "put it onto the battlefield, then shuffle.",
)
WILDS = carte(
    "Evolving Wilds",
    "Land",
    "{T}, Sacrifice this land: Search your library for a basic land card, "
    "put it onto the battlefield tapped, then shuffle.",
)
VISTA = carte(
    "Prismatic Vista",
    "Land",
    "{T}, Pay 1 life, Sacrifice this land: Search your library for a basic land card, "
    "put it onto the battlefield, then shuffle.",
)
RAINBOW_VALE = carte(
    "Rainbow Vale",
    "Land",
    "{T}: Add one mana of any color. An opponent gains control of this land at the beginning of the next end step.",
    "WUBRG",
)
CITY = carte(
    "City of Brass",
    "Land",
    "Whenever this land becomes tapped, it deals 1 damage to you.\n{T}: Add one mana of any color.",
    "WUBRG",
)

CABIN = (
    "({T}: Add {G}.)\nThis land enters tapped unless you control three or more other Forests.\nWhen this land "
    "enters untapped, create a Food token. (It's an artifact with \"{2}, {T}, Sacrifice this token: You gain 3 "
    'life.")'
)

SYN = {"fam": {}, "landfall": None, "lifeloss": None, "lifegain": None}


def ctx():
    return {
        "cmds": [],
        "tribal": [],
        "no_tribal": True,
        "spells": [],
        "avail_types": set(mb.BASIC_TYPE_COLOR),
        "families": set(),
        "lifeloss_on": False,
        "scale": mb.deck_scale(99),
    }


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


class ReglesParDeck(EtatGlobal):
    def setUp(self):
        super().setUp()
        self._forces = set(mb.FORCE_BILANDS)

    def tearDown(self):
        super().tearDown()
        mb.FORCE_BILANDS.clear()
        mb.FORCE_BILANDS.update(self._forces)

    def test_biland_d_un_deck_pas_impose_au_suivant(self):
        # relance de tous les decks dans un seul processus : chaque deck repart de ses propres options
        mb.deck_land_rules(argparse.Namespace(biland=["Underground Sea"]), {"terrains_bannis": ["Arcane Sanctum"]})
        mb.deck_land_rules(argparse.Namespace(biland=[]), {"terrains_bannis": []})
        self.assertEqual((mb.FORCE_BILANDS, mb.BANNED_LANDS), (set(), set()))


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
        panorama = carte(
            "Esper Panorama",
            "Land",
            "{1}, {T}, Sacrifice Esper Panorama: Search your library for a "
            "basic Plains, Island, or Swamp card, put it onto the battlefield tapped, then shuffle.",
        )
        tout = carte(
            "Tout",
            "Land",
            "{T}, Sacrifice Tout: Search your library for a land card, put it onto the "
            "battlefield tapped, then shuffle.",
        )
        self.assertEqual((mb.fetch_spec(panorama)["basic"], mb.fetch_spec(tout)["basic"]), (True, False))

    def test_fetch_basique_non_engage(self):
        self.assertFalse(mb.fetch_spec(VISTA)["tapped"])

    def test_fiabilite_typee_superieure(self):
        self.assertGreater(mb.source_mult(DELTA), mb.source_mult(VISTA))

    def test_fetch_limite_a_l_identite(self):
        mb.IDENTITY.clear()
        mb.IDENTITY.update("UG")
        self.assertEqual(set(mb.fetch_spec(DELTA)["colors"]), {"U"})

    def test_fetch_typee_couleurs_des_cibles_du_deck(self):
        # Hallowed Fountain (Plains Island) au deck : Polluted Delta la cherche, blanc compris, simulation comprise
        # (elle trouve la cible par les types)
        self.addCleanup(mb.TYPED_REACH.__setitem__, 0, mb.TYPED_REACH[0])
        mb.TYPED_REACH[0] = {"Island": {"W", "U"}, "Plains": {"W", "U"}}
        self.assertEqual(mb.land_colors(DELTA, set("WUBRG")), set("WUB"))
        self.assertEqual(mb.land_colors(WILDS, set("WUB")), set("WUB"))
        self.assertEqual(mb.build_library({"d": (DELTA, 1)}, [], set("WUBRG"), 1)[0][1], frozenset("WUB"))

    def test_pas_un_fetch(self):
        for c in (SHOCK, TRILAND, CITY):
            self.assertIsNone(mb.fetch_spec(c), c["name"])


class RampParType(unittest.TestCase):
    def test_farseek_quatre_types(self):
        farseek = carte(
            "Farseek",
            "Sorcery",
            "Search your library for a Plains, Island, Swamp, or Mountain card, "
            "put it onto the battlefield tapped, then shuffle.",
        )
        self.assertEqual(mb.typed_search_types(farseek), {"Plains", "Island", "Swamp", "Mountain"})

    def test_natures_lore_un_type(self):
        lore = carte(
            "Nature's Lore",
            "Sorcery",
            "Search your library for a Forest card, put that card onto the battlefield, then shuffle.",
        )
        self.assertEqual(mb.typed_search_types(lore), {"Forest"})

    def test_cultivate_cherche_des_basiques_pas_des_types(self):
        cultivate = carte(
            "Cultivate",
            "Sorcery",
            "Search your library for up to two basic land cards, reveal those "
            "cards, put one onto the battlefield tapped and the other into your "
            "hand, then shuffle.",
        )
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


class PlafondDesPetitsDecks(unittest.TestCase):
    """The Unluckiest Planeswalker complété à 40 cartes : la marge de +3 réduite à +1 coupait 20 terrains à 16."""

    def test_marge_jamais_reduite_sous_trois(self):
        for taille, marge in ((40, 3), (60, 3), (99, 3), (400, 12)):  # 400 : la marge grandit toujours
            with self.subTest(taille=taille):
                self.assertEqual(mb.deck_scale(taille).land_extra, marge)
        self.assertEqual(mb.deck_scale(40).min_basics_per_color, 1)  # les autres repères restent à l'échelle

    def test_valeurs_d_origine_a_99_cartes(self):
        self.assertEqual(mb.deck_scale(99), (1.0, 3, 3, 3, 3, 4, 4, 3, 3, 3))


class BesoinsDeLaCourbe(unittest.TestCase):
    """Relance de la manabase après l'équilibrage (chaîne) : seulement si ce qu'elle lit de la courbe change."""

    def sort(self, nom, cost, cmc):
        return dict(carte(nom, "Sorcery", "", "G"), cost=cost, cmc=cmc)

    def test_un_sort_echange_au_meme_cout_ne_relance_pas(self):
        avant = mb.mana_needs(
            [(self.sort("A", "{1}{G}", 2), 10), (self.sort("B", "{3}{G}{G}", 5), 5)], {"G"}, mb.deck_scale(99)
        )
        apres = mb.mana_needs(
            [(self.sort("A", "{1}{G}", 2), 10), (self.sort("C", "{3}{G}{G}", 5), 5)], {"G"}, mb.deck_scale(99)
        )
        self.assertEqual(mb.needs_change(avant, apres), [])

    def test_courbe_qui_monte_relance_avec_la_raison(self):
        # 10 sorts à 2 -> 10 sorts à 6 : MV moyenne +4, terrains conseillés en hausse ; GG à 2 : vert plus exigeant
        avant = mb.mana_needs([(self.sort("A", "{1}{G}", 2), 10)], {"G"}, mb.deck_scale(99))
        apres = mb.mana_needs([(self.sort("A", "{4}{G}{G}", 6), 10)], {"G"}, mb.deck_scale(99))
        why = mb.needs_change(avant, apres)
        self.assertEqual((avant["terrains"], apres["terrains"]), (38, 40))
        self.assertTrue(why[0].startswith("terrains conseillés 38 → 40"))
        self.assertEqual(mb.needs_change(apres, apres), [])


class JetonsTribaux(unittest.TestCase):
    ARGOTH = carte(
        "Argoth, Sanctum of Nature",
        "Land",
        "This land enters tapped unless you control a legendary green creature.\n{T}: Add {G}.\n"
        "{2}{G}{G}, {T}: Create a 2/2 green Bear creature token, then mill three cards. "
        "Activate only as a sorcery.\n(Melds with Titania, Voice of Gaea.)",
        "G",
    )
    COUNTRYSIDE = carte(
        "Abundant Countryside",
        "Land",
        "{T}: Add {C}.\n{T}: Add one mana of any color. Spend this mana only to cast a creature "
        "spell.\n{6}, {T}: Create a 1/1 colorless Shapeshifter creature token with changeling. "
        "(It's every creature type.)",
    )
    MIRRORPOOL = carte(
        "Mirrorpool",
        "Land",
        "This land enters tapped.\n{T}: Add {C}.\n{4}{C}, {T}, Sacrifice this land: Create a token "
        "that's a copy of target creature you control.",
    )
    VAULT = carte(
        "Treasure Vault", "Artifact Land", "{T}: Add {C}.\n{X}{X}, {T}, Sacrifice this land: Create X Treasure tokens."
    )
    FIELD = carte(
        "Field of the Dead",
        "Land",
        "This land enters tapped.\n{T}: Add {C}.\nWhenever this land or another land you control enters, "
        "if you control seven or more lands with different names, create a 2/2 black Zombie creature token.",
    )

    def setUp(self):
        self._sauve = list(mb.KEYWORDS), list(mb.TRIBAL)
        mb.KEYWORDS[:] = ["token"]

    def tearDown(self):
        mb.KEYWORDS[:], mb.TRIBAL[:] = self._sauve

    def test_deck_tribal_jetons_du_type_seulement(self):
        # deck d'Ours avec --mot-cle token : un jeton Treasure ou Zombie ne sert pas le tribal
        mb.TRIBAL[:] = ["bear"]
        hits = [
            c["name"]
            for c in (self.ARGOTH, self.COUNTRYSIDE, self.MIRRORPOOL, self.VAULT, self.FIELD)
            if mb.keyword_hit(c)
        ]
        self.assertEqual(hits, ["Argoth, Sanctum of Nature", "Abundant Countryside", "Mirrorpool"])

    def test_types_cites_par_les_sorts_du_deck(self):
        # Sporecrown Thallid (deck Fungus) fait compter les Saprolings ; un jeton donné à l'adversaire (Beast
        # Within) ou « non-Human » ne citent pas un type joué
        sauve = set(mb.CREATURE_TYPES)
        mb.CREATURE_TYPES.update({"Fungus", "Saproling", "Human", "Beast"})
        try:
            got = mb.cited_creature_types(
                [
                    carte(
                        "Sporecrown Thallid",
                        "Creature — Fungus",
                        "Each other creature you control that's a Fungus or Saproling gets +1/+1.",
                    ),
                    carte(
                        "Return of the Wildspeaker",
                        "Instant",
                        "Choose one —\n• Draw cards equal to the greatest power among non-Human creatures you "
                        "control.\n• Non-Human creatures you control get +3/+3 until end of turn.",
                    ),
                    carte(
                        "Beast Within",
                        "Instant",
                        "Destroy target permanent. Its controller creates a 3/3 green Beast creature token.",
                    ),
                ]
            )
        finally:
            mb.CREATURE_TYPES.clear()
            mb.CREATURE_TYPES.update(sauve)
        self.assertEqual(got, {"fungus": "Sporecrown Thallid", "saproling": "Sporecrown Thallid"})

    def test_sans_tribal_tout_jeton_compte(self):
        mb.TRIBAL[:] = []
        self.assertEqual((mb.keyword_hit(self.VAULT), mb.keyword_hit(self.FIELD)), (["token"], ["token"]))


class Exclusions(EtatGlobal):
    def test_terrain_banni(self):
        mb.BANNED_LANDS.add("arcane sanctum")
        self.assertTrue(mb.land_exclusion(TRILAND, ctx(), proposal=True).startswith("interdit"))

    def test_banni_meme_si_toujours_autorise(self):
        bog = carte(
            "Bojuka Bog",
            "Land",
            "This land enters tapped.\nWhen this land enters, exile target player's graveyard.\n{T}: Add {B}.",
            "B",
        )
        self.assertIsNone(mb.land_exclusion(bog, ctx(), proposal=True))
        mb.BANNED_LANDS.add("bojuka bog")
        self.assertIsNotNone(mb.land_exclusion(bog, ctx(), proposal=True))

    def test_donne_le_terrain_a_l_adversaire(self):
        self.assertIn("adversaire", mb.land_exclusion(RAINBOW_VALE, ctx(), proposal=True))

    def test_sans_degats(self):
        self.assertIsNone(mb.land_exclusion(CITY, ctx(), proposal=True))
        mb.NO_PAIN[0] = True
        self.assertIn("--sans-degats", mb.land_exclusion(CITY, ctx(), proposal=True))

    def test_fetch_de_basiques_inutile_sans_basiques(self):
        self.assertIsNone(mb.land_exclusion(WILDS, ctx(), proposal=True))
        mb.NO_BASICS[0] = True
        self.assertIsNotNone(mb.land_exclusion(WILDS, ctx(), proposal=True))
        self.assertIsNone(mb.land_exclusion(DELTA, ctx(), proposal=True))  # fetch typé : garde son intérêt


class TerrainsUtilitaires(EtatGlobal):
    """Terrains que la manabase ne propose pas (effet qu'elle ne sait pas chiffrer) : listés pour l'écran."""

    def test_ecartes_listes_avec_leur_raison_si_le_deck_y_repond(self):
        cabin = carte("Gingerbread Cabin", "Land — Forest", CABIN, "G", edhrec=2944)
        arena = carte(
            "Arena",
            "Land",
            "{3}, {T}: Tap target creature you control and target creature of an "
            "opponent's. Each of those creatures deals damage equal to its power to the other.",
            "",
            edhrec=8487,
        )
        cradle = carte(
            "Gaea's Cradle", "Legendary Land", "{T}: Add {G} for each creature you control.", "G", gc=True, edhrec=442
        )
        mdfc = dict(
            carte(
                "Turntimber Symbiosis // Turntimber, Serpentine Wood",
                "Sorcery",
                "Look at the top seven "
                "cards. You may put a creature card onto the battlefield with three +1/+1 counters on it.",
                "G",
                edhrec=2367,
            ),
            mdfc_land=True,
        )
        tour = carte("Reliquary Tower", "Land", "You have no maximum hand size.\n{T}: Add {C}.", "", edhrec=20)
        sort = carte("Sort Vert", "Sorcery", "Draw a card.", "G", edhrec=1)
        bleu = carte("Terrain Bleu", "Land", "{T}: Add {U}.", "U", edhrec=5)
        vale = carte(
            "Rainbow Vale",
            "Land",
            "{T}: Add one mana of any color. An opponent gains control of Rainbow "
            "Vale at the beginning of the next end phase.",
            "WUBRG",
            "",
            edhrec=3,
        )
        cards = {c["name"].lower(): c for c in (cabin, arena, cradle, mdfc, tour, sort, bleu, vale, SHOCK)}
        deck = dict(
            ctx(),
            spells=[(carte(f"Ours {i}", "Creature — Bear", "Put a +1/+1 counter on it.", "G"), 1) for i in range(10)],
        )
        out = dict(mb.utility_lands(cards, set(), {"G"}, deck, {"Forest": 20}))
        # Reliquary Tower : rien n'y répond dans le deck ; Rainbow Vale « interdit », Terrain Bleu hors identité
        self.assertEqual(
            sorted(out),
            ["Arena", "Gaea's Cradle", "Gingerbread Cabin", "Turntimber Symbiosis // Turntimber, Serpentine Wood"],
        )
        self.assertTrue(out["Gaea's Cradle"].startswith("game changer · "))
        self.assertTrue(
            out["Turntimber Symbiosis // Turntimber, Serpentine Wood"].startswith("double face : sort / terrain · ")
        )
        self.assertTrue(out["Gingerbread Cabin"].startswith("une seule couleur · Forest ×20"))
        self.assertTrue(out["Arena"].startswith("sans mana · "))
        self.assertNotIn("Arena", dict(mb.utility_lands(cards, {"arena"}, {"G"}, deck, {"Forest": 20})))  # au deck

    def test_pertinence_pour_le_deck_avant_le_rang(self):
        # deck d'Ours : Argoth (crée des Bears) passe devant un terrain bien mieux classé sans lien avec le deck,
        # et la ligne dit pourquoi ; Gingerbread Cabin compte les Forests du deck
        argoth = carte(
            "Argoth, Sanctum of Nature",
            "Legendary Land",
            "{T}: Add {G}.\n{2}{G}{G}, {T}: Create a 2/2 green Bear creature token.",
            "G",
            edhrec=3947,
        )
        tour = carte("Reliquary Tower", "Land", "You have no maximum hand size.\n{T}: Add {C}.", "", edhrec=20)
        cabin = carte("Gingerbread Cabin", "Land — Forest", CABIN, "G", edhrec=2944)
        c = dict(ctx(), spells=[(carte(f"Ours {i}", "Creature — Bear", "", "G"), 1) for i in range(10)])
        mb.CREATURE_TYPES.add("Bear")  # rempli par main d'après l'index Scryfall
        try:
            out = mb.utility_lands(
                {x["name"].lower(): x for x in (argoth, tour, cabin)}, set(), {"G"}, c, {"Forest": 20}
            )
        finally:
            mb.CREATURE_TYPES.discard("Bear")
        # Reliquary Tower : rien n'y répond dans ce deck, absente de la section
        self.assertEqual([n for n, _ in out], ["Argoth, Sanctum of Nature", "Gingerbread Cabin"])
        self.assertTrue(out[0][1].endswith("· Bear"))
        self.assertIn("· Forest ×20", out[1][1])

    def test_terrain_de_mana_seul_pas_utilitaire(self):
        # fetch ou mana seul : le rôle de l'optimiseur, pas de cette section
        # ; une fetch à deux terrains (Blighted Woodland) est de la rampe : gardée si le deck a des basiques
        simple = carte("Terrain Vert", "Land", "{T}: Add {G}.", "G", edhrec=1)
        blighted = carte(
            "Blighted Woodland",
            "Land",
            "{T}: Add {C}.\n{3}{G}, {T}, Sacrifice this land: Search your "
            "library for up to two basic land cards, put them onto the battlefield tapped, then shuffle.",
            edhrec=995,
        )
        cards = {c["name"].lower(): c for c in (simple, WILDS, blighted)}
        self.assertEqual(
            [n for n, _ in mb.utility_lands(cards, set(), {"G"}, ctx(), {"Forest": 20})], ["Blighted Woodland"]
        )

    def test_couleur_citee_hors_identite_ecartee(self):
        # « Red legendary creatures you control » : un deck vert n'en a pas, quoique le terrain soit incolore
        def band(nom, couleur):
            return carte(
                nom,
                "Land",
                f'{couleur} legendary creatures you control have "bands with other legendary creatures."',
                "",
                edhrec=9000,
            )

        cards = {
            c["name"].lower(): c for c in (band("Adventurers' Guildhouse", "Green"), band("Mountain Stronghold", "Red"))
        }
        deck = dict(ctx(), spells=[(carte(f"Ours {i}", "Legendary Creature — Bear", "", "G"), 1) for i in range(10)])
        self.assertEqual(
            mb.utility_lands(cards, set(), {"G"}, deck),
            [("Adventurers' Guildhouse", "sans mana · créatures, légendaires")],
        )

    def test_type_choisi_compte_pour_un_deck_tribal(self):
        # Cavern of Souls nomme un type de créature : pour un deck tribal, devant un terrain sans lien
        cavern = carte(
            "Cavern of Souls",
            "Land",
            "As this land enters, choose a creature type.\n{T}: Add {C}.\n"
            "{T}: Add one mana of any color. Spend this mana only to cast a creature spell of the chosen "
            "type, and that spell can't be countered.",
            "C",
            "",
            edhrec=300,
        )
        tour = carte("Reliquary Tower", "Land", "You have no maximum hand size.\n{T}: Add {C}.", "", edhrec=20)
        cards = {c["name"].lower(): c for c in (cavern, tour)}
        sauve = list(mb.TRIBAL)
        mb.TRIBAL[:] = ["bear"]
        try:
            out = mb.utility_lands(cards, set(), {"G"}, dict(ctx(), tribal=["Bear"], no_tribal=False))
        finally:
            mb.TRIBAL[:] = sauve
        self.assertEqual(out, [("Cavern of Souls", "incolore · type choisi (tribal)")])

    def test_non_human_ne_cite_pas_human(self):
        # Drannith Ruins : « target non-Human creature » exclut les Humains au lieu de les citer
        drannith = carte(
            "Drannith Ruins",
            "Land",
            "{T}: Add {C}.\n{2}, {T}: Put two +1/+1 counters on target non-Human creature that entered this turn.",
        )
        mb.CREATURE_TYPES.add("Human")
        try:
            self.assertEqual(mb.creature_words(drannith), set())
        finally:
            mb.CREATURE_TYPES.discard("Human")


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


class TerrainsUtilitairesDuRapport(unittest.TestCase):
    def test_premiers_dans_le_rapport_avec_leur_raison(self):
        # décision de l'utilisateur : sans --interactif, ils n'étaient visibles que dans l'écran
        forest = carte("Forest", "Basic Land — Forest", "({T}: Add {G}.)", "G", edhrec=1)
        ours = carte("Ours", "Creature — Bear", "Put a +1/+1 counter on target creature you control.", "G", edhrec=5)
        n = mb.UTILITY_REPORTED + 5
        utiles = [
            carte(
                f"Utile {i}",
                "Land",
                "{T}: Add {C}.\n{2}, {T}: Put a +1/+1 counter on target creature.",
                "",
                edhrec=100 + i,
            )
            for i in range(n)
        ]
        cards = {c["name"].lower(): c for c in (forest, ours, *utiles)}
        prefs = {k: [] for k in ("terrains_bannis", "suggestions_bannies_partout")}
        prefs.update(
            {
                k: {}
                for k in (
                    "suggestions_bannies",
                    "coeur",
                    "terrains_exclus",
                    "terrains_retires",
                    "terrains_deverrouilles",
                    "planchers",
                )
            }
        )
        args = mb.parser().parse_args(["deck.txt", "--sims", "10", "--iterations", "10", "--restarts", "1"])
        res = mb.run(args, mb.parse_lines("30 Forest\n60 Ours\n"), "deck.txt", cards, {}, prefs, dire=rien)
        rap = res["report_json"]["rapport"]
        self.assertEqual(rap["candidats"]["utilitaires"], n)
        self.assertEqual(
            [u["nom"] for u in rap["terrains_utilitaires"]], [f"Utile {i}" for i in range(mb.UTILITY_REPORTED)]
        )
        self.assertEqual({u["raison"] for u in rap["terrains_utilitaires"]}, {"sans mana · marqueurs +1/+1"})


def rien(_niveau, _texte):
    """dire des tests qui ne lisent pas les messages de la manabase."""


class RelanceSansCommandant(unittest.TestCase):
    def test_commandant_changelin_oublie(self):
        # chaîne ou écran des terrains : mb.run relancé dans le même processus, sur un deck sans commandant
        args, cartes, prefs = self.petit_deck()
        sauve = mb.CMD_CHANGELING[0]
        self.addCleanup(mb.CMD_CHANGELING.__setitem__, 0, sauve)
        mb.CMD_CHANGELING[0] = True  # laissé par un commandant changelin
        mb.run(args, mb.parse_lines("30 Forest\n60 Ours\n"), "deck.txt", cartes, {}, prefs, dire=rien)
        self.assertFalse(mb.CMD_CHANGELING[0])

    def test_messages_rendus_par_dire_rien_d_imprime(self):
        args, cartes, prefs = self.petit_deck()
        dits = []
        with contextlib.redirect_stdout(io.StringIO()) as out:
            mb.run(
                args,
                mb.parse_lines("30 Forest\n60 Ours\n1 Inconnue\n"),
                "deck.txt",
                cartes,
                {},
                prefs,
                dire=lambda niveau, texte: dits.append((niveau, texte)),
            )
        self.assertEqual(out.getvalue(), "")
        self.assertIn(("warn", 'Introuvable (ignorée dans l\'analyse) : "Inconnue" (carte renommée ?)'), dits)
        self.assertIn("info", {n for n, _ in dits})  # progression (optimisation...) comprise

    def test_terrain_interdit_retire_compte_sa_quantite(self):
        # avant : n_lands baissait de la quantité du dernier terrain de la liste (30 Forest), pas du terrain retiré
        args, cartes, prefs = self.petit_deck()
        cartes["friche"] = carte("Friche", "Land", "{T}: Add {G}.", "G", edhrec=2)
        prefs["terrains_bannis"] = ["friche"]
        res = mb.run(args, mb.parse_lines("1 Friche\n30 Forest\n60 Ours\n"), "deck.txt", cartes, {}, prefs, dire=rien)
        self.assertEqual([d["nom"] for d in res["report_json"]["rapport"]["retires"]], ["Friche"])
        self.assertEqual(res["lands"], 30)

    def test_commandant_introuvable_refuse(self):
        args, cartes, prefs = self.petit_deck()
        args.commander = "Personne"
        with self.assertRaisesRegex(EntreeInvalideError, "Personne"):
            mb.run(args, mb.parse_lines("30 Forest\n"), "deck.txt", cartes, {}, prefs, dire=rien)

    @staticmethod
    def petit_deck() -> tuple:
        forest = carte("Forest", "Basic Land — Forest", "({T}: Add {G}.)", "G", edhrec=1)
        ours = carte("Ours", "Creature — Bear", "", identity="G", edhrec=5)
        prefs = {k: [] for k in ("terrains_bannis", "suggestions_bannies_partout")}
        prefs.update(
            {
                k: {}
                for k in (
                    "suggestions_bannies",
                    "coeur",
                    "terrains_exclus",
                    "terrains_retires",
                    "terrains_deverrouilles",
                    "planchers",
                )
            }
        )
        args = mb.parser().parse_args(["deck.txt", "--sims", "10", "--iterations", "10", "--restarts", "1"])
        return args, {"forest": forest, "ours": ours}, prefs


if __name__ == "__main__":
    unittest.main()
