"""Cartes maison (custom/*.txt) : lecture d'un fichier, puis chargement d'un dossier par l'index partagé."""
import tempfile
import unittest
from pathlib import Path

import aide  # noqa: F401  (src/ dans le chemin)

import cartes_custom as cc
import manabase as mb
import regles_speciales as rs
from controleurs import donnees

# carte maison de l'utilisateur (absente de Scryfall) : rulebreaker non créature, peut être commandant
FATAL_SHOCKWAVE = """Nom: Fatal Shockwave
Coût: {R}
Type: Legendary Sorcery
Texte:
(You may cast a legendary sorcery only if you control a legendary creature or planeswalker.)
Rulebreaker — Fatal Shockwave can be your commander.
Deal 3 damage to each opponent. If Fatal Shockwave is your commander it deals 5 damage to each opponent instead.
"""


class LectureDUneCarte(unittest.TestCase):
    def test_rulebreaker_non_creature_peut_commander(self):
        cle, c = cc.parse_card(FATAL_SHOCKWAVE)
        self.assertEqual(cle, "fatal shockwave")
        self.assertEqual((c["cost"], c["cmc"], c["identity"], c["type"]), ("{R}", 1, {"R"}, "Legendary Sorcery"))
        self.assertTrue(c["custom"])
        self.assertEqual(len(c["text"].splitlines()), 3)            # tout ce qui suit « Texte: », sur plusieurs lignes
        self.assertTrue(mb.can_command(c))
        self.assertIn("Construction : commandant hors créature légendaire", rs.rules_broken(c))

    def test_alias_anglais_et_texte_sur_la_ligne_du_champ(self):
        _, c = cc.parse_card("Name: Ours\nCost: {X}{2}{G}{G}\nType: Creature — Bear\nPT: 2/2\nText: Trample\nVigilance")
        self.assertEqual((c["cmc"], c["pt"], c["text"]), (4, "2/2", "Trample\nVigilance"))   # X compte 0

    def test_lignes_et_champs_inconnus_ignores(self):
        _, c = cc.parse_card("# brouillon\nNom: A\nType: Artifact\nRareté: mythique\nTexte:\nTap: draw.")
        self.assertEqual(c["text"], "Tap: draw.")                   # après « Texte: », plus aucun champ n'est lu

    def test_nom_et_type_obligatoires(self):
        for raw in ("Type: Artifact", "Nom: Sans type", ""):
            with self.subTest(raw), self.assertRaises(ValueError):
                cc.parse_card(raw)

    def test_identite_deduite_du_cout_et_du_texte(self):
        _, c = cc.parse_card("Nom: A\nCoût: {1}{W/U}\nType: Creature\nTexte:\n{B}: Regenerate A.")
        self.assertEqual(c["identity"], {"W", "U", "B"})

    def test_identite_imposee_par_le_champ(self):
        _, c = cc.parse_card("Nom: A\nCoût: {R}\nType: Creature\nIdentité: r g x")
        self.assertEqual(c["identity"], {"R", "G"})

    def test_terrain_produit_d_apres_son_texte(self):
        _, c = cc.parse_card("Nom: T\nType: Land\nTexte:\n{T}: Add {C}.\n{T}, Pay 1 life: Add {R} or {G}.")
        self.assertEqual(c["produced"], {"C", "R", "G"})
        _, c = cc.parse_card("Nom: T\nType: Land\nTexte:\n{T}: Add {G} or {U}.")
        self.assertEqual(c["produced"], {"G", "U"})                   # avant : le R de « or » s'ajoutait
        _, c = cc.parse_card("Nom: T\nType: Land\nTexte:\n{T}: Add one mana of any color.")
        self.assertEqual(c["produced"], set("WUBRG"))

    def test_champ_produit_prioritaire_et_non_terrain_sans_deduction(self):
        _, c = cc.parse_card("Nom: T\nType: Land\nProduit: u c z\nTexte:\n{T}: Add {R}.")
        self.assertEqual(c["produced"], {"U", "C"})
        _, c = cc.parse_card("Nom: Rocher\nType: Artifact\nTexte:\n{T}: Add {R}.")
        self.assertEqual(c["produced"], set())


class DossierCustom(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name)

    def test_modeles_ignores_erreurs_listees(self):
        (self.dir / "Fatal Shockwave.txt").write_text(FATAL_SHOCKWAVE, encoding="utf-8-sig")   # BOM du Bloc-notes
        (self.dir / "_modele.txt").write_text("Nom: Modèle\nType: Creature", encoding="utf-8")
        (self.dir / "Casse.txt").write_text("Nom: Sans type", encoding="utf-8")
        (self.dir / "image.png").write_bytes(b"\x89PNG")
        cartes, erreurs = donnees.load_custom_cards(self.dir)
        self.assertEqual(list(cartes), ["fatal shockwave"])
        self.assertEqual(len(erreurs), 1)
        self.assertTrue(erreurs[0].startswith("Casse.txt : "))

    def test_dossier_absent(self):
        self.assertEqual(donnees.load_custom_cards(self.dir / "absent"), ({}, []))


if __name__ == "__main__":
    unittest.main()
