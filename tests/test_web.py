"""Serveur commun (controleurs/serveur.py) et page web de l'atelier (controleurs/web.py) : vrais serveurs sur
127.0.0.1, port libre."""

import http.client
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import quote

from aide import carte

import atelier as at
from controleurs import atelier as ca
from controleurs import config, deck, donnees, serveur, vault, web
from controleurs.entrees import PARSEURS


def lancer(test, server):
    """Lance server dans un fil et le ferme à la fin du test ; rend son port."""
    t = threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True)
    t.start()
    test.addCleanup(t.join)
    test.addCleanup(server.server_close)
    test.addCleanup(server.shutdown)
    return server.server_address[1]


def req(port, method, path, body=None, host="", token=None, longueur=None):
    """(statut, type, corps) ; host="" : l'hôte attendu, None : pas d'en-tête Host ; longueur : Content-Length
    envoyé à la place de la vraie."""
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    c.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
    if host is not None:
        c.putheader("Host", host or f"127.0.0.1:{port}")
    if token:
        c.putheader("X-Token", token)
    data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8") if body is not None else b""
    c.putheader("Content-Length", str(len(data) if longueur is None else longueur))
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
            if chemin == "/image.png":  # hors de /api/ : sans jeton, corps et type donnés tels quels
                return 200, b"\x89PNG", "image/png"
            if chemin == "/api/refus":
                return 404, "carte introuvable"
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

    def test_reponse_brute_et_chemin_hors_api_sans_jeton(self):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        c.request("GET", "/image.png")
        r = c.getresponse()
        self.assertEqual((r.status, r.getheader("Content-Type"), r.read()), (200, "image/png", b"\x89PNG"))
        c.close()
        self.assertEqual(req(self.port, "GET", "/api/refus", token=self.token)[::2], (404, "carte introuvable"))
        self.assertEqual(req(self.port, "GET", "/api/refus")[0], 403)  # /api/ : jeton toujours exigé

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
        # rfile.read(-1) attendrait la fermeture de la connexion : refusé tout de suite
        self.assertEqual(req(self.port, "POST", "/api/echo", {"x": 1}, token=self.token, longueur=-1)[0], 400)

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

    def test_type_de_fichier_inconnu_arrete_au_lancement(self):
        with self.assertRaisesRegex(ValueError, "logo.svg"):
            serveur.creer(0, {"/logo.svg": Path("logo.svg")}, lambda *a: None)


CARTES = {
    c["name"].lower(): c
    for c in (
        carte("Grandmother Goby", "Legendary Creature — Goblin", ""),
        carte("Grizzly Bears", "Creature — Bear", ""),
        {**carte("Sol Ring", "Artifact", "{T}: Add {C}{C}."), "cmc": 1},
        {**carte("Wrath of God", "Sorcery", "Destroy all creatures."), "cmc": 4, "edhrec": 3},
        carte("Llanowar Elves", "Creature — Elf Druid", "", identity="G"),
    )
}
GOBY = {"commandant": ["Grandmother Goby"], "buts": [], "options": []}


class Dossiers(unittest.TestCase):
    """Dossiers temporaires (decklist/, originaux/, rapports/, config/decks.json) et serveur de la page."""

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
        self.racine, self.decks = racine, racine / "config" / "decks.json"
        self.decks.parent.mkdir()
        self.decks.write_text(json.dumps({"Final": GOBY}), encoding="utf-8")
        for p in (
            mock.patch.object(donnees, "ROOT", racine),
            mock.patch.object(vault, "ROOT", racine),
            mock.patch.object(config, "DECKS_FILE", self.decks),
            mock.patch.object(config, "load_commanders", return_value={}),
            mock.patch.object(
                config, "load_choix", return_value={"suggestions_bannies": {}, "suggestions_bannies_partout": []}
            ),
            mock.patch.object(at, "synergie", return_value=[{"name": "Wrath of God", "syn": ["thème", "sorts"]}]),
        ):
            p.start()
            self.addCleanup(p.stop)
        cartes = {k: {**c, "prints": [], "kw": []} for k, c in CARTES.items()}  # champs lus par aides_cartes
        aides = ca.aides(at.aides_cartes(cartes))
        server, self.actions = web.make_server(0, CARTES, {}, lambda n: CARTES.get(n.lower()), aides)
        self.addCleanup(self.actions.arreter)
        self.port = lancer(self, server)
        self.token = jeton(self.port)

    def api(self, chemin, body=None):
        """(statut, réponse JSON ou texte d'erreur) d'un appel de l'API avec le jeton."""
        st, ctype, corps = req(self.port, "POST" if body is not None else "GET", chemin, body, token=self.token)
        return st, json.loads(corps) if ctype == "application/json" else corps

    def fiches(self):
        return json.loads(self.decks.read_text(encoding="utf-8"))


