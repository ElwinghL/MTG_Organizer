"""Chaîne de controleurs/deck.py (manabase -> équilibrage -> manabase refaite -> homogénéisation) : options passées
à la manabase, ordre des étapes (étapes et équilibrage remplacés par des faux)."""

import argparse
import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import aide
from aide import carte

from controleurs import deck as chaine
from controleurs import donnees, memoire
from erreurs import EntreeInvalideError


class Options(unittest.TestCase):
    def test_inconnues_passees_a_manabase_sans_abreviation(self):
        a, rest = chaine.chaine_parser().parse_known_args(
            [
                "d.txt",
                "--commander",
                "Chef",
                "--sans-degats",
                "--biland",
                "Underground Sea",
                "Tropical Island",
                "--favoriser-type",
                "instant",
                "--bilands-engages",
                "12",
                "--interactif",
                "--tribal",
                "Elf",
            ]
        )
        self.assertFalse(a.sans_equilibrage)  # --sans-degats n'abrège pas --sans-equilibrage
        self.assertEqual(a.favoriser_type, ["instant"])  # équilibrage seulement : pas pour manabase.py
        self.assertEqual(
            chaine.manabase_args(a, rest),
            [
                "--commander",
                "Chef",
                "--tribal",
                "Elf",
                "--sans-degats",
                "--biland",
                "Underground Sea",
                "Tropical Island",
                "--bilands-engages",
                "12",
                "--interactif",
            ],
        )


class Etapes(unittest.TestCase):
    def setUp(self):
        self._dossier = tempfile.TemporaryDirectory()
        self.tmp = Path(self._dossier.name)
        self.deck = self.tmp / "Deck.txt"
        self.deck.write_text("1 Forest\n", encoding="utf-8")
        (self.tmp / "Deck.manabase_proposee.txt").write_text("1 Forest\n", encoding="utf-8")
        (self.tmp / "Deck.equilibrage_propose.txt").write_text("1 Forest\n1 Sort\n", encoding="utf-8")
        self._vrais = (
            chaine.manabase,
            chaine.homogeneisation,
            donnees.get_shared_index,
            donnees.reports_dir,
            chaine.equilibrer,
            chaine.mb.needs_change,
        )
        self.etapes, self.equilibrages = [], []
        chaine.manabase = lambda argv: self.etapes.append(["manabase", *argv])
        chaine.homogeneisation = lambda argv: self.etapes.append(["homogeneisation", *argv])
        donnees.get_shared_index = lambda: ({}, {})
        donnees.reports_dir = lambda: self.tmp

    def tearDown(self):
        (
            chaine.manabase,
            chaine.homogeneisation,
            donnees.get_shared_index,
            donnees.reports_dir,
            chaine.equilibrer,
            chaine.mb.needs_change,
        ) = self._vrais
        self._dossier.cleanup()

    def lancer(self, *opts, change=True, courbe=("terrains conseillés 36 → 37",)):
        chaine.mb.needs_change = lambda avant, apres: list(courbe)

        def faux_equilibrage(prop, stem, cmd, cards, alias, a, target, interactive):
            self.equilibrages.append((prop.name, stem, target, interactive))
            return self.tmp / "Deck.equilibrage_propose.txt" if change else None

        chaine.equilibrer = faux_equilibrage
        self.assertEqual(chaine.chaine([str(self.deck), "--landfall", "--gate", *opts]), 0)

    def test_equilibrage_change_manabase_refaite_avec_ecran(self):
        self.lancer("--interactif", "--no-clipboard")
        nouv = str(self.tmp / "Deck.equilibrage_propose.txt")
        self.assertEqual(self.equilibrages, [("Deck.manabase_proposee.txt", "Deck", 99, True)])
        self.assertEqual(
            self.etapes,
            [
                ["manabase", "--chaine", str(self.deck), "--style", "landfall", "--gate", "--interactif"],
                ["manabase", "--chaine", nouv, "--style", "landfall", "--gate", "--interactif", "--nom", "Deck.txt"],
                [
                    "homogeneisation",
                    str(self.tmp / "Deck.manabase_proposee.txt"),
                    "--nom",
                    "Deck.txt",
                    "--no-clipboard",
                ],
            ],
        )

    def test_courbe_presque_inchangee_liste_equilibree_gardee_sans_relance(self):
        self.lancer(courbe=())
        self.assertEqual([e[0] for e in self.etapes], ["manabase", "homogeneisation"])
        self.assertEqual((self.tmp / "Deck.manabase_proposee.txt").read_text(encoding="utf-8"), "1 Forest\n1 Sort\n")

    def test_equilibrage_sans_changement_pas_de_relance(self):
        self.lancer(change=False)
        self.assertEqual([e[0] for e in self.etapes], ["manabase", "homogeneisation"])

    def test_echap_avec_cartes_en_trop_manabase_relancee(self):
        # Échap sans rien valider, 2 cartes pour 1 : seule la manabase propose des retraits de terrains
        prop = self.tmp / "Deck.manabase_proposee.txt"
        prop.write_text("1 Forest\n1 Sort\n", encoding="utf-8")
        self.lancer("--taille", "1", change=False, courbe=())
        self.assertEqual(self.etapes[1][:3], ["manabase", "--chaine", str(prop)])
        self.assertEqual(self.etapes[1][-2:], ["--nom", "Deck.txt"])

    def test_deux_partenaires_jusqu_a_l_homogeneisation(self):
        partner = "Partner (You can have two commanders.)"
        oracle = {
            c["name"].lower(): c
            for c in (
                carte("Thrasios", "Legendary Creature — Merfolk", partner, "GU"),
                carte("Tymna", "Legendary Creature — Human", partner, "WB"),
            )
        }
        donnees.get_shared_index = lambda: (oracle, {})
        self.lancer("--commander", "Thrasios ; Tymna", "--no-clipboard", courbe=())
        self.assertEqual([e[0] for e in self.etapes], ["manabase", "homogeneisation"])
        self.assertEqual(self.etapes[0][3:5], ["--commander", "Thrasios ; Tymna"])
        self.assertEqual(self.etapes[1][-3:-1], ["--commandant", "Thrasios ; Tymna"])

    def test_sans_equilibrage_ni_homogeneisation(self):
        self.lancer("--sans-equilibrage", "--no-homogeneise")
        self.assertEqual((self.equilibrages, [e[0] for e in self.etapes]), ([], ["manabase"]))


