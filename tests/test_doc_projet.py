"""Documentation du projet pour vault/Projet/ : notes de couverture et de qualité lues dans des rapports factices,
entrée doc, recopie de la branche doc dans le vault (dépôts git locaux : jamais de réseau)."""

import io
import json
import re
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import aide

import doc_projet as dp
from controleurs import doc
from controleurs import vault as cv


class Notes(unittest.TestCase):
    def test_couverture_moins_couvert_d_abord_et_liens(self):
        n = dp.note_couverture(
            77.2,
            [("manabase", 90.0, 12), ("atelier", 35.4, 253), ("src/vues/__init__.py", 100.0, 0)],
            {"manabase", "atelier"},
            "abcdef1234",
            "2026-12-22",
        )
        self.assertIn("commit abcdef1, 2026-12-22", n)  # avertissement daté en tête
        self.assertIn("Total : **77 %**", n)
        self.assertLess(n.index("atelier"), n.index("manabase"))
        self.assertIn("| [[Projet/Code/atelier\\|atelier]] | 35 % | 253 |", n)
        self.assertIn("| `src/vues/__init__.py` | 100 % | 0 |", n)  # sans note de code : pas de lien cassé

    def test_qualite_fichier_sans_note_en_texte_et_pipe_echappe(self):
        n = dp.note_qualite(
            [("tests/test_x.py", 3, "F401", "`os` imported but unused"), ("manabase", 7, "B006", "a | b")],
            {"manabase"},
            "abc",
            "2026-12-22",
        )
        self.assertIn("2 avertissement(s)", n)
        self.assertIn("| `tests/test_x.py` | 3 | F401 |", n)
        self.assertIn("| [[Projet/Code/manabase\\|manabase]] | 7 | B006 | a \\| b |", n)

    def test_qualite_sans_avertissement(self):
        self.assertIn("Aucun avertissement", dp.note_qualite([], set(), "abc", "2026-12-22"))


class EntreeDoc(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.tmp = Path(d.name)
        cov = {
            "totals": {"percent_covered": 80.0},
            "files": {"src/doc_projet.py": {"summary": {"percent_covered": 100.0, "missing_lines": 0}}},
        }
        (self.tmp / "cov.json").write_text(json.dumps(cov), encoding="utf-8")
        ruff = [
            {
                "filename": str(aide.RACINE / "tests" / "test_x.py"),
                "location": {"row": 1},
                "code": "F401",
                "message": "m",
            }
        ]
        (self.tmp / "ruff.json").write_text(json.dumps(ruff), encoding="utf-8")

    def lancer(self, sortie, *autres):
        argv = [
            "--sortie",
            str(sortie),
            "--coverage",
            str(self.tmp / "cov.json"),
            "--ruff",
            str(self.tmp / "ruff.json"),
            "--commit",
            "abc1234",
            "--date",
            "2026-12-22",
            *autres,
        ]
        with redirect_stdout(io.StringIO()):
            doc.main(argv)

    def test_ecrit_readme_code_couverture_qualite(self):
        out = self.tmp / "doc"
        self.lancer(out)
        self.assertTrue((out / "README.md").read_text(encoding="utf-8").startswith("---\ntags: [code, readme]"))
        self.assertIn("[[Projet/Code/doc_projet\\|doc_projet]] | 100 %", (out / "Couverture.md").read_text("utf-8"))
        self.assertIn("| `tests/test_x.py` | 1 | F401 | m |", (out / "Qualite.md").read_text("utf-8"))
        note = (out / "Code" / "controleurs.doc.md").read_text(encoding="utf-8")
        self.assertIn("commit abc1234, 2026-12-22", note)
        self.assertIn("[[Projet/Couverture|couverture des tests]]", note)
        self.assertTrue((out / "Code" / "Index du code.md").exists())

    def test_lignes_du_source_liees_au_depot_au_commit_documente(self):
        self.lancer(self.tmp / "avec", "--depot", "https://exemple.org/moi/projet")
        self.lancer(self.tmp / "sans")
        avec = (self.tmp / "avec" / "Code" / "controleurs.doc.md").read_text(encoding="utf-8")
        sans = (self.tmp / "sans" / "Code" / "controleurs.doc.md").read_text(encoding="utf-8")
        self.assertRegex(
            avec,
            r"Ligne : \[src/controleurs/doc\.py:\d+\]\(https://exemple\.org/moi/projet/blob/abc1234/"
            r"src/controleurs/doc\.py#L\d+\)",
        )
        self.assertRegex(sans, r"Ligne : `src/controleurs/doc\.py:\d+`")
        self.assertNotIn("https://", sans)

    def test_pages_html_avec_leurs_donnees(self):
        html = self.tmp / "html"
        self.lancer(self.tmp / "doc", "--html", str(html), "--depot", "https://exemple.org/moi/projet")
        for f in ("index.html", "Couverture.html", "Qualite.html", "Code/controleurs.doc.html", "doc.css", "doc.js"):
            self.assertTrue((html / f).is_file(), f)
        self.assertTrue((html / "Code" / "Index du code.html").is_file())
        page = (html / "Code" / "controleurs.doc.html").read_text(encoding="utf-8")
        self.assertNotIn("{{", page)
        self.assertIn('href="../doc.css"', page)
        donnees = json.loads(
            re.search(r'<script type="application/json" id="donnees">(.*?)</script>', page, re.DOTALL)[1]
        )
        self.assertEqual(
            (donnees["titre"], donnees["page"], donnees["racine"]),
            ("controleurs.doc", "Code/controleurs.doc.html", "../"),
        )
        self.assertIn({"titre": "README du projet", "href": "index.html"}, donnees["pages"])
        liens = json.dumps(donnees["blocs"])
        self.assertIn('"href": "../Couverture.html"', liens)
        self.assertIn("https://exemple.org/moi/projet/blob/abc1234/src/controleurs/doc.py#L", liens)

    def test_html_non_vide_refuse_avant_toute_ecriture(self):
        (self.tmp / "html").mkdir()
        (self.tmp / "html" / "ancien.html").write_text("x", encoding="utf-8")
        with self.assertRaises(SystemExit):
            self.lancer(self.tmp / "doc", "--html", str(self.tmp / "html"))
        self.assertFalse((self.tmp / "doc").exists())

    def test_dossier_non_vide_refuse(self):
        (self.tmp / "doc").mkdir()
        (self.tmp / "doc" / "ancien.md").write_text("x", encoding="utf-8")
        with self.assertRaises(SystemExit):
            self.lancer(self.tmp / "doc")


def git(*args, cwd):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, check=True, capture_output=True
    )


