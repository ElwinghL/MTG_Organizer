"""Vue texte du rapport de manabase (vues/texte.py) : branches que les decks réels ne déclenchent pas
(médaillons, verdict sans symbole, places restées libres) et lignes réservées à la console ou au fichier."""
import unittest

import aide  # noqa: F401
import manabase as mb
import vues.texte as vt


def rapport(**k):
    r = {"deck": "Deck", "identite": ["Blanc"], "commandant_option": None,
         "vue": {"cartes": 99, "terrains": 36, "basiques": 10, "cailloux": 2, "leyline": 0,
                 "medaillons": ["Pearl Medallion"], "medaillons_qte": 1, "mv_moyenne": 3.0, "ramp": 8,
                 "terrains_conseilles": 36},
         "couleurs": [{"nom": "Blanc", "symboles": 0, "ideal": 0, "cible": 0, "sources": 12.0, "ratio": 99,
                       "verdict": mb.color_verdict(99, 0)}],
         "synergies": {"familles": [], "effets": [], "mots_cles": []}, "retires": [], "remplacables": [],
         "exclus": [{"raison": "hors identité", "terrains": 7}], "verrouilles": [],
         "echanges": {"score_avant": 0.5, "score_apres": 0.5, "multicolores": [0, 0], "familles": [],
                      "fetch_pv": None, "retraits": [], "ajouts": []},
         "avant_apres": [], "basiques_finaux": None, "simulation": None,
         "taille": {"cartes": 97, "cible": 99, "en_trop": 0, "retires": 0, "basiques_baisses": [], "manquantes": 2,
                    "ajoutes": 0, "terrains_conseilles": 36, "marge": 3, "plafond": 39},
         "utilitaires": {"places": 2, "ajouts": [{"nom": "Mind Stone", "mv": 2, "desc": "caillou"}]}}
    r.update(k)
    return r


class VueTexte(unittest.TestCase):
    def setUp(self):
        self.lignes = vt.manabase_lignes(rapport())
        self.fichier = [s for s, _, ou in self.lignes if ou != "console"]
        self.console = [s for s, _, ou in self.lignes if ou != "fichier"]

    def test_medaillons(self):
        self.assertIn("Utilitaires de mana : 2 cailloux / créatures, médaillons ×1 (Pearl Medallion)", self.fichier)

    def test_couleur_sans_symbole(self):
        ligne = next(x for x in self.lignes if x[0].startswith("Blanc"))
        self.assertEqual(ligne, ("Blanc           0      0       0     12.0  99.00  aucun symbole, sources inutiles ?",
                                 "33", "tout"))

    def test_places_restees_libres(self):
        self.assertIn("  1 place(s) restent libres : aucun autre utilitaire pertinent.", self.fichier)

    def test_detail_des_exclusions_dans_le_fichier_seulement(self):
        detail = "    7 terrain(s) jamais proposé(s) : hors identité"
        resume = "  7 terrain(s) jamais proposé(s) (détail par raison dans le rapport)."
        self.assertEqual((detail in self.fichier, detail in self.console), (True, False))
        self.assertEqual((resume in self.fichier, resume in self.console), (False, True))

    def test_aucun_echange_en_console_seulement(self):
        self.assertIn("Aucun échange : la mana base est déjà cohérente.", self.console)
        self.assertNotIn("Aucun échange : la mana base est déjà cohérente.", self.fichier)


class Simulation(unittest.TestCase):
    def test_ecart_arrondi_a_zero_ni_rouge_ni_negatif(self):
        # 97.1 % -> 97.08 % : affiché +0.0 pt, donc pas une baisse (vert)
        sim = {"parties": 10, "lignes": [{"metrique": "Commandant jouable au tour 3", "avant": 0.971, "apres": 0.9708,
                                         "plus_haut_mieux": True, "type": "pct"},
                                        {"metrique": "Mana disponible au tour 4 (moyenne)", "avant": 3.52,
                                         "apres": 3.511, "plus_haut_mieux": True, "type": "num"}]}
        lignes = vt.manabase_lignes(rapport(simulation=sim))
        ligne = next(x for x in lignes if x[0].startswith("Commandant"))
        self.assertEqual((ligne[0].split()[-2:], ligne[1]), (["+0.0", "pt"], "32"))
        ligne = next(x for x in lignes if x[0].startswith("Mana disponible"))
        self.assertEqual((ligne[0].split()[-1], ligne[1]), ("-0.01", "31"))


class Empreinte(unittest.TestCase):
    def test_memes_options_dans_un_autre_ordre(self):
        self.assertEqual(mb.options_hash({"taille": 99, "mot_cle": ["a"]}),
                         mb.options_hash({"mot_cle": ["a"], "taille": 99}))
        self.assertNotEqual(mb.options_hash({"taille": 99}), mb.options_hash({"taille": 100}))


if __name__ == "__main__":
    unittest.main()
