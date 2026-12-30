"""Équilibrage d'un deck : rôles, catégories, suggestions, rapport, écran, branchement dans la chaîne."""

import argparse
import gzip
import importlib.util
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from aide import AVEC_PT, RACINE, carte

import equilibrage as eq
import manabase as mb
import roles
import scryfall_bulk as sb
import synergie as syn
import vault_obsidian as vo
import vues.terminal as vterm
import vues.texte as vt
from controleurs import config as cf
from controleurs import deck as ctrl
from controleurs import donnees, presse_papier
from controleurs import relance as rt
from erreurs import EntreeInvalideError


def analyser(f, cmds, oracle, alias, o, target, stem=None):
    """eq.analyse sur un fichier, choix de cartes relus comme le fait le contrôleur."""
    return eq.analyse(ctrl.read_entries(f), cmds, oracle, alias, o, target, cf.load_choix(), stem)


# eq.analyse charge syn.CREATURE_TYPES depuis les petits index de ces tests (« Bear »), et load_creature_types ne
# recharge pas un ensemble rempli : sans remise à l'état d'avant, un module de tests lancé après (decks de référence)
# tournait avec ces types-là
_TYPES_AVANT = set()


def setUpModule():
    _TYPES_AVANT.update(syn.CREATURE_TYPES)


def tearDownModule():
    syn.CREATURE_TYPES.clear()
    syn.CREATURE_TYPES.update(_TYPES_AVANT)


def nouvelle_session(path, stem, cmds, oracle, alias, o, target):
    return eq.EquilibrageSession(
        path.read_text(encoding="utf-8").splitlines(), stem, cmds, oracle, alias, o, target, ctrl.EqStore(stem, cmds, o)
    )


def opts(**kw):
    base = {
        "tribal": [],
        "mot_cle": [],
        "style": [],
        "favoriser_type": [],
        "cout_min": None,
        "cout_max": None,
        "bracket": None,
        "sans_categorie": [],
    }
    return argparse.Namespace(**{**base, **kw})


RAMP = "{T}: Add {G}."
PIOCHE = "Draw a card."
REMOVAL = "Destroy target creature."
MASS = "Destroy all creatures."
TERRAIN = carte("Forest", "Basic Land — Forest", "({T}: Add {G}.)", "G", edhrec=500)


class RolesPartages(unittest.TestCase):
    def test_roles_multiples(self):
        c = carte("Elfe Savant", "Creature — Elf", "{T}: Add {G}.\nWhen this enters, draw a card.")
        self.assertEqual(roles.card_roles(c), {"Ramp", "Pioche"})

    def test_pioche_additionnelle(self):
        c = carte(
            "Sylvan Library", "Enchantment", "At the beginning of your draw step, you may draw two additional cards."
        )
        self.assertIn("Pioche", roles.card_roles(c))

    def test_balayages_asymetriques_reconnus(self):
        for t in (
            "Destroy all non-Dragon creatures.",
            "Overload {6}{U}\nReturn each nonland permanent you don't control to its owner's hand.",
            "Destroy all creatures your opponents control.",
        ):
            self.assertIn("Balayage", roles.card_roles(carte("B", "Sorcery", t)), t)

    def test_suppressions_et_balayages_du_classement_de_blood(self):
        # textes Oracle ; écarts relevés en comparant au classement de Blood, puis leurs voisins dans l'index
        oui = {
            "Suppression ciblée": (
                (
                    "The owner of target permanent shuffles it into their library, then reveals the top card of their "
                    "library. If it's a permanent card, they put it onto the battlefield."
                ),
                "Put target attacking or blocking creature on top of its owner's library.",
                "Sanctum deals X damage to target creature or planeswalker, where X is the number of Shrines you control.",
                "+2: Arzakon deals 3 damage to any other target.",
                "When this creature dies, you may have target creature get -2/-2 until end of turn.",
            ),
            "Balayage": (
                (
                    "This spell costs {1} less to cast for each creature on the battlefield.\n"
                    "Blasphemous Act deals 13 damage to each creature."
                ),
                "Return all attacking creatures to their owner's hand.",
                "Put all creatures on the bottom of their owners' libraries.",
                "As an additional cost to cast this spell, pay X life.\nAll creatures get -X/-X until end of turn.",
                "Put X -1/-1 counters on each creature.",
                "When this creature enters, creatures your opponents control get -2/-2 until end of turn.",
                (
                    "Return target nonland permanent you don't control to its owner's hand.\nOverload {6}{U} (You may cast "
                    'this spell for its overload cost. If you do, change "target" in its text to "each.")'
                ),
            ),
        }
        non = {
            "Suppression ciblée": (
                "Landfall — Whenever a land you control enters, this creature deals 1 damage to target opponent.",
                (
                    "Landfall — Whenever a land you control enters, exile target permanent card with mana value 3 or less "
                    "from your graveyard."
                ),
                "Target creature you don't control gets -4/-0 until end of turn.",
                "Lava Axe deals 5 damage to target player or planeswalker.",
                "Put up to four target basic land cards from a player's graveyard on top of their library.",
                "When Fblthp becomes the target of a spell, shuffle Fblthp into its owner's library.",
                "When this enters, each creature gets -X/-X until end of turn, where X is the number of creatures.",
            ),
            "Balayage": (
                "Return all creature cards from your graveyard to your hand.",
                "When this creature enters, return each other creature you control to its owner's hand.",
            ),
        }
        for role, textes in oui.items():
            for t in textes:
                self.assertIn(role, roles.card_roles(carte("C", "Sorcery", t)), t)
        for role, textes in non.items():
            for t in textes:
                self.assertNotIn(role, roles.card_roles(carte("C", "Sorcery", t)), t)

    def test_pioche_d_un_adversaire_pas_de_la_pioche(self):
        # Smothering Tithe : c'est l'adversaire qui pioche ; Rhystic Study : c'est soi
        tithe = (
            "Whenever an opponent draws a card, that player may pay {2}. If they don't, you create a Treasure token."
        )
        study = "Whenever an opponent casts a spell, you may draw a card unless that player pays {1}."
        self.assertNotIn("Pioche", roles.card_roles(carte("T", "Enchantment", tithe)))
        self.assertIn("Pioche", roles.card_roles(carte("S", "Enchantment", study)))

    def test_pioche_etoile_quand_ce_n_est_pas_forcement_soi(self):
        mine = carte(
            "H", "Artifact", "At the beginning of each player's draw step, that player draws an additional card."
        )
        arena = carte("P", "Enchantment", "At the beginning of your upkeep, you draw a card and you lose 1 life.")
        self.assertTrue(roles.draw_by_others(mine))
        self.assertFalse(roles.draw_by_others(arena))
        self.assertEqual(vt.fonctions({"cats": ["pioche"], "star": True}), "Pioche*")

    def test_tresors_donnes_a_un_autre_pas_du_ramp(self):
        # An Offer You Can't Refuse : le texte de rappel du Trésor dit « Add one mana », mais pour l'adversaire
        rappel = ' (They\'re artifacts with "{T}, Sacrifice this token: Add one mana of any color.")'
        donne = "Counter target noncreature spell. Its controller creates two Treasure tokens." + rappel
        soi = (
            "Whenever this creature attacks a player, if no opponent has more life than that player, "
            "you create two Treasure tokens." + rappel
        )
        self.assertNotIn("Ramp", roles.card_roles(carte("A", "Instant", donne)))
        self.assertIn("Ramp", roles.card_roles(carte("G", "Creature", soi)))

    def test_vault_utilise_le_meme_dictionnaire(self):
        self.assertIs(vo.ROLE_PATTERNS, roles.ROLE_PATTERNS)


class RangEdhrec(unittest.TestCase):
    def test_index_garde_le_meilleur_rang_des_impressions(self):
        base = {
            "name": "Rhystic Study",
            "lang": "en",
            "layout": "normal",
            "type_line": "Enchantment",
            "oracle_text": "",
            "color_identity": ["U"],
            "legalities": {"commander": "legal"},
        }
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "bulk.jsonl.gz"
            with gzip.open(f, "wt", encoding="utf-8") as g:
                for st, rk in (("pcy", 50), ("jmp", 46), ("sld", None)):
                    c = dict(base, set=st, collector_number="1")
                    if rk:
                        c["edhrec_rank"] = rk
                    g.write(json.dumps(c) + "\n")
                g.write(json.dumps(dict(base, name="Sans Rang", set="x", collector_number="2")) + "\n")
            oracle, _ = sb.build_shared(donnees.bulk_cards(f))
        self.assertEqual((oracle["rhystic study"]["edhrec"], oracle["sans rang"]["edhrec"]), (46, None))


