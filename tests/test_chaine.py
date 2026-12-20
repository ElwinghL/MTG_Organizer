"""Chaîne de controleurs/deck.py (manabase -> équilibrage -> manabase refaite -> homogénéisation) : options passées
à la manabase, ordre des étapes (étapes et équilibrage remplacés par des faux), reprise par la relance de tous les
decks et migration des options mémorisées du lanceur (avant la chaîne, « Mana base » la portait)."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

from aide import RACINE
from controleurs import deck as chaine
from controleurs import donnees


class Options(unittest.TestCase):
    def test_inconnues_passees_a_manabase_sans_abreviation(self):
        a, rest = chaine.chaine_parser().parse_known_args(
            ["d.txt", "--commander", "Chef", "--sans-degats", "--biland", "Underground Sea", "Tropical Island",
             "--favoriser-type", "instant", "--bilands-engages", "12", "--interactif", "--tribal", "Elf"])
        self.assertFalse(a.sans_equilibrage)                # --sans-degats n'abrège pas --sans-equilibrage
        self.assertEqual(a.favoriser_type, ["instant"])     # équilibrage seulement : pas pour manabase.py
        self.assertEqual(chaine.manabase_args(a, rest),
                         ["--commander", "Chef", "--tribal", "Elf", "--sans-degats", "--biland", "Underground Sea",
                          "Tropical Island", "--bilands-engages", "12", "--interactif"])


class Etapes(unittest.TestCase):
    def setUp(self):
        self._dossier = tempfile.TemporaryDirectory()
        self.tmp = Path(self._dossier.name)
        self.deck = self.tmp / "Deck.txt"
        self.deck.write_text("1 Forest\n", encoding="utf-8")
        (self.tmp / "Deck.manabase_proposee.txt").write_text("1 Forest\n", encoding="utf-8")
        (self.tmp / "Deck.equilibrage_propose.txt").write_text("1 Forest\n1 Sort\n", encoding="utf-8")
        self._vrais = (chaine.manabase, chaine.homogeneisation, donnees.get_shared_index, donnees.reports_dir,
                       chaine.equilibrer, chaine.mb.needs_change)
        self.etapes, self.equilibrages = [], []
        chaine.manabase = lambda argv: self.etapes.append(["manabase", *argv])
        chaine.homogeneisation = lambda argv: self.etapes.append(["homogeneisation", *argv])
        donnees.get_shared_index = lambda: ({}, {})
        donnees.reports_dir = lambda: self.tmp

    def tearDown(self):
        (chaine.manabase, chaine.homogeneisation, donnees.get_shared_index, donnees.reports_dir, chaine.equilibrer,
         chaine.mb.needs_change) = self._vrais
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
        self.assertEqual(self.etapes, [
            ["manabase", "--chaine", str(self.deck), "--landfall", "--gate", "--interactif"],
            ["manabase", "--chaine", nouv, "--landfall", "--gate", "--interactif", "--nom", "Deck.txt"],
            ["homogeneisation", str(self.tmp / "Deck.manabase_proposee.txt"), "--nom", "Deck.txt",
             "--no-clipboard"]])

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
            chaine.vt.manabase_lignes = lambda rap: [(f"Terrains {rap['terrains']}", None, "tous"),
                                                     ("Pour la console", None, "console")]
            res = {"report_json": {"version": 1, "rapport": {"terrains": 36}},
                   "proposal": ["1 Forest", "1 Sol Ring"]}
            report, prop = chaine.write_manabase("Deck", res)
            self.assertEqual((report.read_text(encoding="utf-8"), prop.read_text(encoding="utf-8")),
                             ("Terrains 36\n", "1 Forest\n1 Sol Ring\n"))
            self.assertEqual((report.name, prop.name), ("Deck.manabase.txt", "Deck.manabase_proposee.txt"))
            import json
            self.assertEqual(json.loads((Path(d) / "Deck.manabase.json").read_text(encoding="utf-8")),
                             res["report_json"])


class ValidationApresScriptSeul(unittest.TestCase):
    """Manabase / équilibrage seuls : la liste choisie n'entre dans decklist/ que si elle est validée."""

    def setUp(self):
        self.appels = []
        self._vrai = chaine.homogeneisation
        chaine.homogeneisation = self.appels.append

    def tearDown(self):
        chaine.homogeneisation = self._vrai

    def test_non_rien_d_ecrit(self):
        for rep in ("", "n"):
            self.assertFalse(chaine.valider(Path("p.txt"), "Deck.txt", None, ask=lambda q, r=rep: r))
        def fin(q):
            raise EOFError
        self.assertFalse(chaine.valider(Path("p.txt"), "Deck.txt", None, ask=fin))
        self.assertEqual(self.appels, [])

    def test_oui_homogeneisation_sous_le_nom_du_deck(self):
        self.assertTrue(chaine.valider(Path("p.txt"), "Deck.txt", {"name": "Chef"}, True, ask=lambda q: "o"))
        self.assertEqual(self.appels, [["p.txt", "--nom", "Deck.txt", "--commandant", "Chef", "--no-clipboard"]])


