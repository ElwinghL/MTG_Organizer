"""Choix des impressions : clés Scryfall des cartes, recherche des impressions, set-cover glouton."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import aide
from test_illustration import impression as impression_illustration

import atelier as at
import homogeneise_sets as hs
import sets_config as sc
from controleurs import config, donnees
from controleurs import deck as ctrl


class CleOracle(unittest.TestCase):
    def test_nom_renomme(self):
        self.assertEqual(hs.oracle_key("Barrow-Downs", {}), "bojuka bog")

    def test_nom_normal_en_minuscules(self):
        self.assertEqual(hs.oracle_key("Sol Ring", {}), "sol ring")

    def test_carte_double_format_decklist(self):
        self.assertEqual(hs.oracle_key("Fire / Ice", {}), "fire // ice")
        self.assertEqual(hs.oracle_key("Fire // Ice", {}), "fire // ice")

    def test_alias_scryfall(self):
        aliases = {"fangorn forest": "yavimaya, cradle of growth"}
        self.assertEqual(hs.oracle_key("Fangorn Forest", aliases), "yavimaya, cradle of growth")


class RechercheImpressions(unittest.TestCase):
    INDEX = {
        "fire // ice": {"mh2": "290"},
        "fire": {"apc": "128"},
        "bojuka bog": {"ltc": "358"},
        "sol ring": {"cmm": "400"},
        "yavimaya, cradle of growth": {"ltc": "1"},
    }
    ALIAS = {"fangorn forest": "yavimaya, cradle of growth"}  # noms alternatifs de l'index partagé (Vue.aliases)

    def test_nom_direct(self):
        self.assertEqual(hs.lookup_prints(self.INDEX, "Sol Ring", self.ALIAS), {"cmm": "400"})

    def test_double_barre_prioritaire_sur_la_face_avant(self):
        self.assertEqual(hs.lookup_prints(self.INDEX, "Fire / Ice", self.ALIAS), {"mh2": "290"})

    def test_renommage(self):
        self.assertEqual(hs.lookup_prints(self.INDEX, "Barrow-Downs", self.ALIAS), {"ltc": "358"})

    def test_nom_alternatif_scryfall(self):
        self.assertEqual(hs.lookup_prints(self.INDEX, "Fangorn Forest", self.ALIAS), {"ltc": "1"})

    def test_introuvable(self):
        self.assertFalse(hs.lookup_prints(self.INDEX, "Carte Inexistante", self.ALIAS))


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
        self.cfg = sc.normalise({"esthetique": {"cartes": {"effets": {"ecarter": ["showcase"]}}}})
        self.oracle = {}
        self.oracle["owlbear"] = {
            "name": "Owlbear",
            "type": "Creature — Bird Bear",
            "prints": [
                impression_illustration("afr", "331", frame_effects=["showcase"]),
                impression_illustration("afr", "198"),
                impression_illustration("afr", "400"),
            ],
        }

    def test_showcase_changee_autre_illustration_lisible_gardee(self):
        rg = hs.reglages(self.cfg)
        self.assertFalse(hs.current_print_ok("owlbear", "AFR", "331", rg, self.oracle))
        self.assertTrue(hs.current_print_ok("owlbear", "AFR", "400", rg, self.oracle))
        self.assertFalse(hs.current_print_ok("owlbear", "AFR", "999", rg, self.oracle))  # numéro inconnu

    def test_impression_imposee(self):
        rg = hs.reglages(dict(self.cfg, impressions={"owlbear": ["afr", "198"]}))
        self.assertFalse(hs.current_print_ok("owlbear", "AFR", "400", rg, self.oracle))
        self.assertTrue(hs.current_print_ok("owlbear", "AFR", "198", rg, self.oracle))


class ConfigRelueAChaqueHomogeneisation(unittest.TestCase):
    """Le lanceur enchaîne les entrées dans un seul processus : la config des sets changée entre deux chaînes
    (entrée « sets », page d'aperçu, fichier modifié à la main) vaut pour la suivante."""

    def setUp(self):
        self.config, self.ctrl, self._vrai = config, ctrl, config.load_config
        self.lus, vrais_reglages = [], hs.reglages
        hs.reglages = lambda cfg: self.lus.append(vrais_reglages(cfg)) or self.lus[-1]
        self.addCleanup(lambda: (setattr(config, "load_config", self._vrai), setattr(hs, "reglages", vrais_reglages)))

    def test_config_changee_entre_deux_homogeneisations(self):
        cfg = {
            "favoris": ["sos"],
            "interdits": ["tmc"],
            "bannis": ["sld"],
            "terrains": "sos",
            "impressions": {"sol ring": ["cmm", "400"]},
        }
        self.config.load_config = lambda: cfg
        with self.assertRaises(SystemExit):  # liste absente : arrêt après la relecture de la config
            self.ctrl.homogeneisation(["absente.txt"])
        rg = self.lus[-1]
        self.assertEqual((rg.preferred, rg.banned, rg.hard_banned, rg.land_set), (("sos",), {"tmc"}, {"sld"}, "sos"))
        self.assertEqual(rg.forced_prints["sol ring"], ("cmm", "400"))  # la config prime sur le code
        cfg.update(favoris=["fdn"], impressions={})
        with self.assertRaises(SystemExit):
            self.ctrl.homogeneisation(["absente.txt"])
        self.assertEqual((self.lus[-1].preferred, self.lus[-1].forced_prints), (("fdn",), {}))


def impression(set_code, num, **k):
    p = {
        "set": set_code,
        "num": num,
        "frame": "2015",
        "border_color": "black",
        "full_art": False,
        "textless": False,
        "frame_effects": [],
        "finishes": ["nonfoil", "foil"],
        "promo_types": [],
        "digital": False,
        "set_type": "expansion",
        "usd": None,
    }
    p.update(k)
    return p


RG = hs.reglages(sc.DEFAULTS)


class HomogeneisationSurUnIndexFactice(unittest.TestCase):
    """hs.homogenise rend tout ce que lisent bilan_final et controleurs/deck.py (une clé renommée les casserait)."""

    ORACLE = {
        "ours": {"name": "Ours", "type": "Creature — Bear", "prints": [impression("m21", "1")]},
        "chef": {"name": "Chef", "type": "Legendary Creature — Human", "prints": [impression("m21", "2")]},
        "tymna": {"name": "Tymna", "type": "Legendary Creature — Human", "prints": [impression("m21", "3")]},
    }

    def test_lignes_commandant_et_decomptes(self):
        a = hs.parser().parse_args(["Deck.txt", "--commandant", "Chef"])
        cherches = []
        with contextlib.redirect_stdout(io.StringIO()):
            res = hs.homogenise(
                a,
                "1 Chef (M21) 2\n1 Ours (ELD) 9\n1 Inconnue\n",
                "Deck",
                self.ORACLE,
                {},
                RG,
                fuzzy=cherches.append,
                dire=lambda *_: None,
            )
        fin = hs.bilan_final(res, RG)
        self.assertEqual(res["lignes"], ["1 Ours (M21) 1", "1 Inconnue"])  # commandant sorti de la liste
        self.assertEqual(res["commandants"], [("Chef", "M21", "2")])
        self.assertEqual(cherches, ["Inconnue"])  # recherche Scryfall des introuvables
        self.assertEqual((res["changes"], res["inchangees"], res["introuvables"]), (1, 1, 1))
        self.assertEqual(res["rapport_json"]["rapport"], res["rapport"])
        self.assertIsNone(res["illustration"])
        self.assertEqual(fin[1], ("success", "Terminé : 1 changements, 1 déjà optimales, 1 introuvables."))

    def test_deux_partenaires_sortis_de_la_liste(self):
        a = hs.parser().parse_args(["Deck.txt", "--commandant", "Chef ; Tymna"])
        with contextlib.redirect_stdout(io.StringIO()):
            res = hs.homogenise(
                a, "1 Chef (M21) 2\n1 Ours (ELD) 9\n1 Tymna\n", "Deck", self.ORACLE, {}, RG, dire=lambda *_: None
            )
        self.assertEqual(res["lignes"], ["1 Ours (M21) 1"])
        self.assertEqual(res["commandants"], [("Chef", "M21", "2"), ("Tymna", "M21", "3")])


class SortieDeLHomogeneisation(unittest.TestCase):
    """deck.homogeneisation choisit le fichier écrit : une erreur ici écraserait la liste d'entrée (decklist/ n'est
    pas suivi par git)."""

    def setUp(self):
        self.ctrl = ctrl
        self._dossier = tempfile.TemporaryDirectory()
        self.addCleanup(self._dossier.cleanup)
        self.tmp = Path(self._dossier.name)
        (self.tmp / "rapports").mkdir()
        self.commandants = []
        self.res = res = {
            "lignes": ["1 Ours (M21) 1"],
            "commandants": [("Chef", "M21", "2")],
            "rapport": {},
            "rapport_json": {"rapport": {}},
            "illustration": None,
            "changes": 1,
            "inchangees": 0,
            "introuvables": 0,
            "basiques_changes": 0,
            "basiques_absents": set(),
            "basiques_connus": True,
        }
        for mod, nom, val in [
            (hs, "homogenise", lambda *a, **k: res),
            (hs, "bilan_final", lambda r, rg: []),
            (hs, "texte_config", lambda rg: "config"),
            (donnees, "download_bulk_file", lambda **k: None),
            (donnees, "get_shared_index", lambda: ({}, {})),
            (donnees, "reports_dir", lambda: self.tmp / "rapports"),
            (ctrl.vt, "sets_choisis_texte", lambda d: "sets\n"),
            (ctrl.vt, "homogeneisation_texte", lambda d: "rapport\n"),
            (config, "set_commander", lambda *a: self.commandants.append(a)),
        ]:
            self.addCleanup(setattr, mod, nom, getattr(mod, nom))
            setattr(mod, nom, val)
        self.entree = self.tmp / "Deck.txt"
        self.entree.write_text("1 Ours\n", encoding="utf-8")

    def lancer(self, *opts, vault=False):
        with contextlib.redirect_stdout(io.StringIO()):
            self.ctrl.homogeneisation(
                [
                    str(self.entree),
                    "--sortie",
                    str(self.tmp),
                    "--no-clipboard",
                    *([] if vault else ["--no-vault"]),
                    *opts,
                ]
            )

    def test_meme_dossier_sans_ecraser_copie_dans_rapports(self):
        # dans decklist/, deck_files prendrait la copie pour un deck (relance, vault, aperçu)
        self.lancer()
        self.assertEqual(self.entree.read_text(encoding="utf-8"), "1 Ours\n")
        self.assertEqual((self.tmp / "rapports" / "Deck.homogene.txt").read_text(encoding="utf-8"), "1 Ours (M21) 1\n")
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["Deck.txt", "rapports"])
        self.assertEqual(self.commandants, [("Deck", [("Chef", "M21", "2")])])

    def test_copie_sans_mise_a_jour_du_vault(self):
        vus = []
        self.addCleanup(setattr, self.ctrl.vault, "main", self.ctrl.vault.main)
        self.ctrl.vault.main = vus.append
        self.lancer(vault=True)
        self.assertEqual(vus, [])
        self.lancer("--nom", "Final.txt", vault=True)
        self.assertEqual(vus, [[str(self.tmp / "Final.txt"), "--cartes", "--rulings"]])

    def test_valider_depuis_l_atelier_ecrit_decklist(self):
        # la liste relue (decklist/Deck.txt) ou une proposition de rapports/ : la sortie est toujours Deck.txt
        prop = self.tmp / "rapports" / "Deck.equilibrage_propose.txt"
        prop.write_text("1 Ours\n", encoding="utf-8")
        for entree in (self.entree, prop):
            self.commandants.clear()
            cmd = at.commande("v", "Deck", {"commandant": ["Chef"]}, entree, None)
            with contextlib.redirect_stdout(io.StringIO()):
                self.ctrl.homogeneisation([*cmd[1:], "--sortie", str(self.tmp), "--no-clipboard", "--no-vault"])
            self.assertEqual(self.entree.read_text(encoding="utf-8"), "1 Ours (M21) 1\n")
            self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["Deck.txt", "rapports"])
            self.assertFalse((self.tmp / "rapports" / "Deck.homogene.txt").exists())
            self.assertEqual(self.commandants, [("Deck", [("Chef", "M21", "2")])])
            self.entree.write_text("1 Ours\n", encoding="utf-8")

    def test_ecraser_remplace_l_entree(self):
        self.lancer("--ecraser")
        self.assertEqual(self.entree.read_text(encoding="utf-8"), "1 Ours (M21) 1\n")

    def test_sans_rapports_rien_dans_rapports(self):
        self.lancer("--sans-rapports", "--nom", "Final.txt")
        self.assertEqual(list((self.tmp / "rapports").iterdir()), [])

    def test_rapports_ecrits(self):
        self.lancer("--nom", "Final.txt")
        self.assertEqual(
            sorted(p.name for p in (self.tmp / "rapports").iterdir()),
            ["Deck.homogeneisation.json", "Deck.rapport.txt", "Deck.sets_choisis.txt"],
        )

    def test_commandant_enregistre_sous_le_nom_du_fichier_ecrit(self):
        self.lancer("--nom", "Final.txt")
        self.assertEqual(self.commandants, [("Final", [("Chef", "M21", "2")])])

    def test_deux_partenaires_acceptes_et_notes(self):
        self.res["commandants"] = [("Chef", "M21", "2"), ("Tymna", "M21", "3")]
        self.lancer("--nom", "Final.txt", "--commandant", "Chef ; Tymna")
        self.assertEqual(self.commandants, [("Final", [("Chef", "M21", "2"), ("Tymna", "M21", "3")])])


if __name__ == "__main__":
    unittest.main()