class Categories(unittest.TestCase):
    def test_carte_polyvalente_dans_deux_categories(self):
        c = carte("Elfe Savant", "Creature — Elf", RAMP + " " + PIOCHE)
        self.assertEqual(eq.categories(c, []), {"ramp", "pioche"})

    def test_terrain_et_mdfc_seulement_terrains(self):
        mdfc = dict(carte("Sorcier // Terrain", "Sorcery", PIOCHE), mdfc_land=True)
        self.assertEqual((eq.categories(TERRAIN, []), eq.categories(mdfc, [])), ({"terrains"}, {"terrains"}))

    def test_sans_role_ni_theme_coeur(self):
        self.assertEqual(eq.categories(carte("Ours", "Creature — Bear", ""), []), {"coeur"})

    def test_landfall_utilitaire(self):
        c = carte("Explorer", "Sorcery", "You may play an additional land this turn.")
        self.assertEqual(eq.categories(c, eq.theme_patterns(opts(style=["landfall"]))), {"utilitaire"})
        self.assertEqual(eq.categories(c, eq.theme_patterns(opts())), {"coeur"})

    def test_type_favorise_n_est_pas_un_mot_cle(self):
        # --favoriser-type ne touche qu'au classement des ajouts, jamais au thème
        c = carte("Ecolier", "Creature — Human", "Whenever you cast an instant spell, scry 1.")
        self.assertNotIn("utilitaire", eq.categories(c, eq.theme_patterns(opts(favoriser_type=["instant"]))))

    def test_tribal_type_choisi(self):
        th = eq.theme_patterns(opts(tribal=["Merfolk"]))
        lord = carte("Seigneur", "Creature — Merfolk", "Other Merfolk you control get +1/+1.")
        choisi = carte("Banniere", "Artifact", "Creatures of the chosen type get +1/+1.")
        self.assertEqual((eq.categories(lord, th), eq.categories(choisi, th)), ({"utilitaire"}, {"utilitaire"}))


class Bilan(unittest.TestCase):
    def test_commandant_qui_pioche_abaisse_la_pioche(self):
        cmd = carte("Chef", "Legendary Creature — Human", "Whenever you attack, draw a card.")
        b = eq.bilan([(1, carte("Divination", "Sorcery", PIOCHE))], [cmd], [])
        self.assertEqual((b["pioche"]["min"], b["pioche"]["max"], b["pioche"]["n"]), (9, 11, 1))

    def test_quantites_et_bornes(self):
        b = eq.bilan([(36, TERRAIN), (2, carte("Ours", "Creature — Bear", ""))], [], [])
        self.assertEqual((b["terrains"]["n"], b["coeur"]["n"], b["coeur"]["max"]), (36, 2, None))
        self.assertEqual((b["utilitaire"]["min"], b["utilitaire"]["max"]), (None, None))  # sans thème

    def test_sans_bracket_ou_bracket_1_a_3_fourchettes_actuelles(self):
        bornes = lambda b: {k: (b[k]["min"], b[k]["max"]) for k in ("terrains", "ramp", "pioche", "removal", "mass")}
        self.assertEqual(bornes(eq.bilan([], [], [])), {k: eq.RANGES[k] for k in bornes(eq.bilan([], [], []))})
        for br in (1, 2, 3):
            self.assertEqual(bornes(eq.bilan([], [], [], bracket=br)), bornes(eq.bilan([], [], [])))

    def test_bracket_haut_fourchettes_hautes_balayage_sans_minimum(self):
        for br in (4, 5):
            b = eq.bilan([], [], [], bracket=br)
            self.assertEqual((b["ramp"]["min"], b["ramp"]["max"], b["pioche"]["min"]), (8, 18, 4))
            # None, pas remonté à 1 comme une borne chiffrée : aucun balayage manquant
            self.assertEqual((b["mass"]["min"], b["mass"]["max"]), (None, 3))
            self.assertNotIn("mass", eq._deficits(b))
        b = eq.bilan([(4, carte("Balayage", "Sorcery", "Destroy all creatures."))], [], [], bracket=5)
        lignes = vt.equilibrage_lignes(eq.report_data("D", b, [], [], [], 4, 99))
        self.assertTrue(any("≤ 3" in ligne and "excédent 1" in ligne for ligne in lignes), lignes)
        self.assertIn("/≤3 ⚠", vterm._state_line(b))


BIDENT = (
    "Whenever a creature you control deals combat damage to a player, you may draw a card.\n"
    "{1}{U}, {T}: Creatures your opponents control attack this turn if able."
)


class AttaqueForcee(unittest.TestCase):
    def test_motif(self):
        for t in (
            BIDENT,
            "When this creature enters, goad target creature an opponent controls.",
            "Enchanted creature gets +2/+2 and is goaded.",
            "Target creature attacks this turn if able.",
        ):
            self.assertIn("Attaque forcée", roles.card_roles(carte("A", "Instant", t)), t)
        # contrainte sur sa propre créature (Juggernaut), pas un effet sur les adversaires
        self.assertNotIn(
            "Attaque forcée",
            roles.card_roles(carte("J", "Artifact Creature", "This creature attacks each combat if able.")),
        )

    def test_pioche_et_attaque_forcee_retiree_apres_les_cartes_a_une_fonction(self):
        bident = carte("Bident of Thassa", "Legendary Enchantment Artifact", BIDENT, "U", edhrec=9000)
        deck = [(1, bident)] + [(1, carte(f"P{i}", "Sorcery", PIOCHE, "U", edhrec=10)) for i in range(14)]
        b = eq.bilan(deck, [], [])
        self.assertEqual(eq.categories(bident, []), {"pioche", "attaque"})
        self.assertEqual((b["attaque"]["n"], b["attaque"]["min"], b["attaque"]["max"]), (1, None, None))
        # 15 pioches pour 10 à 12 : 5 retraits possibles, ceux à une fonction d'abord malgré le rang de Bident
        cuts = [p["name"] for p in eq.suggest_cuts(b, deck, [], [], 2)]
        self.assertEqual(len(cuts), 5)
        self.assertNotIn("Bident of Thassa", cuts)
        # cartes à une fonction protégées (touche c), pioche au-dessus de son minimum : Bident part
        keep = {f"p{i}" for i in range(14)}
        self.assertEqual([p["name"] for p in eq.suggest_cuts(b, deck, [], [], 1, keep)], ["Bident of Thassa"])

    def test_jamais_ajoutee_pour_l_attaque_seule(self):
        goad = carte("Provoc", "Sorcery", "Goad target creature.", "U", edhrec=1)
        b = eq.bilan([], [], [])
        self.assertNotIn(
            "Provoc",
            [p["name"] for p in eq.suggest_adds(b, oracle_de(goad), eq.FiltreAjouts(set(), {"U"}, set()), [], free=5)],
        )


