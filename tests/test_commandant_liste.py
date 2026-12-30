"""Commandant écrit dans la liste (dernier bloc), utilisé faute de --commander : exports Moxfield et autres."""

import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

from aide import carte

import manabase as mb
import regles_speciales as rs
from controleurs import deck as ctrl

WINOTA = carte("Winota, Joiner of Forces", "Legendary Creature — Human Warrior", "", identity="RW")
ESIKA = carte("Esika's Chariot", "Legendary Artifact — Vehicle", "", identity="G")
TEFERI = carte(
    "Teferi, Temporal Archmage",
    "Legendary Planeswalker — Teferi",
    "Teferi, Temporal Archmage can be your commander.",
    identity="U",
)
OURS = carte("Ours", "Creature — Bear", "", identity="G")
# Partenaires fabriqués : seul le texte de capacité compte pour le couple
THRASIOS = carte("Thrasios", "Legendary Creature — Merfolk", "Partner (You can have two commanders.)", identity="GU")
TYMNA = carte("Tymna", "Legendary Creature — Human Cleric", "Partner (You can have two commanders.)", identity="WB")
SURVIVANT = carte("Survivant", "Legendary Creature — Human", "Partner—Survivors (reminder)", identity="R")
CHEF = carte("Chef", "Legendary Creature — Elf", "Choose a Background (reminder)", identity="G")
PASSE = carte("Passé", "Legendary Enchantment — Background", "Commander creatures you own have menace.", identity="B")
CARDS = {c["name"].lower(): c for c in (WINOTA, ESIKA, TEFERI, OURS, THRASIOS, TYMNA, SURVIVANT, CHEF, PASSE)}


def detecte(texte):
    return mb.commander_in_list(mb.parse_lines(texte), CARDS, {})


class CommandantDansLaListe(unittest.TestCase):
    def test_dernier_bloc_meme_apres_sideboard(self):
        # export de la liste Winota : le commandant suit le bloc SIDEBOARD:
        self.assertEqual(
            detecte("1 Ours\n\nSIDEBOARD:\n1 Ours\n\n1 Winota, Joiner of Forces\n"), "Winota, Joiner of Forces"
        )
        self.assertEqual(detecte("1 Ours\n\n1 Teferi, Temporal Archmage"), "Teferi, Temporal Archmage")

    def test_pas_de_bloc_commandant(self):
        for texte in (
            "1 Ours\n1 Winota, Joiner of Forces\n",  # un seul bloc : rien à déduire
            "1 Winota, Joiner of Forces\n\n1 Ours\n",  # dernier bloc : pas un commandant
            "1 Ours\n\n1 Esika's Chariot\n",  # légendaire, mais pas une créature
            "1 Ours\n\n2 Winota, Joiner of Forces\n",  # deux exemplaires
            "1 Ours\n\n1 Winota, Joiner of Forces\n1 Ours\n",  # deux cartes, l'Ours ne commande pas
            "1 Ours\n\n1 Thrasios\n1 Winota, Joiner of Forces\n",  # couple non permis
            "",
        ):
            with self.subTest(texte=texte):
                self.assertIsNone(detecte(texte))

    def test_bloc_de_deux_partenaires(self):
        self.assertEqual(detecte("1 Ours\n\n1 Thrasios\n1 Tymna\n"), "Thrasios ; Tymna")
        self.assertEqual(detecte("1 Ours\n\n1 Chef\n1 Passé\n"), "Chef ; Passé")  # le Background en second

    def test_controleur_annonce_la_deduction(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "deck.txt"
            f.write_text("1 Ours\n\n1 Winota, Joiner of Forces\n", encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(ctrl.commander_from_list(f, CARDS, {}), "Winota, Joiner of Forces")
        self.assertIn("Commandant lu dans la liste : Winota, Joiner of Forces", out.getvalue())


class Partenaires(unittest.TestCase):
    def test_deux_noms_identite_union(self):
        cmds = mb.find_commanders(CARDS, {}, "Thrasios ; Tymna")
        self.assertEqual([c["name"] for c in cmds], ["Thrasios", "Tymna"])
        self.assertEqual(rs.identity(cmds), set("WUBG"))
        self.assertEqual(ctrl.commander_option(cmds), ["--commandant", "Thrasios ; Tymna"])

    def test_deux_commandants_hors_des_99(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "deck.txt"
            f.write_text("3 Ours\n\n1 Thrasios\n1 Tymna\n", encoding="utf-8")
            self.assertEqual(ctrl.deck_count(f, [THRASIOS, TYMNA], CARDS, {}), 3)

    def test_couples_permis_ou_non(self):
        self.assertIsNone(rs.pair_problem(CHEF, PASSE))
        self.assertIsNone(rs.pair_problem(PASSE, CHEF))
        for a, b in ((THRASIOS, SURVIVANT), (THRASIOS, WINOTA), (CHEF, THRASIOS)):
            with self.subTest(a=a["name"], b=b["name"]):
                self.assertIn("ne peuvent pas commander ensemble", rs.pair_problem(a, b))

    def test_couple_illegal_ou_mal_forme_arrete(self):
        for texte in ("Thrasios ; Winota, Joiner of Forces", "Thrasios ; Tymna ; Chef", "Thrasios ;", "Inconnu"):
            with self.subTest(texte=texte), self.assertRaises(SystemExit):
                ctrl.commanders(CARDS, {}, texte)


class AutocompletionDuLanceur(unittest.TestCase):
    """« ; » proposé seulement après un commandant qui permet un second, puis les seuls seconds permis."""

    def setUp(self):
        spec = importlib.util.spec_from_file_location("lanceur", Path(__file__).resolve().parent.parent / "lanceur.py")
        self.la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.la)
        self.cards = {c["name"]: c for c in (WINOTA, THRASIOS, TYMNA, SURVIVANT, CHEF, PASSE)}

    def test_second_commandant(self):
        self.assertTrue(all(map(rs.allows_second, (THRASIOS, SURVIVANT, CHEF))))
        self.assertFalse(rs.allows_second(WINOTA))
        cc = lambda t: self.la.commander_completions(t, self.cards)
        self.assertEqual(cc("Win"), [('"Winota, Joiner of Forces"', "Winota, Joiner of Forces")])
        self.assertEqual(cc("Thra"), [('"Thrasios"', "Thrasios"), ('"Thrasios ; ', "Thrasios ; (second commandant)")])
        self.assertEqual(cc("Pas"), [])  # un Background n'est pas premier
        self.assertEqual([s for _, s in cc("Thrasios ; ")], ["Tymna"])
        self.assertEqual([s for _, s in cc("Chef ; ")], ["Passé"])
        self.assertEqual(cc("Winota, Joiner of Forces ; "), [])

    def test_nom_francais_insere_en_anglais(self):
        cards = {**self.cards, "Winota, Joiner of Forces": {**WINOTA, "nom_fr": "Winota, rassembleuse des forces"}}
        cc = lambda t: self.la.commander_completions(t, cards)
        vu = "Winota, Joiner of Forces (Winota, rassembleuse des forces)"
        self.assertEqual(cc("rassembleuse"), [('"Winota, Joiner of Forces"', vu)])
        self.assertEqual(cc("rassembleûse"), cc("rassembleuse"))  # sans accents
        self.assertEqual(
            cc("Winota"), [('"Winota, Joiner of Forces"', "Winota, Joiner of Forces")]
        )  # anglais : tel quel


if __name__ == "__main__":
    unittest.main()
