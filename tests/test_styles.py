"""Styles de jeu (--style) : chaque recette repère sa carte témoin et laisse les cartes hors sujet."""

import argparse
import contextlib
import io
import unittest

from aide import carte, index_reel

import equilibrage as eq
import styles
from controleurs import deck as ctrl
from manabase import find_card

# une carte réelle par style, qui doit suivre sa recette : un style ajouté sans témoin fait échouer le test
TEMOINS = {
    "aristocrats": "Blood Artist",
    "voltron": "Sword of Fire and Ice",
    "spellslinger": "Young Pyromancer",
    "tokens": "Anointed Procession",
    "reanimator": "Reanimate",
    "blink": "Conjurer's Closet",
    "stax": "Rule of Law",
    "wheels": "Wheel of Fortune",
    "theft": "Threaten",
    "pillow-fort": "Propaganda",
    "lifegain": "Soul Warden",
    "group-hug": "Howling Mine",
    "politics": "Tempt with Discovery",
    "votes": "Council's Judgment",
    "dilemma": "Expropriate",
    "dice": "Wyll, Blade of Frontiers",
    "coin-flip": "Krark's Thumb",
    "counters": "Hardened Scales",
    "minus-counters": "Black Sun's Zenith",
    "proliferate": "Contagion Engine",
    "mill": "Glimpse the Unthinkable",
    "self-mill": "Stitcher's Supplier",
    "artifacts": "Sol Ring",
    "enchantress": "Enchantress's Presence",
    "auras": "Rancor",
    "equipment": "Lightning Greaves",
    "clones": "Clone",
    "extra-turns": "Time Warp",
    "extra-combats": "Relentless Assault",
    "spell-copy": "Reverberate",
    "storm": "Grapeshot",
    "discard": "Mind Rot",
    "burn": "Lightning Bolt",
    "drain": "Zulaport Cutthroat",
    "treasures": "Dockside Extortionist",
    "food": "Gilded Goose",
    "clues": "Tireless Tracker",
    "infect": "Blighted Agent",
    "superfriends": "Jace, the Mind Sculptor",
    "sagas": "The Eldest Reborn",
    "vehicles": "Smuggler's Copter",
    "counterspells": "Counterspell",
    "goad": "Disrupt Decorum",
    "punisher": "Rhystic Study",
    "edicts": "Diabolic Edict",
    "face-down": "Ixidron",
    "graveyard-cast": "Snapcaster Mage",
    "x-spells": "Fireball",
    "big-creatures": "Garruk's Uprising",
    "chaos": "Scrambleverse",
    "lands": "Azusa, Lost but Seeking",
    "cascade": "Bloodbraid Elf",
    "energy": "Aetherworks Marvel",
    "mutate": "Gemrazer",
    "monarch": "Palace Jailer",
    "devotion": "Gray Merchant of Asphodel",
    "legends": "Jhoira's Familiar",
    "cycling": "Fluctuator",
    "madness": "Fiery Temper",
    "flash": "Leyline of Anticipation",
    "ninjutsu": "Ingenious Infiltrator",
    "toughness-matters": "Doran, the Siege Tower",
    "flying": "Serra Angel",
    "dungeons": "Nadaar, Selfless Paladin",
    "adventures": "Edgewall Innkeeper",
}


def opts(**kw):
    base = {"tribal": [], "landfall": False, "gain_vie": False, "perte_vie": False, "mot_cle": [], "style": []}
    return argparse.Namespace(**{**base, **kw})


class Recettes(unittest.TestCase):
    def test_chaque_style_a_un_temoin(self):
        self.assertEqual(set(TEMOINS), set(styles.STYLES))

    def test_sans_style_theme_inchange(self):
        self.assertEqual(eq.theme_patterns(opts()), [])

    def test_voltron_compte_un_equipement_dans_le_theme(self):
        # Equipment lu sur la ligne de type, pas dans le texte
        c = carte("Epee", "Artifact — Equipment", "Equipped creature has haste.")
        self.assertIn("utilitaire", eq.categories(c, eq.theme_patterns(opts(style=["voltron"]))))
        self.assertNotIn("utilitaire", eq.categories(c, eq.theme_patterns(opts())))

    def test_artifacts_lit_le_type_pas_le_texte(self):
        th = styles.patterns(["artifacts"])
        self.assertTrue(styles.theme_hit(carte("Caillou", "Artifact", "{T}: Add {C}."), th))
        self.assertFalse(
            styles.theme_hit(carte("Naturalisation", "Instant", "Destroy target artifact or enchantment."), th)
        )

    def test_x_spells_lit_le_cout(self):
        c = {**carte("Boule", "Sorcery", "This spell deals damage to any target."), "cost": "{X}{R}"}
        self.assertTrue(styles.theme_hit(c, styles.patterns(["x-spells"])))
        self.assertFalse(
            styles.theme_hit(carte("Choc", "Instant", "Deals 2 damage to any target."), styles.patterns(["x-spells"]))
        )

    def test_texte_nettoye_de_la_synergie(self):
        # synergie.relevance lit son propre texte (sans « Activate only as a sorcery ») : c'est lui qui compte
        c = carte("Roi", "Creature — Human", "You become the monarch.")
        th = styles.patterns(["monarch"])
        self.assertFalse(styles.theme_hit(c, th, "Flying"))
        self.assertTrue(styles.theme_hit(c, th))

    def test_style_inconnu_refuse(self):
        for ap in (eq.parser(), ctrl.chaine_parser()):
            with self.subTest(prog=ap.prog), self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                ap.parse_args(["deck.txt", "--style", "inconnu"])

    def test_style_non_transmis_a_la_manabase(self):
        a, rest = ctrl.chaine_parser().parse_known_args(["deck.txt", "--style", "tokens", "--style", "voltron"])
        self.assertEqual(a.style, ["tokens", "voltron"])
        self.assertNotIn("--style", ctrl.manabase_args(a, rest))


class IndexReel(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.oracle, cls.alias = index_reel()

    def test_temoins(self):
        for nom, temoin in TEMOINS.items():
            with self.subTest(style=nom, carte=temoin):
                c = find_card(self.oracle, self.alias, temoin)
                self.assertIsNotNone(c, "témoin absent de l'index")
                self.assertTrue(styles.theme_hit(c, styles.patterns([nom])))

    def test_carte_sans_texte_hors_de_tous_les_styles(self):
        ours = find_card(self.oracle, self.alias, "Grizzly Bears")
        self.assertEqual([n for n in styles.STYLES if styles.theme_hit(ours, styles.patterns([n]))], [])

    def test_aura_qui_handicape_hors_voltron(self):
        # [[Cartes/Pacifism]] : « Enchanted creature can't attack », une aura qui ne renforce pas
        self.assertFalse(styles.theme_hit(find_card(self.oracle, self.alias, "Pacifism"), styles.patterns(["voltron"])))
