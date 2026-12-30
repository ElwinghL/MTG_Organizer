"""Choix passés (historique.py) : signal par carte pour un deck, puis suggestions de l'équilibrage réordonnées."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from aide import carte
from test_equilibrage import PIOCHE, RAMP, opts, oracle_de

import equilibrage as eq
import historique as hi
import vues.texte as vt
from controleurs import config as cf


def session(sid, deck, **options):
    return {"type": "session", "id": sid, "deck": deck, "options": options}


def choix(sid, carte_, sens, action):
    return {"type": "choix", "session": sid, "carte": carte_, "sens": sens, "action": action}


class Signaux(unittest.TestCase):
    def test_seuil_et_sens(self):
        # ajout laissé décoché trois fois : refusée ; retrait laissé décoché trois fois : gardée, donc voulue
        lignes = [session(f"s{i}", "ayula") for i in range(3)]
        lignes += [choix(f"s{i}", "Ours Brun", "ajout", "ignoree") for i in range(3)]
        lignes += [choix(f"s{i}", "Forêt Sacrée", "retrait", "ignoree") for i in range(3)]
        lignes += [choix(f"s{i}", "Deux Fois", "ajout", "ignoree") for i in range(2)]  # sous le seuil
        out = hi.signaux(lignes, "ayula", opts())
        self.assertEqual(out["ours brun"], (-1, "souvent refusée pour ce deck"))
        self.assertEqual(out["forêt sacrée"], (1, "souvent choisie pour ce deck"))
        self.assertNotIn("deux fois", out)

    def test_solde_nul_sans_effet(self):
        lignes = [session("s", "ayula")] + [
            choix("s", "Ours", "ajout", a) for a in ("cochee", "ignoree", "cochee", "ignoree")
        ]
        self.assertEqual(hi.signaux(lignes, "ayula", opts()), {})

    def test_decks_semblables_par_style_ou_tribal_pas_par_couleur(self):
        lignes = [
            session("a", "autre landfall", landfall=True),  # session d'avant --style : booléen lu comme style
            session("b", "autre ours", tribal=["Bear"]),
            session("c", "autre vert"),
        ]
        for sid, nom in (("a", "Pas de Côté"), ("b", "Grizzly"), ("c", "Elfe")):
            lignes += [choix(sid, nom, "ajout", "cochee")] * 3
        out = hi.signaux(lignes, "ayula", opts(style=["landfall"], tribal=["bear"]))
        self.assertEqual(out["pas de côté"], (1, "souvent choisie pour les decks landfall"))
        self.assertEqual(out["grizzly"], (1, "souvent choisie pour les decks tribal Bear"))
        self.assertNotIn("elfe", out)


class SuggestionsReordonnees(unittest.TestCase):
    def test_ajout_refuse_descend_sans_sortir(self):
        a, b = (
            carte("Pioche A", "Sorcery", PIOCHE, "U", edhrec=10),
            carte("Pioche B", "Sorcery", PIOCHE, "U", edhrec=15),
        )
        bilan = eq.bilan([], [], [])

        def noms(hist=None):
            out = eq.suggest_adds(bilan, oracle_de(a, b), eq.FiltreAjouts(set(), {"U"}, set()), [], hist=hist)
            return [p["name"] for p in out if "pioche" in p["cats"]]

        self.assertEqual(noms(), ["Pioche A", "Pioche B"])
        self.assertEqual(noms({"pioche a": (-1, "souvent refusée pour ce deck")}), ["Pioche B", "Pioche A"])

    def test_retrait_refuse_d_abord_garde_en_dernier(self):
        ramps = [carte(f"R{i}", "Artifact", RAMP, edhrec=10 + i) for i in range(12)]
        deck = [(1, r) for r in ramps]
        bilan = eq.bilan(deck, [], [])

        def premier(hist=None):
            return eq.suggest_cuts(bilan, deck, [], [], 1, hist=hist)[0]["name"]

        self.assertEqual(premier(), "R11")  # rang le moins bon d'abord
        self.assertEqual(premier({"r3": (-1, "")}), "R3")
        self.assertEqual(premier({"r11": (1, "")}), "R10")

    def test_raison_affichee_sur_la_ligne(self):
        p = {"name": "Ours", "cats": ["coeur"], "rank": 5, "hist": "souvent refusée pour les decks landfall"}
        self.assertIn("souvent refusée pour les decks landfall", vt.fonctions(p))


class LectureDuJournal(unittest.TestCase):
    def test_absent_vide_et_ligne_invalide_arrete(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(cf, "CONFIG_FILE", Path(d) / "sets_config.json"):
            self.assertEqual(cf.lire_journal(), [])
            (Path(d) / cf.JOURNAL_FILE).write_text('{"type": "session"}\n{coupée\n', encoding="utf-8")
            with self.assertRaises(SystemExit) as e:
                cf.lire_journal()
        self.assertIn("ligne 2", str(e.exception))
