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


if __name__ == "__main__":
    unittest.main()
