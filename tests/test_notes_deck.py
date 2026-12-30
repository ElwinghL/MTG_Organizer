"""Notes du vault (vues/notes) : sideboard de la note de deck, tags des finisseurs, notes de type."""

import unittest

from aide import carte

from vues import notes as vn

HOOF = carte(
    "Craterhoof Behemoth", "Creature — Beast", "When this creature enters, creatures you control gain trample."
)
ELF = carte("Llanowar Elves", "Creature — Elf Druid", "{T}: Add {G}.", "G")
CARTES = {c["name"]: c for c in (HOOF, ELF)}


def note(side=(), missing=(), presentation=None):
    groups = {"Creature": [(1, HOOF["name"], HOOF, None, None)]}
    return vn.deck_note(
        "Essai", [], [], "G", groups, 1, list(missing), list(side), CARTES.get, {}, [], presentation=presentation
    )


class Sideboard(unittest.TestCase):
    def test_carte_absente_de_l_index_listee_apres_celles_du_deck(self):
        L = note(side=[(1, "Inconnue", None, None), (2, "Llanowar Elves", None, None)], missing=["Absente"])
        i = L.index("## Sideboard (3)")
        self.assertTrue(L[i + 4].startswith("- 1 Inconnue "))  # tri par nom
        self.assertTrue(L[i + 5].startswith("- 2 Llanowar Elves "))
        j = L.index("## Cartes introuvables dans l'index")
        self.assertEqual(L[j + 2 : j + 4], ["- Absente", "- Inconnue"])

    def test_sans_sideboard_ni_carte_introuvable(self):
        L = note()
        self.assertFalse([x for x in L if x.startswith(("## Sideboard", "## Cartes introuvables"))])


class TagsDesFinisseurs(unittest.TestCase):
    def test_finisseur_du_plan_genere_en_tag(self):
        self.assertIn("tags: [deck, finisher-go-wide-jetons]", note())

    def test_presentation_qui_remplace_le_plan_sans_tag(self):
        L = note(presentation="---\nmode: remplace\n---\nMon texte")
        self.assertIn("tags: [deck]", L)
        self.assertIn("Mon texte", L)
        self.assertFalse([x for x in L if "Finisseurs reconnus" in x])

    def test_notes_personnelles_gardent_le_plan_et_le_tag(self):
        L = note(presentation="Mon texte")
        self.assertIn("tags: [deck, finisher-go-wide-jetons]", L)
        self.assertIn("### Notes personnelles", L)


class NotesDeType(unittest.TestCase):
    DECKS = {"Craterhoof Behemoth": {"A", "B"}, "Llanowar Elves": {"B"}}

    def test_compte_par_deck(self):
        t = vn.type_notes(self.DECKS, CARTES.get, with_cards=False)["Créatures.md"]
        self.assertIn("2 carte(s) différente(s) de ce type dans tes decks.", t)
        self.assertIn("- [[Decks/A|A]] (1)\n- [[Decks/B|B]] (2)\n", t)

    def test_lien_de_carte_seulement_avec_les_notes_de_carte(self):
        sans = vn.type_notes(self.DECKS, CARTES.get, with_cards=False)["Créatures.md"]
        avec = vn.type_notes(self.DECKS, CARTES.get, with_cards=True)["Créatures.md"]
        self.assertIn("\n- Craterhoof Behemoth\n", sans)
        self.assertNotIn("[[Cartes/", sans)
        self.assertIn("\n- [[Cartes/Craterhoof Behemoth|Craterhoof Behemoth]]\n", avec)

    def test_types_de_creature(self):
        notes = vn.creature_type_notes(self.DECKS, CARTES.get, with_cards=False)
        self.assertEqual(sorted(notes), ["Beast.md", "Druid.md", "Elf.md"])
        self.assertIn("tags: [creature-type]", notes["Elf.md"])
        self.assertIn("- [[Decks/B|B]] (1)", notes["Elf.md"])


if __name__ == "__main__":
    unittest.main()
