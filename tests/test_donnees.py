"""Index Scryfall en lecture seule : ni téléchargement ni reconstruction (les tests sur l'index réel s'en servent)."""
import gzip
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


if __name__ == "__main__":
    unittest.main()
