"""Doc HTML : lecture du Markdown des notes de la CI en données de page (doc_html) et remplissage du gabarit
(vues.doc_html)."""

import json
import re
import unittest

import aide

import doc_html as dh
import vues.doc_html as vdh

ENTETE = "---\ntags: [code]\n---\n\n"


def site(**notes):
    """Pages de doc_html.site pour des notes nommées par mot-clé : Code_x -> « Code/x.md », README -> « README.md »."""
    return dh.site(
        {k.replace("_", "/", 1) + ".md" if k.startswith("Code_") else k + ".md": v for k, v in notes.items()}
    )


def blocs(texte, **autres):
    return site(README=texte, **autres)["index.html"]["blocs"]


class Blocs(unittest.TestCase):
    def test_entete_retire_titres_avec_ancres_doublons_suffixes(self):
        b = blocs(ENTETE + "# Titre\n\n## Écran des terrains\n\n## Écran des terrains\n")
        self.assertEqual([x["t"] for x in b], ["titre", "titre", "titre"])
        self.assertEqual([x["id"] for x in b], ["titre", "écran-des-terrains", "écran-des-terrains-1"])
        self.assertEqual(b[1]["niveau"], 2)

    def test_paragraphe_sur_plusieurs_lignes(self):
        (p,) = blocs("une\nphrase")
        self.assertEqual(p, {"t": "para", "contenu": [{"t": "texte", "v": "une phrase"}]})

    def test_bloc_de_code_garde_ses_lignes_et_sa_langue(self):
        (c,) = blocs("```python\ndef f():\n    return [[1]]\n```")
        self.assertEqual(c, {"t": "code", "langue": "python", "texte": "def f():\n    return [[1]]"})

    def test_bloc_de_code_jamais_ferme(self):
        with self.assertRaisesRegex(ValueError, "jamais fermé"):
            blocs("```text\nx")

    def test_listes_imbriquees(self):
        (lst,) = blocs("- a\n  1. b\n  2. c\n- d\n")
        self.assertFalse(lst["ordonnee"])
        premier, second = lst["elements"]
        self.assertEqual(premier[0]["contenu"], [{"t": "texte", "v": "a"}])
        self.assertTrue(premier[1]["ordonnee"])
        self.assertEqual(len(premier[1]["elements"]), 2)
        self.assertEqual(second[0]["contenu"], [{"t": "texte", "v": "d"}])

    def test_tableau_pipe_echappe_et_pipe_dans_le_code(self):
        (t,) = blocs("| Module | Rôle |\n|---|---|\n| [[Projet/Code/m\\|m]] | `a | b` |\n", Code_m="# m")
        self.assertEqual(t["entetes"], [[{"t": "texte", "v": "Module"}], [{"t": "texte", "v": "Rôle"}]])
        ((lien, code),) = [[c[0] for c in ligne] for ligne in t["lignes"]]
        self.assertEqual(lien, {"t": "lien", "href": "Code/m.html", "contenu": [{"t": "texte", "v": "m"}]})
        self.assertEqual(code, {"t": "code", "v": "a | b"})

    def test_callout_type_titre_et_contenu(self):
        (c,) = blocs("> [!warning] Note générée\n> ne pas modifier\n")
        self.assertEqual((c["genre"], c["titre"]), ("warning", [{"t": "texte", "v": "Note générée"}]))
        self.assertEqual(c["contenu"], [{"t": "para", "contenu": [{"t": "texte", "v": "ne pas modifier"}]}])


