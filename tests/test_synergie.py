"""Synergie commune (synergie.py) : terrains utilitaires et « Cartes qui synergisent » de l'équilibrage."""
import tempfile
import unittest
from pathlib import Path

import aide  # noqa: F401
from aide import carte
import equilibrage as eq
import synergie as syn
import vues.terminal as vterm
from test_equilibrage import opts, oracle_de

MARQUEUR = "Put a +1/+1 counter on target creature you control."


def ours(i):
    return carte(f"Ours {i}", "Creature — Bear", MARQUEUR, "G", edhrec=100 + i)


class AvecTypes(unittest.TestCase):
    def setUp(self):
        self._types, self._tribal = set(syn.CREATURE_TYPES), list(syn.TRIBAL)
        syn.CREATURE_TYPES.clear()
        syn.CREATURE_TYPES.update({"Bear", "Cat"})
        syn.TRIBAL[:] = ["bear"]

    def tearDown(self):
        syn.CREATURE_TYPES.clear()
        syn.CREATURE_TYPES.update(self._types)
        syn.TRIBAL[:] = self._tribal


class Pertinence(AvecTypes):
    def test_deux_sens_pour_les_sorts(self):
        # une Bear sans texte : rien ne la demande dans son texte, mais le deck (tribal, marqueurs) la veut
        prof = syn.profile([(ours(i), 1) for i in range(10)])
        nue = carte("Ourson", "Creature — Bear", "", "G")
        self.assertEqual(syn.relevance(nue, prof)[1], [])
        score, why = syn.relevance(nue, prof, two_way=True)
        self.assertIn("bear", why)
        self.assertIn("créatures", why)


class CartesQuiSynergisent(AvecTypes):
    def test_carte_maison_sans_rang_devant_une_carte_populaire_sans_lien(self):
        maison = dict(carte("Chat Ours", "Creature — Bear", MARQUEUR, "G"), custom=True)
        populaire = carte("Pioche", "Sorcery", "Draw a card.", "G", edhrec=1)
        terrain = carte("Forest", "Basic Land — Forest", "({T}: Add {G}.)", "G", edhrec=1)
        deck = [(1, ours(i)) for i in range(10)]
        out = eq.suggest_synergy(deck, None, oracle_de(maison, populaire, terrain), set(), set("G"), [], set())
        self.assertEqual([p["name"] for p in out], ["Chat Ours"])
        self.assertIn("bear", out[0]["syn"])

    def test_une_carte_dans_une_seule_liste(self):
        # Ours Pioche manque en Pioche et synergise : listée une fois, dans « Cartes qui synergisent »
        both = carte("Ours Pioche", "Creature — Bear", "Draw a card.", "G", edhrec=5)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "Deck.txt"
            p.write_text("".join(f"1 Ours {i}\n" for i in range(10)), encoding="utf-8")
            oracle = oracle_de(both, *(ours(i) for i in range(10)))
            adds = eq.analyse(p, None, oracle, {}, opts(tribal=["Bear"]), 99)[1]
        names = [a["name"] for a in adds]
        self.assertEqual(names.count("Ours Pioche"), 1)
        self.assertTrue(adds[names.index("Ours Pioche")]["syn"])


class Ecran(unittest.TestCase):
    def test_section_synergie_en_tete_cochable(self):
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output import DummyOutput
        adds = [{"name": "Banale", "cats": ["pioche"], "rank": 1},
                {"name": "Chat Ours", "cats": [], "rank": None, "syn": ["bear"]}]
        with create_pipe_input() as inp:
            inp.send_text(" \r")
            res = vterm.choose(eq.bilan([], None, []), adds, [], 99, 99, print, pt_input=inp,
                               pt_output=DummyOutput())
        self.assertEqual(res, ([], ["Chat Ours"]))


if __name__ == "__main__":
    unittest.main()
