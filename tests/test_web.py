"""Serveur commun (controleurs/serveur.py) et page web de l'atelier (controleurs/web.py) : vrais serveurs sur
127.0.0.1, port libre."""

import http.client
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import aide

from controleurs import donnees, serveur, web


def lancer(test, server):
    """Lance server dans un fil et le ferme à la fin du test ; rend son port."""
    t = threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True)
    t.start()
    test.addCleanup(t.join)
    test.addCleanup(server.server_close)
    test.addCleanup(server.shutdown)
    return server.server_address[1]


def req(port, method, path, body=None, host="", token=None):
    """(statut, type, corps) ; host="" : l'hôte attendu, None : pas d'en-tête Host."""
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    c.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
    if host is not None:
        c.putheader("Host", host or f"127.0.0.1:{port}")
    if token:
        c.putheader("X-Token", token)
    data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8") if body is not None else b""
    c.putheader("Content-Length", str(len(data)))
    c.endheaders(data)
    r = c.getresponse()
    out = (r.status, r.getheader("Content-Type"), r.read().decode("utf-8"))
    c.close()
    return out


def jeton(port):
    return json.loads(req(port, "GET", "/api/session")[2])["token"]


class Serveur(unittest.TestCase):
    """Règles communes : hôte exact, jeton, liste fermée de fichiers, codes d'erreur."""

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        page = Path(d.name) / "page.html"
        page.write_text("<!DOCTYPE html>", encoding="utf-8")

        def get(chemin, q):
            erreurs = {"/api/400": ValueError("mauvaise valeur"), "/api/500": OSError("disque illisible")}
            if chemin in erreurs:
                raise erreurs[chemin]
            if chemin == "/api/bug":
                raise ZeroDivisionError
            return {"q": q} if chemin == "/api/echo" else None

        def post(chemin, data):
            return {"recu": data["x"]} if chemin == "/api/echo" else None

        self.port = lancer(self, serveur.creer(0, {"/": page}, get, post, session=lambda: {"titre": "t"}))
        self.token = jeton(self.port)

    def test_hote_exact_exige(self):
        self.assertEqual(req(self.port, "GET", "/api/session", host=f"localhost:{self.port}")[0], 200)
        for host in (None, f"evil.example:{self.port}", f"LOCALHOST:{self.port}", "127.0.0.1"):
            self.assertEqual(req(self.port, "GET", "/api/session", host=host)[0], 403, host)
            self.assertEqual(req(self.port, "GET", "/", host=host)[0], 403, host)
            self.assertEqual(req(self.port, "POST", "/api/echo", {"x": 1}, host=host, token=self.token)[0], 403)

    def test_jeton_exige_sur_l_api_et_les_post(self):
        self.assertEqual(json.loads(req(self.port, "GET", "/api/session")[2])["titre"], "t")
        for token in (None, "faux"):
            self.assertEqual(req(self.port, "GET", "/api/echo", token=token)[0], 403)
            self.assertEqual(req(self.port, "POST", "/api/echo", {"x": 1}, token=token)[0], 403)
        st, ctype, corps = req(self.port, "GET", "/api/echo?a=1&b=2", token=self.token)
        self.assertEqual((st, ctype, json.loads(corps)), (200, "application/json", {"q": {"a": "1", "b": "2"}}))
        self.assertEqual(json.loads(req(self.port, "POST", "/api/echo", {"x": 3}, token=self.token)[2]), {"recu": 3})

    def test_seuls_les_fichiers_de_la_liste(self):
        self.assertEqual(req(self.port, "GET", "/")[:2], (200, "text/html; charset=utf-8"))
        for chemin in ("/page.html", "/../page.html", "/api/inconnu"):
            self.assertEqual(req(self.port, "GET", chemin, token=self.token)[0], 404, chemin)
        self.assertEqual(req(self.port, "POST", "/api/inconnu", {}, token=self.token)[0], 404)

    def test_erreurs_de_requete_400_de_fichier_500(self):
        self.assertEqual(req(self.port, "GET", "/api/400", token=self.token)[::2], (400, "mauvaise valeur"))
        self.assertEqual(req(self.port, "GET", "/api/500", token=self.token)[::2], (500, "disque illisible"))
        self.assertEqual(req(self.port, "POST", "/api/echo", b"pas du json", token=self.token)[0], 400)
        self.assertEqual(req(self.port, "POST", "/api/echo", {"y": 1}, token=self.token)[0], 400)  # clé absente

    def test_un_bug_n_est_pas_maquille_en_erreur_de_requete(self):
        # une exception imprévue n'est ni 400 ni 500 : le serveur coupe la connexion et garde la trace
        with mock.patch("sys.stderr"), self.assertRaises(http.client.RemoteDisconnected):
            req(self.port, "GET", "/api/bug", token=self.token)

    def test_aucun_port_libre(self):
        with (
            mock.patch.object(serveur, "ThreadingHTTPServer", side_effect=OSError("occupé")),
            self.assertRaisesRegex(SystemExit, "Aucun port libre"),
        ):
            serveur.creer(9000, {}, lambda *a: None)


class PageAtelier(unittest.TestCase):
    """Page d'accueil : decks de decklist/ et de originaux/ avec leur dernier passage."""

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        racine = Path(d.name)
        for dossier, noms in (("decklist", ["Final"]), ("originaux", ["Final", "Neuf"]), ("rapports", [])):
            (racine / dossier).mkdir()
            for n in noms:
                (racine / dossier / f"{n}.txt").write_text("1 Sol Ring\n", encoding="utf-8")
        rap = racine / "rapports" / "Final.manabase.json"
        rap.write_text("{}", encoding="utf-8")
        os.utime(rap, (1_800_000_000, 1_800_000_000))
        p = mock.patch.object(donnees, "ROOT", racine)
        p.start()
        self.addCleanup(p.stop)
        self.port = lancer(self, web.make_server(0))

    def test_liste_des_decks(self):
        st, _t, corps = req(self.port, "GET", "/api/decks", token=jeton(self.port))
        self.assertEqual(st, 200)
        decks = json.loads(corps)
        self.assertEqual([(d["nom"], d["en_cours"]) for d in decks], [("Final", False), ("Neuf", True)])
        self.assertEqual(decks[0]["passage"][1], "manabase")
        self.assertIsNone(decks[1]["passage"])

    def test_fichiers_de_la_page(self):
        for chemin, ctype in (
            ("/", "text/html; charset=utf-8"),
            ("/atelier.css", "text/css; charset=utf-8"),
            ("/atelier.js", "text/javascript; charset=utf-8"),
            ("/commun.js", "text/javascript; charset=utf-8"),
        ):
            self.assertEqual(req(self.port, "GET", chemin)[:2], (200, ctype), chemin)

    def test_pas_de_html_dans_le_code(self):
        for module in (serveur, web):
            source = Path(module.__file__).read_text(encoding="utf-8")
            for balise in ("<div", "<html", "<style", "<script", "<tr", "<td"):
                self.assertNotIn(balise, source)
