"""Index Scryfall en lecture seule : ni téléchargement ni reconstruction (les tests sur l'index réel s'en servent)."""
import contextlib
import gzip
import io
import json
import os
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


class TelechargementTronque(unittest.TestCase):
    """Connexion fermée avant la fin : le cache et sa méta restent ceux d'avant, --refresh pourra réessayer."""

    class Reponse:
        def __init__(self, morceaux, manquants):
            self.morceaux, self.length = list(morceaux), manquants

        def read(self, n):
            return self.morceaux.pop(0) if self.morceaux else b""

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def setUp(self):
        self._dossier = tempfile.TemporaryDirectory()
        self.addCleanup(self._dossier.cleanup)
        self.dir = Path(self._dossier.name)
        noms = ("CACHE_FILE", "META_FILE", "ensure_complement", "get_bulk_info", "urlopen")
        for n in noms:
            self.addCleanup(setattr, donnees, n, getattr(donnees, n))
        donnees.CACHE_FILE = self.dir / "bulk.jsonl.gz"
        donnees.META_FILE = self.dir / "bulk.jsonl.gz.meta.json"
        donnees.CACHE_FILE.write_bytes(b"ancien")
        donnees.META_FILE.write_text('{"updated_at": "hier"}', encoding="utf-8")
        donnees.ensure_complement = lambda **k: None
        donnees.get_bulk_info = lambda: {"url": "https://x", "size": 10, "updated_at": "aujourd'hui"}

    def telecharger(self, manquants):
        donnees.urlopen = lambda *a, **k: self.Reponse([b"abc", b"de"], manquants)
        with contextlib.redirect_stdout(io.StringIO()):
            donnees.download_bulk_file(force=True)

    def test_coupure_garde_l_ancien_cache(self):
        with self.assertRaises(OSError):
            self.telecharger(manquants=5)
        self.assertEqual(donnees.CACHE_FILE.read_bytes(), b"ancien")
        self.assertIn("hier", donnees.META_FILE.read_text(encoding="utf-8"))
        self.assertEqual(sorted(x.name for x in self.dir.iterdir()), ["bulk.jsonl.gz", "bulk.jsonl.gz.meta.json"])

    def test_complet_remplace_le_cache(self):
        self.telecharger(manquants=0)
        self.assertEqual(donnees.CACHE_FILE.read_bytes(), b"abcde")
        self.assertIn("aujourd'hui", donnees.META_FILE.read_text(encoding="utf-8"))


class Rulings(unittest.TestCase):
    """Bulk des rulings : jamais de fichier coupé, et un fichier illisible le dit au lieu de se taire."""
    ANCIEN = '[{"oracle_id": "a", "published_at": "2020-01-01", "comment": "ancien"}]'

    def setUp(self):
        self._dossier = tempfile.TemporaryDirectory()
        self.addCleanup(self._dossier.cleanup)
        self.dir = Path(self._dossier.name)
        for n in ("RULINGS_FILE", "RULINGS_META", "urlopen"):
            self.addCleanup(setattr, donnees, n, getattr(donnees, n))
        donnees.RULINGS_FILE = self.dir / "rulings.json"
        donnees.RULINGS_META = self.dir / "rulings.json.meta.json"
        donnees.RULINGS_FILE.write_text(self.ANCIEN, encoding="utf-8")
        donnees.RULINGS_META.write_text('{"updated_at": "hier"}', encoding="utf-8")

    def lire(self, version):
        index = json.dumps({"data": [{"type": "rulings", "updated_at": version, "download_uri": "https://x"}]})
        reponses = [index.encode(), b'[{"oracle_id": "b", "published_at": "2021-01-01", "comment": "neuf"}]']
        donnees.urlopen = lambda *a, **k: contextlib.nullcontext(io.BytesIO(reponses.pop(0)))
        sortie = io.StringIO()
        with contextlib.redirect_stdout(sortie):
            return donnees.download_rulings(), sortie.getvalue()

    def test_fichier_illisible_signale(self):
        donnees.RULINGS_FILE.write_text("[coupé", encoding="utf-8")
        res, sortie = self.lire("hier")                   # à jour : relu sans téléchargement
        self.assertIsNone(res)
        self.assertIn("Rulings illisibles", sortie)

    def test_ecriture_interrompue_garde_l_ancien_fichier(self):
        vrai = donnees.os.fsync
        self.addCleanup(setattr, donnees.os, "fsync", vrai)

        def plein(fd):
            raise OSError(28, "No space left on device")
        donnees.os.fsync = plein
        res, _ = self.lire("aujourd'hui")                 # nouvelle version : téléchargée, écriture en échec
        self.assertEqual(res, {"a": [{"date": "2020-01-01", "text": "ancien"}]})
        self.assertEqual(sorted(x.name for x in self.dir.iterdir()), ["rulings.json", "rulings.json.meta.json"])
        self.assertIn("hier", donnees.RULINGS_META.read_text(encoding="utf-8"))


