"""Réglages esthétiques des impressions (esthetique.py) : validation, niveaux, familles, et leur effet sur le choix
des sets (homogeneise_sets.py) avec des réglages autres que les défauts."""

import contextlib
import io
import unittest

import aide
from test_illustration import impression

import esthetique as es
import homogeneise_sets as hs
import sets_config as sc


def regles(esth):
    return es.Regles(es.normalise(esth))


class Validation(unittest.TestCase):
    def test_cle_inconnue_arrete(self):
        for esth, mot in (
            ({"jetons": {}}, "famille inconnue"),
            ({"cartes": {"couleur": {}}}, "clé inconnue"),
            ({"cartes": {"bordure": {"adorer": ["black"]}}}, "niveau inconnu"),
            ({"cartes": {"bordure": {"accepter": ["black"], "second": ["black"]}}}, "à la fois"),
            ({"cartes": {"favoris": [{"sets": ["cmm"]}]}}, "favoris"),
            ({"cartes": {"favoris_acceptent_tout": "oui"}}, "true ou false"),
            ({"terrains": {"sets": {"30a": {"cadre": "2015"}}}}, "niveau"),
        ):
            with self.subTest(esth=esth), self.assertRaisesRegex(ValueError, mot):
                es.normalise(esth)

    def test_config_invalide_arrete_la_lecture(self):
        with self.assertRaisesRegex(ValueError, "famille inconnue"):
            sc.normalise({"esthetique": {"sorts": {}}})

    def test_valeurs_en_minuscules_et_defauts(self):
        self.assertEqual(sc.normalise({})["esthetique"], es.DEFAUTS)
        self.assertEqual(
            es.normalise({"cartes": {"bordure": {"favoriser": ["Black"]}}}),
            {"cartes": {"bordure": {"favoriser": ["black"]}}},
        )

    def test_reinitialiser_garde_les_reglages(self):
        cfg = sc.normalise({"favoris": ["sos"], "esthetique": {"cartes": {"cadre": {"second": ["1997"]}}}})
        self.assertEqual(sc.reinitialiser(cfg)["esthetique"], cfg["esthetique"])
        self.assertEqual(sc.reinitialiser(cfg)["favoris"], [])


class Niveaux(unittest.TestCase):
    def test_pire_critere_et_raison(self):
        r = regles({"cartes": {"cadre": {"second": ["1997"]}, "promos": {"ecarter": ["serialized"]}}})
        self.assertEqual(r.niveau(impression("m21", "1", frame="1997"), "cartes"), (1, 0, "cadre 1997"))
        p = impression("m21", "1", frame="1997", promo_types=["serialized"])
        self.assertEqual(r.niveau(p, "cartes"), (3, 0, "promos serialized"))
        self.assertEqual(r.niveau(impression("m21", "1"), "cartes"), (0, 0, None))

    def test_etoile_pour_les_valeurs_non_citees(self):
        r = regles({"cartes": {"bordure": {"accepter": ["black"], "second": ["*"]}}})
        self.assertEqual(r.niveau(impression("m21", "1", border_color="white"), "cartes")[0], 1)
        self.assertEqual(r.niveau(impression("m21", "1"), "cartes")[0], 0)

    def test_favoriser_dans_l_ordre(self):
        r = regles({"cartes": {"bordure": {"favoriser": ["borderless", "black"]}}})
        self.assertEqual(r.niveau(impression("m21", "1", border_color="borderless"), "cartes")[:2], (0, 2))
        self.assertEqual(r.niveau(impression("m21", "1"), "cartes")[:2], (0, 1))

    def test_famille_herite_valeur_par_valeur(self):
        r = regles(
            {
                "cartes": {"promos": {"ecarter": ["fullart", "serialized"]}},
                "basiques": {"promos": {"accepter": ["fullart"]}},
            }
        )
        p = impression("m21", "1", promo_types=["fullart"])
        self.assertEqual(r.niveau(p, "terrains")[0], 3)
        self.assertEqual(r.niveau(p, "basiques")[0], 0)
        self.assertEqual(r.niveau(impression("m21", "1", promo_types=["serialized"]), "basiques")[0], 3)

    def test_reglages_propres_a_un_set(self):
        r = regles(
            {
                "cartes": {"cadre": {"second": ["*"], "accepter": ["2015"]}},
                "cailloux": {"sets": {"plst": {"cadre": {"accepter": ["*"]}}}},
            }
        )
        self.assertEqual(r.niveau(impression("plst", "1", frame="1993"), "cailloux")[0], 0)
        self.assertEqual(r.niveau(impression("plst", "1", frame="1993"), "cartes")[0], 1)

    def test_familles(self):
        self.assertEqual(es.famille("Basic Land — Island"), "basiques")
        self.assertEqual(es.famille("Land — Lair"), "terrains")
        self.assertEqual(es.famille("Artifact", produit_du_mana=True), "cailloux")
        self.assertEqual(es.famille("Legendary Enchantment"), "artefacts")
        self.assertEqual(es.famille("Artifact Creature — Golem", produit_du_mana=True), "cartes")


