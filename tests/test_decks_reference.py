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
    ("winota-snowball-stax-20261130.txt", "Winota, Joiner of Forces"),  # commandant après SIDEBOARD:, ignoré
    ("kraum-tymna.txt", "Kraum, Ludevic's Opus ; Tymna the Weaver"),  # en-tête sans quantité, BOM, CRLF
    ("kraum-tymna-bluefarm-20250614.txt", "Kraum, Ludevic's Opus ; Tymna the Weaver"),
    # precons Commander (commandant dans le dernier bloc) : Grixis, Mardu, Simic
    ("sauron-hosts-of-mordor-20241031.txt", "Sauron, Lord of the Rings"),
    ("worf-klingon-fury-20261129.txt", "Worf, Defiant Commander"),
    ("zimone-quandrix-unlimited-20261129.txt", "Zimone, Infinite Analyst"),
)
# « Cartes qui synergisent » faibles mesurées avant la règle des types et des signaux génériques (synergie.py)
SYNERGIE_FAIBLE = {
    "winota-snowball-stax-20261130.txt": ("Tenth District Hero", "Apothecary White", "Devout Chaplain"),
    "kraum-tymna.txt": ("Hope Against Hope", "Rally for the Throne", "Leyline Dowser", "Iron Lad, Young Avenger"),
    "kraum-tymna-bluefarm-20250614.txt": ("Dust Elemental", "Hope Against Hope", "Leyline Dowser"),
    "sauron-hosts-of-mordor-20241031.txt": ("The Immortal Weapons", "Dredging Claw"),
}
# bracket passé à l'équilibrage (--bracket) : les trois decks de tournoi ; les precons gardent le défaut
BRACKET = dict.fromkeys(
    ("winota-snowball-stax-20261130.txt", "kraum-tymna.txt", "kraum-tymna-bluefarm-20250614.txt"), 5
)
# écart toléré entre le nombre de terrains proposé par la manabase et celui du deck
ECART_TERRAINS = 3
# écart toléré, par couleur, entre les sources du deck et celles de la manabase proposée (terrains, rocks, MDFC pour
# moitié : rap["avant_apres"]) : plus grand écart mesuré le 2026-12-22, Worf blanc +3
ECART_SOURCES = 3
# simulation réduite : mêmes calculs, plus rapides ; graine fixe pour des résultats stables
REGLAGES = ["--sims", "1000", "--iterations", "2000", "--restarts", "2", "--seed", "1"]

_INDEX = []
_MANABASE = {}


def index():
    """(oracle, alias, cards) de l'extrait figé, chargé une seule fois pour tout le module."""
    if not _INDEX:
        with gzip.open(DOSSIER / "oracle.json.gz", "rt", encoding="utf-8") as f:
            data = json.load(f)
        oracle = data["oracle"]
        for c in oracle.values():  # JSON : listes ; l'index partagé a des ensembles
            c["produced"], c["identity"] = set(c["produced"]), set(c["identity"])
        cards = ctrl._cards(oracle)
        # types de créature de l'index figé, pas ceux qu'un test précédent a chargés d'un petit index (test_atelier
        # laissait Bear et Goblin : load_creature_types ne recharge pas, et la manabase de Sauron changeait)
        syn.CREATURE_TYPES.clear()
        syn.load_creature_types(cards, mb.BASIC_TYPE_COLOR)  # comme deck.manabase avant mb.run
        _INDEX.extend((oracle, data["alias"], cards))
    return _INDEX


def manabase(fichier, commandant):
    """(entrées du deck, résultat de mb.run) : calculé une fois par deck pour tout le module."""
    if fichier not in _MANABASE:
        _, alias, cards = index()
        path = DOSSIER / fichier
        entries = ctrl.read_entries(path)
        args = mb.parser().parse_args([str(path), "--commander", commandant, *REGLAGES])
        with contextlib.redirect_stdout(io.StringIO()):  # rapport complet de la manabase : inutile ici
            _MANABASE[fichier] = entries, mb.run(args, entries, fichier, cards, alias, prefs_vides())
    return _MANABASE[fichier]


def prefs_vides():
    p = {k: [] for k in cc.ALL_DECKS}
    p.update({k: {} for k in cc.PER_DECK + ("planchers",)})
    return p


def opts_eq(bracket=None):
    return argparse.Namespace(
        bracket=bracket,
        tribal=[],
        landfall=False,
        gain_vie=False,
        perte_vie=False,
        mot_cle=[],
        style=[],
        favoriser_type=[],
        cout_min=None,
        cout_max=None,
        sans_categorie=[],
    )