class CategoriesSansFourchette(unittest.TestCase):
    def test_motifs(self):
        cas = {
            "Jeska's Will": ("Exile the top three cards of your library. You may play them this turn.", "impulse"),
            "Raise the Alarm": ("Create two 1/1 white Soldier creature tokens.", "jetons"),
            "Medallion": ("Red spells you cast cost {1} less to cast.", "reduction"),
            "Anthem": ("Creatures you control get +1/+1.", "anthem"),
            "Reiterate": ("Copy target instant or sorcery spell.", "copie"),
            "Time Warp": ("Target player takes an extra turn after this one.", "tour"),
            "Bats": ("At the beginning of your upkeep, each opponent loses 1 life.", "drain"),
            "Brawn": ("As long as this is in your graveyard, creatures you control have trample.", "mots"),
            "Travel Preparations": ("Put a +1/+1 counter on each of up to two target creatures.", "compteurs"),
            "Metamorph": (
                "You may have this artifact enter as a copy of any artifact or creature on the battlefield.",
                "clones",
            ),
            "Stock Up": (
                (
                    "Look at the top five cards of your library. Put two of them into your hand and the "
                    "rest on the bottom of your library in any order."
                ),
                "selection",
            ),
            "Deflecting Swat": (
                (
                    "If you control a commander, you may cast this spell without paying its mana "
                    "cost.\nYou may choose new targets for target spell or ability."
                ),
                "gratuit",
            ),
            "Ephemerate": (
                "Exile target creature you control, then return it to the battlefield under its owner's control.",
                "blink",
            ),
            "Soul Warden": ("Whenever another creature enters, you gain 1 life.", "vie"),
            "Viscera Seer": ("Sacrifice a creature: Scry 1.", "aristocrates"),
            "Moraug": ("After the main phase, there is an additional combat phase.", "combat"),
            "Glimpse": ("Target player mills three cards.", "mill"),
            "Stitcher's Supplier": ("When this creature enters or dies, mill three cards.", "selfmill"),
            "Rest": ("Exile target player's graveyard.", "exilcim"),
            "Thalia": ("Noncreature spells cost {1} more to cast.", "stax"),
            "Lightning Greaves": ("Equipped creature has shroud and haste.\nEquip {0}", "voltron"),
            "Insurrection": ("Untap all creatures and gain control of them until end of turn.", "vol"),
            "Panharmonicon": (
                (
                    "If an artifact or creature entering causes a triggered ability of a permanent you "
                    "control to trigger, that ability triggers an additional time."
                ),
                "doubleurs",
            ),
            "Veyran": ("Whenever you cast an instant or sorcery spell, scry 1.", "spells"),
            "Changeling Outcast": ("Changeling\nThis creature can't block and can't be blocked.", "imblocable"),
            "Ram Through": (
                "Target creature you control deals damage equal to its power to target creature you don't control.",
                "fling",
            ),
            "Impact Tremors": (
                "Whenever a creature you control enters, this enchantment deals 1 damage to each opponent.",
                "drain",
            ),
        }
        for n, (txt, k) in cas.items():
            self.assertEqual(eq.categories(carte(n, "Sorcery", txt), []), {k, "coeur"}, n)
        # réduction de la carte elle-même, Trésor : pas ces catégories
        self.assertNotIn("reduction", eq.categories(carte("S", "Sorcery", "This spell costs {1} less to cast."), []))
        tresor = carte("T", "Sorcery", "Create a Treasure token.")
        self.assertNotIn("jetons", eq.categories(tresor, []))
        swan = (
            "Counter target enchantment, instant, or sorcery spell. Its controller creates a 2/2 blue Bird "
            "creature token with flying."
        )
        self.assertNotIn("jetons", eq.categories(carte("Swan Song", "Instant", swan), []))
        swords = "Exile target creature. Its controller gains life equal to its power."
        self.assertNotIn("vie", eq.categories(carte("Swords to Plowshares", "Instant", swords), []))
        vision = (
            "Suspend 4—{U} (Rather than cast this card from your hand, pay {U} and exile it with four time "
            "counters on it. When the last is removed, you may cast it without paying its mana cost.)\n"
            "Target player draws three cards."
        )
        self.assertNotIn("gratuit", eq.categories(carte("Ancestral Vision", "Sorcery", vision), []))
        carte_map = (
            "Whenever a land an opponent controls enters, if that player controls more lands than you, "
            "you may put a land card from your hand onto the battlefield."
        )
        self.assertNotIn("gratuit", eq.categories(carte("Archaeomancer's Map", "Artifact", carte_map), []))
        self.assertIn("gratuit", eq.categories(carte("Bloodbraid Elf", "Creature", "Haste\nCascade"), []))
        lore = "Search your library for a Forest card, put that card onto the battlefield, then shuffle."
        farseek = (
            "Search your library for a Plains, Island, Swamp, or Mountain card and put it onto the battlefield tapped."
        )
        hireling = (
            "Whenever one or more creatures you control deal combat damage to a player, create two Treasure tokens."
        )
        for n, t in (("Nature's Lore", lore), ("Farseek", farseek), ("Grim Hireling", hireling)):
            self.assertIn("ramp", eq.categories(carte(n, "Sorcery", t), []), n)
        reanimate = (
            "Put target creature card from a graveyard onto the battlefield under your control. You lose life "
            "equal to its mana value."
        )
        self.assertIn("recursion", eq.categories(carte("Reanimate", "Sorcery", reanimate), []))
        cloak = eq.categories(
            carte("Whispersilk Cloak", "Artifact — Equipment", "Equipped creature can't be blocked and has shroud."), []
        )
        self.assertTrue({"voltron", "imblocable"} <= cloak)
        self.assertNotIn(
            "voltron",
            eq.categories(carte("Pacifism", "Enchantment — Aura", "Enchanted creature can't attack or block."), []),
        )
        wrath = "Destroy all creatures. They can't be regenerated."
        self.assertEqual(eq.categories(carte("Wrath of God", "Sorcery", wrath), []), {"mass"})

    def test_impulse_compte_en_pioche_dans_un_deck_d_exil(self):
        jw = carte("Jeska's Will", "Sorcery", "Exile the top three cards of your library. You may play them this turn.")
        self.assertEqual(eq.categories(jw, [], impulse_draw=True), {"pioche"})
        prosper = "Whenever you play a card exiled with one of your permanents, deal 1 damage to each opponent."
        self.assertTrue(eq.EXILE_DECK_RE.search(prosper))
        self.assertFalse(eq.EXILE_DECK_RE.search("Whenever you attack, draw a card."))


def oracle_de(*cartes):
    return {c["name"].lower(): c for c in cartes}


class Suggestions(unittest.TestCase):
    def deck_sans_pioche(self):
        return [(1, carte("Ours", "Creature — Bear", "", "G"))]

    def test_cout_min_et_max(self):
        bon = carte("Gros", "Sorcery", PIOCHE, "G", edhrec=5)
        bon["cmc"] = 6
        petit = carte("Petit", "Sorcery", PIOCHE, "G", edhrec=1)
        petit["cmc"] = 2
        b = eq.bilan([], [], [])
        noms = lambda cmc: [
            p["name"]
            for p in eq.suggest_adds(b, oracle_de(bon, petit), eq.FiltreAjouts(set(), set("G"), set(), cmc), [])
        ]
        self.assertEqual(noms((5, None)), ["Gros"])
        self.assertEqual(noms((None, 3)), ["Petit"])
        self.assertEqual(noms((None, None)), ["Petit", "Gros"])

    def test_cout_min_superieur_au_max_refuse(self):
        with self.assertRaisesRegex(EntreeInvalideError, "--cout-min 5 plus grand que --cout-max 3"):
            eq.analyse([], [], {}, {}, opts(cout_min=5, cout_max=3), 99, {})

    def test_suggestions_filtrees(self):
        bonne = carte("Bonne Pioche", "Sorcery", PIOCHE, "U", edhrec=10)
        exclues = [
            carte("Changer", "Sorcery", PIOCHE, "U", gc=True, edhrec=1),
            carte("Bannie", "Sorcery", PIOCHE, "U", edhrec=2),
            carte("Illegale", "Sorcery", PIOCHE, "U", legal=False, edhrec=3),
            carte("Rouge", "Sorcery", PIOCHE, "R", edhrec=4),
            carte("Terrain Pioche", "Land", PIOCHE, "U", edhrec=5),
            carte("Deja La", "Sorcery", PIOCHE, "U", edhrec=6),
            dict(carte("Maison", "Sorcery", PIOCHE, "U", edhrec=7), custom=True),
            carte("Sans Rang", "Sorcery", PIOCHE, "U"),
        ]
        b = eq.bilan(self.deck_sans_pioche(), [], [])
        adds = eq.suggest_adds(b, oracle_de(bonne, *exclues), eq.FiltreAjouts({"deja la"}, {"U", "G"}, {"bannie"}), [])
        self.assertEqual([a["name"] for a in adds], ["Bonne Pioche"])

    def test_carte_double_face_proposee_une_fois(self):
        # index de la chaîne (deck.avec_faces_avant) : la face avant pointe sur la même fiche que le nom complet
        dfc = carte("Pioche Recto // Verso", "Sorcery", PIOCHE, "U", edhrec=1)
        cards = ctrl.avec_faces_avant(oracle_de(dfc))
        self.assertEqual(len(cards), 2)
        adds = eq.suggest_adds(
            eq.bilan(self.deck_sans_pioche(), [], []), cards, eq.FiltreAjouts(set(), {"U", "G"}, set()), []
        )
        self.assertEqual([a["name"] for a in adds], ["Pioche Recto // Verso"])

    def test_entree_reversible_sans_type_ignoree(self):
        # « Sol Ring // Sol Ring » (impression réversible) : entrée d'index sans type, pas une vraie carte
        rev = dict(carte("Sol Ring // Sol Ring", "", "{T}: Add {C}{C}.", "", edhrec=1))
        b = eq.bilan(self.deck_sans_pioche(), [], [])
        self.assertEqual(eq.suggest_adds(b, oracle_de(rev), eq.FiltreAjouts(set(), {"U", "G"}, set()), []), [])

    def test_suggestions_classees_polyvalence(self):
        simple = carte("Simple", "Sorcery", PIOCHE, "U", edhrec=10)
        double = carte("Double", "Creature — Elf", RAMP + " " + PIOCHE, "G", edhrec=14)
        ramps = [(1, carte(f"R{i}", "Artifact", RAMP)) for i in range(10)]  # ramp au minimum : seule la pioche manque
        b = eq.bilan(ramps, [], [])
        adds = eq.suggest_adds(b, oracle_de(simple, double), eq.FiltreAjouts(set(), {"U", "G"}, set()), [])
        self.assertEqual([a["name"] for a in adds], ["Double", "Simple"])  # 14 / 1,5 < 10

    def test_types_favorises_remontent(self):
        simple = carte("Simple", "Sorcery", PIOCHE, "U", edhrec=10)
        bete = carte("Bete", "Artifact Creature — Golem", PIOCHE, "U", edhrec=15)
        ramps = [(1, carte(f"R{i}", "Artifact", RAMP)) for i in range(10)]  # seule la pioche manque
        b = eq.bilan(ramps, [], [])
        sans = eq.suggest_adds(b, oracle_de(simple, bete), eq.FiltreAjouts(set(), {"U"}, set()), [])
        avec = eq.suggest_adds(b, oracle_de(simple, bete), eq.FiltreAjouts(set(), {"U"}, set()), [], {"creature"})
        self.assertEqual([a["name"] for a in sans], ["Simple", "Bete"])
        # Simple (#10), hors liste : 10 × 4 > 15, meilleur rang de la liste ; pas proposée
        self.assertEqual([a["name"] for a in avec], ["Bete"])
        tres_bonne = carte("Tres Bonne", "Sorcery", PIOCHE, "U", edhrec=3)  # 3 × 4 ≤ 15 : proposée quand même
        avec = eq.suggest_adds(
            b, oracle_de(simple, bete, tres_bonne), eq.FiltreAjouts(set(), {"U"}, set()), [], {"creature"}
        )
        self.assertEqual([a["name"] for a in avec], ["Tres Bonne", "Bete"])  # 3 < 15 / 2 : en tête

    def test_ordre_des_types_favorises(self):
        ephemere = carte("Ephemere", "Instant", PIOCHE, "U", edhrec=10)
        bete = carte("Bete", "Enchantment Creature — Golem", PIOCHE, "U", edhrec=15)
        ramps = [(1, carte(f"R{i}", "Artifact", RAMP)) for i in range(10)]  # seule la pioche manque
        b = eq.bilan(ramps, [], [])

        def noms(fav):
            return [
                a["name"]
                for a in eq.suggest_adds(b, oracle_de(ephemere, bete), eq.FiltreAjouts(set(), {"U"}, set()), [], fav)
            ]

        self.assertEqual(noms(["creature", "instant"]), ["Bete", "Ephemere"])  # 15 / 4 < 10 / 2
        self.assertEqual(noms(["instant", "creature"]), ["Ephemere", "Bete"])  # 10 / 4 < 15 / 2
        bete_aff = eq.suggest_adds(
            b, oracle_de(bete), eq.FiltreAjouts(set(), {"U"}, set()), [], ["enchantment", "creature"]
        )[0]
        self.assertEqual(bete_aff["fav"], ["enchantment", "creature"])  # dans l'ordre donné

    def test_balayage_asymetrique_favorise_et_affiche(self):
        sym = carte("Sym", "Sorcery", MASS, "W", edhrec=10)
        asym = carte("Asym", "Sorcery", "Destroy all creatures your opponents control.", "W", edhrec=15)
        adds = eq.suggest_adds(eq.bilan([], [], []), oracle_de(sym, asym), eq.FiltreAjouts(set(), {"W"}, set()), [])
        masses = [a for a in adds if a["cats"] == ["mass"]]
        self.assertEqual([a["name"] for a in masses], ["Asym", "Sym"])  # 15 / 2 < 10
        self.assertIn("Mass removal asymétrique", vt.fonctions(masses[0]))
        self.assertEqual(vt.fonctions(masses[1]), "Mass removal")
        meathook = carte(
            "Meathook",
            "Enchantment",
            "When this enters, each creature gets -X/-X until end of turn.\n"
            "Whenever a creature your opponents control dies, you gain 1 life.",
        )
        self.assertFalse(eq._asym(meathook, {"mass"}))  # l'asymétrie doit être dans la phrase du balayage

    def test_places_libres_comblees(self):
        # deck équilibré mais sous sa taille : assez d'ajouts pour combler (+ 2), sans fonction au-dessus de son max
        cands = [carte(f"P{i}", "Sorcery", PIOCHE, "U", edhrec=i + 1) for i in range(3)] + [
            carte(f"R{i}", "Artifact", RAMP, "U", edhrec=i + 10) for i in range(5)
        ]
        deck = [(1, carte(f"D{i}", "Sorcery", PIOCHE, "U")) for i in range(12)]  # pioche 12 = max
        deck += [(1, carte(f"A{i}", "Artifact", RAMP, "U")) for i in range(10)]  # ramp 10 = min
        adds = eq.suggest_adds(
            eq.bilan(deck, [], []), oracle_de(*cands), eq.FiltreAjouts(set(), {"U"}, set()), [], free=3
        )
        self.assertEqual([a["name"] for a in adds], ["R0", "R1"])  # 2 places de ramp avant son max (12)

    def test_manque_plus_deux_alternatives(self):
        cands = [carte(f"P{i}", "Sorcery", PIOCHE, "U", edhrec=i + 1) for i in range(20)]
        deck = [(1, carte(f"D{i}", "Sorcery", PIOCHE, "U")) for i in range(7)]  # pioche 7, min 10
        adds = eq.suggest_adds(eq.bilan(deck, [], []), oracle_de(*cands), eq.FiltreAjouts(set(), {"U"}, set()), [])
        self.assertEqual(sum("pioche" in a["cats"] for a in adds), 5)


