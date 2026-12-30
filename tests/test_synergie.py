"""Synergie commune (synergie.py) : terrains utilitaires et « Cartes qui synergisent » de l'équilibrage."""

import re
import tempfile
import unittest
from pathlib import Path

from aide import AVEC_PT, carte
from test_equilibrage import opts, oracle_de

import equilibrage as eq
import manabase as mb
import synergie as syn
import vues.terminal as vterm

MARQUEUR = "Put a +1/+1 counter on target creature you control."


def ours(i):
    return carte(f"Ours {i}", "Creature — Bear", MARQUEUR, "G", edhrec=100 + i)


class AvecTypes(unittest.TestCase):
    def setUp(self):
        self._types = set(syn.CREATURE_TYPES)
        syn.CREATURE_TYPES.clear()
        syn.CREATURE_TYPES.update({"Bear", "Cat"})
        self.tribal = ["bear"]

    def tearDown(self):
        syn.CREATURE_TYPES.clear()
        syn.CREATURE_TYPES.update(self._types)

    def profile(self, spells, cmds=()):
        return syn.profile(spells, cmds, self.tribal)


class Pertinence(AvecTypes):
    def test_deux_sens_pour_les_sorts(self):
        # une Bear sans texte : rien ne la demande dans son texte, mais le deck (tribal, marqueurs) la veut
        prof = self.profile([(ours(i), 1) for i in range(10)])
        nue = carte("Ourson", "Creature — Bear", "", "G")
        self.assertEqual(syn.relevance(nue, prof)[1], [])
        score, why = syn.relevance(nue, prof, two_way=True)
        self.assertIn("bear", why)
        self.assertIn("créatures", why)

    def test_tribal_propre_a_chaque_profil(self):
        # deux sessions d'ajout ouvertes (atelier web) : le tribal de l'une ne doit rien changer pour l'autre
        nue = carte("Ourson", "Creature — Bear", "", "G")
        deck = [(ours(i), 1) for i in range(10)]
        ayula, autre = syn.profile(deck, (), ["bear"]), syn.profile(deck, (), [])
        self.assertIn("bear", syn.relevance(nue, ayula, two_way=True)[1])
        self.assertNotIn("bear", syn.relevance(nue, autre, two_way=True)[1])
        self.assertIn("bear", syn.relevance(nue, ayula, two_way=True)[1])

    def test_commandant_changelin_ne_fait_pas_de_chaque_type_un_theme(self):
        # Chat Plot de Paille, changelin : une carte qui nomme les Walls ne lui répond pas
        syn.CREATURE_TYPES.add("Wall")
        chef = carte("Chef Changelin", "Legendary Creature — Shapeshifter Bear Cat Wall", "Changeling", "G")
        prof = self.profile([(ours(i), 1) for i in range(10)], [chef])
        mur = carte("Mur", "Enchantment", "Walls you control get +1/+1.", "G")
        self.assertNotIn("Wall", syn.relevance(mur, prof)[1])

    def test_type_cite_par_une_seule_carte_pas_un_theme(self):
        self.tribal = []
        syn.CREATURE_TYPES.add("Human")
        cite = carte("Cite", "Creature — Bear", "Other Humans you control get +1/+1.", "G")
        humain = carte("Humain", "Creature — Human", "", "G")
        humains = [(dict(humain, name=f"Humain {i}"), 1) for i in range(2)]  # au-dessus de TYPE_SHARE
        un = self.profile([(cite, 1)] + humains + [(ours(i), 1) for i in range(7)])
        deux = self.profile([(cite, 1), (dict(cite, name="Cite Bis"), 1)] + humains + [(ours(i), 1) for i in range(6)])
        self.assertNotIn("human", syn.relevance(humain, un, two_way=True)[1])
        self.assertIn("human", syn.relevance(humain, deux, two_way=True)[1])

    def test_type_non_declare_compte_selon_sa_part_hors_commandant(self):
        # Kraum + Tymna : Tymna, Human comptée CMD_WEIGHT fois, faisait des Humains un type du deck
        self.tribal = []
        syn.CREATURE_TYPES.add("Human")
        chef = carte("Chef Humain", "Legendary Creature — Human", "", "W")
        renfort = carte("Renfort", "Sorcery", "Create two 1/1 white Human creature tokens.", "W")
        humain = carte("Humain", "Creature — Human", "", "W")
        seul = self.profile([(ours(i), 1) for i in range(10)], [chef])
        self.assertNotIn("Human", syn.relevance(renfort, seul, two_way=True)[1])
        humains = [(dict(humain, name=f"Humain {i}"), 1) for i in range(2)]  # 2 / 15 (chef compris) : au-dessus
        avec = self.profile(humains + [(ours(i), 1) for i in range(8)], [chef])
        self.assertIn("Human", syn.relevance(renfort, avec, two_way=True)[1])
        self.assertIn("Human", syn.relevance(renfort, seul)[1])  # terrains de la manabase : inchangé

    def test_commandant_compte_double_par_un_declencheur_pas_par_une_mention(self):
        # Zimone : « for each +1/+1 counter on Zimone » (statique) faisait des marqueurs le plan du commandant
        marqueur = carte("Marqueur", "Sorcery", MARQUEUR, "G")
        deck = [(ours(i), 1) for i in range(10)]
        mention = carte(
            "Chef Statique", "Legendary Creature — Bear", "Spells cost {1} less for each +1/+1 counter on it.", "G"
        )
        declencheur = carte(
            "Chef Déclencheur",
            "Legendary Creature — Bear",
            "Whenever a +1/+1 counter is put on a creature you control, draw a card.",
            "G",
        )
        cout = carte("Chef Coût", "Legendary Creature — Bear", "Remove a +1/+1 counter from it: Draw a card.", "G")
        why_mention = syn.relevance(marqueur, self.profile(deck, [mention]), two_way=True)[1]
        self.assertIn("marqueurs +1/+1", why_mention)
        for chef in (declencheur, cout):
            self.assertIn(
                "marqueurs +1/+1 (commandant)", syn.relevance(marqueur, self.profile(deck, [chef]), two_way=True)[1]
            )

    def test_type_tribal_declare_devant_les_signaux_cumules(self):
        # Ayula (--tribal Bear) : un Ours sans texte passait derrière une carte qui cumule thème et signaux
        prof = self.profile([(ours(i), 1) for i in range(10)])
        nue = carte("Ourson", "Creature — Bear", "", "G")
        cumul = carte("Cumul", "Creature — Cat", MARQUEUR + " Creatures you control can't be blocked.", "G")
        plan = [re.compile(r"\bcounter\b", re.IGNORECASE)]
        self.assertGreater(
            syn.score(syn.traits(nue, plan), prof, two_way=True)[0],
            syn.score(syn.traits(cumul, plan), prof, two_way=True)[0],
        )

    def test_signaux_generiques_seul_le_meilleur_compte(self):
        # Dust Elemental chez Kraum + Tymna : créatures, artefacts, éphémères, évasion additionnés
        prof = self.profile([(ours(i), 1) for i in range(10)])
        nue = carte("Nue", "Creature — Elemental", "", "G")
        evasive = carte("Évasive", "Creature — Elemental", "Creatures you control can't be blocked.", "G")
        score, why = syn.relevance(evasive, prof, two_way=True)
        self.assertIn("évasion", why)
        self.assertEqual(score, syn.relevance(nue, prof, two_way=True)[0])

    def test_theme_declare_un_seul_bonus(self):
        prof = self.profile([(ours(i), 1) for i in range(10)])
        devot = carte("Dévot", "Sorcery", "Draw cards equal to your devotion to green.", "G")
        plan = [re.compile(r"\bdevotion\b", re.IGNORECASE), re.compile(r"\bgreen\b", re.IGNORECASE)]
        self.assertEqual(syn.relevance(devot, prof, themes=plan)[1].count("thème du deck"), 1)
        self.assertNotIn("thème du deck", syn.relevance(devot, prof)[1])


