"""Choix de cartes (config/choix_cartes.json) : bannis, exclus, cœur, planchers... et migration depuis
sets_config.json. Travaille sur un dossier temporaire : ta vraie configuration n'est jamais écrite."""

import json
import tempfile
import unittest
from pathlib import Path

import aide  # noqa: F401

import sets_config as sc
from controleurs import config as cf
from controleurs import outils


class AvecDossierTemporaire(unittest.TestCase):
    def setUp(self):
        self._dossier = tempfile.TemporaryDirectory()
        self._vrai = cf.CONFIG_FILE
        cf.CONFIG_FILE = Path(self._dossier.name) / "sets_config.json"  # choix_cartes.json le suit

    def tearDown(self):
        cf.CONFIG_FILE = self._vrai
        self._dossier.cleanup()

    def ecrire(self, fichier, donnees):
        (Path(self._dossier.name) / fichier).write_text(
            donnees if isinstance(donnees, str) else json.dumps(donnees), encoding="utf-8"
        )

    def lire(self, fichier):
        return json.loads((Path(self._dossier.name) / fichier).read_text(encoding="utf-8"))


class Choix(AvecDossierTemporaire):
    def test_fichier_a_cote_de_sets_config(self):
        self.assertEqual(cf.choix_file(), Path(self._dossier.name) / "choix_cartes.json")

    def test_fichier_absent_listes_vides(self):
        c = cf.load_choix()
        self.assertEqual((c["terrains_bannis"], c["coeur"], c["planchers"]), ([], {}, {}))

    def test_par_deck_sans_doublon(self):
        cf.ban_suggestion("Karador", "Sol Ring")
        cf.ban_suggestion("Karador", "sol ring")
        cf.ban_suggestion("Goby", "Divination")
        cf.mark_core("Karador", "Sol Ring")
        cf.mark_core("Karador", "sol ring")
        cf.retire_land("Goby", "Urborg, Tomb of Yawgmoth")
        cf.exclude_land("Goby", "Command Beacon")
        cf.unlock_land("Ayula", "Evendo, Waking Haven")
        cf.set_floor("Ayula", "Forest", 20)
        c = cf.load_choix()
        self.assertEqual(c["suggestions_bannies"], {"Karador": ["Sol Ring"], "Goby": ["Divination"]})
        self.assertEqual(c["coeur"], {"Karador": ["Sol Ring"]})
        self.assertEqual(
            (c["terrains_retires"], c["terrains_exclus"]),
            ({"Goby": ["Urborg, Tomb of Yawgmoth"]}, {"Goby": ["Command Beacon"]}),
        )
        self.assertEqual(
            (c["terrains_deverrouilles"], c["planchers"]),
            ({"Ayula": ["Evendo, Waking Haven"]}, {"Ayula": {"Forest": 20}}),
        )
        cf.unmark_core("Karador", "SOL RING")
        self.assertEqual(cf.load_choix()["coeur"], {"Karador": []})

    def test_tous_les_decks_sans_doublon_casse_gardee(self):
        cf.ban_land("Tarnished Citadel")
        cf.ban_land("tarnished citadel")
        cf.ban_suggestion_all("Sol Ring")
        c = cf.load_choix()
        self.assertEqual(
            (c["terrains_bannis"], c["suggestions_bannies_partout"]), (["Tarnished Citadel"], ["Sol Ring"])
        )

    def test_ancien_format_liste(self):
        self.ecrire("choix_cartes.json", {"suggestions_bannies": []})  # vide : ignoré
        self.assertEqual(cf.load_choix()["suggestions_bannies"], {})
        self.ecrire("choix_cartes.json", {"suggestions_bannies": ["Sol Ring"]})  # des noms : à qui ? arrêt
        with self.assertRaises(SystemExit) as e:
            cf.load_choix()
        self.assertIn("par deck", str(e.exception))

    def test_mauvais_types_arretent_sans_reecrire(self):
        for data, cle in (
            ({"coeur": {"Deck": "Sol Ring"}}, "Deck"),
            ({"terrains_bannis": "Bog"}, "terrains_bannis"),
            ({"planchers": {"Deck": {"Forest": "2"}}}, "Deck"),
            ({"terrains_exclus": []}, "terrains_exclus"),
            ({"planchers": {"Deck": {"Forest": True}}}, "Deck"),
        ):
            with self.subTest(data):
                self.ecrire("choix_cartes.json", data)
                avant = (Path(self._dossier.name) / "choix_cartes.json").read_text(encoding="utf-8")
                with self.assertRaises(SystemExit) as e:
                    cf.ban_land("Sol Ring")
                self.assertIn(cle, str(e.exception))
                self.assertEqual((Path(self._dossier.name) / "choix_cartes.json").read_text(encoding="utf-8"), avant)

    def test_cle_inconnue_gardee_a_la_sauvegarde(self):
        self.ecrire("choix_cartes.json", {"terrains_bannis": [], "mes_notes": ["à garder"]})
        cf.ban_land("Bojuka Bog")
        self.assertEqual(
            self.lire("choix_cartes.json"),
            {**cf.load_choix(), "mes_notes": ["à garder"], "terrains_bannis": ["Bojuka Bog"]},
        )

    def test_json_invalide_arrete_sans_reecrire(self):
        self.ecrire("choix_cartes.json", "{pas du json")
        with self.assertRaises(SystemExit):
            cf.ban_land("Sol Ring")
        self.assertEqual((Path(self._dossier.name) / "choix_cartes.json").read_text(encoding="utf-8"), "{pas du json")


