"""Commentaires par carte et par deck (modèle pur, sans fichier)."""

import unittest

import aide  # noqa: F401

import commentaires as cm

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


if __name__ == "__main__":
    unittest.main()
