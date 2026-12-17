"""Préférences (config/sets_config.json) : lecture, erreurs, déplacements entre listes.
Travaille sur un fichier temporaire : ta vraie configuration n'est jamais écrite."""
import json
import tempfile
import unittest
from pathlib import Path

import aide  # noqa: F401
import sets_config as sc


class AvecFichierTemporaire(unittest.TestCase):
    def setUp(self):
        self._dossier = tempfile.TemporaryDirectory()
        self._vrai = sc.CONFIG_FILE
        sc.CONFIG_FILE = Path(self._dossier.name) / "sets_config.json"

    def tearDown(self):
        sc.CONFIG_FILE = self._vrai
        self._dossier.cleanup()

    def ecrire(self, texte):
        sc.CONFIG_FILE.write_text(texte, encoding="utf-8")


class Lecture(AvecFichierTemporaire):
    def test_fichier_absent_valeurs_par_defaut(self):
        cfg = sc.load_config()
        self.assertEqual(cfg["favoris"], sc.DEFAULTS["favoris"])

    def test_json_invalide_arrete_sans_toucher_au_fichier(self):
        self.ecrire('{"favoris": ["sta",],}')
        with self.assertRaises(SystemExit):
            sc.load_config()
        self.assertEqual(sc.CONFIG_FILE.read_text(encoding="utf-8"), '{"favoris": ["sta",],}')

    def test_codes_mis_en_minuscules(self):
        self.ecrire('{"bannis": ["SLD", "Msh"], "terrains": "SOS"}')
        cfg = sc.load_config()
        self.assertEqual((cfg["bannis"], cfg["terrains"]), (["sld", "msh"], "sos"))

    def test_mauvais_types_ignores(self):
        self.ecrire('{"favoris": "sta", "terrains": 3, "terrains_bannis": "Tarnished Citadel"}')
        cfg = sc.load_config()
        self.assertEqual(cfg["favoris"], sc.DEFAULTS["favoris"])
        self.assertNotIn("terrains_bannis", cfg)

    def test_terrains_bannis_gardent_leur_casse_et_survivent_a_une_sauvegarde(self):
        self.ecrire('{"terrains_bannis": ["Tarnished Citadel"]}')
        sc.save_config(sc.set_state(sc.load_config(), "sld", "banni"))
        self.assertEqual(json.loads(sc.CONFIG_FILE.read_text())["terrains_bannis"], ["Tarnished Citadel"])

    def test_defauts_non_modifies_par_les_appelants(self):
        sc.load_config()["favoris"].append("zzz")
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


class Reinitialisation(AvecFichierTemporaire):
    def test_reset_garde_les_terrains_bannis(self):
        self.ecrire('{"bannis": ["sld"], "terrains_bannis": ["Tarnished Citadel"]}')
        sc.main(["reset"])
        d = json.loads(sc.CONFIG_FILE.read_text())
        self.assertEqual((d["bannis"], d["terrains_bannis"]), ([], ["Tarnished Citadel"]))


class ImpressionsEtJetonsChoisis(AvecFichierTemporaire):
    def test_impression_choisie_enregistree_et_relue(self):
        sc.save_config(sc.set_print(sc.load_config(), "Sol Ring", "TRC", 499))
        self.assertEqual(sc.load_config()["impressions"], {"sol ring": ["trc", "499"]})

    def test_jeton_force_puis_libere(self):
        cfg = sc.set_token(sc.load_config(), "oid-1", "TPIP", "19", "Treasure")
        sc.save_config(cfg)
        self.assertEqual(sc.load_config()["jetons"], {"oid-1": ["tpip", "19", "Treasure"]})
        sc.save_config(sc.set_token(sc.load_config(), "oid-1"))
        self.assertEqual(sc.load_config()["jetons"], {})

    def test_entrees_mal_formees_ignorees(self):
        self.ecrire('{"impressions": {"a": ["x"], "b": ["sld", 1]}, "jetons": {"k": ["t", "1"]}}')
        cfg = sc.load_config()
        self.assertEqual((cfg["impressions"], cfg["jetons"]), ({"b": ["sld", "1"]}, {}))

    def test_reinitialiser_garde_les_choix(self):
        sc.save_config(sc.set_token(sc.set_print(sc.load_config(), "Sol Ring", "trc", "499"), "k", "t", "1", "T"))
        sc.main(["reinitialiser"])
        cfg = sc.load_config()
        self.assertEqual((cfg["impressions"], cfg["jetons"]), ({"sol ring": ["trc", "499"]}, {"k": ["t", "1", "T"]}))