class DecksDeReference(unittest.TestCase):
    signaux = []

    @classmethod
    def tearDownClass(cls):
        print(
            "\nDecks de référence (retraits proposés, signal à examiner) :", *cls.signaux, sep="\n  ", file=sys.stderr
        )

    def verifier(self, fichier, commandant):
        _, alias, cards = index()
        path = DOSSIER / fichier
        entries, res = manabase(fichier, commandant)
        cmds = res["cmds"]
        deck = [(e["qty"], eq.find_card(cards, alias, e["name"])) for e in entries if e["name"]]
        self.assertTrue(all(c for _, c in deck), "carte du deck absente de l'index figé")
        if cmds:
            identite = set().union(*(c["identity"] for c in cmds))
        else:
            identite = set().union(*(c["identity"] for _, c in deck if not mb.is_land(c)))
        dans_le_deck = {c["name"] for _, c in deck}

        terrains = sum(q for q, c in deck if mb.is_land(c))
        self.assertLessEqual(
            abs(res["lands"] - terrains),
            ECART_TERRAINS,
            f"manabase : {res['lands']} terrains proposés pour {terrains} dans le deck",
        )
        rapport = res["report_json"]["rapport"]
        cible_avant = {m["nom"]: m["cible"] for m in rapport["couleurs"]}
        for m in rapport["avant_apres"]:
            self.assertLessEqual(
                abs(m["apres"] - m["avant"]),
                ECART_SOURCES,
                f"manabase : sources {m['nom']} {m['avant']:g} -> {m['apres']:g}",
            )
            # proche n'est pas bon : une couleur ne passe pas sous sa cible, ni ne s'en éloigne si elle y était déjà
            # sous (Winota, rouge 0.97 : gardé)
            avant, apres = m["avant"] / cible_avant[m["nom"]], m["apres"] / m["cible"]
            self.assertGreaterEqual(
                round(apres, 6),
                round(min(1, avant), 6),
                f"manabase : {m['nom']} sources / cible {avant:.2f} -> {apres:.2f}",
            )
        for nom in res["adds"]:
            c = eq.find_card(cards, alias, nom)
            self.assertLessEqual(set(c["identity"]), identite, f"manabase : {nom} hors identité")
            self.assertFalse(c["gc"] and nom not in dans_le_deck, f"manabase : {nom} est un Game Changer")

        total = sum(q for q, c in deck if all(c is not m for m in cmds))
        _, ajouts, retraits, _, _, _ = eq.analyse(
            entries, cmds, cards, alias, opts_eq(BRACKET.get(fichier)), total, prefs_vides(), path.stem
        )
        for a in ajouts:
            c = eq.find_card(cards, alias, a["name"])
            self.assertLessEqual(set(c["identity"]), identite, f"équilibrage : {a['name']} hors identité")
            self.assertFalse(c["gc"], f"équilibrage : {a['name']} est un Game Changer")
            self.assertFalse(mb.is_land(c), f"équilibrage : terrain {a['name']} proposé")
        if fichier in BRACKET:
            # mesuré avec les fourchettes des brackets 2-3 : Path to Exile retiré chez Winota (pioche voulue à 4),
            # ramp non Game Changer de Kraum + Tymna retiré en excédent (16 pour 12)
            noms = {r["name"] for r in retraits}
            self.assertNotIn("Path to Exile", noms)
            ramp = [r["name"] for r in retraits if "ramp" in r["cats"]]
            self.assertFalse(ramp, f"équilibrage : ramp retiré {ramp}")
            # garde-fou de régression : fourchettes tirées de ces decks, ils ne déclenchent aucun retrait
            self.assertFalse(retraits, f"équilibrage : retraits en bracket {BRACKET[fichier]} {sorted(noms)}")
        faibles = [a["name"] for a in ajouts if "syn" in a and a["name"] in SYNERGIE_FAIBLE.get(fichier, ())]
        self.assertFalse(faibles, f"synergie : cartes faibles proposées {faibles}")
        # mesuré avant la règle : Lion's Eye Diamond et les Mox de Kraum, Game Changers, partaient en excédent de ramp
        gc = [r["name"] for r in retraits if (c := eq.find_card(cards, alias, r["name"])) and c["gc"]]
        self.assertFalse(gc, f"équilibrage : Game Changers du deck retirés {gc}")
        self.signaux.append(
            f"{path.stem} : manabase {sum(res['cuts'].values())} terrain(s) changé(s), "
            f"équilibrage {len(retraits)} retrait(s) : {', '.join(r['name'] for r in retraits)}"
        )

    def test_decks(self):
        for fichier, commandant in DECKS:
            with self.subTest(deck=fichier):
                self.verifier(fichier, commandant)

    def test_decks_bracket_5_gardent_fetchs_et_doubles_non_engages(self):
        # decks de tournoi : leurs fetchlands et doubles terrains non engagés sont les meilleurs terrains possibles ;
        # mesuré avant le garde-fou : la manabase les remplaçait par des basiques et des terrains lents. Un retrait
        # par terrain imposé ajouté reste permis (Urborg et Bojuka Bog dans un deck noir sans place libre :
        # décision de l'utilisateur)
        _, alias, cards = index()
        for fichier, commandant in DECKS[:3]:
            with self.subTest(deck=fichier):
                _, res = manabase(fichier, commandant)
                retires = [eq.find_card(cards, alias, n) for n in res["cuts"]]
                rapides = [
                    c["name"]
                    for c in retires
                    if ((fs := mb.fetch_spec(c)) and not fs["slow"])
                    or (len(c["produced"] & set("WUBRG")) >= 2 and mb.tapped_status(c) == "untapped")
                ]
                imposes = [n for n, _ in res["imposed"] if n in res["adds"]]
                self.assertLessEqual(
                    len(rapides),
                    len(imposes),
                    f"manabase : fetchlands ou doubles non engagés retirés {rapides}, "
                    f"terrains imposés ajoutés {imposes}",
                )


if __name__ == "__main__":
    unittest.main()