class Retraits(unittest.TestCase):
    def test_retraits_jamais_commandant_terrain_maison_coeur(self):
        cmd = carte("Chef", "Legendary Creature — Human", MASS, edhrec=9000)
        masses = [carte(f"M{i}", "Sorcery", MASS, edhrec=100 + i) for i in range(5)]  # 5 > max 3
        deck = [
            (1, cmd),
            (1, TERRAIN),
            (1, carte("Ours", "Creature — Bear", "", edhrec=99999)),
            (1, dict(carte("Maison", "Sorcery", MASS), custom=True)),
        ] + [(1, m) for m in masses]
        cuts = eq.suggest_cuts(eq.bilan(deck, [cmd], []), deck, [cmd], [], 0)
        self.assertEqual([c["name"] for c in cuts], ["M4", "M3"])  # excédent 2, rang le moins bon d'abord

    def test_retrait_ne_passe_pas_sous_le_minimum(self):
        ramps = [carte(f"R{i}", "Artifact", RAMP, edhrec=10 + i) for i in range(10)]  # ramp 10 = min
        cuts = eq.suggest_cuts(eq.bilan([(1, r) for r in ramps], [], []), [(1, r) for r in ramps], [], [], 3)
        self.assertEqual(cuts, [])

    def test_coeur_retire_seulement_au_dessus_de_30_et_en_dernier(self):
        ramps = [carte(f"R{i}", "Artifact", RAMP, edhrec=10 + i) for i in range(11)]  # 11, min 10
        coeur = [carte(f"Ours{i}", "Creature — Bear", "", edhrec=99999 - i) for i in range(32)]
        deck = [(1, r) for r in ramps] + [(1, c) for c in coeur]
        cuts = eq.suggest_cuts(eq.bilan(deck, [], []), deck, [], [], 5)
        self.assertEqual([c["name"] for c in cuts], ["R10", "Ours0", "Ours1"])  # cœur ramené à 30, pas plus

    def test_theme_et_coeur_sans_maximum(self):
        th = eq.theme_patterns(opts(style=["landfall"]))
        lf = [
            carte(
                f"L{i}",
                "Creature — Elemental",
                "Landfall — Whenever a land you control enters, gain 1 life.",
                edhrec=5000 + i,
            )
            for i in range(20)
        ]
        ours = [carte(f"Ours{i}", "Creature — Bear", "", edhrec=9000 + i) for i in range(40)]
        deck = [(1, c) for c in lf + ours]
        b = eq.bilan(deck, [], th)
        self.assertEqual((b["utilitaire"]["max"], b["coeur"]["max"]), (None, None))
        self.assertEqual(eq.suggest_cuts(b, deck, [], th, 0), [])  # aucun excédent à retirer

    def test_type_favorise_affiche(self):
        bete = carte("Bete", "Artifact Creature — Golem", PIOCHE + " " + REMOVAL, "U", edhrec=15)
        ramps = [(1, carte(f"R{i}", "Artifact", RAMP)) for i in range(10)]
        adds = eq.suggest_adds(
            eq.bilan(ramps, [], []), oracle_de(bete), eq.FiltreAjouts(set(), {"U"}, set()), [], {"creature"}
        )
        self.assertEqual((adds[0]["cats"], adds[0]["fav"]), (["pioche", "removal"], ["creature"]))
        self.assertIn("Pioche, Removal ciblé · creature", vt.ligne_proposition(adds[0]))

    def test_theme_garde_son_maximum_pour_faire_de_la_place(self):
        th = eq.theme_patterns(opts(style=["landfall"]))
        # utilitaire 14, max 12
        lf = [
            carte(
                f"L{i}",
                "Creature — Elemental",
                "Landfall — Whenever a land you control enters, gain 1 life.",
                edhrec=5000 + i,
            )
            for i in range(14)
        ]
        deck = [(1, c) for c in lf]
        cuts = eq.suggest_cuts(eq.bilan(deck, [], th), deck, [], th, 6)
        self.assertEqual([c["name"] for c in cuts], ["L13", "L12"])  # excédent seulement

    def test_carte_du_coeur_jamais_retiree(self):
        masses = [carte(f"M{i}", "Sorcery", MASS, edhrec=100 + i) for i in range(5)]  # 5 > max 3
        deck = [(1, m) for m in masses]
        cuts = eq.suggest_cuts(eq.bilan(deck, [], []), deck, [], [], 0, keep={"m4"})
        self.assertEqual([c["name"] for c in cuts], ["M3", "M2"])

    def test_balayage_symetrique_retire_avant_l_asymetrique(self):
        masses = [carte(f"M{i}", "Sorcery", MASS, edhrec=100 + i) for i in range(3)]
        asym = carte("Asym", "Sorcery", "Destroy all creatures your opponents control.", edhrec=9999)
        deck = [(1, c) for c in masses + [asym]]  # 4 > max 3
        cuts = eq.suggest_cuts(eq.bilan(deck, [], []), deck, [], [], 0)
        self.assertEqual([c["name"] for c in cuts], ["M2"])  # pas Asym, pire rang

    def test_polyvalente_jamais_retiree(self):
        multi = [carte(f"X{i}", "Creature — Elf", MASS + " " + PIOCHE, edhrec=10 + i) for i in range(5)]
        deck = [(1, m) for m in multi]
        self.assertEqual(eq.suggest_cuts(eq.bilan(deck, [], []), deck, [], [], 0), [])