class EcrituresDeLaManabase(unittest.TestCase):
    """La manabase rend rapport, JSON et liste proposée ; le contrôleur les écrit dans rapports/."""

    def test_trois_fichiers_dans_rapports(self):
        with tempfile.TemporaryDirectory() as d:
            vrai = donnees.reports_dir
            self.addCleanup(setattr, donnees, "reports_dir", vrai)
            donnees.reports_dir = lambda: Path(d)
            # mise en forme : vues/texte.py ; les lignes « console » ne vont pas dans le fichier
            self.addCleanup(setattr, chaine.vt, "manabase_lignes", chaine.vt.manabase_lignes)
            chaine.vt.manabase_lignes = lambda rap: [
                (f"Terrains {rap['terrains']}", None, "tous"),
                ("Pour la console", None, "console"),
            ]
            res = {"report_json": {"version": 1, "rapport": {"terrains": 36}}, "proposal": ["1 Forest", "1 Sol Ring"]}
            report, prop = chaine.write_manabase("Deck", res)
            self.assertEqual(
                (report.read_text(encoding="utf-8"), prop.read_text(encoding="utf-8")),
                ("Terrains 36\n", "1 Forest\n1 Sol Ring\n"),
            )
            self.assertEqual((report.name, prop.name), ("Deck.manabase.txt", "Deck.manabase_proposee.txt"))

            self.assertEqual(
                json.loads((Path(d) / "Deck.manabase.json").read_text(encoding="utf-8")), res["report_json"]
            )


class ValidationApresScriptSeul(unittest.TestCase):
    """Manabase / équilibrage seuls : plus de question en console, la liste choisie reste dans rapports/ et la fin
    dit comment la valider (une seule porte : l'homogénéisation)."""

    def test_annonce_le_chemin_complet(self):
        dits = []
        with mock.patch.object(chaine.vm, "dire", side_effect=lambda k, m: dits.append(m)):
            chaine.annoncer_validation(Path("rapports/Deck.manabase_proposee.txt"), "Deck.txt")
        complet = Path("rapports/Deck.manabase_proposee.txt").resolve()
        self.assertEqual(
            dits, [f"À valider : touche v de l'atelier, ou lanceur.py homogeneise {complet} --nom Deck.txt"]
        )


