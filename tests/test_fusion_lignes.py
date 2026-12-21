"""Une carte ne doit figurer que sur une ligne de la decklist finale : manabase fusionne ses
ajouts avec la ligne existante, homogeneise fusionne les lignes devenues identiques."""
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import aide  # noqa: F401  (ajoute src/ au chemin)

import homogeneise_sets as hs
import manabase as mb
from controleurs.deck import read_entries


def entrees(texte):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "deck.txt"
        p.write_text(texte, encoding="utf-8")
        return read_entries(p)


def resolve(nom):
    """Comme find_card : nom Scryfall (« A // B ») en minuscules, même écrit « A / B »."""
    return nom.replace(" / ", " // ").lower()


def proposees(texte, retraits=None, ajouts=None):
    return mb.build_proposed_lines(entrees(texte), resolve, Counter(retraits or {}),
                                   Counter(ajouts or {}))


class AjoutsManabase(unittest.TestCase):
    def test_ajout_d_une_carte_deja_presente_fusionne(self):
        lignes = proposees("1 Sol Ring (CMM) 400\n18 Island (SLD) 1653\n", ajouts={"Island": 5})
        self.assertEqual(lignes, ["1 Sol Ring (CMM) 400", "23 Island (SLD) 1653"])

    def test_ajout_d_une_carte_absente_nouvelle_ligne_avant_le_sideboard(self):
        lignes = proposees("1 Sol Ring (CMM) 400\nSIDEBOARD:\n1 Opt (XLN) 65\n",
                           ajouts={"Island": 2})
        self.assertEqual(lignes, ["1 Sol Ring (CMM) 400", "2 Island", "SIDEBOARD:",
                                  "1 Opt (XLN) 65"])

    def test_carte_presente_seulement_au_sideboard_pas_de_fusion(self):
        lignes = proposees("1 Sol Ring (CMM) 400\nSIDEBOARD:\n1 Island (SLD) 1653\n",
                           ajouts={"Island": 3})
        self.assertEqual(lignes, ["1 Sol Ring (CMM) 400", "3 Island", "SIDEBOARD:",
                                  "1 Island (SLD) 1653"])

    def test_retrait_partiel_et_ajout_dans_le_meme_passage(self):
        lignes = proposees("10 Island (SLD) 1653\n1 Myriad Landscape (VOC) 176\n",
                           retraits={"island": 4, "myriad landscape": 1},
                           ajouts={"Mistrise Village": 1})
        self.assertEqual(lignes, ["6 Island (SLD) 1653", "1 Mistrise Village"])

    def test_retrait_puis_ajout_de_la_meme_carte(self):
        lignes = proposees("3 Island (SLD) 1653\n", retraits={"island": 3}, ajouts={"Island": 2})
        self.assertEqual(lignes, ["2 Island"])

    def test_format_quantite_avec_x_conserve(self):
        lignes = proposees("1x Arcane Signet (CMM) 375\n", ajouts={"Arcane Signet": 1})
        self.assertEqual(lignes, ["2x Arcane Signet (CMM) 375"])

    def test_carte_double_barre_simple_ou_double(self):
        lignes = proposees("1 Fire / Ice (DMR) 211\n", ajouts={"Fire // Ice": 1})
        self.assertEqual(lignes, ["2 Fire / Ice (DMR) 211"])

    def test_sans_ajout_ni_retrait_liste_inchangee(self):
        texte = "1 Sol Ring (CMM) 400\n5 Island (SLD) 1653\nSIDEBOARD:\n1 Opt (XLN) 65\n"
        self.assertEqual(proposees(texte), texte.splitlines())


class FusionHomogeneise(unittest.TestCase):
    def test_deux_lignes_island_devenues_identiques(self):
        self.assertEqual(hs.merge_duplicate_lines(
            ["1 Sol Ring (CMM) 400", "18 Island (SOS) 268", "5 Island (SOS) 268"]),
            ["1 Sol Ring (CMM) 400", "23 Island (SOS) 268"])

    def test_meme_nom_impressions_differentes_pas_de_fusion(self):
        lignes = ["1 Sol Ring (CMM) 400", "1 Sol Ring (SLD) 1494"]
        self.assertEqual(hs.merge_duplicate_lines(lignes), lignes)

    def test_sideboard_jamais_fusionne(self):
        lignes = ["2 Island (SOS) 268", "SIDEBOARD:", "1 Island (SOS) 268", "1 Island (SOS) 268"]
        self.assertEqual(hs.merge_duplicate_lines(lignes), lignes)

    def test_lignes_sans_set_non_fusionnees(self):
        lignes = ["1 Chat Pelle", "1 Chat Pelle"]   # cartes personnalisées : pas d'impression
        self.assertEqual(hs.merge_duplicate_lines(lignes), lignes)

    def test_lignes_non_parsees_conservees(self):
        lignes = ["Deck", "1 Opt (XLN) 65", "Deck", "2 Opt (XLN) 65"]
        self.assertEqual(hs.merge_duplicate_lines(lignes), ["Deck", "3 Opt (XLN) 65", "Deck"])

    def test_format_quantite_avec_x(self):
        self.assertEqual(hs.merge_duplicate_lines(["1x Opt (XLN) 65", "2 Opt (XLN) 65"]),
                         ["3x Opt (XLN) 65"])


if __name__ == "__main__":
    unittest.main()