class ChoixDesSets(unittest.TestCase):
    """Effet des réglages sur l'homogénéisation (pools et set-cover)."""

    def index(self, esth, oracle, **sets):
        """(primary, fallback) ; réglages et vue gardés dans self.rg, self.vue pour choose_coverage."""
        self.rg = hs.reglages(sc.normalise({"esthetique": esth, **sets}))
        with contextlib.redirect_stdout(io.StringIO()):
            self.vue = hs.build_index(oracle, {}, self.rg, dire=lambda *_: None)
        return self.vue.primary, self.vue.fallback

    def test_niveau_jamais_et_dernier_recours(self):
        oracle = {
            "ours": {
                "name": "Ours",
                "type": "Creature — Bear",
                "prints": [impression("fut", "1", frame="future"), impression("sld", "2", border_color="borderless")],
            }
        }
        esth = {"cartes": {"bordure": {"ecarter": ["borderless"]}, "cadre": {"jamais": ["future"]}}}
        primary, fallback = self.index(esth, oracle)
        self.assertEqual((primary.get("ours"), fallback["ours"]), (None, {"sld": "2"}))
        self.assertIn("ours", self.vue.never_skipped)

    def test_favori_global_accepte_tout_sauf_si_la_famille_refuse(self):
        oracle = {
            "lieu": {"name": "Lieu", "type": "Land", "prints": [impression("sta", "1", border_color="borderless")]},
            "sort": {"name": "Sort", "type": "Instant", "prints": [impression("sta", "2", border_color="borderless")]},
        }
        esth = {"cartes": {"bordure": {"ecarter": ["borderless"]}}, "terrains": {"favoris_acceptent_tout": False}}
        primary, fallback = self.index(esth, oracle, favoris=["sta"])
        self.assertEqual((primary["sort"], fallback["lieu"]), ({"sta": "2"}, {"sta": "1"}))

    def test_impression_favorisee_choisie_dans_son_set(self):
        oracle = {
            "ours": {
                "name": "Ours",
                "type": "Creature — Bear",
                "prints": [impression("cmm", "1"), impression("cmm", "2", border_color="borderless")],
            }
        }
        primary, _ = self.index({"cartes": {"bordure": {"favoriser": ["borderless"]}}}, oracle)
        self.assertEqual(primary["ours"], {"cmm": "2"})

    def test_faveur_departage_le_set_cover(self):
        oracle = {
            "a": {"name": "A", "type": "Instant", "prints": [impression("m20", "1"), impression("m21", "1")]},
            "b": {
                "name": "B",
                "type": "Instant",
                "prints": [impression("m20", "2", border_color="borderless"), impression("m21", "2")],
            },
        }
        self.index({}, oracle)
        allowed = {"A": {"m20": "1", "m21": "1"}, "B": {"m20": "2", "m21": "2"}}
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(
                hs.choose_coverage(allowed, {}, self.rg, self.vue, dire=lambda *_: None)["chosen_order"], [("m21", 2)]
            )
            self.index({"cartes": {"bordure": {"favoriser": ["borderless"]}}}, oracle)
            self.assertEqual(
                hs.choose_coverage(allowed, {}, self.rg, self.vue, dire=lambda *_: None)["chosen_order"], [("m20", 2)]
            )

    def test_favori_conditionnel_de_famille(self):
        style = impression("cmm", "9", border_color="borderless", frame_effects=["inverted"])
        oracle = {
            "caillou": {
                "name": "Caillou",
                "type": "Artifact",
                "produced": {"C"},
                "prints": [impression("cmm", "1"), style, impression("plst", "3")],
            },
            "vase": {
                "name": "Vase",
                "type": "Artifact",
                "prints": [impression("cmm", "1"), style, impression("plst", "3")],
            },
        }
        esth = {
            "cartes": {"bordure": {"ecarter": ["borderless"]}},
            "cailloux": {"favoris": [{"sets": ["cmm"], "si": {"bordure": "borderless", "effets": "inverted"}}, "plst"]},
        }
        primary, _ = self.index(esth, oracle)
        self.assertEqual(primary["caillou"]["cmm"], "9")
        self.assertEqual(primary["vase"]["cmm"], "1")
        allowed = {"Caillou": primary["caillou"], "Vase": primary["vase"]}
        with contextlib.redirect_stdout(io.StringIO()):
            prio = hs.choose_coverage(allowed, {}, self.rg, self.vue, dire=lambda *_: None)["priority_coverage"]
        self.assertEqual(prio, {"Caillou": "cmm", "Vase": "cmm"})  # Vase : set déjà utilisé (reuse_sets)


