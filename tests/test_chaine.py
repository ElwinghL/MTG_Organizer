"""chaine.py (manabase -> équilibrage -> manabase refaite -> homogénéisation) : options passées à manabase.py,
ordre des étapes (sous-processus et équilibrage remplacés par des faux), reprise par relance_tous.py et
migration des options mémorisées du lanceur (avant chaine.py, « Mana base » portait la chaîne)."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

from aide import RACINE
import chaine
from controleurs import ecrans
import relance_tous as rt


class Options(unittest.TestCase):
    def test_inconnues_passees_a_manabase_sans_abreviation(self):
        a, rest = chaine.parser().parse_known_args(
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
        self._vrais = (chaine.step, chaine.get_shared_index, chaine.reports_dir, ecrans.equilibrage,
                       chaine.needs_change)
        self.etapes, self.equilibrages = [], []
        chaine.step = lambda cmd: self.etapes.append([Path(cmd[1]).name] + cmd[2:])
        chaine.get_shared_index = lambda: ({}, {})
        chaine.reports_dir = lambda: self.tmp

    def tearDown(self):
        (chaine.step, chaine.get_shared_index, chaine.reports_dir, ecrans.equilibrage,
         chaine.needs_change) = self._vrais
        self._dossier.cleanup()

    def lancer(self, *opts, change=True, courbe=("terrains conseillés 36 → 37",)):
        chaine.needs_change = lambda avant, apres: list(courbe)
        def faux_equilibrage(prop, stem, cmd, cards, alias, a, target, interactive, rep_dir):
            self.equilibrages.append((prop.name, stem, target, interactive))
            return self.tmp / "Deck.equilibrage_propose.txt" if change else None
        ecrans.equilibrage = faux_equilibrage
        self.assertEqual(chaine.main([str(self.deck), "--landfall", "--gate", *opts]), 0)

    def test_equilibrage_change_manabase_refaite_avec_ecran(self):
        self.lancer("--interactif", "--no-clipboard")
        nouv = str(self.tmp / "Deck.equilibrage_propose.txt")
        self.assertEqual(self.equilibrages, [("Deck.manabase_proposee.txt", "Deck", 99, True)])
        self.assertEqual(self.etapes, [
            ["manabase.py", "--chaine", str(self.deck), "--landfall", "--gate", "--interactif"],
            ["manabase.py", "--chaine", nouv, "--landfall", "--gate", "--interactif", "--nom", "Deck.txt"],
            ["homogeneise_sets.py", str(self.tmp / "Deck.manabase_proposee.txt"), "--nom", "Deck.txt",
             "--no-clipboard"]])

    def test_courbe_presque_inchangee_liste_equilibree_gardee_sans_relance(self):
        self.lancer(courbe=())
        self.assertEqual([e[0] for e in self.etapes], ["manabase.py", "homogeneise_sets.py"])
        self.assertEqual((self.tmp / "Deck.manabase_proposee.txt").read_text(encoding="utf-8"), "1 Forest\n1 Sort\n")

    def test_equilibrage_sans_changement_pas_de_relance(self):
        self.lancer(change=False)
        self.assertEqual([e[0] for e in self.etapes], ["manabase.py", "homogeneise_sets.py"])

    def test_echap_avec_cartes_en_trop_manabase_relancee(self):
        # Échap sans rien valider, 2 cartes pour 1 : seule la manabase propose des retraits de terrains
        prop = self.tmp / "Deck.manabase_proposee.txt"
        prop.write_text("1 Forest\n1 Sort\n", encoding="utf-8")
        self.lancer("--taille", "1", change=False, courbe=())
        self.assertEqual(self.etapes[1][:3], ["manabase.py", "--chaine", str(prop)])
        self.assertEqual(self.etapes[1][-2:], ["--nom", "Deck.txt"])

    def test_sans_equilibrage_ni_homogeneisation(self):
        self.lancer("--sans-equilibrage", "--no-homogeneise")
        self.assertEqual((self.equilibrages, [e[0] for e in self.etapes]), ([], ["manabase.py"]))


class ValidationApresScriptSeul(unittest.TestCase):
    """manabase.py / equilibrage.py lancés seuls : la liste choisie n'entre dans decklist/ que si elle est validée."""

    def setUp(self):
        import subprocess
        self.appels = []
        self._vrai = subprocess.run
        subprocess.run = lambda cmd: self.appels.append(cmd) or subprocess.CompletedProcess(cmd, 0)

    def tearDown(self):
        import subprocess
        subprocess.run = self._vrai

    def test_non_rien_d_ecrit(self):
        for rep in ("", "n"):
            self.assertFalse(ecrans.valider(Path("p.txt"), "Deck.txt", None, ask=lambda q, r=rep: r))
        def fin(q):
            raise EOFError
        self.assertFalse(ecrans.valider(Path("p.txt"), "Deck.txt", None, ask=fin))
        self.assertEqual(self.appels, [])

    def test_oui_homogeneisation_sous_le_nom_du_deck(self):
        self.assertTrue(ecrans.valider(Path("p.txt"), "Deck.txt", {"name": "Chef"}, True, ask=lambda q: "o"))
        self.assertEqual([Path(self.appels[0][1]).name] + self.appels[0][2:],
                         ["homogeneise_sets.py", "p.txt", "--nom", "Deck.txt", "--commandant", "Chef", "--no-clipboard"])


class Reprise(unittest.TestCase):
    def test_relance_tous_lit_chaine_et_ancien_manabase(self):
        hist = [{"cmd": ["py", "/x/manabase.py", "decklist/Deck.txt", "--gate", "--no-vault"]},
                {"cmd": ["py", "/x/chaine.py", "decklist/Deck.txt", "--landfall", "--interactif"]}]
        self.assertEqual(rt.last_manabase(hist, Path("decklist/Deck.txt")), ["--landfall"])
        self.assertEqual(rt.last_manabase(hist[:1], Path("decklist/Deck.txt")), ["--gate"])
        self.assertTrue(rt.deck_command(Path("decklist/Deck.txt"), [], False)[1].endswith("chaine.py"))

    def test_lanceur_memoire_de_mana_base_passe_a_la_chaine(self):
        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)
        state = {"memo_decks": {"Deck.txt": {"manabase.py": '--commander "Chef X" --favoriser-type instant '
                                                            '--cout-min 4 --gate --no-vault'},
                                "Autre.txt": {"manabase.py": "--gate", "chaine.py": "--landfall"}}}
        memo = la.migrate_memo(state)["memo_decks"]
        self.assertEqual(memo["Deck.txt"]["chaine.py"],
                         '--commander "Chef X" --favoriser-type instant --cout-min 4 --gate --no-vault')
        self.assertEqual(memo["Deck.txt"]["manabase.py"], "--commander 'Chef X' --gate")
        self.assertEqual(memo["Autre.txt"]["chaine.py"], "--landfall")      # déjà mémorisée : gardée


if __name__ == "__main__":
    unittest.main()
