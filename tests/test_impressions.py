"""Choix des impressions : clés Scryfall des cartes, recherche des impressions, set-cover glouton."""
import unittest

import aide  # noqa: F401
import homogeneise_sets as hs


class CleOracle(unittest.TestCase):
    def test_nom_renomme(self):
        self.assertEqual(hs.oracle_key("Barrow-Downs"), "bojuka bog")
        self.assertIn(hs.oracle_key("Barrow-Downs"), hs.FORCED_PRINTS)

    def test_nom_normal_en_minuscules(self):
        self.assertEqual(hs.oracle_key("Sol Ring"), "sol ring")

    def test_carte_double_format_decklist(self):
        self.assertEqual(hs.oracle_key("Fire / Ice"), "fire // ice")
        self.assertEqual(hs.oracle_key("Fire // Ice"), "fire // ice")

    def test_alias_scryfall(self):
        hs.ALIASES["fangorn forest"] = "yavimaya, cradle of growth"
        try:
            self.assertEqual(hs.oracle_key("Fangorn Forest"), "yavimaya, cradle of growth")
        finally:
            del hs.ALIASES["fangorn forest"]


class RechercheImpressions(unittest.TestCase):
    INDEX = {"fire // ice": {"mh2": "290"}, "fire": {"apc": "128"},
             "bojuka bog": {"ltc": "358"}, "sol ring": {"cmm": "400"}}

    def test_nom_direct(self):
        self.assertEqual(hs.lookup_prints(self.INDEX, "Sol Ring"), {"cmm": "400"})

    def test_double_barre_prioritaire_sur_la_face_avant(self):
        self.assertEqual(hs.lookup_prints(self.INDEX, "Fire / Ice"), {"mh2": "290"})

    def test_renommage(self):
        self.assertEqual(hs.lookup_prints(self.INDEX, "Barrow-Downs"), {"ltc": "358"})

    def test_introuvable(self):
        self.assertFalse(hs.lookup_prints(self.INDEX, "Carte Inexistante"))


class SetCover(unittest.TestCase):
    def test_vide(self):
        self.assertEqual(hs.greedy_set_cover({}), ([], {}))

    def test_carte_sans_impression_ignoree(self):
        ordre, cov = hs.greedy_set_cover({"A": {}, "B": {"x": "1"}})
        self.assertEqual(cov, {"B": "x"})

    def test_le_set_qui_couvre_le_plus_gagne(self):
        ordre, cov = hs.greedy_set_cover({"A": {"x": "1", "y": "1"}, "B": {"y": "2"}, "C": {"y": "3"}})
        self.assertEqual(ordre, [("y", 3)])
        self.assertEqual(set(cov.values()), {"y"})

    def test_egalite_departagee_de_facon_stable(self):
        # à égalité de cartes couvertes, le code de set le plus grand (ordre alphabétique) gagne
        cartes = {"A": {"aaa": "1", "zzz": "1"}}
        self.assertEqual(hs.greedy_set_cover(cartes)[1], {"A": "zzz"})
        self.assertEqual(hs.greedy_set_cover(dict(reversed(list(cartes.items()))))[1], {"A": "zzz"})

    def test_entree_non_modifiee(self):
        cartes = {"A": {"x": "1"}}
        hs.greedy_set_cover(cartes)
        self.assertEqual(cartes, {"A": {"x": "1"}})


class ReutilisationDesSets(unittest.TestCase):
    def test_carte_placee_dans_un_set_deja_utilise(self):
        cartes = {"Bog": {"ltc": "358"}, "Heroic": {"ltc": "249", "who": "476"}}
        self.assertEqual(hs.reuse_sets(cartes, {"Bog": "ltc"}), {"Heroic": "ltc"})

    def test_le_set_le_plus_utilise_gagne(self):
        deja = {"A": "ltc", "B": "ltc", "C": "cmm"}
        cartes = {**{k: {v: "1"} for k, v in deja.items()}, "X": {"cmm": "1", "ltc": "2"}}
        self.assertEqual(hs.reuse_sets(cartes, deja), {"X": "ltc"})

    def test_aucun_set_commun(self):
        self.assertEqual(hs.reuse_sets({"X": {"who": "1"}}, {"A": "ltc"}), {})

    def test_rien_de_place(self):
        self.assertEqual(hs.reuse_sets({"X": {"who": "1"}}, {}), {})

    def test_carte_deja_placee_non_deplacee(self):
        self.assertEqual(hs.reuse_sets({"A": {"ltc": "1", "cmm": "2"}}, {"A": "cmm", "B": "ltc", "C": "ltc"}), {})

    def test_carte_sans_impression(self):
        self.assertEqual(hs.reuse_sets({"X": {}}, {"A": "ltc"}), {})


