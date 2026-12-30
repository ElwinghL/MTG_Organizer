"""Styles de jeu (--style) : chaque recette repère sa carte témoin et laisse les cartes hors sujet."""

import argparse
import contextlib
import io
import unittest

from aide import carte, index_reel

import equilibrage as eq
import manabase as mb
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
    "etb": "Panharmonicon",
    "stax": "Rule of Law",
    "wheels": "Wheel of Fortune",
    "theft": "Threaten",
    "pillow-fort": "Propaganda",
    "lifegain": "Soul Warden",
    "landfall": "Lotus Cobra",
    "lifeloss": "Bloodchief Ascension",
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
    base = {"tribal": [], "mot_cle": [], "style": []}
    return argparse.Namespace(**{**base, **kw})


class Recettes(unittest.TestCase):
    def test_chaque_style_a_un_temoin(self):
        self.assertEqual(set(TEMOINS), set(styles.STYLES))

    def test_vie_quantite_dans_la_condition_pas_dans_l_effet(self):
        # Bloodchief Ascension (« if an opponent lost 2 or more life ») manquait au style lifeloss, témoin compris ;
        # dans l'effet, une quantité prendrait toutes les cartes qui drainent
        for rx, verbe in ((styles.LIFELOSS_RE, "lost"), (styles.LIFEGAIN_RE, "gained")):
            for qte in ("2 or more ", "X ", "that much ", ""):
                with self.subTest(verbe=verbe, qte=qte):
                    self.assertTrue(
                        rx.search(f"At the beginning of each end step, if a player {verbe} {qte}life this turn")
                    )
        self.assertFalse(styles.LIFELOSS_RE.search("Whenever a creature you control dies, each opponent loses 1 life."))
        self.assertFalse(styles.LIFEGAIN_RE.search("Whenever another creature enters, you gain 1 life."))
        self.assertTrue(styles.LIFELOSS_RE.search("Whenever an opponent loses life, draw a card."))  # inchangé

    def test_landfall_terrains_rendus_du_cimetiere(self):
        # Life from the Loam restait un candidat ordinaire au retrait chez Karador (landfall)
        landfall = styles.patterns(["landfall"])
        for texte in (
            "Return up to three target land cards from your graveyard to your hand.",  # Life from the Loam
            "Return all land cards from your graveyard to the battlefield.",  # Splendid Reclamation
        ):
            with self.subTest(texte=texte):
                self.assertTrue(styles.theme_hit(carte("C", "Sorcery", texte), landfall))
        rampe = "Search your library for a basic land card, put it onto the battlefield tapped, then shuffle."
        self.assertFalse(styles.theme_hit(carte("Rampe", "Sorcery", rampe), landfall))

    def test_etb_blink_doubleurs_et_recompenses(self):
        # « duplication d'effets d'entrée » (génération) n'avait aucun style : Panharmonicon restait hors thème
        etb = styles.patterns(["etb"])
        for texte in (
            (
                "If an artifact or creature entering the battlefield causes a triggered ability of a permanent you control "
                "to trigger, that ability triggers an additional time."
            ),  # Panharmonicon
            "Whenever another creature you control enters, put a +1/+1 counter on each creature you control.",
            (
                "{1}, {T}: Exile target creature you control, then return that card to the battlefield under your "
                "control."
            ),  # Conjurer's Closet : blink
        ):
            with self.subTest(texte=texte):
                self.assertTrue(styles.theme_hit(carte("C", "Artifact", texte), etb))
        self.assertFalse(styles.theme_hit(carte("Seule", "Creature", "When this creature enters, draw a card."), etb))
        self.assertFalse(
            styles.theme_hit(carte("Terrain", "Artifact", "Whenever a land you control enters, scry 1."), etb)
        )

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

    def test_synergie_seule_transmise_a_la_manabase_une_fois(self):
        argv = ["deck.txt", "--style", "tokens", "--landfall", "--style", "landfall", "--perte-vie"]
        a, rest = ctrl.chaine_parser().parse_known_args(argv)
        self.assertEqual(a.style, ["tokens", "landfall", "landfall", "lifeloss"])
        self.assertEqual(ctrl.manabase_args(a, rest)[-4:], ["--style", "landfall", "--style", "lifeloss"])

    def test_anciennes_options_alias_du_style(self):
        for ap in (eq.parser(), mb.parser(), ctrl.chaine_parser()):
            with self.subTest(prog=ap.prog):
                a = ap.parse_known_args(["deck.txt", "--landfall", "--gain-vie", "--perte-vie"])[0]
                self.assertEqual(a.style, ["landfall", "lifegain", "lifeloss"])
                self.assertNotIn("--landfall", ap.format_usage())  # aliases cachés de l'aide

    def test_style_force_la_synergie_de_la_manabase(self):
        sans = mb.parser().parse_args(["deck.txt"])
        avec = mb.parser().parse_args(["deck.txt", "--style", "lifeloss"])
        self.assertIsNone(mb.detect_synergies(sans, {}, {}, mb.deck_scale(99))["lifeloss"])
        self.assertTrue(mb.detect_synergies(avec, {}, {}, mb.deck_scale(99))["lifeloss"]["forced"])

    def test_famille_detectee_puis_les_styles(self):
        # une famille retenue ne doit pas écraser les repères lus par les familles suivantes et les styles
        a = mb.parser().parse_args(["deck.txt", "--style", "landfall"])
        a.gate = True
        syn = mb.detect_synergies(a, {}, {}, mb.deck_scale(99))
        self.assertEqual(syn["fam"]["gate"]["scale"], 1.0)
        self.assertTrue(syn["landfall"]["forced"])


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
