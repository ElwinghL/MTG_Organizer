"""Page d'aperçu des impressions (apercu_prints.py) et choix du deck (scryfall_bulk.find_deck).
Tout se passe dans des dossiers temporaires : ni decklist/ ni config/ ne sont touchés."""

import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import aide
from test_illustration import impression

import apercu_prints as ap
import homogeneise_sets as hs
import sets_config as sc
from controleurs import apercu as ca
from controleurs import config, donnees
from controleurs import vault as cv

CARTES = {
    "sol ring": {"name": "Sol Ring", "type": "Artifact", "prints": []},
    "fire // ice": {"name": "Fire // Ice", "type": "Instant", "prints": []},
    "island": {"name": "Island", "type": "Basic Land — Island", "prints": []},
}


def find(n):
    return CARTES.get(n.lower().replace(" / ", " // "))


CFG = {"favoris": ["sta"], "terrains": "sos", "impressions": {"fire // ice": ["mh2", "290"]}}


class Origine(unittest.TestCase):
    def test_impression_choisie(self):
        self.assertEqual(ap.origin("fire // ice", "MH2", "290", CFG), "choisi")

    def test_terrain_de_base_dans_le_set_des_terrains(self):
        self.assertEqual(ap.origin("island", "SOS", "280", CFG), "force")

    def test_set_favori(self):
        self.assertEqual(ap.origin("fire // ice", "STA", "1", CFG), "prefere")

    def test_algo_et_sans_set(self):
        self.assertEqual(ap.origin("fire // ice", "MH2", "1", CFG), "algo")
        self.assertEqual(ap.origin("fire // ice", None, None, CFG), "aucune")


class ClassementSelonLesReglages(unittest.TestCase):
    """Bordures de la page (vert / orange / rouge) : celles des réglages esthétiques de l'utilisateur."""

    def regler(self, esthetique, **sets):
        return hs.reglages(sc.normalise({"esthetique": esthetique, **sets}))

    def test_defauts_neutres_tout_accepte_sauf_numerique(self):
        rg = hs.reglages(sc.DEFAULTS)
        carte = {"name": "Ours", "type": "Creature — Bear"}
        self.assertEqual(ap.classify(impression("m21", "1", border_color="borderless"), carte, rg)[0], "ok")
        self.assertEqual(
            ap.classify(impression("m21", "1", digital=True), carte, rg), ("bad", "jamais (numerique oui)")
        )

    def test_qui_aime_le_borderless(self):
        rg = self.regler({"cartes": {"bordure": {"favoriser": ["borderless"], "second": ["black"]}}})
        carte = {"name": "Ours", "type": "Creature — Bear"}
        self.assertEqual(ap.classify(impression("m21", "1", border_color="borderless"), carte, rg)[0], "ok")
        self.assertEqual(ap.classify(impression("m21", "2"), carte, rg), ("mid", "second choix (bordure black)"))

    def test_famille_des_terrains_et_set_favori(self):
        rg = self.regler(
            {"terrains": {"effets": {"ecarter": ["*"]}, "favoris_acceptent_tout": False}},
            favoris=["sta"],
        )
        legendaire = impression("sta", "1", frame_effects=["legendary"])
        self.assertEqual(ap.classify(legendaire, {"name": "Lieu", "type": "Land"}, rg)[0], "bad")
        self.assertEqual(ap.classify(legendaire, {"name": "Sort", "type": "Instant"}, rg)[0], "ok")

    def test_style_favori_des_cailloux(self):
        style = {"sets": ["cmm"], "si": {"bordure": "borderless", "effets": "inverted"}}
        rg = self.regler({"cartes": {"bordure": {"ecarter": ["borderless"]}}, "cailloux": {"favoris": [style]}})
        p = impression("cmm", "9", border_color="borderless", frame_effects=["inverted"])
        caillou = {"name": "Caillou", "type": "Artifact", "produced": {"C"}}
        self.assertEqual(ap.classify(p, caillou, rg), ("ok", "style favori"))
        self.assertEqual(ap.classify(p, {"name": "Vase", "type": "Artifact"}, rg)[0], "bad")

    def test_deux_configs_en_parallele_sans_etat_partage(self):
        # l'aperçu sert ses requêtes sans verrou : une config lue pour une requête ne doit rien changer pour une
        # autre requête servie en même temps avec une autre config
        carte = {
            "name": "Ours",
            "type": "Creature — Bear",
            "prints": [impression("m21", "1", border_color="borderless")],
        }
        cfg_ok = sc.normalise({"esthetique": {"cartes": {"bordure": {"favoriser": ["borderless"]}}}})
        cfg_non = sc.normalise({"esthetique": {"cartes": {"bordure": {"ecarter": ["borderless"]}}}})
        avant = ap.card_prints(carte, {}, cfg_ok)
        ap.card_prints(carte, {}, cfg_non)
        self.assertEqual(ap.card_prints(carte, {}, cfg_ok), avant)
        self.assertEqual(avant[0]["prints"][0]["cls"], "ok")
        self.assertEqual(ap.card_prints(carte, {}, cfg_non)[0]["prints"][0]["cls"], "bad")