class PageAtelier(Dossiers):
    """Accueil (decks de decklist/ et de originaux/, nouveau deck) et fiche d'un deck ; dossiers temporaires."""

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

    def test_fiche_lue_avec_le_resume(self):
        st, f = self.api("/api/fiche?deck=Final")
        self.assertEqual(st, 200)
        self.assertEqual((f["nom"], f["commandant"], f["buts"], f["options"]), ("Final", ["Grandmother Goby"], [], []))
        self.assertEqual(f["resume"], {"cartes": 1, "terrains": 0, "mv": 1.0})
        self.assertEqual(f["passage"][1], "manabase")

    def test_changements_verifies_puis_enregistres(self):
        st, f = self.api("/api/fiche", {"deck": "Final", "champ": "but", "valeur": "tribal Goblin"})
        self.assertEqual((st, f["ok"], f["message"], f["buts"]), (200, True, "enregistré", ["tribal Goblin"]))
        self.assertEqual(self.fiches()["Final"]["buts"], [{"sorte": "tribal", "nom": "Goblin"}])
        self.api("/api/fiche", {"deck": "Final", "champ": "options", "valeur": "--cout-max 6"})
        self.assertEqual(self.fiches()["Final"]["options"], ["--cout-max", "6"])
        _st, f = self.api("/api/fiche", {"deck": "Final", "champ": "retirer", "valeur": 0})
        self.assertEqual((f["ok"], f["buts"], self.fiches()["Final"]["buts"]), (True, [], []))

    def test_changement_refuse_ne_touche_pas_la_fiche(self):
        st, f = self.api("/api/fiche", {"deck": "Final", "champ": "commandant", "valeur": "Grizzly Bears"})
        self.assertEqual((st, f["ok"], f["commandant"]), (200, False, ["Grandmother Goby"]))
        self.assertIn("ne peut pas être commandant", f["message"])
        self.assertEqual(self.fiches(), {"Final": GOBY})

    def test_deck_ou_champ_inconnu_refuse(self):
        # le nom du deck sert à construire des chemins : seul un deck de la liste passe
        for nom in ("../config/decks", "Absent"):
            self.assertEqual(self.api(f"/api/fiche?deck={nom}"), (400, f"deck inconnu : {nom}"))
            self.assertEqual(self.api("/api/fiche", {"deck": nom, "champ": "but", "valeur": "x"})[0], 400)
        self.assertEqual(self.api("/api/fiche", {"deck": "Final", "champ": "fichier", "valeur": "x"})[0], 400)
        self.assertEqual(self.api("/api/fiche", {"deck": "Final", "champ": "retirer", "valeur": "un"})[0], 400)
        self.assertEqual(self.fiches(), {"Final": GOBY})

    def test_nouveau_deck_cree_sa_liste_et_sa_fiche(self):
        self.assertEqual(
            self.api("/api/nouveau", {"nom": "Gobelins", "commandant": "grandmother goby"}), (200, {"nom": "Gobelins"})
        )
        self.assertEqual((self.racine / "originaux" / "Gobelins.txt").read_text(encoding="utf-8"), "")
        self.assertEqual(self.fiches()["Gobelins"], GOBY)
        st, f = self.api("/api/fiche?deck=Gobelins")
        self.assertEqual((st, f["resume"]["cartes"]), (200, 0))

    def generer(self, **k):
        """POST /api/generer avec une génération factice (controleurs/atelier.generer est testé à part)."""
        f = {**GOBY, "buts": [{"sorte": "tribal", "nom": "Goblin"}]}
        with mock.patch.object(ca, "generer", return_value=(f, [CARTES["sol ring"]])) as generer:
            reponse = self.api("/api/generer", {"nom": "Gob", "commandant": "Grandmother Goby", **k})
        return reponse, generer

    def test_deck_genere_cree_seulement_sur_le_jeton_de_la_proposition(self):
        (st, p), generer = self.generer(mecanique="gobelins", essentielles="Sol Ring")
        self.assertEqual(st, 200)
        self.assertEqual((p["nom"], p["buts"], p["cartes"]), ("Gob", ["tribal Goblin"], ["Sol Ring"]))
        self.assertEqual(generer.call_args.args[2:4], ("gobelins", "Sol Ring"))
        self.assertFalse((self.racine / "originaux" / "Gob.txt").exists())  # rien d'écrit avant la validation
        self.assertEqual(self.api("/api/nouveau", {"jeton": p["jeton"]}), (200, {"nom": "Gob"}))
        self.assertEqual((self.racine / "originaux" / "Gob.txt").read_text(encoding="utf-8"), "1 Sol Ring\n")
        self.assertEqual(self.fiches()["Gob"]["buts"], [{"sorte": "tribal", "nom": "Goblin"}])
        # jeton consommé : une seconde création est refusée
        st, texte = self.api("/api/nouveau", {"jeton": p["jeton"]})
        self.assertEqual(st, 400)
        self.assertIn("périmée", texte)

    def test_jeton_inconnu_ou_perime_refuse(self):
        self.assertEqual(self.api("/api/nouveau", {"jeton": "x"})[0], 400)  # aucune proposition
        (_st, p), _g = self.generer()
        (_st, p2), _g = self.generer()  # une seule proposition gardée : la première est périmée
        self.assertEqual(self.api("/api/nouveau", {"jeton": p["jeton"]})[0], 400)
        self.assertEqual(self.api("/api/nouveau", {"jeton": "x"})[0], 400)
        self.assertEqual(sorted(p.name for p in (self.racine / "originaux").iterdir()), ["Final.txt", "Neuf.txt"])
        self.assertEqual(self.api("/api/nouveau", {"jeton": p2["jeton"]}), (200, {"nom": "Gob"}))

    def test_generer_exige_le_jeton_de_session(self):
        corps = {"nom": "Gob", "commandant": "Grandmother Goby", "mecanique": "x"}
        self.assertEqual(req(self.port, "POST", "/api/generer", corps)[0], 403)
        self.assertEqual(req(self.port, "POST", "/api/nouveau", {"jeton": "x"})[0], 403)

    def commentaires(self):
        fichier = self.racine / "config" / "commentaires.json"
        p = mock.patch.object(config, "CONFIG_FILE", fichier.with_name("sets_config.json"))  # jamais le vrai config/
        p.start()
        self.addCleanup(p.stop)
        return fichier

    def test_commentaire_ajoute_puis_retire(self):
        fichier = self.commentaires()
        self.assertEqual(self.api("/api/commentaires?deck=Final"), (200, {"commentaires": {}}))
        st, r = self.api("/api/commentaires", {"deck": "Final", "carte": "sol ring", "texte": " Toujours "})
        self.assertEqual((st, r), (200, {"commentaires": {"Sol Ring": ["Toujours"]}}))  # nom Scryfall
        self.assertEqual(json.loads(fichier.read_text(encoding="utf-8")), {"Final": {"Sol Ring": ["Toujours"]}})
        corps = {"deck": "Final", "carte": "Sol Ring", "texte": "Toujours", "retirer": True}
        self.assertEqual(self.api("/api/commentaires", corps), (200, {"commentaires": {}}))

    def test_commentaire_refuse_sans_rien_ecrire(self):
        fichier = self.commentaires()
        for corps, motif in (
            ({"deck": "Final", "carte": "Carte Inconnue", "texte": "x"}, "carte inconnue"),
            ({"deck": "Final", "carte": "Sol Ring", "texte": "x" * 1001}, "trop long"),
            ({"deck": "Final", "carte": "Sol Ring", "texte": "  "}, "vide"),
            ({"deck": "Final", "carte": "Sol Ring", "texte": "absent", "retirer": True}, "introuvable"),
        ):
            st, texte = self.api("/api/commentaires", corps)
            self.assertEqual(st, 400)
            self.assertIn(motif, texte)
        self.assertEqual(self.api("/api/commentaires?deck=Inconnu")[0], 400)
        self.assertFalse(fichier.exists())

    def test_commentaires_exigent_le_jeton_de_session(self):
        self.commentaires()
        self.assertEqual(req(self.port, "GET", "/api/commentaires?deck=Final")[0], 403)
        corps = {"deck": "Final", "carte": "Sol Ring", "texte": "x"}
        self.assertEqual(req(self.port, "POST", "/api/commentaires", corps)[0], 403)
        self.assertEqual(req(self.port, "POST", "/api/commentaires", corps, host="evil.test", token=self.token)[0], 403)

    def test_nouveau_deck_refuse(self):
        for nom, cmd, erreur in (
            ("final", "Grandmother Goby", "existe déjà"),
            ("../x", "Grandmother Goby", "nom :"),
            ("Ours", "Grizzly Bears", "ne peut pas être commandant"),
        ):
            st, texte = self.api("/api/nouveau", {"nom": nom, "commandant": cmd})
            self.assertEqual(st, 400, nom)
            self.assertIn(erreur, texte)
        self.assertEqual(sorted(p.name for p in (self.racine / "originaux").iterdir()), ["Final.txt", "Neuf.txt"])
        self.assertEqual(self.fiches(), {"Final": GOBY})

    def completions(self, champ, texte):
        st, props = self.api(f"/api/completer?champ={champ}&texte={quote(texte)}")
        self.assertEqual(st, 200)
        return [p["valeur"] for p in props]

    def test_completion_des_champs(self):
        # mêmes propositions que l'atelier du terminal ; la valeur est le texte entier du champ une fois choisie
        self.assertEqual(self.completions("commandant", "grand"), ["Grandmother Goby"])
        self.assertEqual(self.completions("but", "tribal gob"), ["tribal Goblin"])
        self.assertEqual(self.completions("options", "--gate --tribal Be"), ["--gate --tribal Bear"])
        opts = self.completions("options", "--gate --cout-m")
        self.assertEqual(sorted(opts), ["--gate --cout-max", "--gate --cout-min"])
        self.assertNotIn("--interactif", self.completions("options", "--inter"))
        self.assertEqual(self.api("/api/completer?champ=fichier&texte=x"), (400, "champ inconnu : fichier"))

    def ajout(self, carte, delta, filtre=""):
        return self.api("/api/ajout", {"deck": "Final", "carte": carte, "delta": delta, "filtre": filtre})

    def test_ajout_de_cartes(self):
        st, p = self.api("/api/ajout?deck=Final&filtre=wrath")
        self.assertEqual((st, p["nom"], p["compte"], p["taille"]), (200, "Final", 1, 99))
        self.assertEqual(p["gauche"], [{"name": "Wrath of God", "rang": 3, "type": "Sorcery", "au_deck": False}])
        self.assertEqual(p["droite"], [{"name": "Wrath of God", "syn": ["thème", "sorts"]}])
        st, p = self.ajout("Wrath of God", 1, "wrath")
        self.assertEqual((st, p["ok"], p["message"], p["compte"]), (200, True, "ajoutée : Wrath of God", 2))
        self.assertTrue(p["gauche"][0]["au_deck"])
        self.assertEqual(p["courbe"], [0, 1, 0, 0, 1, 0, 0, 0])
        liste = self.racine / "originaux" / "Final.txt"
        self.assertEqual(liste.read_text(encoding="utf-8"), "1 Sol Ring\n1 Wrath of God\n")
        _st, p = self.ajout("Wrath of God", 1)
        self.assertEqual((p["ok"], p["compte"]), (False, 2))
        self.assertIn("déjà dans le deck", p["message"])
        _st, p = self.ajout("Sol Ring", -1)
        self.assertEqual((p["ok"], liste.read_text(encoding="utf-8")), (True, "1 Wrath of God\n"))

    def test_liste_changee_hors_de_la_page_relue(self):
        self.api("/api/ajout?deck=Final")
        liste = self.racine / "originaux" / "Final.txt"
        liste.write_text("1 Sol Ring\n1 Grizzly Bears\n", encoding="utf-8")  # atelier du terminal, chaîne...
        _st, p = self.ajout("Wrath of God", 1)
        self.assertEqual(p["compte"], 3)
        self.assertEqual(liste.read_text(encoding="utf-8"), "1 Sol Ring\n1 Grizzly Bears\n1 Wrath of God\n")

    def test_ajout_refuse(self):
        liste = self.racine / "originaux" / "Final.txt"
        for corps, erreur in (
            ({"deck": "Final", "carte": "Llanowar Elves", "delta": 1}, "ni jouable"),  # hors de l'identité
            ({"deck": "Final", "carte": "Carte Inconnue", "delta": 1}, "ni jouable"),
            ({"deck": "Final", "carte": "Sol Ring", "delta": 2}, "delta"),
            ({"deck": "Final", "carte": "Sol Ring", "delta": True}, "delta"),
            ({"deck": "../config/decks", "carte": "Sol Ring", "delta": 1}, "deck inconnu"),
        ):
            st, texte = self.api("/api/ajout", corps)
            self.assertEqual(st, 400, corps)
            self.assertIn(erreur, texte)
        self.assertEqual(liste.read_text(encoding="utf-8"), "1 Sol Ring\n")