class IndexEnMemoire(unittest.TestCase):
    """Index gardé dans le processus : relu seulement si force=True ou si une de ses sources change."""

    def setUp(self):
        self._dossier = tempfile.TemporaryDirectory()
        self.addCleanup(self._dossier.cleanup)
        self.dir = Path(self._dossier.name)
        for n in ("ROOT", "CACHE_FILE", "COMPLEMENT_FILE", "load_index", "_shared_raw", "save_index", "_INDEX"):
            self.addCleanup(setattr, donnees, n, getattr(donnees, n))
        donnees.ROOT = self.dir
        donnees.CACHE_FILE = self.dir / "bulk.jsonl.gz"
        donnees.CACHE_FILE.write_bytes(b"bulk")
        donnees.COMPLEMENT_FILE = self.dir / "absent.json"
        donnees._INDEX = {}
        self.lectures = 0

        def lire(*_):                       # index sur disque : relu en entier à chaque lecture
            self.lectures += 1
            return {"sol ring": {"name": "Sol Ring", "text": "", "type": "Artifact"}}, {"anneau": "sol ring"}
        donnees.load_index = lire
        donnees._shared_raw = lire                   # force=True : reconstruit depuis le bulk
        donnees.save_index = lambda *a: None

    def charger(self, **opts):
        with contextlib.redirect_stdout(io.StringIO()):
            return donnees.get_shared_index(**opts)

    def test_lu_une_fois_et_copie_pour_chaque_appelant(self):
        oracle, alias = self.charger()
        oracle["ajout"] = {"name": "Ajout"}                 # comme deck._cards : clés ajoutées par l'appelant
        del alias["anneau"]
        oracle2, alias2 = self.charger()
        self.assertEqual(self.lectures, 1)
        self.assertNotIn("ajout", oracle2)
        self.assertEqual(alias2, {"anneau": "sol ring"})

    def test_force_relit(self):
        self.charger()
        self.charger(force=True)
        self.assertEqual(self.lectures, 2)

    def test_carte_maison_ajoutee_ou_modifiee_relit(self):
        self.charger()
        (self.dir / "custom").mkdir()
        carte = self.dir / "custom" / "Chat.txt"
        carte.write_text("Nom: Chat\nType: Creature", encoding="utf-8")
        self.assertIn("chat", self.charger()[0])
        carte.write_text("Nom: Chat\nType: Legendary Creature", encoding="utf-8")
        st = carte.stat()
        os.utime(carte, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000))   # même seconde : mtime forcé
        self.assertEqual(self.charger()[0]["chat"]["type"], "Legendary Creature")
        self.assertEqual(self.lectures, 3)

    def test_bulk_remplace_relit(self):
        self.charger()
        donnees.CACHE_FILE.write_bytes(b"bulk plus recent")
        self.charger()
        self.assertEqual(self.lectures, 2)


if __name__ == "__main__":
    unittest.main()
