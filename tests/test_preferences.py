"""Préférences (config/sets_config.json) : lecture, erreurs, déplacements entre listes.
Travaille sur un fichier temporaire : ta vraie configuration n'est jamais écrite."""
import json
import tempfile
import unittest
from pathlib import Path

import aide  # noqa: F401
import sets_config as sc
from controleurs import config as cf


class AvecFichierTemporaire(unittest.TestCase):
    def setUp(self):
        self._dossier = tempfile.TemporaryDirectory()
        self._vrai = cf.CONFIG_FILE
        cf.CONFIG_FILE = Path(self._dossier.name) / "sets_config.json"

    def tearDown(self):
        cf.CONFIG_FILE = self._vrai
        self._dossier.cleanup()

    def ecrire(self, texte):
        cf.CONFIG_FILE.write_text(texte, encoding="utf-8")


class Lecture(AvecFichierTemporaire):
    def test_fichier_absent_valeurs_par_defaut(self):
        cfg = cf.load_config()
        self.assertEqual(cfg["favoris"], sc.DEFAULTS["favoris"])

    def test_json_invalide_arrete_sans_toucher_au_fichier(self):
        self.ecrire('{"favoris": ["sta",],}')
        with self.assertRaises(SystemExit):
            cf.load_config()
        self.assertEqual(cf.CONFIG_FILE.read_text(encoding="utf-8"), '{"favoris": ["sta",],}')

    def test_codes_mis_en_minuscules(self):
        self.ecrire('{"bannis": ["SLD", "Msh"], "terrains": "SOS"}')
        cfg = cf.load_config()
        self.assertEqual((cfg["bannis"], cfg["terrains"]), (["sld", "msh"], "sos"))

    def test_mauvais_types_arretent_sans_toucher_au_fichier(self):
        for texte, cle in (('{"favoris": "sta"}', "favoris"), ('{"terrains": 3}', "terrains"),
                           ('{"bannis": ["sld", 1]}', "bannis"), ('["sta"]', "objet JSON")):
            with self.subTest(texte):
                self.ecrire(texte)
                with self.assertRaises(SystemExit) as e:
                    cf.load_config()
                self.assertIn(cle, str(e.exception))
                self.assertEqual(cf.CONFIG_FILE.read_text(encoding="utf-8"), texte)

    def test_cle_inconnue_gardee_a_la_sauvegarde(self):
        self.ecrire('{"favoris": ["sta"], "note": {"a": 1}}')
        cf.save_config(sc.set_state(cf.load_config(), "sos", "favori"))
        self.assertEqual(json.loads(cf.CONFIG_FILE.read_text(encoding="utf-8"))["note"], {"a": 1})

    def test_defauts_non_modifies_par_les_appelants(self):
        cf.load_config()["favoris"].append("zzz")
        self.assertNotIn("zzz", sc.DEFAULTS["favoris"])


class Etats(unittest.TestCase):
    def cfg(self):
        return {"favoris": ["sos"], "interdits": ["tmc"], "bannis": []}

    def test_un_set_dans_une_seule_liste(self):
        cfg = sc.set_state(self.cfg(), "TMC", "favori")
        self.assertEqual((cfg["favoris"], cfg["interdits"]), (["sos", "tmc"], []))
        self.assertEqual(sc.state_of(cfg, "tmc"), "favori")

    def test_neutre_retire_de_partout(self):
        cfg = sc.set_state(self.cfg(), "sos", "neutre")
        self.assertEqual(sc.state_of(cfg, "sos"), "neutre")
        self.assertEqual(cfg["favoris"], [])

    def test_espaces_et_casse(self):
        cfg = sc.set_state(self.cfg(), "  SLD ", "banni")
        self.assertEqual(cfg["bannis"], ["sld"])

    def test_etat_inconnu_refuse(self):
        with self.assertRaises(ValueError):
            sc.set_state(self.cfg(), "sld", "adore")

    def test_liste_absente_creee(self):
        cfg = sc.set_state({"favoris": []}, "sld", "banni")
        self.assertEqual(cfg["bannis"], ["sld"])