class ErreursDesModeles(unittest.TestCase):
    """Un modèle refuse par ValueError ; le contrôleur affiche et arrête comme avant (message, code de sortie)."""

    def manabase(self, erreur):
        """deck.manabase sur une liste quelconque, mb.run remplacé par un faux qui lève erreur."""
        with tempfile.TemporaryDirectory() as d:
            deck = Path(d) / "Deck.txt"
            deck.write_text("1 Forest\n", encoding="utf-8")
            with (
                mock.patch.object(donnees, "download_bulk_file"),
                mock.patch.object(donnees, "get_shared_index", return_value=({}, {})),
                mock.patch.object(chaine.mb, "run", side_effect=erreur) as self.run,
            ):
                chaine.manabase([str(deck), "--commander", "Chef"])

    def test_manabase_lance_autant_de_processus_que_la_memoire_permet(self):
        # 1 Go laissé au PC, 235 Mo par processus de l'optimiseur : 2 processus, pas un par processeur
        dispo = memoire.GO + 2 * memoire.PROCESSUS + 1
        with (
            mock.patch.object(memoire, "memoire_disponible", return_value=dispo),
            mock.patch.object(chaine.os, "cpu_count", return_value=8),
            self.assertRaises(KeyboardInterrupt),
        ):
            self.manabase(KeyboardInterrupt())
        self.assertEqual(self.run.call_args.kwargs["workers"], 2)

    def test_manabase_refusee_message_en_erreur_et_code_1(self):
        with contextlib.redirect_stdout(io.StringIO()) as out, self.assertRaises(SystemExit) as e:
            self.manabase(EntreeInvalideError("Identité vide : impossible d'optimiser."))
        self.assertEqual(e.exception.code, 1)
        self.assertEqual(out.getvalue(), "Identité vide : impossible d'optimiser.\n")

    def test_bug_dans_la_manabase_remonte_avec_sa_trace(self):
        # une ValueError ordinaire (max() d'une suite vide...) n'est pas une erreur de l'utilisateur : pas attrapée
        with self.assertRaisesRegex(ValueError, "max\\(\\) arg is an empty sequence") as e:
            self.manabase(ValueError("max() arg is an empty sequence"))
        self.assertNotIsInstance(e.exception, EntreeInvalideError)

    def test_equilibrage_options_contradictoires_arret_avec_le_message(self):
        with tempfile.TemporaryDirectory() as d:
            deck = Path(d) / "Deck.txt"
            deck.write_text("1 Forest\n", encoding="utf-8")
            o = argparse.Namespace(cout_min=5, cout_max=3)
            with self.assertRaises(SystemExit) as e:
                chaine.equilibrer(deck, "Deck", [], {}, {}, o, 99, interactive=False)
        self.assertEqual(e.exception.code, "--cout-min 5 plus grand que --cout-max 3 : aucun ajout possible.")


class Reprise(unittest.TestCase):
    def test_relance_tous_lit_chaine_et_ancien_manabase(self):
        hist = [
            {"cmd": ["py", "/x/manabase.py", "decklist/Deck.txt", "--gate", "--no-vault"]},
            {"cmd": ["py", "/x/chaine.py", "decklist/Deck.txt", "--landfall", "--interactif"]},
        ]
        self.assertEqual(chaine.last_manabase(hist, Path("decklist/Deck.txt")), ["--landfall"])
        self.assertEqual(chaine.last_manabase(hist[:1], Path("decklist/Deck.txt")), ["--gate"])

    def test_opts_de_la_relance_remplace_la_valeur_de_l_historique(self):
        self.assertEqual(
            chaine.merge_options(["--taille", "100", "--landfall"], ["--taille", "99"]),
            ["--landfall", "--taille", "99"],
        )
        self.assertEqual(
            chaine.merge_options(["--biland", "A", "B", "--gate"], ["--sans-degats", "--gate"]),
            ["--biland", "A", "B", "--sans-degats", "--gate"],
        )
        self.assertEqual(chaine.merge_options(["--taille=100"], ["--taille", "99"]), ["--taille", "99"])
        self.assertEqual(chaine.merge_options([], []), [])

    def historique(self, contenu=None):
        """HISTORY_FILE dans un dossier temporaire (contenu None : fichier absent)."""
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        sauve = chaine.HISTORY_FILE
        self.addCleanup(setattr, chaine, "HISTORY_FILE", sauve)
        chaine.HISTORY_FILE = d / "vault" / ".historique.jsonl"
        if contenu is not None:
            chaine.HISTORY_FILE.parent.mkdir()
            chaine.HISTORY_FILE.write_text(contenu, encoding="utf-8")
        return chaine.HISTORY_FILE

    def test_historique_absent_vide(self):
        self.historique()
        self.assertEqual(chaine.load_history(), [])

    def test_historique_ligne_illisible_arrete(self):
        for ligne in ("{pas du json", "[1, 2]"):
            with self.subTest(ligne=ligne):
                f = self.historique('{"cmd": ["chaine", "Deck.txt"]}\n\n' + ligne + "\n")
                with self.assertRaises(SystemExit) as e:
                    chaine.load_history()
                self.assertIn(f"{f}, ligne 3 illisible", str(e.exception.code))

    def test_historique_ecrit_puis_relu(self):
        self.historique()
        chaine.log(["chaine", "Deck.txt", "--landfall"])
        self.assertEqual([e["cmd"] for e in chaine.load_history()], [["chaine", "Deck.txt", "--landfall"]])

    def test_ecriture_impossible_signalee(self):
        f = self.historique()
        f.parent.mkdir()
        f.mkdir()  # un dossier à la place du fichier : open échoue
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            chaine.log(["chaine", "Deck.txt"])
        self.assertIn("lancement non historisé", err.getvalue())

    def test_historique_ancien_et_nouveau_format(self):
        # lanceur avant la refonte : chemin du script ; depuis : nom de l'entrée
        hist = [
            {"cmd": ["py", "/x/chaine.py", "decklist/Deck.txt", "--gate"]},
            {"cmd": ["chaine", "decklist/Deck.txt", "--landfall", "--interactif"]},
        ]
        self.assertEqual(chaine.last_manabase(hist, Path("decklist/Deck.txt")), ["--landfall"])
        self.assertEqual(chaine.last_manabase(hist[:1], Path("decklist/Deck.txt")), ["--gate"])


if __name__ == "__main__":
    unittest.main()
