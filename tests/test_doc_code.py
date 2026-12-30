"""Documentation du code : analyse du source (doc_code) et notes Projet/Code/ (vues/doc_code)."""

import unittest

import aide

import doc_code as dc
from vues import doc_code as vdc

SOURCES = {
    "a": (
        '"""Module a."""\n'
        "import b\n"
        "from c import g as h\n"
        "from paquet import d\n"
        "import paquet.d as pd\n"
        "\n"
        "\n"
        "def f(x: int = 1, *reste, k=2) -> int:\n"
        '    """Fait f.\n'
        '    Suite de la docstring."""\n'
        "\n"
        "    def imbriquee():\n"
        "        return h()\n"
        "\n"
        "    b.u()\n"
        "    d.v()\n"
        "    pd.v()\n"
        "    f()\n"
        "    return _p\n"
        "\n"
        "\n"
        "def _p(): pass\n"
        "\n"
        "\n"
        'TABLE = {"x": f}\n'
        "\n"
        "\n"
        "class K(b.Base):\n"
        '    """K."""\n'
        "\n"
        "    @staticmethod\n"
        "    def m(\n"
        "        y,\n"
        "    ) -> None:\n"
        "        self.n()\n"
        "\n"
        "    def n(self):\n"
        "        return K\n"
    ),
    "b": '"""b.py — module b."""\ndef u():\n    """U."""\nclass Base: pass\n',
    "c": "def g(): pass\n",
    "paquet.d": "def v(): pass\n",
}


class Analyse(unittest.TestCase):
    def setUp(self):
        self.mods = dc.analyse(SOURCES)
        self.defs = {d.nom: d for d in self.mods["a"].definitions}

    def test_imports_du_projet_seulement(self):
        self.assertEqual(self.mods["a"].imports, {"b", "c", "paquet.d"})

    def test_signature_telle_qu_ecrite(self):
        self.assertEqual(self.defs["f"].signature, "def f(x: int = 1, *reste, k=2) -> int")
        self.assertEqual(self.defs["K"].signature, "class K(b.Base)")
        m = self.defs["K"].methodes[0]
        self.assertEqual((m.nom, m.sorte), ("K.m", "méthode"))
        self.assertEqual(m.signature, "@staticmethod\ndef m(\n    y,\n) -> None")  # coupée, décorée, désindentée
        self.assertEqual(self.defs["_p"].signature, "def _p()")  # corps sur la même ligne : reconstruite

    def test_docstring_complete_et_internes(self):
        self.assertEqual(self.defs["f"].doc, "Fait f.\nSuite de la docstring.")
        self.assertTrue(self.defs["_p"].interne)
        self.assertFalse(self.defs["f"].interne)
        self.assertEqual(sorted(self.defs), ["K", "_p", "f"])  # ni imbriquee ni TABLE

    def test_utilisations(self):
        u = dc.utilisations(SOURCES, self.mods)
        self.assertEqual(u[("b", "u")], [("a", "f")])  # import b ; b.u()
        self.assertEqual(u[("c", "g")], [("a", "f")])  # from c import g as h, appel dans une fonction imbriquée
        self.assertEqual(u[("paquet.d", "v")], [("a", "f")])  # from paquet import d et import paquet.d as pd
        self.assertEqual(u[("a", "_p")], [("a", "f")])  # passée en valeur
        self.assertEqual(u[("a", "f")], [("a", "")])  # table au niveau du module ; l'appel récursif ne compte pas
        self.assertEqual(u[("a", "K.n")], [("a", "K.m")])  # self.n()
        self.assertEqual(u[("b", "Base")], [("a", "")])  # base de classe
        self.assertEqual(dc.importateurs(self.mods), {"b": ["a"], "c": ["a"], "paquet.d": ["a"]})


class Notes(unittest.TestCase):
    def setUp(self):
        mods = dc.analyse(SOURCES)
        self.ctx = vdc.Contexte(
            modules=mods,
            chemins={m: f"src/{m.replace('.', '/')}.py" for m in mods},
            utilisations=dc.utilisations(SOURCES, mods),
            importateurs=dc.importateurs(mods),
        )

    def test_sections_dans_l_ordre(self):
        n = vdc.note_module("a", self.ctx)
        titres = [x for x in n.split("\n") if x.startswith("#")]
        self.assertEqual(
            titres,
            ["# a", "## Utilise", "## Fonctions", "### f", "## Classes", "### K", "#### K.m", "#### K.n",
             "## Fonctions internes", "### _p"],
        )  # fmt: skip

    def test_section_d_une_fonction(self):
        n = vdc.note_module("a", self.ctx)
        self.assertIn(
            "### f\n\n```python\ndef f(x: int = 1, *reste, k=2) -> int\n```\n\nLigne : `src/a.py:8`\n\n"
            "```text\nFait f.\nSuite de la docstring.\n```\n\n"
            "**Utilisée par** : [[Projet/Code/a|a]] (niveau du module)\n",
            n,
        )
        self.assertIn("**Utilisée par** : [[Projet/Code/a#K.m|a.K.m]]", n)
        self.assertIn("### _p\n\n```python\ndef _p()\n```\n\nLigne : `src/a.py:22`\n\n_Pas de docstring._", n)

    def test_utilise_par_et_aucune_utilisation(self):
        b = vdc.note_module("b", self.ctx)
        self.assertIn("## Utilisé par\n\n- [[Projet/Code/a|a]]\n", b)
        c = vdc.note_module("c", vdc.Contexte(modules=self.ctx.modules, chemins=self.ctx.chemins))
        self.assertIn("_Aucune utilisation relevée dans le projet._", c)

    def test_lien_vers_le_depot(self):
        self.ctx.depot, self.ctx.commit = "https://exemple.org/x/y", "abc1234"
        self.assertIn(
            "Ligne : [src/a.py:8](https://exemple.org/x/y/blob/abc1234/src/a.py#L8)", vdc.note_module("a", self.ctx)
        )

    def test_index_role_et_docstrings(self):
        i = vdc.index(self.ctx)
        self.assertIn("| Module | Rôle | Docstrings |", i)
        self.assertIn("| [[Projet/Code/a\\|a]] | Module a. | 2/4 |", i)  # f, K ; sans : K.m, K.n
        self.assertIn("| [[Projet/Code/b\\|b]] | module b. | 1/2 |", i)  # « b.py — » retiré


if __name__ == "__main__":
    unittest.main()
