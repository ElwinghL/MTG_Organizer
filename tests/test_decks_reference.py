"""Manabase et équilibrage sur de vrais decks Commander (99 cartes + commandants, singleton), avec un index
Scryfall figé, hors ligne. Décision de l'utilisateur : les decks de test sont des decks Commander valides.

Les decks (tests/decks_reference/) sont figés à la date de relevé ; l'index aussi (oracle.json.gz, régénéré
volontairement par generer_oracle.py). Vérifié : aucune suggestion absurde (hors identité, Game Changer, terrain
proposé par l'équilibrage) et un nombre de terrains proche du deck. Le nombre de retraits proposés est affiché
comme signal à examiner, sans faire échouer : les decks de tournoi (bracket 5) sont plus optimisés que ceux
pour lesquels les algorithmes sont réglés.
"""
import argparse
import contextlib
import gzip
import io
import json
import sys
import unittest
from pathlib import Path

import aide  # noqa: F401

import choix_cartes as cc
import equilibrage as eq
import manabase as mb
import synergie as syn
from controleurs import deck as ctrl

DOSSIER = Path(__file__).resolve().parent / "decks_reference"

# (fichier, commandant passé en --commander) ; source : listes fournies par l'utilisateur.
# Winota et Kraum + Tymna : bracket 5, éprouvées en tournoi.
# Kraum + Tymna : partenaires, passés ensemble (« A ; B », décision de l'utilisateur).
DECKS = (
    ("winota-snowball-stax-20261130.txt", "Winota, Joiner of Forces"),   # commandant après SIDEBOARD:, ignoré
    ("kraum-tymna.txt", "Kraum, Ludevic's Opus ; Tymna the Weaver"),     # en-tête sans quantité, BOM, CRLF
    ("kraum-tymna-bluefarm-20250614.txt", "Kraum, Ludevic's Opus ; Tymna the Weaver"),
    # precons Commander (commandant dans le dernier bloc) : Grixis, Mardu, Simic
    ("sauron-hosts-of-mordor-20241031.txt", "Sauron, Lord of the Rings"),
    ("worf-klingon-fury-20261129.txt", "Worf, Defiant Commander"),
    ("zimone-quandrix-unlimited-20261129.txt", "Zimone, Infinite Analyst"),
)
# écart toléré entre le nombre de terrains proposé par la manabase et celui du deck
ECART_TERRAINS = 3
# simulation réduite : mêmes calculs, plus rapides ; graine fixe pour des résultats stables
REGLAGES = ["--sims", "1000", "--iterations", "2000", "--restarts", "2", "--seed", "1"]

_INDEX = []


def index():
    """(oracle, alias, cards) de l'extrait figé, chargé une seule fois pour tout le module."""
    if not _INDEX:
        with gzip.open(DOSSIER / "oracle.json.gz", "rt", encoding="utf-8") as f:
            data = json.load(f)
        oracle = data["oracle"]
        for c in oracle.values():                 # JSON : listes ; l'index partagé a des ensembles
            c["produced"], c["identity"] = set(c["produced"]), set(c["identity"])
        cards = ctrl._cards(oracle)
        syn.load_creature_types(cards, mb.BASIC_TYPE_COLOR)       # comme deck.manabase avant mb.run
        _INDEX.extend((oracle, data["alias"], cards))
    return _INDEX


def prefs_vides():
    p = {k: [] for k in cc.ALL_DECKS}
    p.update({k: {} for k in cc.PER_DECK + ("planchers",)})
    return p


def opts_eq():
    return argparse.Namespace(tribal=[], landfall=False, gain_vie=False, perte_vie=False, mot_cle=[], style=[],
                              favoriser_type=[], cout_min=None, cout_max=None)


class DecksDeReference(unittest.TestCase):
    signaux = []

    @classmethod
    def tearDownClass(cls):
        print("\nDecks de référence (retraits proposés, signal à examiner) :", *cls.signaux, sep="\n  ",
              file=sys.stderr)

    def verifier(self, fichier, commandant):
        oracle, alias, cards = index()
        path = DOSSIER / fichier
        entries = ctrl.read_entries(path)
        args = mb.parser().parse_args([str(path)] + (["--commander", commandant] if commandant else []) + REGLAGES)
        with contextlib.redirect_stdout(io.StringIO()):          # rapport complet de la manabase : inutile ici
            res = mb.run(args, entries, fichier, cards, alias, prefs_vides())
        cmds = res["cmds"]
        deck = [(e["qty"], eq.find_card(cards, alias, e["name"])) for e in entries if e["name"]]
        self.assertTrue(all(c for _, c in deck), "carte du deck absente de l'index figé")
        if cmds:
            identite = set().union(*(c["identity"] for c in cmds))
        else:
            identite = set().union(*(c["identity"] for _, c in deck if not mb.is_land(c)))
        dans_le_deck = {c["name"] for _, c in deck}

        terrains = sum(q for q, c in deck if mb.is_land(c))
        self.assertLessEqual(abs(res["lands"] - terrains), ECART_TERRAINS,
                             f"manabase : {res['lands']} terrains proposés pour {terrains} dans le deck")
        for nom in res["adds"]:
            c = eq.find_card(cards, alias, nom)
            self.assertLessEqual(set(c["identity"]), identite, f"manabase : {nom} hors identité")
            self.assertFalse(c["gc"] and nom not in dans_le_deck, f"manabase : {nom} est un Game Changer")

        total = sum(q for q, c in deck if all(c is not m for m in cmds))
        _, ajouts, retraits, _, _, _ = eq.analyse(entries, cmds, cards, alias, opts_eq(), total, prefs_vides(),
                                                  path.stem)
        for a in ajouts:
            c = eq.find_card(cards, alias, a["name"])
            self.assertLessEqual(set(c["identity"]), identite, f"équilibrage : {a['name']} hors identité")
            self.assertFalse(c["gc"], f"équilibrage : {a['name']} est un Game Changer")
            self.assertFalse(mb.is_land(c), f"équilibrage : terrain {a['name']} proposé")
        self.signaux.append(f"{path.stem} : manabase {sum(res['cuts'].values())} terrain(s) changé(s), "
                            f"équilibrage {len(retraits)} retrait(s) : {', '.join(r['name'] for r in retraits)}")

    def test_decks(self):
        for fichier, commandant in DECKS:
            with self.subTest(deck=fichier):
                self.verifier(fichier, commandant)


if __name__ == "__main__":
    unittest.main()