class SuggestionsBannies(AvecFichierTemporaire):
    """« b » dans l'écran d'équilibrage : carte bannie des suggestions, pour ce deck seulement."""

    def test_suggestion_bannie_par_deck_sans_doublon(self):
        sc.ban_suggestion("Karador", "Sol Ring")
        sc.ban_suggestion("Karador", "sol ring")
        sc.ban_suggestion("Goby", "Divination")
        self.assertEqual(sc.load_config()["suggestions_bannies"], {"Karador": ["Sol Ring"], "Goby": ["Divination"]})

    def test_reinitialiser_garde_les_suggestions_bannies(self):
        sc.ban_suggestion("Goby", "Divination")
        sc.main(["reinitialiser"])
        self.assertEqual(sc.load_config()["suggestions_bannies"], {"Goby": ["Divination"]})

    def test_ancien_format_liste(self):
        self.ecrire('{"suggestions_bannies": []}')                 # vide : ignoré
        self.assertEqual(sc.load_config()["suggestions_bannies"], {})
        self.ecrire('{"suggestions_bannies": ["Sol Ring"]}')       # des noms : à qui ? arrêt
        with self.assertRaises(SystemExit) as e:
            sc.load_config()
        self.assertIn("par deck", str(e.exception))

    def test_coeur_par_deck_sans_doublon(self):
        sc.mark_core("Karador", "Sol Ring")
        sc.mark_core("Karador", "sol ring")
        sc.mark_core("Goby", "Divination")
        self.assertEqual(sc.load_config()["coeur"], {"Karador": ["Sol Ring"], "Goby": ["Divination"]})

    def test_reinitialiser_garde_le_coeur(self):
        sc.mark_core("Karador", "Sol Ring")
        sc.main(["reinitialiser"])
        self.assertEqual(sc.load_config()["coeur"], {"Karador": ["Sol Ring"]})

    def test_terrains_retires_par_deck_et_terrain_banni_sans_doublon(self):
        sc.retire_land("Goby", "Urborg, Tomb of Yawgmoth")
        sc.retire_land("Goby", "urborg, tomb of yawgmoth")
        sc.ban_land("Tarnished Citadel")
        sc.ban_land("tarnished citadel")
        cfg = sc.load_config()
        self.assertEqual((cfg["terrains_retires"], cfg["terrains_bannis"]),
                         ({"Goby": ["Urborg, Tomb of Yawgmoth"]}, ["Tarnished Citadel"]))
        sc.exclude_land("Goby", "Command Beacon")
        sc.exclude_land("Goby", "command beacon")
        sc.main(["reinitialiser"])
        cfg = sc.load_config()
        self.assertEqual((cfg["terrains_retires"], cfg["terrains_exclus"]),
                         ({"Goby": ["Urborg, Tomb of Yawgmoth"]}, {"Goby": ["Command Beacon"]}))

    def test_json_invalide_arrete_sans_reecrire(self):
        self.ecrire("{pas du json")
        with self.assertRaises(SystemExit):
            sc.ban_suggestion("Karador", "Sol Ring")
        self.assertEqual(sc.CONFIG_FILE.read_text(encoding="utf-8"), "{pas du json")


if __name__ == "__main__":
    unittest.main()


class Commandants(AvecFichierTemporaire):
    """config/commandants.json : impression du commandant, hors de decklist/."""

    def setUp(self):
        super().setUp()
        self._vrai_cmd = sc.COMMANDERS_FILE
        sc.COMMANDERS_FILE = Path(self._dossier.name) / "commandants.json"

    def tearDown(self):
        sc.COMMANDERS_FILE = self._vrai_cmd
        super().tearDown()

    def test_ecrit_puis_relu_sans_toucher_aux_autres_decks(self):
        sc.set_commander("A", "Arzakon", "mbc", "33")
        sc.set_commander("K", "Karador, Ghost Chieftain", None, None)
        sc.set_commander("A", "Arzakon", "pmbc", "1")
        self.assertEqual(sc.load_commanders(), {"A": ["Arzakon", "PMBC", "1"],
                                                "K": ["Karador, Ghost Chieftain", "", ""]})

    def test_image_ignoree_a_la_lecture_et_gardee_a_l_ecriture(self):
        sc.COMMANDERS_FILE.write_text(json.dumps({"C": ["Chat", "", "", "custom/Chat.png"]}), encoding="utf-8")
        self.assertEqual(sc.load_commanders(), {"C": ["Chat", "", ""]})
        sc.set_commander("C", "Chat", "mbc", "1")
        self.assertEqual(json.loads(sc.COMMANDERS_FILE.read_text(encoding="utf-8"))["C"],
                         ["Chat", "MBC", "1", "custom/Chat.png"])
        self.assertEqual(sc.commander_image("C"), sc.ROOT / "custom/Chat.png")
        self.assertIsNone(sc.commander_image("absent"))

    def test_json_invalide_arrete_sans_ecraser(self):
        sc.COMMANDERS_FILE.write_text("{oups", encoding="utf-8")
        with self.assertRaises(SystemExit):
            sc.set_commander("A", "Arzakon", "mbc", "33")
        self.assertEqual(sc.COMMANDERS_FILE.read_text(encoding="utf-8"), "{oups")