class ImpressionDuDeckDansLeMemeSet(unittest.TestCase):
    """Sort déjà dans le set choisi : son numéro ne change que si son impression n'est pas lisible."""

    def setUp(self):
        from test_illustration import impression
        self._cache, self._forced = dict(hs._ORACLE_CACHE), dict(hs.FORCED_PRINTS)
        hs._ORACLE_CACHE.clear()
        hs._ORACLE_CACHE["owlbear"] = {"name": "Owlbear", "type": "Creature — Bird Bear", "prints": [
            impression("afr", "331", frame_effects=["showcase"]), impression("afr", "198"), impression("afr", "400")]}

    def tearDown(self):
        hs._ORACLE_CACHE.clear()
        hs._ORACLE_CACHE.update(self._cache)
        hs.FORCED_PRINTS.clear()
        hs.FORCED_PRINTS.update(self._forced)

    def test_showcase_changee_autre_illustration_lisible_gardee(self):
        self.assertFalse(hs.current_print_ok("owlbear", "AFR", "331"))
        self.assertTrue(hs.current_print_ok("owlbear", "AFR", "400"))
        self.assertFalse(hs.current_print_ok("owlbear", "AFR", "999"))       # numéro inconnu

    def test_impression_imposee(self):
        hs.FORCED_PRINTS["owlbear"] = ("afr", "198")
        self.assertFalse(hs.current_print_ok("owlbear", "AFR", "400"))
        self.assertTrue(hs.current_print_ok("owlbear", "AFR", "198"))


class ConfigRelueAChaqueHomogeneisation(unittest.TestCase):
    """Le lanceur enchaîne les entrées dans un seul processus : la config des sets changée entre deux chaînes
    (entrée « sets », page d'aperçu, fichier modifié à la main) vaut pour la suivante."""

    def setUp(self):
        import sets_config
        from controleurs import deck as ctrl
        self.sc, self.ctrl, self._vrai = sets_config, ctrl, sets_config.load_config
        self.addCleanup(lambda: (setattr(sets_config, "load_config", self._vrai), hs.apply_config(self._vrai())))

    def test_config_changee_entre_deux_homogeneisations(self):
        cfg = {"favoris": ["sos"], "interdits": ["tmc"], "bannis": ["sld"], "terrains": "sos",
               "impressions": {"sol ring": ["cmm", "400"]}}
        self.sc.load_config = lambda: cfg
        with self.assertRaises(SystemExit):            # liste absente : arrêt après la relecture de la config
            self.ctrl.homogeneisation(["absente.txt"])
        self.assertEqual((hs.PREFERRED_SETS, hs.BANNED_SETS, hs.HARD_BANNED_SETS, hs.LAND_FORCED_SET),
                         (["sos"], {"tmc"}, {"sld"}, "sos"))
        self.assertEqual(hs.FORCED_PRINTS["sol ring"], ("cmm", "400"))      # la config prime sur le code
        self.assertIn("bojuka bog", hs.FORCED_PRINTS)                        # la table du code reste
        cfg.update(favoris=["fdn"], impressions={})
        with self.assertRaises(SystemExit):
            self.ctrl.homogeneisation(["absente.txt"])
        self.assertEqual((hs.PREFERRED_SETS, hs.FORCED_PRINTS["sol ring"]), (["fdn"], ("sld", "1494")))


if __name__ == "__main__":
    unittest.main()