class Reprise(unittest.TestCase):
    def test_relance_tous_lit_chaine_et_ancien_manabase(self):
        hist = [{"cmd": ["py", "/x/manabase.py", "decklist/Deck.txt", "--gate", "--no-vault"]},
                {"cmd": ["py", "/x/chaine.py", "decklist/Deck.txt", "--landfall", "--interactif"]}]
        self.assertEqual(chaine.last_manabase(hist, Path("decklist/Deck.txt")), ["--landfall"])
        self.assertEqual(chaine.last_manabase(hist[:1], Path("decklist/Deck.txt")), ["--gate"])

    def test_opts_de_la_relance_remplace_la_valeur_de_l_historique(self):
        self.assertEqual(chaine.merge_options(["--taille", "100", "--landfall"], ["--taille", "99"]),
                         ["--landfall", "--taille", "99"])
        self.assertEqual(chaine.merge_options(["--biland", "A", "B", "--gate"], ["--sans-degats", "--gate"]),
                         ["--biland", "A", "B", "--sans-degats", "--gate"])
        self.assertEqual(chaine.merge_options(["--taille=100"], ["--taille", "99"]), ["--taille", "99"])
        self.assertEqual(chaine.merge_options([], []), [])

    def test_historique_ancien_et_nouveau_format(self):
        # lanceur avant la refonte : chemin du script ; depuis : nom de l'entrée
        hist = [{"cmd": ["py", "/x/chaine.py", "decklist/Deck.txt", "--gate"]},
                {"cmd": ["chaine", "decklist/Deck.txt", "--landfall", "--interactif"]}]
        self.assertEqual(chaine.last_manabase(hist, Path("decklist/Deck.txt")), ["--landfall"])
        self.assertEqual(chaine.last_manabase(hist[:1], Path("decklist/Deck.txt")), ["--gate"])

    def test_lanceur_memoire_de_mana_base_passe_a_la_chaine(self):
        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)
        state = {"memo_decks": {"Deck.txt": {"manabase.py": '--commander "Chef X" --favoriser-type instant '
                                                            '--cout-min 4 --gate --no-vault'},
                                "Autre.txt": {"manabase.py": "--gate", "chaine.py": "--landfall",
                                              "homogeneise_sets.py": "--illustration chat"}}}
        memo = la.migrate_memo(state)["memo_decks"]
        self.assertEqual(memo["Deck.txt"]["chaine"],
                         '--commander "Chef X" --favoriser-type instant --cout-min 4 --gate --no-vault')
        self.assertEqual(memo["Deck.txt"]["manabase"], "--commander 'Chef X' --gate")
        self.assertEqual(memo["Autre.txt"]["chaine"], "--landfall")      # déjà mémorisée : gardée
        # avant la refonte, rangées sous le nom du script : désormais sous celui de l'entrée
        self.assertEqual(memo["Autre.txt"], {"manabase": "--gate", "chaine": "--landfall",
                                             "homogeneise": "--illustration chat"})



class RelanceDeTousLesDecks(unittest.TestCase):
    def setUp(self):
        self._dossier = tempfile.TemporaryDirectory()
        root = Path(self._dossier.name)
        (root / "decklist").mkdir()
        for nom in ("A", "B"):
            (root / "decklist" / f"{nom}.txt").write_text("1 Forest\n", encoding="utf-8")
        self._vrais = (chaine.ROOT, chaine.HISTORY_FILE, chaine.chaine)
        chaine.ROOT, chaine.HISTORY_FILE = root, root / "vault" / ".historique.jsonl"
        self.lances = []

        def faux(argv):
            self.lances.append(Path(argv[0]).stem)
            if argv[0].endswith("A.txt"):
                raise SystemExit("Commandant introuvable : X")
            return 0
        chaine.chaine = faux

    def tearDown(self):
        chaine.ROOT, chaine.HISTORY_FILE, chaine.chaine = self._vrais
        self._dossier.cleanup()

    def test_echec_d_un_deck_n_arrete_pas_les_suivants(self):
        self.assertEqual(chaine.relance(["--sans-equilibrage"]), 1)
        self.assertEqual(self.lances, ["A", "B"])

    def test_erreur_inattendue_deck_suivant_traite(self):
        # un bug (KeyError) dans un deck : diagnostic et trace affichés, ÉCHEC, puis le deck suivant
        import contextlib
        import io

        def bug(argv):
            self.lances.append(Path(argv[0]).stem)
            if argv[0].endswith("A.txt"):
                raise KeyError("prints")
        chaine.chaine = bug
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(chaine.relance(["--sans-equilibrage"]), 1)
        self.assertEqual(self.lances, ["A", "B"])
        self.assertIn("A : erreur inattendue, KeyError : 'prints'", err.getvalue())
        self.assertIn("Traceback", err.getvalue())
        self.assertIn("ÉCHEC (KeyError", out.getvalue())

    def test_stop_au_premier_echec(self):
        self.assertEqual(chaine.relance(["--sans-equilibrage", "--stop"]), 1)
        self.assertEqual(self.lances, ["A"])


if __name__ == "__main__":
    unittest.main()
