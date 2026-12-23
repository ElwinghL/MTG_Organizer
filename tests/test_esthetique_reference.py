"""Garde-fou du passage des goûts codés en dur aux réglages esthétiques (esthetique.py) : avec les réglages
historiques (tests/impressions_reference/reglages_historiques.json, les anciennes constantes du code écrites en
config), l'homogénéisation des decks de référence rend exactement les listes qu'elle rendait avant (sorties.json,
relevées avec le code d'avant sur le même extrait figé des impressions)."""

import contextlib
import gzip
import io
import json
import unittest
from pathlib import Path

import aide

import homogeneise_sets as hs
import sets_config as sc

ICI = Path(__file__).resolve().parent
DOSSIER = ICI / "impressions_reference"
DECKS = ICI / "decks_reference"
COMMANDANTS = {
    "winota-snowball-stax-20261130.txt": "Winota, Joiner of Forces",
    "kraum-tymna.txt": "Kraum, Ludevic's Opus ; Tymna the Weaver",
    "kraum-tymna-bluefarm-20250614.txt": "Kraum, Ludevic's Opus ; Tymna the Weaver",
    "sauron-hosts-of-mordor-20241031.txt": "Sauron, Lord of the Rings",
    "worf-klingon-fury-20261129.txt": "Worf, Defiant Commander",
    "zimone-quandrix-unlimited-20261129.txt": "Zimone, Infinite Analyst",
}


def homogeneiser(cfg):
    with gzip.open(DOSSIER / "impressions.json.gz", "rt", encoding="utf-8") as f:
        data = json.load(f)
    oracle = {k: dict(v, produced=set(v["produced"])) for k, v in data["oracle"].items()}
    hs.apply_config(sc.normalise(cfg))
    out = {}
    for fichier, commandant in COMMANDANTS.items():
        a = hs.parser().parse_args([fichier, "--commandant", commandant])
        with contextlib.redirect_stdout(io.StringIO()):
            r = hs.homogenise(
                a,
                (DECKS / fichier).read_text(encoding="utf-8-sig"),
                fichier,
                oracle,
                data["alias"],
                dire=lambda *_: None,
            )
        out[fichier] = {"lignes": r["lignes"], "commandants": [list(x) for x in r["commandants"]]}
    return out


class ReglagesHistoriques(unittest.TestCase):
    def tearDown(self):
        hs.apply_config(sc.DEFAULTS)
        hs.build_index({}, {}, dire=lambda *_: None)

    def test_meme_sortie_qu_avant(self):
        cfg = json.loads((DOSSIER / "reglages_historiques.json").read_text(encoding="utf-8"))
        attendu = json.loads((DOSSIER / "sorties.json").read_text(encoding="utf-8"))
        obtenu = homogeneiser(cfg)
        for fichier in COMMANDANTS:
            with self.subTest(deck=fichier):
                self.assertEqual(obtenu[fichier], attendu[fichier])

    def test_config_d_avant_sans_cle_esthetique_meme_sortie(self):
        # config écrite avant les réglages esthétiques (celle de l'utilisateur : sets, pas d'« esthetique », ni lairs, ni
        # les impressions de l'ancienne table du code) : lue avec les réglages historiques, sans migration
        cfg = json.loads((DOSSIER / "reglages_historiques.json").read_text(encoding="utf-8"))
        ancienne = {k: cfg[k] for k in ("favoris", "interdits", "bannis", "terrains")}
        attendu = json.loads((DOSSIER / "sorties.json").read_text(encoding="utf-8"))
        obtenu = homogeneiser(ancienne)
        for fichier in COMMANDANTS:
            with self.subTest(deck=fichier):
                self.assertEqual(obtenu[fichier], attendu[fichier])

    def test_sauvegarde_d_une_config_d_avant_garde_les_reglages_historiques(self):
        cfg = json.loads((DOSSIER / "reglages_historiques.json").read_text(encoding="utf-8"))
        lue = sc.normalise({"favoris": ["sta"], "impressions": {"Sol Ring": ["CMM", "1"]}})
        self.assertEqual(lue["esthetique"], sc.normalise(cfg)["esthetique"])
        self.assertEqual(lue["impressions"], {**cfg["impressions"], "sol ring": ["cmm", "1"]})  # la config passe devant
        # ce que la sauvegarde écrit se relit à l'identique : jamais l'esthétique neutre à la place
        self.assertEqual(sc.normalise(json.loads(json.dumps(lue))), lue)
        self.assertEqual(sc.HISTORIQUE, cfg)  # copie figée du test = valeurs du code
        # fichier absent (nouvel utilisateur) : défauts neutres
        self.assertEqual(sc.normalise({})["esthetique"], sc.DEFAULTS["esthetique"])