class RecopieDansLeVault(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        tmp = Path(d.name)
        self.source, self.depot, self.vault = tmp / "source", tmp / "depot", tmp / "vault"
        for p in (self.source, self.depot):
            p.mkdir()
            git("init", "-q", cwd=p)
        git("checkout", "-q", "-b", "doc", cwd=self.source)
        (self.source / "Code").mkdir()
        (self.source / "Code" / "m.md").write_text("note m", encoding="utf-8")
        (self.source / "html").mkdir()  # pages HTML de la même doc : pour un navigateur, pas recopiées
        (self.source / "html" / "index.html").write_text("page", encoding="utf-8")
        git("add", ".", cwd=self.source)
        git("commit", "-q", "-m", "doc", cwd=self.source)
        git("remote", "add", "origin", str(self.source), cwd=self.depot)
        (self.vault / "Projet").mkdir(parents=True)
        (self.vault / "Projet" / "ancienne.md").write_text("modifiée à la main", encoding="utf-8")
        self.addCleanup(setattr, cv, "DOC_DEPOT", cv.DOC_DEPOT)
        cv.DOC_DEPOT = self.depot

    def recopier(self):
        out = io.StringIO()
        with redirect_stdout(out):
            cv.recopie_doc(self.vault)
        return out.getvalue()

    def test_remplace_projet_en_entier_sans_les_pages_html(self):
        self.recopier()
        fichiers = sorted(p.relative_to(self.vault).as_posix() for p in self.vault.rglob("*") if p.is_file())
        self.assertEqual(fichiers, ["Projet/Code/m.md"])

    def test_hors_ligne_projet_garde(self):
        git("remote", "set-url", "origin", str(self.source.parent / "absent"), cwd=self.depot)
        self.assertIn("non recopiée", self.recopier())
        self.assertTrue((self.vault / "Projet" / "ancienne.md").exists())

    def test_git_absent_projet_garde(self):
        with mock.patch.object(subprocess, "run", side_effect=FileNotFoundError("git")):
            self.assertIn("non recopiée", self.recopier())
        self.assertTrue((self.vault / "Projet" / "ancienne.md").exists())


if __name__ == "__main__":
    unittest.main()
