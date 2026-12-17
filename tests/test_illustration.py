"""Homogénéisation par motif d'illustration : recherche Scryfall art: et son cache, choix des impressions."""
import io
import json
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError

import aide  # noqa: F401
import scryfall_bulk as sb


class FausseReponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def page(cartes, suivante=None):
    data = {"data": [{"name": n, "set": s, "collector_number": c} for n, s, c in cartes],
            "has_more": bool(suivante), "next_page": suivante}
    return FausseReponse(json.dumps(data).encode())


class RechercheArt(unittest.TestCase):
    def setUp(self):
        self._dossier = tempfile.TemporaryDirectory()
        self._vrais = sb.ART_CACHE_FILE, sb.urlopen, sb.time.sleep
        sb.ART_CACHE_FILE = Path(self._dossier.name) / "illustrations.json"
        sb.time.sleep = lambda s: None
        self.urls = []

    def tearDown(self):
        sb.ART_CACHE_FILE, sb.urlopen, sb.time.sleep = self._vrais
        self._dossier.cleanup()

    def reseau(self, *reponses):
        rep = list(reponses)

        def fausse(req, timeout=None):
            self.urls.append(req.full_url)
            r = rep.pop(0)
            if isinstance(r, Exception):
                raise r
            return r
        sb.urlopen = fausse

    def test_deux_pages_puis_cache_sans_reseau(self):
        self.reseau(page([("Chat", "mh3", "12")], "https://suite"), page([("Chien", "one", "5")]))
        date, prints = sb.art_search("Cat")
        self.assertEqual(prints, {("mh3", "12"), ("one", "5")})
        cache = json.loads(sb.ART_CACHE_FILE.read_text(encoding="utf-8"))
        self.assertEqual(cache["cat"]["prints"], [["Chat", "mh3", "12"], ["Chien", "one", "5"]])
        self.assertEqual(cache["cat"]["date"], date)
        self.reseau(OSError("pas de réseau"))
        self.assertEqual(sb.art_search(" CAT ")[1], prints)
        self.assertEqual(len(self.urls), 2)

    def test_refresh_refait_la_recherche(self):
        self.reseau(page([("Chat", "mh3", "12")]), page([("Chat", "mh3", "13")]))
        sb.art_search("cat")
        self.assertEqual(sb.art_search("cat", refresh=True)[1], {("mh3", "13")})

    def test_aucun_resultat_mis_en_cache(self):
        self.reseau(HTTPError("u", 404, "Not Found", {}, None))
        self.assertEqual(sb.art_search("zzz")[1], set())
        self.assertEqual(json.loads(sb.ART_CACHE_FILE.read_text(encoding="utf-8"))["zzz"]["prints"], [])

    def test_mot_avec_espaces_entre_guillemets(self):
        self.reseau(page([]))
        sb.art_search(" Black  Cat ")
        self.assertIn("q=art%3A%22black+cat%22", self.urls[0])
        self.assertIn("unique=prints", self.urls[0])
        self.assertIn("black cat", json.loads(sb.ART_CACHE_FILE.read_text(encoding="utf-8")))

    def test_reseau_indisponible_sans_cache_arrete(self):
        self.reseau(OSError("pas de réseau"))
        with self.assertRaises(SystemExit):
            sb.art_search("cat")
        self.assertFalse(sb.ART_CACHE_FILE.exists())

    def test_cache_invalide_arrete_sans_ecraser(self):
        sb.ART_CACHE_FILE.write_text("{oups", encoding="utf-8")
        with self.assertRaises(SystemExit):
            sb.art_search("cat")
        self.assertEqual(sb.ART_CACHE_FILE.read_text(encoding="utf-8"), "{oups")


if __name__ == "__main__":
    unittest.main()