class Analyse(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.vrai = cf.CONFIG_FILE
        cf.CONFIG_FILE = self.tmp / "sets_config.json"
        cf.CONFIG_FILE.with_name("choix_cartes.json").write_text(
            '{"suggestions_bannies": {"deck": ["Carte Fantome"], "autre": ["Pioche Verte"]}}', encoding="utf-8"
        )

    def tearDown(self):
        cf.CONFIG_FILE = self.vrai

    def lancer(self, lignes, target=99):
        f = self.tmp / "deck.txt"
        f.write_text("\n".join(lignes) + "\n", encoding="utf-8")
        ours = carte("Ours", "Creature — Bear", "", "G", edhrec=500)
        maison = dict(carte("Maison", "Sorcery", PIOCHE, "G"), custom=True)
        oracle = oracle_de(ours, maison, TERRAIN, carte("Pioche Verte", "Sorcery", PIOCHE, "G", edhrec=3))
        return analyser(f, [], oracle, {}, opts(), target, "deck")

    def test_introuvable_et_maison_signalees_hors_comptes(self):
        b, adds, cuts, notes, entries, total = self.lancer(["1 Ours", "1 Maison", "1 Inconnue"])
        self.assertEqual((b["coeur"]["n"], b["pioche"]["n"], total), (1, 0, 3))
        self.assertTrue(any("Inconnue" in n for n in notes) and any("Maison" in n for n in notes))
        self.assertNotIn("Maison", [c["name"] for c in cuts])

    def test_commandant_inconnu_aucun_ajustement_et_signale(self):
        b, adds, cuts, notes, *_ = self.lancer(["1 Ours"])
        self.assertEqual(b["pioche"]["min"], 10)
        self.assertTrue(any("commandant" in n.lower() for n in notes))
        self.assertEqual([a["name"] for a in adds], ["Pioche Verte"])  # identité déduite : vert

    def test_bannie_seulement_pour_son_deck(self):
        adds = self.lancer(["1 Ours"])[1]
        self.assertEqual([a["name"] for a in adds], ["Pioche Verte"])  # bannie pour « autre » seulement

    def test_bannie_pour_tous_les_decks(self):
        # touche b : liste commune à tous les decks, en plus de celle du deck (touche e)
        cf.CONFIG_FILE.with_name("choix_cartes.json").write_text(
            '{"suggestions_bannies_partout": ["Pioche Verte"]}', encoding="utf-8"
        )
        self.assertEqual(self.lancer(["1 Ours"])[1], [])

    def test_nom_banni_sans_carte_signale(self):
        notes = self.lancer(["1 Ours"])[3]
        self.assertTrue(any("Carte Fantome" in n for n in notes))

    def test_ligne_du_commandant_hors_compte(self):
        # la liste proposée par la manabase commence par le commandant (pour l'homogénéisation)
        cmd = carte("Chef", "Legendary Creature — Human", "", "G", edhrec=50)
        f = self.tmp / "deck.txt"
        f.write_text("1 Chef\n1 Ours\n", encoding="utf-8")
        oracle = oracle_de(cmd, carte("Ours", "Creature — Bear", "", "G", edhrec=500))
        b, adds, cuts, notes, entries, total = analyser(f, [cmd], oracle, {}, opts(), 1)
        self.assertEqual((total, b["coeur"]["n"]), (1, 1))

    def test_coeur_du_deck_lu_dans_la_config(self):
        cf.mark_core("deck", "Ours")
        b, adds, cuts, notes, *_ = self.lancer(["40 Ours"], target=40)  # cœur 40 > 30 : retirable
        self.assertNotIn("Ours", [c["name"] for c in cuts])
        self.assertTrue(any("Ours" in n and "cœur" in n.lower() for n in notes))

    def test_places_libres_avant_retraits_pour_faire_de_la_place(self):
        # balayage : manque 1 ; une place libre (98 cartes pour 99) : pas de ramp retiré pour faire de la place
        cartes = (
            [carte(f"R{i}", "Artifact", RAMP, "G", edhrec=10 + i) for i in range(11)]
            + [carte(f"P{i}", "Sorcery", PIOCHE, "G", edhrec=10 + i) for i in range(10)]
            + [carte(f"K{i}", "Instant", REMOVAL, "G", edhrec=10 + i) for i in range(5)]
        )
        f = self.tmp / "deck.txt"
        f.write_text("".join(f"1 {c['name']}\n" for c in cartes) + "72 Ours\n", encoding="utf-8")
        oracle = oracle_de(
            *cartes,
            carte("Ours", "Creature — Bear", "", "G", edhrec=500),
            carte("Rasage", "Sorcery", MASS, "G", edhrec=5),
        )
        cuts = analyser(f, [], oracle, {}, opts(), 99, "deck")[2]
        self.assertEqual(cuts, [])
        self.assertEqual(len(analyser(f, [], oracle, {}, opts(), 98, "deck")[2]), 1)  # complet : 1 retrait

    def test_sort_qui_cherche_un_basique_absent_retire(self):
        # une seule Plains : Chercheur (basic Plains) est retiré d'office, sa place sert aux ajouts ;
        # Fixeur (basic Forest or Plains) garde 2 Forest à chercher ; Cultivate (basic land) : tout basique
        cherche = "Search your library for a basic {} card, put it onto the battlefield."
        f = self.tmp / "deck.txt"
        f.write_text("1 Plains\n2 Forest\n1 Chercheur\n1 Fixeur\n1 Cultivate\n94 Ours\n", encoding="utf-8")
        oracle = oracle_de(
            carte("Plains", "Basic Land — Plains", "", "W"),
            TERRAIN,
            carte("Chercheur", "Sorcery", cherche.format("Plains"), "", "W", edhrec=40),
            carte("Fixeur", "Sorcery", cherche.format("Forest or Plains"), "", "GW", edhrec=41),
            carte("Cultivate", "Sorcery", cherche.format("land"), "", "G", edhrec=42),
            carte("Ours", "Creature — Bear", "", "GW", edhrec=500),
        )
        b, adds, cuts, notes, entries, total = analyser(f, [], oracle, {}, opts(), 99, "deck")
        self.assertEqual([c["name"] for c in cuts if "desc" in c], ["Chercheur"])
        self.assertEqual(cuts[0]["desc"], "cherche Plains de base : moins de 2 au deck")
        self.assertNotIn("Chercheur", [n for k in b.values() for n in k["cartes"]])  # hors bilan

    def test_deck_trop_long_retraits_pour_revenir_a_la_cible(self):
        # la manabase ne s'occupe plus de la taille du deck : 101 cartes pour 99, 2 retraits de plus
        cartes = [carte(f"C{i}", "Creature — Bear", "", "G", edhrec=100 + i) for i in range(101)]
        f = self.tmp / "deck.txt"
        f.write_text("".join(f"1 {c['name']}\n" for c in cartes), encoding="utf-8")
        oracle = oracle_de(*cartes)
        n99, n101 = (len(analyser(f, [], oracle, {}, opts(), t, "deck")[2]) for t in (99, 101))
        self.assertEqual(n99 - n101, 2)

    def test_taille_400(self):
        b, adds, cuts, notes, entries, total = self.lancer(["399 Ours"], target=399)
        self.assertEqual((b["coeur"]["n"], total), (399, 399))
        self.assertEqual((b["ramp"]["min"], b["ramp"]["max"], b["coeur"]["min"]), (40, 48, 101))  # × 399 / 99

    def test_fourchettes_proportionnelles_a_la_taille(self):
        th = eq.theme_patterns(opts(style=["landfall"]))
        b = eq.bilan([], [], th, 198)  # deck deux fois plus grand
        self.assertEqual(
            {k: (v["min"], v["max"]) for k, v in b.items()},
            {
                "terrains": (72, 80),
                "ramp": (20, 24),
                "pioche": (20, 24),
                "removal": (10, 16),
                "mass": (2, 6),
                **dict.fromkeys(eq.FREE, (None, None)),
                "utilitaire": (8, None),
                "coeur": (50, None),
            },
        )
        self.assertEqual((b["utilitaire"]["floor"], b["coeur"]["floor"]), (24, 60))
        petit = eq.bilan([], [], [], 59)  # jamais 0 pour une fonction
        self.assertEqual((petit["mass"]["min"], petit["ramp"]["min"]), (1, 6))

    def test_rapport_ecrit(self):
        b, adds, cuts, notes, entries, total = self.lancer(["1 Ours"])
        t = "\n".join(vt.equilibrage_lignes(eq.report_data("MonDeck", b, adds, cuts, notes, total, 99)))
        self.assertIn("10-12", t)
        self.assertIn("Pioche Verte", t)

    def test_rapport_json(self):
        b, adds, cuts, notes, entries, total = self.lancer(["1 Ours"])
        d = eq.report_json(
            eq.report_data("MonDeck", b, adds, cuts, notes, total, 99),
            [carte("Chef", "Legendary Creature", "")],
            opts(style=["landfall"]),
        )
        self.assertEqual((d["version"], d["commandant"], d["options"]["style"]), (1, "Chef", ["landfall"]))
        self.assertEqual(d["empreinte"], mb.options_hash(d["options"]))
        r = d["rapport"]
        self.assertEqual((r["cartes"], r["cible"]), (1, 99))
        self.assertIn("Pioche Verte", [p["name"] for p in r["ajouts"]])
        pioche = next(c for c in r["categories"] if c["cle"] == "pioche")
        self.assertEqual((pioche["n"], pioche["manque"], pioche["excedent"]), (0, 10, 0))
        self.assertNotIn("attaque", [c["cle"] for c in r["categories"]])  # sans fourchette et vide : cachée


class Ecran(unittest.TestCase):
    CUTS = [{"name": "X", "cats": ["coeur"], "rank": 9000}]
    ADDS = [{"name": "Y", "cats": ["pioche"], "rank": 5}, {"name": "Z", "cats": ["pioche"], "rank": 6}]

    def test_courbe_avant_apres(self):
        # MV 1, 2, 2, 3, 9 (7+) ; après : un 3 retiré, un 2 ajouté. Barres à la hauteur du plus grand compte
        lines = vterm.curve_lines([1, 2, 2, 3, 9], [1, 2, 2, 2, 9], height=2)
        txt = "".join(s for _, s in lines)
        rows = txt.splitlines()
        self.assertEqual(rows[0], "Courbe de mana (sorts) · MV moyenne 3.40 → 3.20")
        # colonnes de 6 caractères, barre au milieu ; 3 cartes à MV 2 = hauteur pleine, 1 carte = 5/16 : ▅ en bas
        self.assertEqual(rows[1], " " * 14 + "██" + " " * 32)
        self.assertEqual(rows[2], " " * 8 + "▅▅" + " " * 4 + "██" + " " * 28 + "▅▅" + " " * 2)
        self.assertIn(" 7+", rows[3])
        self.assertEqual(rows[4].split(), ["0", "1", "3", "0", "0", "0", "0", "1"])
        self.assertEqual(rows[5].split(), ["+1", "-1"])
        self.assertIn(("fg:ansigreen", "  +1  "), lines)

    def test_courbe_sans_changement_ni_sort(self):
        txt = "".join(s for _, s in vterm.curve_lines([], [], height=2))
        self.assertTrue(txt.startswith("Courbe de mana (sorts) · MV moyenne 0.00\n"))

    def test_total_apres_selection(self):
        self.assertEqual(vterm.total_after(99, ["X"], []), 98)
        self.assertEqual(vterm.total_after(99, ["X"], ["Y"]), 99)

    def test_coeur_et_absence_d_ecran(self):
        self.assertEqual(vterm.choose(eq.bilan([], [], []), [], [], 99, 99, print, on_core=print), ([], []))

    def test_ligne_a_la_largeur_du_terminal(self):
        p = {
            "name": "Nom De Carte Vraiment Tres Long Pour Un Terminal",
            "cats": ["pioche", "removal"],
            "rank": 12345,
            "fav": ["creature"],
        }
        for cols in (50, 80, 200):
            line = vterm._row_line(p, cols, 48, checked=False)
            self.assertLessEqual(len(line.rstrip("\n")), cols)
            self.assertTrue(line.rstrip().endswith("#12345"))
        self.assertIn("…", vterm._row_line(p, 50, 48, checked=False))
        self.assertIn(p["name"] + " ", vterm._row_line(p, 200, 48, checked=True))  # assez large : rien coupé
        self.assertIn("Pioche, Removal ciblé · creature", vterm._row_line(p, 200, 48, checked=True))

    def test_aucune_proposition_pas_d_ecran(self):
        self.assertEqual(vterm.choose(eq.bilan([], [], []), [], [], 99, 99, print), ([], []))

    def test_sans_prompt_toolkit_message_clair(self):
        ancien = sys.modules.get("prompt_toolkit")
        sys.modules["prompt_toolkit"] = None  # import impossible, comme hors du venv
        try:
            with self.assertRaises(SystemExit) as e:
                vterm.choose(eq.bilan([], [], []), self.ADDS, self.CUTS, 99, 99, print)
        finally:
            if ancien is None:
                del sys.modules["prompt_toolkit"]
            else:
                sys.modules["prompt_toolkit"] = ancien
        self.assertIn("--sans-equilibrage", str(e.exception))

    def clavier(self, touches, open_url=None, coeur=None):
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output import DummyOutput

        bannies = []
        with create_pipe_input() as inp:
            inp.send_text(touches)
            res = vterm.choose(
                eq.bilan([], [], []),
                list(self.ADDS),
                list(self.CUTS),
                99,
                99,
                bannies.append,
                pt_input=inp,
                pt_output=DummyOutput(),
                open_url=open_url,
                on_core=coeur.append if coeur is not None else None,
            )
        return res, bannies

    @AVEC_PT
    def test_c_marque_le_coeur_et_retire_la_ligne(self):
        coeur = []
        # c sur X (retrait) : mémorisé, ligne retirée ; c sur Y (ajout, désormais en tête) : ignoré ;
        # Espace coche Y, Échap
        res, _ = self.clavier("cc \x1b", coeur=coeur)
        self.assertEqual((coeur, res), (["X"], None))  # Échap : sortie, rien de validé ici

    def test_focus_rendu_au_terminal(self):
        vues, rendues = iter(["T", "T", "navigateur"]), []
        vterm._give_focus_back("T", lambda: next(vues), rendues.append, wait=0)
        self.assertEqual(rendues, ["T"])
        self.assertIsNone(next(vues, None))  # attend que le navigateur ait pris le focus

    @AVEC_PT
    def test_fleche_droite_ouvre_scryfall(self):
        ouverts = []
        self.clavier("\x1b[B\x1b[C\x1b", open_url=ouverts.append)  # ↓ sur Y, → , Échap
        self.assertEqual(ouverts, ["https://scryfall.com/search?q=%21%22Y%22"])

    @AVEC_PT
    def test_cocher_bannir_valider(self):
        # Espace coche X (retrait), ↓ va sur Y, b le bannit (Z prend sa place), Espace coche Z, Entrée
        self.assertEqual(self.clavier(" \x1b[Bb \r"), ((["X"], ["Z"]), ["Y"]))

    @AVEC_PT
    def test_entree_rend_la_selection_meme_si_compte_faux(self):
        # X seule cochée : 98 cartes ; c'est la session qui repropose de quoi combler
        self.assertEqual(self.clavier(" \r"), ((["X"], []), []))


class EcranDeck(unittest.TestCase):
    ROWS = [
        ("pioche", {"name": "X", "cats": ["pioche", "removal"], "rank": 5}),
        ("removal", {"name": "X", "cats": ["pioche", "removal"], "rank": 5}),
        ("coeur", {"name": "Y", "cats": ["coeur"], "rank": 9}),
    ]

    def clavier(self, touches):
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output import DummyOutput

        coeur = []
        with create_pipe_input() as inp:
            inp.send_text(touches)
            res = vterm.choose_deck(
                self.ROWS, ["Y"], lambda n, on: coeur.append((n, on)), pt_input=inp, pt_output=DummyOutput()
            )
        return res, coeur

    @AVEC_PT
    def test_marquer_deproteger_valider(self):
        # Espace Espace sur X (pioche) : marquée puis démarquée ; ↓ X (removal), Espace : marquée (partout) ;
        # ↓ Y : c la déprotège ; Entrée
        self.assertEqual(self.clavier("  \x1b[B \x1b[Bc\r"), (["X"], [("Y", False)]))

    @AVEC_PT
    def test_espace_sur_le_coeur_le_retire_du_coeur_seulement(self):
        # ↓↓ Y (cœur) : Espace la sort du cœur sans la marquer pour retrait
        self.assertEqual(self.clavier("\x1b[B\x1b[B \r"), ([], [("Y", False)]))

    @AVEC_PT
    def test_c_bascule_et_echap_sort(self):
        # c protège X, Espace sur X (désormais du cœur) la sort du cœur, c la protège de nouveau
        self.assertEqual(self.clavier("c c\x1b"), (None, [("X", True), ("X", False), ("X", True)]))

    @AVEC_PT
    def test_defile_vers_la_ligne_choisie(self):
        # terminal de 15 lignes, 60 cartes : la 51e doit apparaître à l'écran une fois atteinte,
        # le rappel des touches aussi alors que la fin de la liste ne l'est jamais

        from prompt_toolkit.data_structures import Size
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output.vt100 import Vt100_Output

        buf = io.StringIO()
        out = Vt100_Output(buf, lambda: Size(rows=15, columns=80), term="xterm")
        rows = [("pioche", {"name": f"Carte{i:02d}", "cats": ["pioche"], "rank": i}) for i in range(60)]
        with create_pipe_input() as inp:
            inp.send_text("\x1b[B" * 50 + "\r")
            vterm.choose_deck(rows, [], lambda n, on: None, pt_input=inp, pt_output=out)
        self.assertIn("Carte50", buf.getvalue())
        self.assertNotIn("Carte59", buf.getvalue())
        self.assertIn("naviguer", buf.getvalue())  # rappel des touches fixé en bas, hors de la liste

    @AVEC_PT
    def test_courbe_fixee_en_tete(self):
        # 15 lignes, 60 propositions : descendre jusqu'à la 51e garde la courbe (en-tête) et les touches (pied)

        from prompt_toolkit.data_structures import Size
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output.vt100 import Vt100_Output

        buf = io.StringIO()
        out = Vt100_Output(buf, lambda: Size(rows=30, columns=80), term="xterm")
        adds = [{"name": f"Carte{i:02d}", "cats": ["pioche"], "rank": i} for i in range(60)]
        with create_pipe_input() as inp:
            inp.send_text("\x1b[B" * 50 + "\x1b")
            vterm.choose(
                eq.bilan([], [], []),
                adds,
                [],
                99,
                99,
                print,
                pt_input=inp,
                pt_output=out,
                curve={"deck": [1, 2, 2, 3], "mv": {n["name"]: 2 for n in adds}},
            )
        fin = buf.getvalue()[-3000:]  # dernier affichage : après la descente
        self.assertIn("Carte50", fin)
        self.assertIn("MV moyenne", fin)
        self.assertIn("naviguer", fin)

    def test_texte_des_lignes(self):
        self.assertIn("X", vterm._row_line(self.ROWS[0][1], 80, 10, checked=True))


class Chaine(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.vrai = cf.CONFIG_FILE
        cf.CONFIG_FILE = self.tmp / "sets_config.json"

        self.addCleanup(setattr, donnees, "reports_dir", donnees.reports_dir)
        donnees.reports_dir = lambda: self.tmp
        # écran des catégories : Échap (choix inchangé) sauf test qui le remplace (lancer, categories=)
        self.addCleanup(setattr, vterm, "choose_categories", vterm.choose_categories)
        vterm.choose_categories = lambda *a, **k: None
        self.liste = self.tmp / "X.manabase_proposee.txt"
        self.liste.write_text("1 Chef\n1 Ours\n1 Forest\n", encoding="utf-8")
        self.cmd = carte("Chef", "Legendary Creature — Human", "", "G", edhrec=50)
        self.oracle = oracle_de(
            self.cmd,
            carte("Ours", "Creature — Bear", "", "G", edhrec=500),
            TERRAIN,
            carte("Pioche Verte", "Sorcery", PIOCHE, "G", edhrec=3),
        )

    def tearDown(self):
        cf.CONFIG_FILE = self.vrai

    def lancer(self, interactive, choix=None, deck=None, categories=None):
        """choix / deck : réponses successives des écrans 1 et 2 (testés à part : Ecran, EcranDeck) ; categories :
        réponse de l'écran des catégories (None : Échap, choix inchangé)."""
        if choix is not None:
            seq1, seq2 = iter(choix if isinstance(choix, list) else [choix]), iter(deck or [[]])
            seq0 = iter([categories])
            for nom, seq in (("choose_categories", seq0), ("choose", seq1), ("choose_deck", seq2)):
                self.addCleanup(setattr, vterm, nom, getattr(vterm, nom))
                setattr(vterm, nom, lambda *a, _s=seq, **k: next(_s))
        return ctrl.equilibrer(self.liste, "X", [self.cmd], self.oracle, {}, opts(), 2, interactive=interactive)

    def test_courbe_de_la_session(self):
        # sorts de la liste (ni commandant ni terrain) et MV des cartes proposées, pour la courbe de l'écran
        self.oracle["ours"]["cmc"], self.oracle["pioche verte"]["cmc"] = 2, 3
        s = nouvelle_session(self.liste, "X", [self.cmd], self.oracle, {}, opts(), 2)
        c = s.curve()
        self.assertEqual((c["deck"], c["mv"]["Pioche Verte"], c["mv"]["Ours"]), ([2], 3, 2))
        s.submit(([], ["Pioche Verte"]))
        self.assertEqual(sorted(s.curve()["deck"]), [2, 3])  # liste modifiée relue

    def test_session_pilotee_sans_ecran(self):
        # ce que fera la vue web : écran 1, écran 2, fin, sans prompt_toolkit
        s = nouvelle_session(self.liste, "X", [self.cmd], self.oracle, {}, opts(), 2)
        sc = s.screen()
        self.assertEqual(sc["ecran"], "suggestions")
        self.assertIn("Pioche Verte", [p["name"] for p in sc["adds"]])
        s.submit((["Ours"], ["Pioche Verte"]))
        sc = s.screen()
        self.assertEqual(sc["ecran"], "deck")
        self.assertIn("Pioche Verte", {p["name"] for _, p in sc["rows"]})
        s.submit_deck([])
        self.assertTrue(s.done)
        self.assertIn("1 Pioche Verte", s.result())

    def test_nom_du_deck_sur_les_ecrans(self):
        # la relance de tous les decks les enchaîne : chaque écran dit lequel est affiché
        vus = []
        for nom, fn in (
            ("choose", lambda *a, **k: vus.append(k["title"]) or ([], [])),
            ("choose_deck", lambda *a, **k: vus.append(k["deck"]) or []),
        ):
            self.addCleanup(setattr, vterm, nom, getattr(vterm, nom))
            setattr(vterm, nom, fn)
        ctrl.equilibrer(self.liste, "Mon_Deck", [self.cmd], self.oracle, {}, opts(), 2, interactive=True)
        self.assertEqual(vus, ["Équilibrage · Mon Deck", "Mon Deck"])

    def test_trop_long_deux_fois_tri_sur_le_deck_complet(self):
        # Pioche Verte ajoutée sans retrait : 4 cartes pour 3, l'écran 1 revient ; validé encore trop long :
        # écran 2, le deck complet, avec le compte
        # (deux cartes du cœur : une peut être proposée au retrait sans passer sous le plancher)
        self.liste.write_text("1 Chef\n1 Ours\n1 Ours Bis\n1 Forest\n", encoding="utf-8")
        oracle = oracle_de(*self.oracle.values(), carte("Ours Bis", "Creature — Bear", "", "G", edhrec=600))
        s = nouvelle_session(self.liste, "X", [self.cmd], oracle, {}, opts(), 3)
        s.submit(([], ["Pioche Verte"]))
        self.assertEqual((s.screen()["ecran"], s.total), ("suggestions", 4))
        self.assertTrue(s.cuts)
        s.submit(([], []))
        sc = s.screen()
        self.assertEqual((sc["ecran"], sc["total"], sc["target"]), ("deck", 4, 3))

    def journal(self):
        return [json.loads(x) for x in (self.tmp / "journal_choix.jsonl").read_text(encoding="utf-8").splitlines()]

    def test_choix_journalises(self):
        # une ligne par carte et par décision, à côté de config/sets_config.json : de quoi croiser plus tard
        oracle = oracle_de(*self.oracle.values(), carte("Pioche Bis", "Sorcery", PIOCHE, "G", edhrec=4))
        s = nouvelle_session(self.liste, "X", [self.cmd], oracle, {}, opts(style=["landfall"]), 2)
        sc = s.screen()
        proposes = [p["name"] for p in sc["adds"]]
        self.assertGreater(len(proposes), 1)
        s.submit(([], ["Pioche Verte"]))
        s.set_core("Pioche Verte", on=True)
        s.submit_deck([])
        session, *choix = self.journal()
        self.assertEqual(
            (
                session["type"],
                session["v"],
                session["outil"],
                session["deck"],
                session["commandant"],
                session["couleurs"],
                session["options"]["style"],
            ),
            ("session", 1, "equilibrage", "X", "Chef", "G", ["landfall"]),
        )
        self.assertEqual(session["empreinte"], mb.options_hash(session["options"]))
        self.assertTrue(all(c["session"] == session["id"] and c["type"] == "choix" for c in choix))
        vu = {(c["ecran"], c["carte"], c["sens"]): c["action"] for c in choix}
        self.assertEqual(vu[("suggestions", "Pioche Verte", "ajout")], "cochee")
        self.assertEqual({vu[("suggestions", n, "ajout")] for n in proposes if n != "Pioche Verte"}, {"ignoree"})
        self.assertEqual(vu[("deck", "Pioche Verte", "retrait")], "coeur")
        self.assertEqual(len([c for c in choix if c["ecran"] == "suggestions" and c["sens"] == "ajout"]), len(proposes))
        pv = next(c for c in choix if c["carte"] == "Pioche Verte" and c["ecran"] == "suggestions")
        self.assertEqual((pv["rang"], pv["categories"]), (3, ["pioche"]))

    def test_b_tous_les_decks_e_ce_deck(self):
        s = nouvelle_session(self.liste, "X", [self.cmd], self.oracle, {}, opts(), 2)
        self.assertIn("tous les decks", s.ban("Pioche Verte"))
        s.exclude("Autre Carte")
        cfg = cf.load_choix()
        self.assertEqual(
            (cfg["suggestions_bannies_partout"], cfg["suggestions_bannies"]), (["Pioche Verte"], {"X": ["Autre Carte"]})
        )

    def test_echap_ne_journalise_que_bannies_et_coeur(self):
        s = nouvelle_session(self.liste, "X", [self.cmd], self.oracle, {}, opts(), 2)
        s.submit(None)
        self.assertFalse((self.tmp / "journal_choix.jsonl").exists())  # rien de choisi : rien d'écrit
        s = nouvelle_session(self.liste, "X", [self.cmd], self.oracle, {}, opts(), 2)
        s.ban("Pioche Verte")
        s.submit(None)
        self.assertEqual(
            [(c["carte"], c["action"]) for c in self.journal() if c["type"] == "choix"], [("Pioche Verte", "bannie")]
        )

    def test_boucle_retrait_deck_puis_nouvel_ajout(self):
        new = self.lancer(True, [([], []), ([], ["Pioche Verte"])], deck=[["Ours"], []])
        t = new.read_text(encoding="utf-8")
        self.assertIn("Pioche Verte", t)
        self.assertNotIn("Ours", t)

    def test_sortie_du_coeur_relance_le_bilan(self):
        # écran 2 : Ours sortie du cœur, rien de retiré ; le bilan est refait et l'écran 1 revient
        cf.mark_core("X", "Ours")
        vus, deck = [], iter([lambda f: (f("Ours", False), [])[1], lambda f: []])
        for nom, fn in (
            ("choose", lambda *a, **k: vus.append(1) or ([], [])),
            ("choose_deck", lambda rows, core, f, **k: next(deck)(f)),
        ):
            self.addCleanup(setattr, vterm, nom, getattr(vterm, nom))
            setattr(vterm, nom, fn)
        self.assertIsNone(ctrl.equilibrer(self.liste, "X", [self.cmd], self.oracle, {}, opts(), 2, interactive=True))
        self.assertEqual(len(vus), 2)
        self.assertNotIn("Ours", cf.load_choix()["coeur"].get("X", []))

    def test_carte_protegee_listee_sous_coeur_a_l_ecran_2(self):
        self.liste.write_text("1 Chef\n1 Pioche Verte\n1 Forest\n", encoding="utf-8")
        cf.mark_core("X", "Pioche Verte")
        vues = []
        for nom, fn in (
            ("choose", lambda *a, **k: ([], [])),
            ("choose_deck", lambda rows, *a, **k: vues.extend(rows) or []),
        ):
            self.addCleanup(setattr, vterm, nom, getattr(vterm, nom))
            setattr(vterm, nom, fn)
        ctrl.equilibrer(self.liste, "X", [self.cmd], self.oracle, {}, opts(), 3, interactive=True)
        self.assertEqual(sorted(k for k, p in vues if p["name"] == "Pioche Verte"), ["coeur", "pioche"])

    def test_compte_faux_l_ecran_revient_avec_de_nouvelles_propositions(self):
        # Ours retirée sans ajout : le deck a une carte de moins, l'écran 1 revient avec Pioche Verte
        vus, rep1 = [], iter([(["Ours"], []), ([], ["Pioche Verte"])])
        for nom, fn in (
            ("choose", lambda b, adds, *a, msg="", **k: vus.append(([p["name"] for p in adds], msg)) or next(rep1)),
            ("choose_deck", lambda *a, **k: []),
        ):
            self.addCleanup(setattr, vterm, nom, getattr(vterm, nom))
            setattr(vterm, nom, fn)
        new = ctrl.equilibrer(self.liste, "X", [self.cmd], self.oracle, {}, opts(), 2, interactive=True)
        self.assertEqual(len(vus), 2)
        self.assertIn("Pioche Verte", vus[1][0])
        self.assertIn("au lieu de 2", vus[1][1])
        self.assertIn("Pioche Verte", new.read_text(encoding="utf-8"))

    def test_echap_garde_les_choix_valides(self):
        new = self.lancer(True, [(["Ours"], ["Pioche Verte"])], deck=[None])  # Échap à l'écran 2
        t = new.read_text(encoding="utf-8")
        self.assertIn("Pioche Verte", t)
        self.assertNotIn("Ours", t)

    def test_echap_d_entree_pas_de_liste(self):
        self.assertIsNone(self.lancer(True, [None]))

    def test_rapport_seul_sans_interactif(self):
        self.assertIsNone(self.lancer(False))
        self.assertTrue((self.tmp / "X.equilibrage.txt").exists())

    def test_aucun_choix_pas_de_nouvelle_liste(self):
        self.assertIsNone(self.lancer(True, ([], [])))

    def test_seul_interactif_ecrit_la_liste_sans_relance(self):
        for mod, nom, val in [
            (donnees, "get_shared_index", lambda: (self.oracle, {})),
            (donnees, "reports_dir", lambda: self.tmp),
            (vterm, "choose", lambda *a, **k: (["Ours"], ["Pioche Verte"])),
            (vterm, "choose_deck", lambda *a, **k: []),
        ]:
            self.addCleanup(setattr, mod, nom, getattr(mod, nom))
            setattr(mod, nom, val)
        deck = self.tmp / "Deck.txt"
        deck.write_text("1 Ours\n1 Forest\n", encoding="utf-8")

        copies = []
        self.addCleanup(setattr, presse_papier, "copier", presse_papier.copier)
        presse_papier.copier = lambda t: copies.append(t) or "test"
        annonces = []  # plus de question : la fin dit comment valider la liste proposée

        self.addCleanup(setattr, ctrl, "annoncer_validation", ctrl.annoncer_validation)
        ctrl.annoncer_validation = lambda path, nom: annonces.append((path.name, nom))
        self.assertEqual(ctrl.equilibrage([str(deck), "--commander", "Chef", "--taille", "2", "--interactif"]), 0)
        self.assertEqual(annonces, [("Deck.equilibrage_propose.txt", "Deck.txt")])
        # ajouts en fin de liste
        self.assertEqual(
            (self.tmp / "Deck.equilibrage_propose.txt").read_text(encoding="utf-8"), "1 Forest\n1 Pioche Verte\n"
        )
        self.assertEqual(deck.read_text(encoding="utf-8"), "1 Ours\n1 Forest\n")  # decklist intacte
        self.assertEqual(copies, ["1 Forest\n1 Pioche Verte\n"])  # liste finale copiée
        ctrl.equilibrage([str(deck), "--commander", "Chef", "--taille", "2", "--no-clipboard"])
        self.assertEqual(len(copies), 1)  # --no-clipboard : rien

    def test_dossier_passe_comme_deck_message_de_find_deck(self):
        # un dossier existe mais n'est pas un deck : arrêt avec le message de find_deck, avant l'index
        self.addCleanup(setattr, donnees, "deck_files", donnees.deck_files)
        donnees.deck_files = list
        with self.assertRaises(SystemExit) as e:
            ctrl.equilibrage([str(self.tmp), "--no-clipboard"])
        self.assertEqual(str(e.exception), f"deck « {self.tmp} » : aucun. Précise le nom.")

    def test_choix_appliques(self):
        new = self.lancer(True, (["Ours"], ["Pioche Verte"]))
        self.assertEqual(new, self.tmp / "X.equilibrage_propose.txt")
        self.assertEqual(new.read_text(encoding="utf-8").split("\n")[:3], ["1 Chef", "1 Forest", "1 Pioche Verte"])


class RelanceTousEtLanceur(unittest.TestCase):
    def test_relance_tous_sans_ecrans_par_defaut(self):
        cmd = rt.deck_command(Path("decklist/X.txt"), ["--gate"], interactif=False, sans_equilibrage=False)
        self.assertEqual(cmd, ["decklist/X.txt", "--gate", "--no-clipboard"])

    def test_relance_tous_ecrans_ou_sans_equilibrage(self):
        self.assertEqual(
            rt.deck_command(Path("X.txt"), [], interactif=True, sans_equilibrage=True)[-2:],
            ["--sans-equilibrage", "--interactif"],
        )

    def test_options_d_historique_ignorees(self):
        self.assertTrue({"--interactif", "--sans-equilibrage"} <= ctrl.DROP)

    def lanceur(self):
        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_lanceur_completion_valeurs(self):
        la = self.lanceur()
        lists = {"--mot-cle": ["instant", "Flying"], "--type": ["creature", "instant"], "--tribal": ["Elf Warrior"]}
        # option ordonnée : guillemet ouvert, > pour enchaîner la suivante
        self.assertEqual(la.option_values("--landfall --mot-cle IN", lists), ("IN", [('"instant>', "instant")]))
        self.assertEqual(
            la.option_values("--type ", lists), ("", [('"creature>', "creature"), ('"instant>', "instant")])
        )
        # valeur déjà choisie plus proposée
        self.assertEqual(
            la.option_values('--type "instant>', lists), ('"instant>', [('"instant>creature>', "creature")])
        )
        self.assertEqual(la.option_values("--tribal El", lists), ("El", [('"Elf Warrior"', "Elf Warrior")]))
        self.assertIsNone(la.option_values("--mot-cle energy ", lists))  # valeur finie : options
        self.assertIsNone(la.option_values("--landfall ins", lists))  # option sans liste

    def test_aide_manabase_et_chaine_documentent_chaque_option(self):
        for script, debut, fin in (
            ("manabase.py", "def parser(", "return ap"),
            ("controleurs/deck.py", "def chaine_parser(", "return ap"),
        ):
            src = (RACINE / "src" / script).read_text(encoding="utf-8")
            doc = src.split('"""')[1]
            main = src[src.index(debut) : src.index(fin)]
            flags = set(re.findall(r'add_argument\(\s*"(--[\w-]+)"(?![^\n]*SUPPRESS)', main))
            self.assertEqual(sorted(f for f in flags if f not in doc), [], script)
            self.assertIn("description=__doc__", main)


class FetchsEtLandfall(unittest.TestCase):
    def test_fetch_comptee_dans_le_theme_landfall(self):
        fetch = carte(
            "Evolving Wilds",
            "Land",
            "{T}, Sacrifice this land: Search your library for a basic land card, put it onto the "
            "battlefield tapped, then shuffle.",
        )
        autre = carte("Command Tower", "Land", "{T}: Add one mana of any color in your commander's color identity.")
        landfall = eq.theme_patterns(opts(style=["landfall"]))
        self.assertEqual(eq.categories(fetch, landfall), {"terrains", "utilitaire"})
        self.assertEqual(eq.categories(autre, landfall), {"terrains"})
        self.assertEqual(eq.categories(fetch, eq.theme_patterns(opts())), {"terrains"})


if __name__ == "__main__":
    unittest.main()