# faux lanceur.py : écrit sa ligne, attend ATTENTE secondes, sort en échec (3) pour l'équilibrage
FAUX_LANCEUR = [
    sys.executable,
    "-c",
    (
        "import os, sys, time; print('lignes', sys.argv[1:]); time.sleep(float(os.environ.get('ATTENTE', '0')));"
        " sys.exit(3 if sys.argv[1] == 'equilibrage' else 0)"
    ),
]


class Actions(Dossiers):
    """Actions de la fiche : sous-processus (faux lanceur.py), journal suivi, une à la fois par deck."""

    def setUp(self):
        super().setUp()
        self.historique = []
        for p in (
            mock.patch.object(web, "LANCER", FAUX_LANCEUR),
            mock.patch.object(deck, "log", self.historique.append),
        ):
            p.start()
            self.addCleanup(p.stop)

    def lancer_action(self, action, *, presse_papier=False):
        st, j = self.api("/api/action", {"deck": "Final", "action": action, "presse_papier": presse_papier})
        self.assertEqual(st, 200, j)
        fin = time.monotonic() + 10
        while not j["fini"] and time.monotonic() < fin:
            time.sleep(0.05)
            j = self.api("/api/journal?deck=Final")[1]
        return j

    def test_parseurs_des_actions_ceux_des_entrees(self):
        self.assertEqual(web.PARSEURS_ACTIONS, {e: PARSEURS[e] for e, _l in at.ACTIONS.values()})
        self.assertEqual(
            web.COPIENT,
            {
                e
                for e, f in PARSEURS.items()
                if f and e in web.PARSEURS_ACTIONS and "--no-clipboard" in f().format_usage()
            },
        )

    def test_action_lancee_et_suivie(self):
        self.assertEqual(self.api("/api/journal?deck=Final"), (200, {}))
        j = self.lancer_action("c")
        self.assertEqual((j["fini"], j["code"]), (True, 0))
        liste = str(self.racine / "originaux" / "Final.txt")
        self.assertIn(f"'chaine', '{liste}', '--commander', 'Grandmother Goby', '--no-clipboard'", j["texte"])
        self.assertNotIn("--interactif", j["texte"])  # pas d'écrans à cocher dans le navigateur
        self.assertTrue(j["cmd"].startswith("lanceur.py chaine "))
        self.assertEqual(self.historique, [["chaine", liste, "--commander", "Grandmother Goby"]])

    def test_presse_papier_et_code_de_sortie(self):
        j = self.lancer_action("v", presse_papier=True)
        self.assertNotIn("--no-clipboard", j["texte"])
        self.assertIn("'--ecraser'", j["texte"])  # valider met decklist/ à jour, même relue
        j = self.lancer_action("m")  # la manabase ne copie jamais : pas d'option --no-clipboard
        self.assertNotIn("--no-clipboard", j["texte"])
        self.assertEqual(j["code"], 0)
        self.assertEqual(self.lancer_action("e")["code"], 3)

    def test_une_action_a_la_fois_par_deck_puis_arret(self):
        with mock.patch.dict(os.environ, {"ATTENTE": "30"}):
            self.assertEqual(self.api("/api/action", {"deck": "Final", "action": "t", "presse_papier": False})[0], 200)
            st, texte = self.api("/api/action", {"deck": "Final", "action": "c", "presse_papier": False})
        self.assertEqual(st, 400)
        self.assertIn("tourne déjà", texte)
        self.assertFalse(self.api("/api/journal?deck=Final")[1]["fini"])
        proc = self.actions.en_cours["Final"][1]
        self.actions.arreter()  # arrêt du serveur : l'action en cours est arrêtée
        self.assertIsNotNone(proc.poll())
        self.assertEqual(len(self.historique), 1)

    def test_action_refusee(self):
        for corps, erreur in (
            ({"deck": "Final", "action": "x", "presse_papier": False}, "action inconnue"),
            ({"deck": "Final", "action": "c", "presse_papier": "non"}, "presse_papier"),
            ({"deck": "../config/decks", "action": "c", "presse_papier": False}, "deck inconnu"),
        ):
            st, texte = self.api("/api/action", corps)
            self.assertEqual(st, 400, corps)
            self.assertIn(erreur, texte)
        self.assertEqual(self.historique, [])
