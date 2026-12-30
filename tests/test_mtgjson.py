"""Complément MTGJSON : saltiness, decks officiels et noms français, rangés sous le nom Scryfall et ajoutés à
l'oracle."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import aide

import mtgjson as mj
import vault_obsidian as vo
from controleurs import donnees
from vues.texte import fonctions

ATOMIC = {
    "Stasis": [{"edhrecSaltiness": 3.05}],
    "Fire // Ice": [{"edhrecSaltiness": 0.2}, {"edhrecSaltiness": 0.2}],
    "Carte Neuve": [{}],  # saltiness inconnue
}
DECKS = [
    (
        {"name": "Deck B", "code": "BBB", "releaseDate": "2023-01-01"},
        {"commander": [{"name": "Stasis"}], "mainBoard": [{"name": "Sol Ring"}], "sideBoard": [{"name": "Hors"}]},
    ),
    (
        {"name": "Deck A", "code": "AAA", "releaseDate": "2020-05-01"},
        {"commander": [], "mainBoard": [{"name": "Sol Ring"}, {"name": "Sol Ring"}]},
    ),
]


class Complement(unittest.TestCase):
    def test_saltiness_et_decks(self):
        out = mj.build_complement(ATOMIC, DECKS)
        self.assertEqual(out["stasis"], {"salt": 3.05, "decks": [["Deck B", "BBB", "2023-01-01"]]})
        self.assertEqual(out["fire // ice"], {"salt": 0.2})
        self.assertNotIn("carte neuve", out)
        self.assertEqual(out["sol ring"]["decks"], [["Deck A", "AAA", "2020-05-01"], ["Deck B", "BBB", "2023-01-01"]])
        self.assertNotIn("hors", out)  # réserve : pas dans le deck

    def test_ajout_a_l_oracle(self):
        oracle = {
            "stasis": {"name": "Stasis"},
            "sol ring": {"name": "Sol Ring"},
            "bruna, the fading light": {"name": "Bruna, the Fading Light"},
        }
        atomic = dict(ATOMIC, **{"Bruna, the Fading Light // Brisela, Voice of Nightmares": [{"edhrecSaltiness": 0.5}]})
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "c.json"
            f.write_text(json.dumps({"version": "x", "cartes": mj.build_complement(atomic, DECKS)}))
            garde, donnees.COMPLEMENT_FILE = donnees.COMPLEMENT_FILE, f
            try:
                mj.merge(oracle, donnees.load_complement())
                f.write_text(json.dumps({"cartes": {}}))
                with self.assertRaises(SystemExit):  # fichier abîmé : arrêt, pas de valeurs vides
                    donnees.load_complement()
            finally:
                donnees.COMPLEMENT_FILE = garde
        self.assertEqual(oracle["stasis"]["salt"], 3.05)
        self.assertEqual(oracle["bruna, the fading light"]["salt"], 0.5)  # meld : nom MTGJSON à deux faces
        self.assertNotIn("salt", oracle["sol ring"])
        self.assertEqual(len(oracle["sol ring"]["decks_officiels"]), 2)


def fr(nom, type_fr=""):
    return {"foreignData": [{"language": "German", "name": "x"}, {"language": "French", "name": nom, "type": type_fr}]}


FR = {
    "Sol Ring": [{"type": "Artifact", **fr("Anneau solaire", "Artefact")}],
    "Ayula, Queen Among Bears": [
        {"type": "Legendary Creature — Bear", **fr("Ayula, reine parmi les ours", "Créature légendaire : ours")}
    ],
    "Delver of Secrets // Insectile Aberration": [
        {
            "type": "Creature — Human Wizard",
            **fr("Sondeur de secrets // Aberration insectoïde", "Créature : humain et sorcier"),
        },
        # tiret parasite ; une face sans le même nombre de sous-types est ignorée
        {"type": "Creature — Human Insect", **fr("Sondeur de secrets // Aberration insectoïde", "Créature : - humain")},
    ],
    "Stasis": [{"type": "Enchantment", "edhrecSaltiness": 3.05}],  # sans nom français
}


class NomsFrancais(unittest.TestCase):
    def test_construction(self):
        out = mj.build_complement(FR, [])
        self.assertEqual(out["sol ring"], {"fr": "Anneau solaire"})  # pas une créature : pas de sous-types
        self.assertEqual(out["ayula, queen among bears"]["types_fr"], [["ours", "Bear"]])
        self.assertEqual(
            out["delver of secrets // insectile aberration"]["types_fr"], [["humain", "Human"], ["sorcier", "Wizard"]]
        )
        self.assertEqual(out["stasis"], {"salt": 3.05})

    def oracle(self, *noms):
        return {n.lower(): {"name": n} for n in noms}

    def test_alias_sans_jamais_changer_ce_que_find_rendait(self):
        atomic = {
            **FR,
            "Dragon Whelp": [{"type": "Creature — Dragon", **fr("Dragonnet")}],
            # nom français identique au nom anglais d'une autre carte : jamais son alias
            "Fireball": [{"type": "Sorcery", **fr("Sol Ring")}],
            # nom français déjà alias d'une autre carte
            "Shock": [{"type": "Instant", **fr("Fangorn Forest")}],
            # deux cartes au même nom français : ambigu, aucun alias
            "Mana Leak": [{"type": "Instant", **fr("Fuite de mana")}],
            "Mana Leak Bis": [{"type": "Instant", **fr("Fuite de mana")}],
        }
        oracle = self.oracle(*atomic)
        alias = {"fangorn forest": "yavimaya, cradle of growth"}
        mj.merge(oracle, {"cartes": mj.build_complement(atomic, [])}, alias)
        find = lambda n: vo.lookup(oracle, alias, n)
        self.assertEqual(find("Anneau solaire")["name"], "Sol Ring")
        self.assertEqual(find("anneau SOLAIRE")["name"], "Sol Ring")
        self.assertEqual(find("Sondeur de secrets")["name"], "Delver of Secrets // Insectile Aberration")  # face avant
        self.assertEqual(find("Sol Ring")["name"], "Sol Ring")
        self.assertEqual(alias["fangorn forest"], "yavimaya, cradle of growth")
        self.assertNotIn("fuite de mana", alias)
        self.assertEqual(oracle["mana leak"]["nom_fr"], "Fuite de mana")  # le nom reste affichable
        self.assertEqual(oracle["ayula, queen among bears"]["types_fr"], [["ours", "Bear"]])

    def test_sans_alias_seulement_les_cartes(self):
        oracle = self.oracle("Sol Ring")
        mj.merge(oracle, {"cartes": mj.build_complement(FR, [])})
        self.assertEqual(oracle["sol ring"]["nom_fr"], "Anneau solaire")

    def test_table_des_types_a_la_majorite(self):
        cartes = [{"types_fr": [["elfe", "Elf"]]}] * 19 + [{"types_fr": [["elfe", "Barbarian"]]}]
        cartes += [{"types_fr": [["légende", "Noble"]]}, {"types_fr": [["légende", "Wizard"]]}, {"name": "x"}]
        self.assertEqual(mj.types_fr(dict(enumerate(cartes))), {"elfe": "Elf"})

    def test_ancien_format_reconstruit_meme_version(self):
        reponses = {
            "Meta.json": {"data": {"version": "v1"}},
            "AtomicCards.json.xz": {"data": FR},
            "DeckList.json": {"data": []},
        }
        with tempfile.TemporaryDirectory() as d, mock.patch.object(donnees, "COMPLEMENT_FILE", Path(d) / "c.json"):
            donnees.COMPLEMENT_FILE.write_text(json.dumps({"version": "v1", "cartes": {}}))
            with (
                mock.patch.object(donnees, "_mtgjson_get_json", side_effect=reponses.get),
                redirect_stdout(io.StringIO()),
            ):
                donnees.ensure_complement(refresh=True)
                data = donnees.load_complement()
                self.assertEqual((data["format"], data["cartes"]["sol ring"]["fr"]), (mj.FORMAT, "Anneau solaire"))
                donnees.COMPLEMENT_FILE.write_text(json.dumps({**data, "cartes": {}}))
                donnees.ensure_complement(refresh=True)  # même version, format à jour : rien de reconstruit
                self.assertEqual(donnees.load_complement()["cartes"], {})


class Affichage(unittest.TestCase):
    def test_sel_affiche_au_dela_du_seuil(self):
        p = {"cats": ["pioche"], "salt": 2.82}
        self.assertTrue(fonctions(p).endswith("sel 2.8"))
        self.assertNotIn("sel", fonctions(dict(p, salt=0.3)))
        self.assertNotIn("sel", fonctions({"cats": ["pioche"]}))


if __name__ == "__main__":
    unittest.main()
