"""Complément MTGJSON : saltiness et decks officiels, rangés sous le nom Scryfall et ajoutés à l'oracle."""
import json
import tempfile
import unittest
from pathlib import Path

import mtgjson as mj
from controleurs import donnees
from vues.texte import fonctions

ATOMIC = {"Stasis": [{"edhrecSaltiness": 3.05}],
          "Fire // Ice": [{"edhrecSaltiness": 0.2}, {"edhrecSaltiness": 0.2}],
          "Carte Neuve": [{}]                                       # saltiness inconnue
}
DECKS = [({"name": "Deck B", "code": "BBB", "releaseDate": "2023-01-01"},
          {"commander": [{"name": "Stasis"}], "mainBoard": [{"name": "Sol Ring"}], "sideBoard": [{"name": "Hors"}]}),
         ({"name": "Deck A", "code": "AAA", "releaseDate": "2020-05-01"},
          {"commander": [], "mainBoard": [{"name": "Sol Ring"}, {"name": "Sol Ring"}]})]


class Complement(unittest.TestCase):
    def test_saltiness_et_decks(self):
        out = mj.build_complement(ATOMIC, DECKS)
        self.assertEqual(out["stasis"], {"salt": 3.05, "decks": [["Deck B", "BBB", "2023-01-01"]]})
        self.assertEqual(out["fire // ice"], {"salt": 0.2})
        self.assertNotIn("carte neuve", out)
        self.assertEqual(out["sol ring"]["decks"], [["Deck A", "AAA", "2020-05-01"], ["Deck B", "BBB", "2023-01-01"]])
        self.assertNotIn("hors", out)                              # réserve : pas dans le deck

    def test_ajout_a_l_oracle(self):
        oracle = {"stasis": {"name": "Stasis"}, "sol ring": {"name": "Sol Ring"},
                  "bruna, the fading light": {"name": "Bruna, the Fading Light"}}
        atomic = dict(ATOMIC, **{"Bruna, the Fading Light // Brisela, Voice of Nightmares": [{"edhrecSaltiness": 0.5}]})
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "c.json"
            f.write_text(json.dumps({"version": "x", "cartes": mj.build_complement(atomic, DECKS)}))
            garde, donnees.COMPLEMENT_FILE = donnees.COMPLEMENT_FILE, f
            try:
                mj.merge(oracle, donnees.load_complement())
                f.write_text(json.dumps({"cartes": {}}))
                with self.assertRaises(SystemExit):                # fichier abîmé : arrêt, pas de valeurs vides
                    donnees.load_complement()
            finally:
                donnees.COMPLEMENT_FILE = garde
        self.assertEqual(oracle["stasis"]["salt"], 3.05)
        self.assertEqual(oracle["bruna, the fading light"]["salt"], 0.5)        # meld : nom MTGJSON à deux faces
        self.assertNotIn("salt", oracle["sol ring"])
        self.assertEqual(len(oracle["sol ring"]["decks_officiels"]), 2)


class Affichage(unittest.TestCase):
    def test_sel_affiche_au_dela_du_seuil(self):
        p = {"cats": ["pioche"], "salt": 2.82}
        self.assertTrue(fonctions(p).endswith("sel 2.8"))
        self.assertNotIn("sel", fonctions(dict(p, salt=0.3)))
        self.assertNotIn("sel", fonctions({"cats": ["pioche"]}))


if __name__ == "__main__":
    unittest.main()