class EnLigne(unittest.TestCase):
    def contenu(self, texte, **autres):
        return blocs(texte, **autres)[0]["contenu"]

    def test_code_gras_italique_et_texte_garde_tel_quel(self):
        c = self.contenu("**gras** `<deck>` _note_ *aussi* fin <b>")
        self.assertEqual(
            c,
            [
                {"t": "gras", "contenu": [{"t": "texte", "v": "gras"}]},
                {"t": "texte", "v": " "},
                {"t": "code", "v": "<deck>"},
                {"t": "texte", "v": " "},
                {"t": "italique", "contenu": [{"t": "texte", "v": "note"}]},
                {"t": "texte", "v": " "},
                {"t": "italique", "contenu": [{"t": "texte", "v": "aussi"}]},
                {"t": "texte", "v": " fin <b>"},
            ],
        )

    def test_lien_obsidian_dans_du_code_reste_du_texte(self):
        self.assertEqual(self.contenu("`[[carte, set]]`"), [{"t": "code", "v": "[[carte, set]]"}])

    def test_lien_vers_note_et_ancre_relatif_a_la_page(self):
        pages = site(
            README="x",
            Couverture="# Couverture",
            Code_a="[[Projet/Couverture|couverture]] [[Projet/Code/b#f]] [[#Titre a]]\n\n## Titre a",
            Code_b="### f",
        )
        a, b, c = [n for n in pages["Code/a.html"]["blocs"][0]["contenu"] if n["t"] == "lien"]
        self.assertEqual((a["href"], a["contenu"][0]["v"]), ("../Couverture.html", "couverture"))
        self.assertEqual((b["href"], b["contenu"][0]["v"]), ("b.html#f", "Code/b#f"))
        self.assertEqual(c["href"], "#titre-a")

    def test_nom_avec_espace_encode(self):
        (lien,) = self.contenu("[[Projet/Code/Index du code]]", **{"Code_Index du code": "# Index"})
        self.assertEqual(lien["href"], "Code/Index%20du%20code.html")

    def test_carte_vers_scryfall(self):
        (lien,) = self.contenu("[[Cartes/Fire -- Ice]]")
        self.assertEqual(lien["href"], "https://scryfall.com/search?q=%21%22Fire%20//%20Ice%22")
        self.assertEqual(lien["contenu"], [{"t": "texte", "v": "Fire // Ice"}])

    def test_lien_markdown_ancre_externe_et_fichier_du_depot(self):
        texte = "[écran](#écran) [site](https://x.org/a) [MIT](LICENSE)\n\n## Écran"
        sans = [n for n in blocs(texte)[0]["contenu"] if n["t"] != "texte" or n["v"].strip()]
        self.assertEqual([n.get("href") for n in sans], ["#écran", "https://x.org/a", None])
        self.assertEqual(sans[2], {"t": "texte", "v": "MIT"})  # sans adresse du dépôt : le texte seul
        avec = dh.site({"README.md": texte}, "https://x.org/depot/blob/abc")["index.html"]["blocs"][0]["contenu"]
        self.assertIn("https://x.org/depot/blob/abc/LICENSE", [n.get("href") for n in avec])

    def test_image_et_lien_autour(self):
        (lien,) = self.contenu("[![CI](https://b.svg)](https://ci)")
        self.assertEqual(lien["href"], "https://ci")
        self.assertEqual(lien["contenu"], [{"t": "image", "src": "https://b.svg", "alt": "CI"}])


class Liens(unittest.TestCase):
    def test_note_inconnue_arrete(self):
        with self.assertRaisesRegex(ValueError, r"README\.md : lien vers une note inconnue \(Code/absent\.md\)"):
            blocs("[[Projet/Code/absent]]")

    def test_ancre_absente_arrete(self):
        with self.assertRaisesRegex(ValueError, r"ancre absente \(Code/b\.md#g\)"):
            site(README="[[Projet/Code/b#g]]", Code_b="### f")

    def test_lien_hors_de_la_doc_arrete(self):
        with self.assertRaisesRegex(ValueError, "hors de la doc"):
            blocs("[[Decks/Karador]]")


class Site(unittest.TestCase):
    def test_titre_racine_et_navigation(self):
        pages = site(README="# README du projet", Qualite="# Qualité", Code_m="# m", **{"Code_Index du code": "x"})
        self.assertEqual(sorted(pages), ["Code/Index du code.html", "Code/m.html", "Qualite.html", "index.html"])
        m = pages["Code/m.html"]
        self.assertEqual((m["titre"], m["page"], m["racine"]), ("m", "Code/m.html", "../"))
        self.assertEqual(pages["index.html"]["racine"], "")
        self.assertEqual(pages["Code/Index du code.html"]["titre"], "Index du code")  # sans titre : le nom
        self.assertEqual(
            [p["href"] for p in m["pages"]],
            ["index.html", "Qualite.html", "Code/Index%20du%20code.html", "Code/m.html"],
        )


class Remplir(unittest.TestCase):
    GABARIT = "<title>{{titre}}</title><link href='{{racine}}a.css'><script>{{donnees}}</script>{{racine}}"

    def test_reperes_remplaces_titre_echappe_et_script_jamais_ferme(self):
        d = {"titre": "a < b", "racine": "../", "blocs": [{"t": "texte", "v": "</script><!-- {{titre}}"}]}
        page = vdh.remplir(self.GABARIT, d)
        self.assertTrue(page.startswith("<title>a &lt; b</title><link href='../a.css'>"))
        self.assertTrue(page.endswith("</script>../"))
        donnees = re.search(r"<script>(.*)</script>", page)[1]
        self.assertNotIn("<", donnees)
        self.assertEqual(json.loads(donnees), d)  # le repère dans les données reste tel quel

    def test_repere_absent(self):
        with self.assertRaisesRegex(ValueError, r"repère \{\{donnees\}\} manque"):
            vdh.remplir("{{titre}}{{racine}}", {"titre": "t", "racine": ""})


if __name__ == "__main__":
    unittest.main()
