"""Commandant écrit dans la liste (dernier bloc), utilisé faute de --commander : exports Moxfield et autres."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from aide import carte
import manabase as mb
from controleurs import deck as ctrl

WINOTA = carte("Winota, Joiner of Forces", "Legendary Creature — Human Warrior", "", identity="RW")
ESIKA = carte("Esika's Chariot", "Legendary Artifact — Vehicle", "", identity="G")
TEFERI = carte("Teferi, Temporal Archmage", "Legendary Planeswalker — Teferi",
               "Teferi, Temporal Archmage can be your commander.", identity="U")
OURS = carte("Ours", "Creature — Bear", "", identity="G")
CARDS = {c["name"].lower(): c for c in (WINOTA, ESIKA, TEFERI, OURS)}


def detecte(texte):
    return mb.commander_in_list(mb.parse_lines(texte), CARDS, {})


class CommandantDansLaListe(unittest.TestCase):
    def test_dernier_bloc_meme_apres_sideboard(self):
        # export de la liste Winota : le commandant suit le bloc SIDEBOARD:
        self.assertEqual(detecte("1 Ours\n\nSIDEBOARD:\n1 Ours\n\n1 Winota, Joiner of Forces\n"),
                         "Winota, Joiner of Forces")
        self.assertEqual(detecte("1 Ours\n\n1 Teferi, Temporal Archmage"), "Teferi, Temporal Archmage")

    def test_pas_de_bloc_commandant(self):
        for texte in ("1 Ours\n1 Winota, Joiner of Forces\n",          # un seul bloc : rien à déduire
                      "1 Winota, Joiner of Forces\n\n1 Ours\n",         # dernier bloc : pas un commandant
                      "1 Ours\n\n1 Esika's Chariot\n",                 # légendaire, mais pas une créature
                      "1 Ours\n\n2 Winota, Joiner of Forces\n",        # deux exemplaires
                      "1 Ours\n\n1 Winota, Joiner of Forces\n1 Ours\n",  # bloc de deux cartes (partenaires : à part)
                      ""):
            with self.subTest(texte=texte):
                self.assertIsNone(detecte(texte))

    def test_controleur_annonce_la_deduction(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "deck.txt"
            f.write_text("1 Ours\n\n1 Winota, Joiner of Forces\n", encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(ctrl.commander_from_list(f, CARDS, {}), "Winota, Joiner of Forces")
        self.assertIn("Commandant lu dans la liste : Winota, Joiner of Forces", out.getvalue())


if __name__ == "__main__":
    unittest.main()