class ImpressionsEtJetonsChoisis(AvecFichierTemporaire):
    def test_impression_choisie_enregistree_et_relue(self):
        cf.save_config(sc.set_print(cf.load_config(), "Sol Ring", "TRC", 499))
        self.assertEqual(cf.load_config()["impressions"], {"sol ring": ["trc", "499"]})

    def test_jeton_force_puis_libere(self):
        cfg = sc.set_token(cf.load_config(), "oid-1", "TPIP", "19", "Treasure")
        cf.save_config(cfg)
        self.assertEqual(cf.load_config()["jetons"], {"oid-1": ["tpip", "19", "Treasure"]})
        cf.save_config(sc.set_token(cf.load_config(), "oid-1"))
        self.assertEqual(cf.load_config()["jetons"], {})

    def test_entrees_mal_formees_arretent(self):
        for texte, cle in (('{"impressions": {"a": ["x"]}}', "a"), ('{"impressions": {"b": ["sld", 1]}}', "b"),
                           ('{"impressions": {"c": ["sld", "1", "2"]}}', "c"), ('{"jetons": {"k": ["t", "1"]}}', "k"),
                           ('{"jetons": []}', "jetons")):
            with self.subTest(texte):
                self.ecrire(texte)
                with self.assertRaises(SystemExit) as e:
                    cf.load_config()
                self.assertIn(cle, str(e.exception))

    def test_reinitialiser_garde_les_choix(self):
        cf.save_config(sc.set_token(sc.set_print(cf.load_config(), "Sol Ring", "trc", "499"), "k", "t", "1", "T"))
        cf.save_config({**cf.load_config(), "note": "à la main", "favoris": ["zzz"]})
        sc.main(["reinitialiser"])
        cfg = cf.load_config()
        self.assertEqual((cfg["impressions"], cfg["jetons"]), ({"sol ring": ["trc", "499"]}, {"k": ["t", "1", "T"]}))
        self.assertEqual((cfg["note"], cfg["favoris"]), ("à la main", sc.DEFAULTS["favoris"]))


if __name__ == "__main__":
    unittest.main()


class Commandants(AvecFichierTemporaire):
    """config/commandants.json : impression du commandant, hors de decklist/."""

    def setUp(self):
        super().setUp()
        self._vrai_cmd = cf.COMMANDERS_FILE
        cf.COMMANDERS_FILE = Path(self._dossier.name) / "commandants.json"

    def tearDown(self):
        cf.COMMANDERS_FILE = self._vrai_cmd
        super().tearDown()

    def test_ecrit_puis_relu_sans_toucher_aux_autres_decks(self):
        cf.set_commander("A", [("Arzakon", "mbc", "33")])
        cf.set_commander("K", [("Karador, Ghost Chieftain", None, None)])
        cf.set_commander("A", [("Arzakon", "pmbc", "1")])
        self.assertEqual(cf.load_commanders(), {"A": ["Arzakon", "PMBC", "1"],
                                                "K": ["Karador, Ghost Chieftain", "", ""]})

    def test_image_ignoree_a_la_lecture_et_gardee_a_l_ecriture(self):
        cf.COMMANDERS_FILE.write_text(json.dumps({"C": ["Chat", "", "", "custom/Chat.png"]}), encoding="utf-8")
        self.assertEqual(cf.load_commanders(), {"C": ["Chat", "", ""]})
        cf.set_commander("C", [("Chat", "mbc", "1")])
        self.assertEqual(json.loads(cf.COMMANDERS_FILE.read_text(encoding="utf-8"))["C"],
                         ["Chat", "MBC", "1", "custom/Chat.png"])
        self.assertEqual(cf.commander_image("C"), cf.ROOT / "custom/Chat.png")
        self.assertIsNone(cf.commander_image("absent"))

    def lire(self):
        return json.loads(cf.COMMANDERS_FILE.read_text(encoding="utf-8"))

    def test_partenaires_forme_double_et_images_par_carte(self):
        cf.COMMANDERS_FILE.write_text(json.dumps({"T": ["Thrasios", "", "", "img/t.png"]}), encoding="utf-8")
        cf.set_commander("T", [("Thrasios", "c16", "1"), ("Tymna", "c16", "2")])         # plat -> double
        self.assertEqual(self.lire()["T"], [["Thrasios", "C16", "1", "img/t.png"], ["Tymna", "C16", "2"]])
        cf.set_commander("A", [("Arzakon", "mbc", "33")])                               # autre deck : T intact
        self.assertEqual(self.lire()["T"], [["Thrasios", "C16", "1", "img/t.png"], ["Tymna", "C16", "2"]])
        cf.set_commander("T", [("Thrasios", "cmr", "9")])                               # double -> plat
        self.assertEqual(self.lire()["T"], ["Thrasios", "CMR", "9", "img/t.png"])

    def test_fichier_mixte_forme_double_mise_de_cote(self):
        # vault, tts et la page d'aperçu ne lisent pas encore la forme double
        cf.COMMANDERS_FILE.write_text(json.dumps({"A": ["Arzakon", "MBC", "33"],
                                                  "T": [["Thrasios", "C16", "1", "i.png"], ["Tymna", "C16", "2"]]}),
                                      encoding="utf-8")
        self.assertEqual(cf.load_commanders(), {"A": ["Arzakon", "MBC", "33"]})
        self.assertIsNone(cf.commander_image("T"))

    def test_json_invalide_arrete_sans_ecraser(self):
        cf.COMMANDERS_FILE.write_text("{oups", encoding="utf-8")
        with self.assertRaises(SystemExit):
            cf.set_commander("A", [("Arzakon", "mbc", "33")])
        self.assertEqual(cf.COMMANDERS_FILE.read_text(encoding="utf-8"), "{oups")
