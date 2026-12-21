"""Index Scryfall en lecture seule : ni téléchargement ni reconstruction (les tests sur l'index réel s'en servent)."""
import contextlib
import gzip
import io
import tempfile
import unittest
from pathlib import Path

import aide  # noqa: F401  (src/ dans le chemin)
import scryfall_bulk as sb
from controleurs import donnees


class IndexEnLectureSeule(unittest.TestCase):
    def setUp(self):
        self._dossier = tempfile.TemporaryDirectory()
        self.dir = Path(self._dossier.name)
        noms = ("CACHE_FILE", "COMPLEMENT_FILE", "download_bulk_file", "load_custom_cards")
        self._vrais = {n: getattr(donnees, n) for n in noms}
        for n in noms:
            self.addCleanup(setattr, donnees, n, self._vrais[n])
        self.addCleanup(self._dossier.cleanup)
        donnees.CACHE_FILE = self.dir / "bulk.jsonl.gz"
        donnees.COMPLEMENT_FILE = self.dir / "complement.json"
        donnees.download_bulk_file = lambda *a, **k: self.fail("téléchargement en lecture seule")
        donnees.load_custom_cards = lambda folder=None: ({}, [])

    def test_bulk_absent(self):
        self.assertIsNone(donnees.get_shared_index(lecture_seule=True))
        self.assertEqual(list(self.dir.iterdir()), [])

    def test_index_absent_ou_perime_non_reconstruit(self):
        with gzip.open(donnees.CACHE_FILE, "wt", encoding="utf-8") as f:
            f.write("[\n]\n")
        self.assertIsNone(donnees.get_shared_index(lecture_seule=True))
        self.assertEqual(list(self.dir.iterdir()), [donnees.CACHE_FILE])
        donnees.save_index("shared", "ancienne signature", ({}, {}))
        self.assertIsNone(donnees.get_shared_index(lecture_seule=True))

    def test_index_a_jour_lu(self):
        with gzip.open(donnees.CACHE_FILE, "wt", encoding="utf-8") as f:
            f.write("[\n]\n")
        sig = sb.make_signature(sb.build_shared, sb._front_type, sb.SKIP_LAYOUTS)
        donnees.save_index("shared", sig, ({"ours": {"name": "Ours"}}, {}))
        oracle, _alias = donnees.get_shared_index(lecture_seule=True)
        self.assertEqual(oracle, {"ours": {"name": "Ours"}})

    def test_index_illisible_echoue_au_lieu_d_etre_ignore(self):
        with gzip.open(donnees.CACHE_FILE, "wt", encoding="utf-8") as f:
            f.write("[\n]\n")
        donnees._index_path("shared").write_bytes(b"coupe en plein")
        with self.assertRaises(RuntimeError) as e:
            donnees.get_shared_index(lecture_seule=True)
        self.assertIn("illisible", str(e.exception))


class IndexIllisible(unittest.TestCase):
    """Usage normal : un .idx abîmé se signale, puis l'appelant reconstruit l'index."""

    def setUp(self):
        self._dossier = tempfile.TemporaryDirectory()
        self.addCleanup(self._dossier.cleanup)
        self.addCleanup(setattr, donnees, "CACHE_FILE", donnees.CACHE_FILE)
        donnees.CACHE_FILE = Path(self._dossier.name) / "bulk.jsonl.gz"
        with gzip.open(donnees.CACHE_FILE, "wt", encoding="utf-8") as f:
            f.write("[\n]\n")

    def test_message_puis_none(self):
        donnees._index_path("tokens").write_bytes(b"\x80\x05coupe")
        sortie = io.StringIO()
        with contextlib.redirect_stdout(sortie):
            self.assertIsNone(donnees.load_index("tokens", "sig"))
        self.assertIn("illisible", sortie.getvalue())

    def test_index_valide_relu(self):
        donnees.save_index("tokens", "sig", {"a": 1})
        self.assertEqual(donnees.load_index("tokens", "sig"), {"a": 1})
        self.assertIsNone(donnees.load_index("tokens", "autre"))


class EcritureSure(unittest.TestCase):
    def setUp(self):
        self._dossier = tempfile.TemporaryDirectory()
        self.addCleanup(self._dossier.cleanup)
        self.f = Path(self._dossier.name) / "sous" / "choix.json"

    def test_ecrit_et_ne_laisse_rien_a_cote(self):
        donnees.ecrire_texte(self.f, "nouveau\n")
        donnees.ecrire_texte(self.f, "remplacé\n")
        self.assertEqual(self.f.read_text(encoding="utf-8"), "remplacé\n")
        self.assertEqual([x.name for x in self.f.parent.iterdir()], ["choix.json"])

    def test_ecriture_interrompue_garde_l_ancien_fichier(self):
        donnees.ecrire_texte(self.f, "ancien\n")
        vrai = donnees.os.fsync
        self.addCleanup(setattr, donnees.os, "fsync", vrai)

        def coupure(fd):
            raise KeyboardInterrupt
        donnees.os.fsync = coupure                     # Ctrl+C pendant l'écriture
        with self.assertRaises(KeyboardInterrupt):
            donnees.ecrire_texte(self.f, "nouveau, coupé")
        self.assertEqual(self.f.read_text(encoding="utf-8"), "ancien\n")
        self.assertEqual([x.name for x in self.f.parent.iterdir()], ["choix.json"])

    def test_disque_plein_garde_l_ancien_fichier(self):
        donnees.ecrire_texte(self.f, "ancien\n")
        vrai = donnees.os.fsync
        self.addCleanup(setattr, donnees.os, "fsync", vrai)

        def plein(fd):
            raise OSError(28, "No space left on device")
        donnees.os.fsync = plein                       # l'écriture n'atteint pas le disque
        with self.assertRaises(OSError):
            donnees.ecrire_texte(self.f, "nouveau, coupé")
        self.assertEqual(self.f.read_text(encoding="utf-8"), "ancien\n")
        self.assertEqual([x.name for x in self.f.parent.iterdir()], ["choix.json"])


if __name__ == "__main__":
    unittest.main()