class Reglage(unittest.TestCase):
    """Écran de réglage (page d'aperçu) : une valeur change de niveau, les autres réglages restent."""

    def test_valeur_deplacee_puis_retiree(self):
        esth = es.normalise({"cartes": {"bordure": {"second": ["white", "gold"]}, "cadre": {"jamais": ["future"]}}})
        esth = es.regler(esth, "cartes", "bordure", "white", "ecarter")
        self.assertEqual(esth["cartes"]["bordure"], {"second": ["gold"], "ecarter": ["white"]})
        esth = es.regler(esth, "cartes", "bordure", "gold", None)
        esth = es.regler(esth, "cartes", "bordure", "white", None)
        self.assertEqual(esth, {"cartes": {"cadre": {"jamais": ["future"]}}})
        self.assertEqual(
            es.regler({}, "basiques", "full_art", "oui", "accepter"), {"basiques": {"full_art": {"accepter": ["oui"]}}}
        )

    def test_garde_favoris_et_sets_de_la_famille(self):
        esth = es.normalise({"cailloux": {"favoris": ["plst", "*"], "sets": {"plst": {"cadre": {"accepter": ["*"]}}}}})
        esth = es.regler(esth, "cailloux", "bordure", "white", "second")
        self.assertEqual(esth["cailloux"]["favoris"], ["plst", "*"])
        self.assertIn("sets", esth["cailloux"])

    def test_reglage_inconnu_refuse(self):
        for args in (
            ("sorts", "bordure", "x", None),
            ("cartes", "couleur", "x", None),
            ("cartes", "bordure", "x", "adorer"),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                es.regler({}, *args)

    def test_valeurs_connues(self):
        v = es.valeurs_connues({"x": {"prints": [impression("m21", "1", frame_effects=["legendary"])]}})
        self.assertEqual((v["cadre"], v["effets"], v["foil_seul"]), (["2015"], ["legendary"], ["non", "oui"]))
