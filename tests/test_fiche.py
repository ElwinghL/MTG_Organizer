"""Fiche de deck (fiche.py) et sa migration (entrée « fiches ») : lecture d'une ligne de la chaîne, argv rendu,
fiche refusée avec un message clair, fiche existante jamais remplacée. Index et config factices ; ni réseau, ni
données de l'utilisateur."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from aide import carte

import fiche
from controleurs import config, deck, donnees, outils, vault

CARTES = {
    c["name"].lower(): c
    for c in (
        carte("Grandmother Goby", "Legendary Creature — Goblin", ""),
        carte("Grizzly Bears", "Creature — Bear", ""),
        carte("Tymna the Weaver", "Legendary Creature — Human Cleric", "Partner"),
        carte("Kraum, Ludevic's Opus", "Legendary Creature — Zombie Horror", "Partner"),
        carte("Wilson, Refined Grizzly", "Legendary Creature — Bear Warrior", "Choose a Background"),
        carte("Raised by Giants", "Legendary Enchantment — Background", "Commander creatures you own get +10/+10."),
        # rituel légendaire maison (custom/) qui « can be your commander »
        carte("Fatal Shockwave", "Legendary Sorcery", "Fatal Shockwave can be your commander."),
    )
}
find = CARTES.get
find_nom = lambda n: CARTES.get(n.lower())

GOBY = [
    "--commander",
    "Grandmother Goby",
    "--tribal",
    "Merfolk",
    "--tribal",
    "Merfolk",
    "--favoriser-type",
    "instant",
    "--mot-cle",
    "instant",
    "--interactif",
    "--cout-min",
    "4",
    "--landfall",
    "--style",
    "flash",
]


def bonne(**k):
    return {"commandant": ["Grandmother Goby"], "buts": [], "options": [], **k}


class LigneDeLaChaine(unittest.TestCase):
    def test_buts_a_part_but_repete_une_fois_lancement_seul_oublie(self):
        self.assertEqual(
            fiche.depuis_argv(GOBY),
            {
                "commandant": ["Grandmother Goby"],
                "buts": [
                    {"sorte": "tribal", "nom": "Merfolk"},
                    {"sorte": "mot-cle", "nom": "instant"},
                    {"sorte": "style", "nom": "landfall"},
                    {"sorte": "style", "nom": "flash"},
                ],
                "options": ["--favoriser-type", "instant", "--cout-min", "4"],
            },
        )

    def test_aller_retour(self):
        f = fiche.depuis_argv(GOBY)
        self.assertEqual(fiche.depuis_argv(fiche.options(f)), f)

    def test_forme_avec_egal(self):
        self.assertEqual(
            fiche.depuis_argv(["--commander=Grandmother Goby", "--tribal=Elf", "--taille=100"]),
            bonne(buts=[{"sorte": "tribal", "nom": "Elf"}], options=["--taille", "100"]),
        )

    def test_partenaires_en_un_seul_commander(self):
        f = fiche.depuis_argv(["--commander", "Tymna the Weaver ; Kraum, Ludevic's Opus"])
        self.assertEqual(f["commandant"], ["Tymna the Weaver", "Kraum, Ludevic's Opus"])
        self.assertEqual(fiche.options(f)[:2], ["--commander", "Tymna the Weaver ; Kraum, Ludevic's Opus"])


class AnciensButs(unittest.TestCase):
    def test_ancien_but_devient_style_sans_doublon(self):
        f = bonne(buts=[{"sorte": "gain-vie"}, {"sorte": "style", "nom": "lifegain"}, {"sorte": "landfall"}])
        self.assertEqual(
            fiche.a_jour(f)["buts"], [{"sorte": "style", "nom": "lifegain"}, {"sorte": "style", "nom": "landfall"}]
        )

    def test_fiche_a_jour_rendue_telle_quelle(self):
        f = bonne(buts=[{"sorte": "tribal", "nom": "Elf"}])
        self.assertIs(fiche.a_jour(f), f)


class Validation(unittest.TestCase):
    def refus(self, f, motif):
        with self.assertRaisesRegex(ValueError, motif):
            fiche.valider(f, find_nom)

    def test_fiche_bien_formee_acceptee(self):
        fiche.valider(fiche.depuis_argv(GOBY), find_nom)

    def test_commandants_permis(self):
        for noms in (
            ["Fatal Shockwave"],
            ["Tymna the Weaver", "Kraum, Ludevic's Opus"],
            ["Wilson, Refined Grizzly", "Raised by Giants"],
        ):
            fiche.valider(bonne(commandant=noms), find_nom)

    def test_commandants_refuses(self):
        self.refus(bonne(commandant=["Grizzly Bears"]), "ne peut pas être commandant")
        self.refus(bonne(commandant=["Inconnu"]), "introuvable")
        self.refus(bonne(commandant=["Tymna the Weaver", "Grandmother Goby"]), "ne peuvent pas commander ensemble")
        self.refus(bonne(commandant=[]), "un nom, ou deux")

    def test_buts_refuses(self):
        self.refus(bonne(buts=[{"sorte": "style", "nom": "inconnu"}]), "style inconnu")
        self.refus(bonne(buts=[{"sorte": "couleur", "nom": "bleu"}]), "sorte de but inconnue")
        self.refus(bonne(buts=[{"sorte": "tribal"}]), "un nom est attendu")
        self.refus(bonne(buts=[{"sorte": "landfall", "nom": "x"}]), "pas de nom attendu")

    def test_options_sans_but_ni_lancement(self):
        self.refus(bonne(options=["--tribal", "Elf"]), "--tribal")
        self.refus(bonne(options=["--interactif"]), "--interactif")
        self.refus(bonne(options="--gate"), "liste de mots")

    def test_bracket_garde_par_la_fiche_jusqu_a_l_equilibrage(self):
        import atelier
        import equilibrage as eq

        f = fiche.depuis_argv(["--commander", "Grandmother Goby", "--bracket", "5", "--gate"])
        self.assertEqual(f["options"], ["--bracket", "5", "--gate"])
        self.assertEqual(
            atelier.pour_parseur(fiche.options(f), eq.parser()), ["--commander", "Grandmother Goby", "--bracket", "5"]
        )
        self.assertEqual(deck.chaine_parser().parse_known_args(["d.txt", *fiche.options(f)])[0].bracket, 5)


class Migration(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.racine = Path(d.name)
        (self.racine / "decklist").mkdir()
        (self.racine / "config").mkdir()
        for nom in ("Goby", "Ours", "Ancien"):
            (self.racine / "decklist" / f"{nom}.txt").write_text("1 Grizzly Bears\n", encoding="utf-8")
        self.memo = {
            "Goby.txt": {"chaine": '--commander "Grandmother Goby" --tribal Merfolk --interactif'},
            "Ours.txt": {"chaine": "--commander 'Grizzly Bears'"},
        }
        (self.racine / "config" / "lanceur.json").write_text(json.dumps({"memo_decks": self.memo}), encoding="utf-8")
        self.ancienne = bonne(commandant=["Fatal Shockwave"])
        self.decks = self.racine / "config" / "decks.json"
        self.decks.write_text(json.dumps({"Ancien": self.ancienne}), encoding="utf-8")
        for p in (
            mock.patch.object(config, "ROOT", self.racine),
            mock.patch.object(config, "DECKS_FILE", self.decks),
            mock.patch.object(config, "load_commanders", return_value={}),
            mock.patch.object(deck, "load_history", return_value=[]),
            mock.patch.object(vault, "ROOT", self.racine),
            mock.patch.object(donnees, "get_shared_index", return_value=(CARTES, {})),
        ):
            p.start()
            self.addCleanup(p.stop)

    def lancer(self, *argv):
        with redirect_stdout(io.StringIO()) as out:
            code = outils.fiches(list(argv))
        return code, out.getvalue()

    def test_fiche_creee_refusee_signalee_existante_gardee(self):
        code, out = self.lancer()
        self.assertEqual(code, 1)
        self.assertIn("Ours : fiche refusée (Grizzly Bears ne peut pas être commandant", out)
        self.assertEqual(
            json.loads(self.decks.read_text(encoding="utf-8")),
            {"Ancien": self.ancienne, "Goby": bonne(buts=[{"sorte": "tribal", "nom": "Merfolk"}])},
        )

    def test_dry_n_ecrit_rien(self):
        avant = self.decks.read_text(encoding="utf-8")
        code, out = self.lancer("--dry")
        self.assertEqual(self.decks.read_text(encoding="utf-8"), avant)
        self.assertIn("1 fiche(s) à créer", out)

    def test_historique_si_le_menu_n_a_rien(self):
        self.memo.clear()
        (self.racine / "config" / "lanceur.json").write_text("{}", encoding="utf-8")
        hist = [{"date": "d", "cmd": ["chaine", "decklist/Goby.txt", "--commander", "grandmother goby", "--gate"]}]
        with mock.patch.object(deck, "load_history", return_value=hist):
            self.lancer()
        goby = json.loads(self.decks.read_text(encoding="utf-8"))["Goby"]
        self.assertEqual(goby, bonne(options=["--gate"]))  # nom Scryfall exact, casse comprise


if __name__ == "__main__":
    unittest.main()
