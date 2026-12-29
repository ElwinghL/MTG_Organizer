"""Commentaires par carte et par deck : modèle pur, puis lecture et écriture de config/commentaires.json (dossier
temporaire : ta vraie configuration n'est jamais écrite)."""

import json
import unittest
from pathlib import Path

import aide
from test_choix_cartes import AvecDossierTemporaire

import commentaires as cm
from controleurs import config as cf

DATA = {
    "karador": {"Sol Ring": ["Toujours en main de départ"], "Spore Frog": ["Combo avec Karador", "Brouillard"]},
    "ayula": {"Sol Ring": ["Rapide"]},
}


class Validation(unittest.TestCase):
    def test_structure_valide(self):
        cm.valider(DATA)
        cm.valider({})

    def test_structures_invalides(self):
        for data in (
            [],
            {"karador": []},
            {"karador": {"Sol Ring": "texte"}},
            {"karador": {"Sol Ring": [""]}},
            {"karador": {"Sol Ring": [3]}},
            {"karador": {"Sol Ring": ["a"], "sol ring": ["b"]}},
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                cm.valider(data)


class Lecture(unittest.TestCase):
    def test_commentaires_d_une_carte_sans_casse(self):
        self.assertEqual(cm.de_la_carte(DATA, "karador", "spore frog"), ["Combo avec Karador", "Brouillard"])
        self.assertEqual(cm.de_la_carte(DATA, "karador", "Forest"), [])
        self.assertEqual(cm.de_la_carte(DATA, "inconnu", "Sol Ring"), [])

    def test_par_deck_pour_la_note_de_carte(self):
        self.assertEqual(
            cm.par_deck(DATA, "Sol Ring"), {"ayula": ["Rapide"], "karador": ["Toujours en main de départ"]}
        )

    def test_carte_sortie_du_deck_signalee(self):
        self.assertEqual(cm.hors_du_deck(DATA, "karador", ["sol ring", "Forest"]), ["Spore Frog"])


class Modification(unittest.TestCase):
    def test_ajout_sans_modifier_l_entree(self):
        out = cm.ajouter(DATA, "karador", "sol ring", "  Premier tour  ")
        self.assertEqual(out["karador"]["Sol Ring"], ["Toujours en main de départ", "Premier tour"])
        self.assertEqual(DATA["karador"]["Sol Ring"], ["Toujours en main de départ"])
        cm.valider(out)

    def test_ajout_nouveau_deck_et_doublon(self):
        out = cm.ajouter({}, "winota", "Path to Exile", "Garder")
        self.assertEqual(cm.ajouter(out, "winota", "Path to Exile", "Garder"), out)
        with self.assertRaises(ValueError):
            cm.ajouter(out, "winota", "Path to Exile", "   ")
        with self.assertRaisesRegex(ValueError, "trop long"):
            cm.ajouter(out, "winota", "Path to Exile", "x" * (cm.LONGUEUR_MAX + 1))

    def test_retrait_vide_carte_puis_deck(self):
        out = cm.retirer(DATA, "ayula", "Sol Ring", "Rapide")
        self.assertNotIn("ayula", out)
        self.assertEqual(
            list(cm.retirer({**DATA, "winota": {"X": ["a"]}}, "karador", "Sol Ring", "Toujours en main de départ")),
            ["karador", "ayula", "winota"],
        )
        out = cm.retirer(DATA, "karador", "Spore Frog", " Brouillard ")
        self.assertEqual(out["karador"]["Spore Frog"], ["Combo avec Karador"])
        self.assertIn("Brouillard", DATA["karador"]["Spore Frog"])
        with self.assertRaises(ValueError):
            cm.retirer(DATA, "karador", "Sol Ring", "absent")


class Fichier(AvecDossierTemporaire):
    def test_absent_vide_puis_aller_retour(self):
        self.assertEqual(cf.load_commentaires(), {})
        cf.commenter("winota", "Path to Exile", "Garder")
        self.assertEqual(self.lire("commentaires.json"), {"winota": {"Path to Exile": ["Garder"]}})
        self.assertEqual(cf.commenter("winota", "path to exile", "Garder", retirer=True), {})
        self.assertEqual(self.lire("commentaires.json"), {})

    def test_modification_a_la_main_gardee(self):
        self.ecrire("commentaires.json", DATA)
        cf.commenter("winota", "Path to Exile", "Garder")
        self.assertEqual(self.lire("commentaires.json"), {**DATA, "winota": {"Path to Exile": ["Garder"]}})

    def test_invalide_arrete_sans_reecrire(self):
        for contenu in ("{pas du json", json.dumps({"karador": {"Sol Ring": "pas une liste"}})):
            self.ecrire("commentaires.json", contenu)
            with self.assertRaises(SystemExit) as e:
                cf.commenter("karador", "Sol Ring", "x")
            self.assertIn("commentaires.json invalide", str(e.exception))
            self.assertEqual((Path(self._dossier.name) / "commentaires.json").read_text(encoding="utf-8"), contenu)


if __name__ == "__main__":
    unittest.main()