class ReecritureDeLaDecklist(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.deck = Path(self._d.name) / "deck.txt"

    def tearDown(self):
        self._d.cleanup()

    def test_toutes_les_lignes_de_la_carte_changent_le_reste_non(self):
        self.deck.write_text(
            "1 Sol Ring (CMM) 1\n1 Fire / Ice (MH2) 1 *F*\n\nSIDEBOARD:\n2 Fire / Ice\n", encoding="utf-8"
        )
        self.assertEqual(ca.rewrite_line(self.deck, "fire // ice", "mh2", "290", find), 2)
        self.assertEqual(
            self.deck.read_text(encoding="utf-8"),
            "1 Sol Ring (CMM) 1\n1 Fire / Ice (MH2) 290 *F*\n\nSIDEBOARD:\n2 Fire / Ice (MH2) 290\n",
        )

    def test_sans_saut_de_ligne_final_conserve(self):
        self.deck.write_text("1 Sol Ring (CMM) 1", encoding="utf-8")
        ca.rewrite_line(self.deck, "sol ring", "sld", "1494", find)
        self.assertEqual(self.deck.read_text(encoding="utf-8"), "1 Sol Ring (SLD) 1494")

    def test_carte_absente_fichier_intact(self):
        self.deck.write_text("1 Sol Ring (CMM) 1\n", encoding="utf-8")
        self.assertEqual(ca.rewrite_line(self.deck, "island", "sos", "1", find), 0)
        self.assertEqual(self.deck.read_text(encoding="utf-8"), "1 Sol Ring (CMM) 1\n")


class CartesDuDeck(unittest.TestCase):
    def test_deck_puis_sideboard_sans_doublon(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "deck.txt"
            p.write_text("1 Sol Ring (CMM) 1\n\nSIDEBOARD:\n1 Sol Ring (TDC) 106\n1 Fire / Ice\n", encoding="utf-8")
            self.assertEqual(
                [(q, n, s) for q, n, s, _nm, _c in ca.deck_cards(p, find)],
                [(1, "Sol Ring", "CMM"), (1, "Fire / Ice", None)],
            )


class ImpressionsDUnJeton(unittest.TestCase):
    def test_groupees_par_set(self):
        prints = {
            "k": {
                "name": "Treasure",
                "prints": [("tkhm", "19"), ("tsnc", "17"), ("tkhm", "20")],
                "img": {("tkhm", "19"): "u"},
            }
        }
        sets = ap.token_prints("k", prints)
        self.assertEqual(
            [(s["code"], [p["num"] for p in s["prints"]]) for s in sets], [("tkhm", ["19", "20"]), ("tsnc", ["17"])]
        )
        self.assertEqual(sets[0]["prints"][0]["img"], "u")


class ChoixDuDeck(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.files = [Path(self._d.name) / f"{n}.txt" for n in ("Kenrith", "Kenrith_v2", "Arzakon")]

    def tearDown(self):
        self._d.cleanup()

    def test_nom_exact_prioritaire(self):
        self.assertEqual(donnees.find_deck("kenrith", self.files), self.files[0])

    def test_debut_de_nom(self):
        self.assertEqual(donnees.find_deck("arz", self.files), self.files[2])

    def test_ambigu_ou_absent(self):
        with self.assertRaises(ValueError):
            donnees.find_deck("ken", self.files)
        with self.assertRaises(ValueError):
            donnees.find_deck("zzz", self.files)


if __name__ == "__main__":
    unittest.main()


class PageDuDeckTriee(unittest.TestCase):
    def test_commandant_types_sideboard_puis_jetons(self):
        cartes = [
            (1, "Island", None, None, find("Island")),
            (1, "Fire / Ice", None, None, find("Fire / Ice")),
            (1, "Krav", None, None, {"name": "Krav", "type": "Creature"}),
            (1, "Sol Ring", None, None, find("Sol Ring")),
            (1, "Kenrith", None, None, {"name": "Kenrith", "type": "Legendary Creature"}),
        ]
        page = ap.deck_page(
            Path("d.txt"),
            cartes,
            {},
            {},
            commanders=["kenrith"],
            side={"krav"},
            tokens=[("k", "Treasure", "tcmm", "9")],
            tprints={"k": {"img": {}}},
        )
        self.assertEqual(
            [(s["titre"], [c["name"] for c in s["cartes"]]) for s in page["sections"]],
            [
                ("Commandant", ["Kenrith"]),
                ("Artefacts", ["Sol Ring"]),
                ("Éphémères", ["Fire / Ice"]),
                ("Terrains", ["Island"]),
                ("Sideboard", ["Krav"]),
            ],
        )
        self.assertEqual([(j["key"], j["name"], j["origine"]) for j in page["jetons"]], [("k", "Treasure", "algo")])
        json.dumps(page)  # servi tel quel par /api/deck

    def test_image_du_commandant_maison(self):
        cartes = [
            (1, "Chat", None, None, {"name": "Chat", "type": "Legendary Creature", "custom": True}),
            (1, "Island", None, None, find("Island")),
        ]
        page = ap.deck_page(
            Path("d.txt"), cartes, {}, {}, commanders=["chat"], commander_imgs={"chat": "/img_commandant?deck=d"}
        )
        chat = page["sections"][0]["cartes"][0]
        self.assertEqual((chat["img"], chat["hors"]), ("/img_commandant?deck=d", "carte personnalisée"))
        self.assertEqual(page["sections"][1]["cartes"][0]["hors"], None)


class ModeJetons(unittest.TestCase):
    def test_force_ou_le_plus_choisi(self):
        tokens = {
            "a": {"name": "Treasure", "decks": {"X": ("tcmm", "9"), "Y": ("tcmm", "9"), "Z": ("tafr", "1")}},
            "b": {"name": "Bear", "decks": {"X": ("tm19", "2")}},
        }
        prints = {"a": {"img": {("tcmm", "9"): "u9", ("tsnc", "3"): "u3"}}, "b": {"img": {}}}
        out = ap.tokens_page(tokens, prints, {"jetons": {"b": ["tsnc", "3", "Bear"]}})
        bear, tres = out  # triés par nom
        self.assertEqual((bear["origine"], bear["set"], bear["variantes"]), ("choisi", "tsnc", 0))
        self.assertEqual(
            (tres["origine"], tres["set"], tres["img"], tres["variantes"], tres["decks"]),
            ("algo", "tcmm", "u9", 2, ["X", "Y", "Z"]),
        )


class FichiersStatiques(unittest.TestCase):
    def test_servis_et_sans_html_dans_le_code(self):
        for fichier in ca.STATIC.values():
            self.assertTrue(fichier.is_file(), fichier)
        self.assertNotIn("innerHTML", (ca.WEB / "apercu.js").read_text(encoding="utf-8"))
        for module in (ap, ca):
            source = Path(module.__file__).read_text(encoding="utf-8")
            for balise in ("<div", "<html", "<style", "<script"):
                self.assertNotIn(balise, source)


class Serveur(unittest.TestCase):
    """Vrai serveur sur 127.0.0.1 (port libre) ; config, deck et commandant redirigés vers un dossier temporaire."""

    SOL = {"name": "Sol Ring", "type": "Artifact", "prints": [{"set": "sld", "num": "1494"}]}
    TPRINTS = {"k": {"name": "Treasure", "prints": [("tkhm", "19")], "img": {("tkhm", "19"): "u"}}}

    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        d = Path(self._d.name)
        self.deck, self.cfg = d / "Deck.txt", d / "sets_config.json"
        self.deck.write_text("1 Sol Ring (CMM) 1 *F*\n", encoding="utf-8")
        for p in (
            mock.patch.object(config, "CONFIG_FILE", self.cfg),
            mock.patch.object(donnees, "deck_files", lambda: [self.deck]),
            mock.patch.object(cv, "deck_commander", lambda *a: ([], [])),
        ):
            p.start()
            self.addCleanup(p.stop)
        find = {"sol ring": self.SOL}.get
        self.server = ca.make_server(self.deck, lambda n: find(n.lower()), {}, 0, ({}, {}, self.TPRINTS))
        self.port = self.server.server_address[1]
        self.host = f"127.0.0.1:{self.port}"
        t = threading.Thread(target=self.server.serve_forever, args=(0.05,), daemon=True)
        t.start()
        self.addCleanup(self._d.cleanup)
        self.addCleanup(t.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.token = json.loads(self.req("GET", "/api/session")[1])["token"]

    def req(self, method, path, body=None, host="", token=None):
        """(statut, corps) ; host="" : l'hôte attendu, None : pas d'en-tête Host."""
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        c.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
        if host is not None:
            c.putheader("Host", host or self.host)
        if token:
            c.putheader("X-Token", token)
        data = json.dumps(body).encode("utf-8") if body is not None else b""
        c.putheader("Content-Length", str(len(data)))
        c.endheaders(data)
        r = c.getresponse()
        out = (r.status, r.read().decode("utf-8"))
        c.close()
        return out

    def post(self, path, body, **kw):
        return self.req("POST", path, body, token=kw.pop("token", self.token), **kw)

    def test_hote_exact_exige(self):
        self.assertEqual(self.req("GET", "/api/session", host=f"localhost:{self.port}")[0], 200)
        for host in (None, f"evil.example:{self.port}", f"LOCALHOST:{self.port}", "127.0.0.1"):
            self.assertEqual(self.req("GET", "/api/session", host=host)[0], 403, host)
            self.assertEqual(self.req("GET", "/", host=host)[0], 403, host)
            self.assertEqual(self.post("/api/set", {"set": "sta", "state": "favori"}, host=host)[0], 403, host)
        self.assertFalse(self.cfg.exists())

    def test_jeton_exige(self):
        for token in (None, "faux"):
            self.assertEqual(self.post("/api/set", {"set": "sta", "state": "favori"}, token=token)[0], 403)
        self.assertFalse(self.cfg.exists())

    def test_set(self):
        for body in ({"set": "s-t", "state": "favori"}, {"set": "sta", "state": "adore"}, {"state": "favori"}):
            self.assertEqual(self.post("/api/set", body)[0], 400, body)
        self.assertFalse(self.cfg.exists())
        self.assertEqual(self.post("/api/set", {"set": "STA", "state": "favori"})[0], 200)
        self.assertIn("sta", json.loads(self.cfg.read_text(encoding="utf-8"))["favoris"])

    def test_reglages_esthetiques(self):
        page = json.loads(self.req("GET", "/api/esthetique", token=self.token)[1])
        self.assertEqual((page["reglages"], page["criteres"]["numerique"]), (sc.DEFAULTS["esthetique"], ["non", "oui"]))
        for body in (
            {"famille": "sorts", "critere": "bordure", "valeur": "black", "niveau": "accepter"},
            {"famille": "cartes", "critere": "bordure", "valeur": "black", "niveau": "adorer"},
            {"famille": "cartes", "critere": "bordure", "valeur": "black"},
        ):
            self.assertEqual(self.post("/api/esthetique", body)[0], 400, body)
        self.assertFalse(self.cfg.exists())
        body = {"famille": "terrains", "critere": "bordure", "valeur": "Borderless", "niveau": "ecarter"}
        self.assertEqual(self.post("/api/esthetique", body)[0], 200)
        esth = json.loads(self.cfg.read_text(encoding="utf-8"))["esthetique"]
        self.assertEqual(esth["terrains"], {"bordure": {"ecarter": ["borderless"]}})
        self.assertEqual(esth["cartes"], sc.DEFAULTS["esthetique"]["cartes"])  # le reste est gardé

    def test_jeton(self):
        for body in ({"key": "z"}, {"key": "k", "set": "tsnc", "num": "1"}):
            self.assertEqual(self.post("/api/token", body)[0], 400, body)
        self.assertFalse(self.cfg.exists())
        statut, corps = self.post("/api/token", {"key": "k", "set": "tkhm", "num": "19"})
        self.assertEqual((statut, json.loads(corps)), (200, {"img": "u"}))
        self.assertEqual(json.loads(self.cfg.read_text(encoding="utf-8"))["jetons"]["k"], ["tkhm", "19", "Treasure"])

    def test_impression_ecrit_le_deck_puis_la_config(self):
        self.assertEqual(
            self.post("/api/print", {"deck": "Deck", "card": "Sol Ring", "set": "sld", "num": "7"})[0], 400
        )
        statut, corps = self.post("/api/print", {"deck": "Deck", "card": "Sol Ring", "set": "SLD", "num": "1494"})
        self.assertEqual((statut, json.loads(corps)["lines"]), (200, 1))
        self.assertEqual(self.deck.read_text(encoding="utf-8"), "1 Sol Ring (SLD) 1494 *F*\n")
        self.assertEqual(json.loads(self.cfg.read_text(encoding="utf-8"))["impressions"]["sol ring"], ["sld", "1494"])

    def test_impression_d_un_partenaire_garde_l_autre(self):
        cmd = Path(self._d.name) / "commandants.json"
        cmd.write_text(json.dumps({"Deck": [["Sol Ring", "CMM", "1"], ["Krav", "BBD", "4"]]}), encoding="utf-8")
        with (
            mock.patch.object(config, "COMMANDERS_FILE", cmd),
            mock.patch.object(cv, "deck_commander", lambda *a: (["Sol Ring", "Krav"], [self.SOL])),
        ):
            statut, corps = self.post("/api/print", {"deck": "Deck", "card": "Sol Ring", "set": "SLD", "num": "1494"})
        self.assertEqual((statut, json.loads(corps)["commandant"]), (200, True))
        self.assertEqual(
            json.loads(cmd.read_text(encoding="utf-8"))["Deck"], [["Sol Ring", "SLD", "1494"], ["Krav", "BBD", "4"]]
        )

    def test_deck_non_ecrit_preference_non_enregistree(self):
        with mock.patch.object(donnees, "ecrire_texte", side_effect=OSError("disque plein")):
            statut, corps = self.post("/api/print", {"deck": "Deck", "card": "Sol Ring", "set": "sld", "num": "1494"})
        self.assertEqual((statut, corps), (500, "disque plein"))
        self.assertFalse(self.cfg.exists())

    def test_config_invalide_message_et_serveur_vivant(self):
        self.cfg.write_text("{", encoding="utf-8")
        statut, corps = self.post("/api/print", {"deck": "Deck", "card": "Sol Ring", "set": "sld", "num": "1494"})
        self.assertEqual(statut, 500)
        self.assertTrue(corps.startswith(f"{self.cfg} invalide ("), corps)
        self.assertEqual(self.deck.read_text(encoding="utf-8"), "1 Sol Ring (CMM) 1 *F*\n")
        self.assertEqual(self.req("GET", "/api/session")[0], 200)