class Migration(AvecDossierTemporaire):
    """Choix rangés autrefois dans sets_config.json : déplacés une fois dans choix_cartes.json."""

    def test_choix_deplaces_impressions_gardees(self):
        self.ecrire(
            "sets_config.json",
            {
                "favoris": ["sta"],
                "terrains_bannis": ["Tarnished Citadel"],
                "coeur": {"Goby": ["Divination"]},
                "planchers": {"Ayula": {"Forest": 20}},
            },
        )
        c = cf.load_choix()
        self.assertEqual(
            (c["terrains_bannis"], c["coeur"], c["planchers"]),
            (["Tarnished Citadel"], {"Goby": ["Divination"]}, {"Ayula": {"Forest": 20}}),
        )
        self.assertEqual(self.lire("sets_config.json"), {"favoris": ["sta"]})

    def test_sauvegarde_des_sets_ne_perd_pas_les_choix(self):
        # sets_config lu avant toute lecture des choix : la migration passe d'abord, rien n'est effacé
        self.ecrire("sets_config.json", {"terrains_bannis": ["Tarnished Citadel"]})
        cf.save_config(sc.set_state(cf.load_config(), "sld", "banni"))
        self.assertEqual(cf.load_choix()["terrains_bannis"], ["Tarnished Citadel"])
        self.assertNotIn("terrains_bannis", self.lire("sets_config.json"))

    def test_les_deux_fichiers_ont_des_choix_arret(self):
        self.ecrire("sets_config.json", {"terrains_bannis": ["A"]})
        self.ecrire("choix_cartes.json", {"terrains_bannis": ["B"]})
        with self.assertRaises(SystemExit) as e:
            cf.load_choix()
        self.assertIn("terrains_bannis", str(e.exception))
        self.assertEqual(self.lire("sets_config.json"), {"terrains_bannis": ["A"]})  # rien touché

    def test_reset_des_sets_ne_touche_pas_aux_choix(self):
        cf.ban_land("Tarnished Citadel")
        outils.sets(["reset"])
        self.assertEqual(cf.load_choix()["terrains_bannis"], ["Tarnished Citadel"])


if __name__ == "__main__":
    unittest.main()
