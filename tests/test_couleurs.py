"""Les cartes que manabase peut AJOUTER (terrains candidats, utilitaires de mana) doivent être
légales, hors Game Changers et dans l'identité couleur du deck, pour les 32 identités possibles
(incolore, mono, bi... jusqu'à cinq couleurs).

Deux niveaux :
  - cartes fabriquées : tous les terrains bi/tri/quadri/penta et un caillou par couleur ;
  - index Scryfall réel (scryfall_data/) : sauté s'il n'a pas été téléchargé."""
import itertools
import unittest

from aide import carte
import manabase as mb
from controleurs import donnees

IDENTITES = ["".join(c) for n in range(6) for c in itertools.combinations("WUBRG", n)]
SYN = {"fam": {}, "landfall": None, "lifeloss": None, "lifegain": None}


def ctx():
    return {"cmd": None, "tribal": [], "no_tribal": True, "spells": [],
            "avail_types": set(mb.BASIC_TYPE_COLOR), "families": set(), "lifeloss_on": False}


def terrain_de(cols, **kw):
    add = " or ".join("{%s}" % c for c in cols)
    return carte(f"Land {cols}", "Land", f"This land enters tapped.\n{{T}}: Add {add}.", cols, **kw)


def caillou_de(col, **kw):
    return dict(carte(f"Rock {col}", "Artifact", "{T}: Add {%s}." % col, col, **kw), cmc=2, cost="{2}")


class AvecIdentite(unittest.TestCase):
    def setUp(self):
        self._sauve = (set(mb.IDENTITY), set(mb.BANNED_LANDS), mb.NO_BASICS[0])
        mb.BANNED_LANDS.clear()
        mb.NO_BASICS[0] = False

    def tearDown(self):
        ident, bans, mb.NO_BASICS[0] = self._sauve
        mb.IDENTITY.clear()
        mb.IDENTITY.update(ident)
        mb.BANNED_LANDS.clear()
        mb.BANNED_LANDS.update(bans)

    def regler(self, ident):
        mb.IDENTITY.clear()
        mb.IDENTITY.update(ident)
        return set(ident)

    def verifier_ajouts(self, ident, terrains, utilitaires):
        for c in terrains + utilitaires:
            self.assertTrue(c["legal"], c["name"])
            self.assertFalse(c["gc"], c["name"])
            self.assertLessEqual(set(c["identity"]), set(ident), c["name"])
        for c in terrains:
            self.assertGreaterEqual(len(mb.land_colors(c, set(ident))), 2,
                                    f"{c['name']} : un terrain ajouté doit apporter 2 couleurs du deck")
        for c in utilitaires:
            self.assertFalse(mb.is_land(c), c["name"])


class CartesFabriquees(AvecIdentite):
    COMBOS = ["".join(c) for n in range(1, 6) for c in itertools.combinations("WUBRG", n)]

    def pool(self):
        cards = {}
        for cols in self.COMBOS:
            for c in (terrain_de(cols), terrain_de(cols, legal=False), terrain_de(cols, gc=True)):
                cards[f"{c['name']} {c['legal']} {c['gc']}".lower()] = c
        for col in "WUBRG":
            for c in (caillou_de(col), caillou_de(col, legal=False)):
                cards[f"{c['name']} {c['legal']}".lower()] = c
        return cards

    def test_trente_deux_identites(self):
        cards = self.pool()
        for ident in IDENTITES:
            with self.subTest(identite=ident or "incolore"):
                cid = self.regler(ident)
                terrains, _ = mb.candidate_lands(cards, set(), cid, ctx(), SYN, False, False)
                utils = mb.propose_utilities(cards, set(), cid, [], [], [], 10, False)
                self.verifier_ajouts(ident, terrains, utils)
                # exactement les terrains légaux de 2+ couleurs inclus dans l'identité
                attendus = {f"Land {c}" for c in self.COMBOS if len(c) >= 2 and set(c) <= cid}
                self.assertEqual({c["name"] for c in terrains}, attendus)

    def test_deck_incolore_aucun_terrain_colore(self):
        cid = self.regler("")
        terrains, _ = mb.candidate_lands(self.pool(), set(), cid, ctx(), SYN, False, False)
        self.assertEqual(terrains, [])

    def test_game_changer_autorise_sur_demande(self):
        cid = self.regler("WU")
        terrains, _ = mb.candidate_lands(self.pool(), set(), cid, ctx(), SYN, True, False)
        self.assertIn(True, {c["gc"] for c in terrains})
        self.assertNotIn(False, {c["legal"] for c in terrains})

    def test_identite_plus_large_que_la_production(self):
        # un terrain qui produit W mais dont l'identité contient B n'entre pas dans un deck WU
        cid = self.regler("WU")
        piege = carte("Trap Land", "Land", "{T}: Add {W} or {U}.\n{B}: This land deals 1 damage.", "WU", identity="WUB")
        terrains, _ = mb.candidate_lands({"trap land": piege}, set(), cid, ctx(), SYN, False, False)
        self.assertEqual(terrains, [])

    def test_utilitaire_jamais_hors_identite(self):
        for ident in IDENTITES:
            with self.subTest(identite=ident or "incolore"):
                cid = self.regler(ident)
                utils = mb.propose_utilities(self.pool(), set(), cid, [], [], [], 10, False)
                self.assertEqual({c["name"] for c in utils}, {f"Rock {c}" for c in cid})


@unittest.skipUnless(donnees.CACHE_FILE.exists(), "index Scryfall absent (scryfall_data/)")
class IndexReel(AvecIdentite):
    @classmethod
    def setUpClass(cls):
        cls.cards, _ = donnees.get_shared_index()

    def test_trente_deux_identites(self):
        for ident in IDENTITES:
            with self.subTest(identite=ident or "incolore"):
                cid = self.regler(ident)
                terrains, _ = mb.candidate_lands(self.cards, set(), cid, ctx(), SYN, False, False)
                utils = mb.propose_utilities(self.cards, set(), cid, [], [], [], 15, False)
                self.verifier_ajouts(ident, terrains, utils)
                if len(ident) >= 2:
                    self.assertTrue(terrains, "aucun terrain proposé pour une identité multicolore")

    def test_aucun_basique_propose(self):
        cid = self.regler("WUBRG")
        terrains, _ = mb.candidate_lands(self.cards, set(), cid, ctx(), SYN, False, False)
        self.assertFalse([c["name"] for c in terrains if "Basic" in c["type"]])

    def test_terrain_banni_absent(self):
        cid = self.regler("WUBRG")
        mb.BANNED_LANDS.add("tarnished citadel")
        terrains, _ = mb.candidate_lands(self.cards, set(), cid, ctx(), SYN, False, False)
        self.assertNotIn("Tarnished Citadel", {c["name"] for c in terrains})


if __name__ == "__main__":
    unittest.main()
