"""Préférences ordonnées : options « a>b>c » (ordre.py), ancien nom --favoriser-type, complétion terminée par
Espace, bonus de --mot-cle par position dans la manabase."""

import io
import unittest
from contextlib import redirect_stderr

from aide import AVEC_PT, carte

import atelier as at
import equilibrage as eq
import manabase as mb
from controleurs import deck as ctrl


class Options(unittest.TestCase):
    def test_chaine_et_repetition_dans_l_ordre(self):
        a = eq.parser().parse_args(["D", "--type", "Instant>sorcery", "--type", "creature>instant"])
        self.assertEqual(a.favoriser_type, ["instant", "sorcery", "creature"])  # minuscules, sans doublon
        a = eq.parser().parse_args(["D", "--mot-cle", "token>graveyard", "--mot-cle", "devotion"])
        self.assertEqual(a.mot_cle, ["token", "graveyard", "devotion"])

    def test_ancien_nom_meme_liste(self):
        # historique et options mémorisées de l'ancien menu : --favoriser-type reste lu
        a = ctrl.chaine_parser().parse_args(["D", "--favoriser-type", "instant", "--type", "artifact"])
        self.assertEqual(a.favoriser_type, ["instant", "artifact"])
        self.assertEqual(eq.parser().parse_args(["D"]).favoriser_type, [])

    def test_type_inconnu_arrete(self):
        err = io.StringIO()
        with redirect_stderr(err), self.assertRaises(SystemExit):
            eq.parser().parse_args(["D", "--type", "instant>sortilege"])
        self.assertIn("sortilege inconnu", err.getvalue())

    def test_manabase_lit_l_ordre(self):
        self.assertEqual(mb.parser().parse_args(["D", "--mot-cle", "a>b"]).mot_cle, ["a", "b"])


class FinDeListe(unittest.TestCase):
    def test_espace_ferme_la_liste(self):
        self.assertEqual(at.fin_de_liste('--gate --type "instant>sorcery>'), '--gate --type "instant>sorcery" ')
        self.assertIsNone(at.fin_de_liste('--type "instant'))  # valeur en cours : Espace normal
        self.assertIsNone(at.fin_de_liste('--tribal "Elf>'))  # option non ordonnée

    @AVEC_PT
    def test_espace_dans_le_champ(self):
        from prompt_toolkit.buffer import Buffer
        from prompt_toolkit.document import Document

        from vues.atelier import espace

        buf = Buffer(document=Document('--type "instant> --gate', cursor_position=len('--type "instant>')))
        espace(buf)
        self.assertEqual((buf.text, buf.cursor_position), ('--type "instant"  --gate', len('--type "instant" ')))
        buf = Buffer(document=Document("--gate"))
        espace(buf)
        self.assertEqual(buf.text, "--gate ")


class BonusDesMotsCles(unittest.TestCase):
    SYN = {"fam": {}, "landfall": None, "lifeloss": None, "lifegain": None}
    JETONS = carte("Jetons", "Land", "{T}: Add {C}.\n{5}, {T}: Create a 1/1 token.")
    CIMETIERE = carte("Cimetiere", "Land", "{T}: Add {C}.\n{T}: Exile target card from a graveyard.")

    def setUp(self):
        self.sauve = list(mb.KEYWORDS), list(mb.TRIBAL), set(mb.IDENTITY)
        mb.TRIBAL[:] = []
        mb.IDENTITY.clear()
        mb.IDENTITY.add("G")

    def tearDown(self):
        mb.KEYWORDS[:], mb.TRIBAL[:] = self.sauve[0], self.sauve[1]
        mb.IDENTITY.clear()
        mb.IDENTITY.update(self.sauve[2])

    def test_premier_mot_bonus_entier_dernier_un_n_ieme(self):
        mb.KEYWORDS[:] = ["token", "graveyard"]
        self.assertAlmostEqual(mb.land_bonus(self.JETONS, self.SYN), mb.KEYWORD_BONUS)
        self.assertAlmostEqual(mb.land_bonus(self.CIMETIERE, self.SYN), mb.KEYWORD_BONUS / 2)
        mb.KEYWORDS[:] = ["graveyard", "token"]
        self.assertAlmostEqual(mb.land_bonus(self.JETONS, self.SYN), mb.KEYWORD_BONUS / 2)


if __name__ == "__main__":
    unittest.main()