class CartesQuiSynergisent(AvecTypes):
    def test_carte_maison_sans_rang_devant_une_carte_populaire_sans_lien(self):
        maison = dict(carte("Chat Ours", "Creature — Bear", MARQUEUR, "G"), custom=True)
        populaire = carte("Pioche", "Sorcery", "Draw a card.", "G", edhrec=1)
        terrain = carte("Forest", "Basic Land — Forest", "({T}: Add {G}.)", "G", edhrec=1)
        deck = [(1, ours(i)) for i in range(10)]
        out = eq.suggest_synergy(
            deck,
            [],
            oracle_de(maison, populaire, terrain),
            eq.FiltreAjouts(set(), set("G"), set()),
            [],
            tribal=self.tribal,
        )
        self.assertEqual([p["name"] for p in out], ["Chat Ours"])
        self.assertIn("bear", out[0]["syn"])

    def test_traits_gardes_d_un_appel_a_l_autre(self):
        # atelier : un appel par carte ajoutée, chaque carte de l'index n'est lue qu'une fois
        maison = dict(carte("Chat Ours", "Creature — Bear", MARQUEUR, "G"), custom=True)
        populaire = carte("Pioche", "Sorcery", "Draw a card.", "G", edhrec=1)
        oracle = oracle_de(maison, populaire)
        deck = [(1, ours(i)) for i in range(10)]
        traits = {}
        premier = eq.suggest_synergy(
            deck, [], oracle, eq.FiltreAjouts(set(), set("G"), set()), [], traits=traits, tribal=self.tribal
        )
        self.assertEqual(
            premier,
            eq.suggest_synergy(deck, [], oracle, eq.FiltreAjouts(set(), set("G"), set()), [], tribal=self.tribal),
        )
        self.assertEqual(set(traits), {id(maison), id(populaire)})
        # traits déjà là : relus tels quels, la carte n'est pas relue (sinon Pioche n'aurait pas de thème)
        traits[id(populaire)] = dict(traits[id(populaire)], theme=True)
        out = eq.suggest_synergy(
            deck + [(1, ours(10))], [], oracle, eq.FiltreAjouts(set(), set("G"), set()), [], traits=traits
        )
        self.assertIn("thème du deck", out[[p["name"] for p in out].index("Pioche")]["syn"])

    def test_une_carte_dans_une_seule_liste(self):
        # Ours Pioche manque en Pioche et synergise : listée une fois, dans « Cartes qui synergisent »
        both = carte("Ours Pioche", "Creature — Bear", "Draw a card.", "G", edhrec=5)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "Deck.txt"
            p.write_text("".join(f"1 Ours {i}\n" for i in range(10)), encoding="utf-8")
            oracle = oracle_de(both, *(ours(i) for i in range(10)))
            adds = eq.analyse(
                mb.parse_lines(p.read_text(encoding="utf-8")),
                [],
                oracle,
                {},
                opts(tribal=["Bear"]),
                99,
                {"suggestions_bannies": {}, "suggestions_bannies_partout": [], "coeur": {}},
            )[1]
        names = [a["name"] for a in adds]
        self.assertEqual(names.count("Ours Pioche"), 1)
        self.assertTrue(adds[names.index("Ours Pioche")]["syn"])


@AVEC_PT
class Ecran(unittest.TestCase):
    def test_section_synergie_en_tete_cochable(self):
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output import DummyOutput

        adds = [
            {"name": "Banale", "cats": ["pioche"], "rank": 1},
            {"name": "Chat Ours", "cats": [], "rank": None, "syn": ["bear"]},
        ]
        with create_pipe_input() as inp:
            inp.send_text(" \r")
            res = vterm.choose(eq.bilan([], [], []), adds, [], 99, 99, print, pt_input=inp, pt_output=DummyOutput())
        self.assertEqual(res, ([], ["Chat Ours"]))


if __name__ == "__main__":
    unittest.main()
