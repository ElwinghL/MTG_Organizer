"""Briques mathématiques de l'optimiseur : probabilités hypergéométriques et paiement d'un coût."""
import math
import unittest

import aide  # noqa: F401
import manabase_optim as mo


class Hypergeometrique(unittest.TestCase):
    def test_zero_requis_toujours_vrai(self):
        self.assertEqual(mo.hyper_sf(99, 0, 7, 0), 1.0)

    def test_impossible_si_pas_assez_de_sources_ou_de_pioches(self):
        self.assertEqual(mo.hyper_sf(99, 2, 10, 3), 0.0)
        self.assertEqual(mo.hyper_sf(99, 40, 2, 3), 0.0)

    def test_tout_pioche(self):
        self.assertAlmostEqual(mo.hyper_sf(10, 3, 10, 3), 1.0)

    def test_valeur_connue(self):
        # 1 source dans 10 cartes, 1 pioche : 1/10
        self.assertAlmostEqual(mo.hyper_sf(10, 1, 1, 1), 0.1)
        # au moins 1 source sur 7 pioches, 17 sources dans 99
        attendu = 1 - math.comb(82, 7) / math.comb(99, 7)
        self.assertAlmostEqual(mo.hyper_sf(99, 17, 7, 1), attendu)

    def test_plus_de_sources_jamais_pire(self):
        valeurs = [mo.hyper_sf(99, k, 10, 2) for k in range(0, 40)]
        self.assertEqual(valeurs, sorted(valeurs))


class SourcesFractionnaires(unittest.TestCase):
    def test_entier_identique_a_hyper_sf(self):
        self.assertEqual(mo.p_sources(99, 17.0, 9, 1), mo.hyper_sf(99, 17, 9, 1))

    def test_interpolation_entre_deux_entiers(self):
        lo, hi = mo.hyper_sf(99, 17, 9, 1), mo.hyper_sf(99, 18, 9, 1)
        self.assertAlmostEqual(mo.p_sources(99, 17.5, 9, 1), (lo + hi) / 2)


class Groupes(unittest.TestCase):
    def test_sorts_identiques_regroupes_et_poids_additionnes(self):
        g = mo.build_groups([{"pips": ["G", "U"], "cmc": 3, "weight": 1.0},
                             {"pips": ["U", "G"], "cmc": 3.2, "weight": 2.0}])
        self.assertEqual(len(g), 1)
        self.assertEqual(g[0]["weight"], 3.0)

    def test_tour_borne(self):
        g = mo.build_groups([{"pips": [], "cmc": 0, "weight": 1},
                             {"pips": ["B"] * 3, "cmc": 15, "weight": 1}])
        tours = sorted(x["turn"] for x in g)
        self.assertEqual(tours, [1, mo.MAX_TURN])

    def test_score_sans_sort_colore(self):
        self.assertEqual(mo.exact_score([], 99, {}), 1.0)


class Paiement(unittest.TestCase):
    W, U, WU, C2 = frozenset("W"), frozenset("U"), frozenset("WU"), frozenset()

    def test_pas_assez_de_mana(self):
        self.assertFalse(mo.can_pay([(self.W, 1)], [], 2))

    def test_cout_incolore(self):
        self.assertTrue(mo.can_pay([(self.C2, 2)], [], 2))

    def test_reaffectation_des_sources(self):
        # W/U doit payer U et la source W payer W, quel que soit l'ordre des symboles
        self.assertTrue(mo.can_pay([(self.WU, 1), (self.W, 1)], ["W", "U"], 2))
        self.assertTrue(mo.can_pay([(self.W, 1), (self.WU, 1)], ["U", "W"], 2))

    def test_deux_symboles_une_seule_source_de_la_couleur(self):
        self.assertFalse(mo.can_pay([(self.W, 1), (self.U, 1)], ["W", "W"], 2))

    def test_une_source_double_paie_deux_symboles(self):
        gg = frozenset("G")
        self.assertTrue(mo.can_pay([(gg, 2)], ["G", "G"], 2))
        self.assertFalse(mo.can_pay([(gg, 2)], ["G", "G", "G"], 3))
        self.assertFalse(mo.can_pay([(gg, 2)], ["G", "U"], 2))

    def test_couleur_absente(self):
        self.assertFalse(mo.can_pay([(self.WU, 1), (self.WU, 1)], ["B"], 1))


if __name__ == "__main__":
    unittest.main()
