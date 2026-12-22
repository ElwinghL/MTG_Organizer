"""Atelier : sessions de l'accueil et de la fiche (atelier.py), lecture des decks et des fiches
(controleurs/atelier.py), écrans pilotés au clavier (vues/atelier.py) et boucle du lanceur. Dossiers et index
factices ; ni réseau, ni données de l'utilisateur."""
import importlib.util
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from aide import AVEC_PT, RACINE, carte

import atelier as at
import equilibrage as eq
import manabase as mb
from controleurs import atelier as ca
from controleurs import config, donnees, outils, vault

CARTES = {c["name"].lower(): c for c in (
    carte("Grandmother Goby", "Legendary Creature — Goblin", ""),
    carte("Grizzly Bears", "Creature — Bear", ""),
    {**carte("Sol Ring", "Artifact", "{T}: Add {C}{C}."), "cmc": 1},
    {**carte("Wrath of God", "Sorcery", "Destroy all creatures."), "cmc": 4},
    carte("Forest", "Basic Land — Forest", "", produced="G"))}
find = lambda n: CARTES.get(n.lower())


def goby(**k):
    return {"commandant": ["Grandmother Goby"], "buts": [], "options": [], **k}


class Resume(unittest.TestCase):
    def test_cartes_terrains_et_mv_des_sorts(self):
        r = at.resume(mb.parse_lines("1 Sol Ring\n1 Wrath of God\n10 Forest\n1 Carte Inconnue\n\nSIDEBOARD:\n"
                                     "1 Grizzly Bears\n"), find)
        self.assertEqual(r, {"cartes": 13, "terrains": 10, "mvs": [1, 4]})
        self.assertEqual(at.mv_moyenne(r["mvs"]), 2.5)
        self.assertEqual(at.mv_moyenne([]), 0.0)


class Buts(unittest.TestCase):
    def test_texte_aller_retour(self):
        for b in ({"sorte": "tribal", "nom": "Elf"}, {"sorte": "landfall"}, {"sorte": "mot-cle", "nom": "mutate"}):
            self.assertEqual(at.but_depuis_texte(at.but_texte(b)), b)
        self.assertEqual(at.but_texte({"sorte": "style", "nom": "flash"}), "style flash « Flash (jeu au tour adverse) »")
        with self.assertRaisesRegex(ValueError, "sortes"):
            at.but_depuis_texte("couleur bleu")

    def test_completions_sorte_puis_nom(self):
        self.assertEqual(at.completions_but("ga", [], []), [("gain-vie", "gain-vie")])
        self.assertEqual(at.completions_but("tribal el", ["Bear", "Elf", "Shapeshifter"], []), [("tribal Elf", "Elf")])
        flash = at.completions_but("style flash", [], [])
        self.assertEqual(flash[0], ("style flash", "flash · Flash (jeu au tour adverse)"))
        self.assertEqual(at.completions_but("landfall x", [], []), [])


class Commande(unittest.TestCase):
    def test_options_triees_par_entree_et_ecrans_ouverts(self):
        f = goby(buts=[{"sorte": "tribal", "nom": "Merfolk"}], options=["--gate", "--favoriser-type", "instant"])
        self.assertEqual(at.commande("e", f, "decklist/G.txt", eq.parser()),
                         ["equilibrage", "decklist/G.txt", "--commander", "Grandmother Goby", "--tribal", "Merfolk",
                          "--favoriser-type", "instant", "--interactif"])     # --gate : manabase seulement
        self.assertEqual(at.commande("m", f, "originaux/G.txt", mb.parser())[-3:], ["Merfolk", "--gate", "--interactif"])
        self.assertEqual(at.commande("v", f, "decklist/G.txt", None),
                         ["homogeneise", "decklist/G.txt", "--commandant", "Grandmother Goby"])


class Accueil(unittest.TestCase):
    def test_selection_tourne_et_finit_sur_outils(self):
        s = at.AccueilSession([{"nom": "A", "en_cours": False}, {"nom": "B", "en_cours": True}], choisi="B")
        self.assertEqual(s.choix(), ("deck", "B"))
        s.bouger(1)
        self.assertEqual(s.choix(), ("outils", None))
        s.bouger(1)
        self.assertEqual(s.choix(), ("deck", "A"))
        self.assertEqual(at.AccueilSession([], "X").choix(), ("outils", None))


class Fiche(unittest.TestCase):
    def setUp(self):
        self.ecrites = []
        self.s = at.FicheSession("G", goby(), find, self.ecrites.append)

    def test_changement_valide_enregistre(self):
        self.assertTrue(self.s.ajouter_but("tribal Merfolk"))
        self.assertTrue(self.s.options("--gate --taille 99"))
        self.assertTrue(self.s.commandant('"grandmother goby"'))
        self.assertEqual(self.s.fiche, goby(buts=[{"sorte": "tribal", "nom": "Merfolk"}],
                                            options=["--gate", "--taille", "99"]))
        self.assertEqual(len(self.ecrites), 3)
        self.assertTrue(self.s.retirer_but(0))
        self.assertEqual(self.s.fiche["buts"], [])

    def test_changement_refuse_rien_d_ecrit(self):
        for appel, motif in ((lambda: self.s.commandant("Grizzly Bears"), "ne peut pas être commandant"),
                             (lambda: self.s.ajouter_but("style inconnu"), "style inconnu"),
                             (lambda: self.s.ajouter_but("couleur bleu"), "sortes"),
                             (lambda: self.s.options("--tribal Elf"), "--tribal"),
                             (lambda: self.s.options('"ouvert'), "options")):
            self.assertFalse(appel())
            self.assertIn(motif, self.s.message)
        self.assertFalse(self.s.retirer_but(3))
        self.s.ajouter_but("landfall")
        self.assertFalse(self.s.ajouter_but("landfall"))
        self.assertEqual(self.s.message, "but déjà présent")
        self.assertEqual(self.s.fiche, goby(buts=[{"sorte": "landfall"}]))
        self.assertEqual(len(self.ecrites), 1)


class Dossiers(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.racine = Path(d.name)
        for dossier, noms in (("decklist", ("Final", "Les_deux")), ("originaux", ("Les_deux", "en_cours"))):
            (self.racine / dossier).mkdir()
            for n in noms:
                (self.racine / dossier / f"{n}.txt").write_text(f"1 Sol Ring\n2 Forest\n# {dossier}\n",
                                                                encoding="utf-8")
        (self.racine / "config").mkdir()
        self.decks = self.racine / "config" / "decks.json"
        for p in (mock.patch.object(donnees, "ROOT", self.racine),
                  mock.patch.object(config, "DECKS_FILE", self.decks),
                  mock.patch.object(config, "load_commanders", return_value={}),
                  mock.patch.object(vault, "ROOT", self.racine)):
            p.start()
            self.addCleanup(p.stop)

    def test_decks_des_deux_dossiers(self):
        self.assertEqual(ca.liste_decks(), [{"nom": "en_cours", "en_cours": True},
                                            {"nom": "Final", "en_cours": False},
                                            {"nom": "Les_deux", "en_cours": False}])

    def test_liste_lue_selon_l_entree(self):
        self.assertEqual(ca.chemin("Les_deux", "chaine").parent.name, "originaux")
        self.assertEqual(ca.chemin("Les_deux", "equilibrage").parent.name, "decklist")
        self.assertEqual(ca.chemin("en_cours", "tts").parent.name, "originaux")      # pas encore dans decklist/
        self.assertEqual(ca.chemin("Final", "manabase").parent.name, "decklist")
        with self.assertRaisesRegex(ValueError, "ni dans decklist/ ni dans originaux/"):
            ca.chemin("Absent", "chaine")
        self.assertEqual(ca.resume("Final", find), {"cartes": 3, "terrains": 2, "mvs": [1]})

    def test_dernier_passage_le_plus_recent(self):
        self.assertIsNone(ca.dernier_passage("Final"))
        rap = self.racine / "rapports"
        rap.mkdir()
        for suf, t in (("manabase.json", 1_800_000_000), ("homogeneisation.json", 1_800_100_000),
                       ("equilibrage.txt", 1_900_000_000)):          # .txt : pas un passage
            (rap / f"Final.{suf}").write_text("{}", encoding="utf-8")
            os.utime(rap / f"Final.{suf}", (t, t))
        self.assertEqual(ca.dernier_passage("Final")[1], "validation")

    def test_fiche_lue_sinon_deduite_puis_enregistree_sans_ecraser(self):
        self.decks.write_text(json.dumps({"Final": goby()}), encoding="utf-8")
        self.assertEqual(ca.fiche("Final", CARTES, find), goby())
        with mock.patch.object(config, "load_commanders", return_value={"en_cours": [["Grandmother Goby", "", ""]]}):
            neuve = ca.fiche("en_cours", CARTES, find)
        self.assertEqual(neuve, goby())
        ca.enregistrer("en_cours", {**neuve, "options": ["--gate"]})
        self.assertEqual(json.loads(self.decks.read_text(encoding="utf-8")),
                         {"Final": goby(), "en_cours": goby(options=["--gate"])})

    def test_migration_seulement_sans_decks_json(self):
        with mock.patch.object(outils, "fiches") as fiches, redirect_stdout(io.StringIO()):
            self.assertTrue(ca.migrer_si_absent())
            fiches.assert_called_once_with([])
            self.decks.write_text("{}", encoding="utf-8")
            self.assertFalse(ca.migrer_si_absent())
            fiches.assert_called_once()


@AVEC_PT
class Ecrans(unittest.TestCase):
    def piloter(self, ecran, touches, *args):
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output import DummyOutput

        from vues import atelier as va
        with create_pipe_input() as inp:
            inp.send_text(touches)
            return getattr(va, ecran)(*args, pt_input=inp, pt_output=DummyOutput())

    def test_accueil(self):
        decks = [{"nom": "A", "en_cours": False}, {"nom": "B", "en_cours": True}]
        infos = lambda nom: [f"infos {nom}"]
        self.assertEqual(self.piloter("accueil", "\x1b[B\r", at.AccueilSession(decks), infos), ("deck", "B"))
        self.assertEqual(self.piloter("accueil", "o", at.AccueilSession(decks), infos), ("outils", None))
        self.assertIsNone(self.piloter("accueil", "\x1b", at.AccueilSession(decks), infos))

    def test_fiche_but_ajoute_puis_action(self):
        ecrites = []
        s = at.FicheSession("G", goby(options=["--gate"]), find, ecrites.append)
        aides = {"commandants": {}, "types": ["Elf"], "mots": [], "options": [("--gate", "", "aide", False)],
                 "valeurs": {}}
        # Tab : Actions -> Commandant ; ↓ : liste des buts ; Tab : nouveau but ; saisie, Entrée ; Maj+Tab x3 :
        # Actions ; c. Échap à la fin : une touche mal routée fait échouer le test au lieu de le bloquer
        touches = "\t\x1b[B\ttribal Elf\r\x1b[Z\x1b[Z\x1b[Zc\x1b"
        self.assertEqual(self.piloter("fiche", touches, s, [1, 4], aides), "c")
        self.assertEqual(s.fiche["buts"], [{"sorte": "tribal", "nom": "Elf"}])
        self.assertEqual(len(ecrites), 1)
        self.assertIsNone(self.piloter("fiche", "\x1b", s, [], aides))


class BoucleDuLanceur(unittest.TestCase):
    def test_accueil_fiche_action_puis_quitter(self):
        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)
        from vues import atelier as va
        lances = []
        with mock.patch.object(ca, "migrer_si_absent"), \
                mock.patch.object(la, "load_card_data", return_value=({}, [], [], [])), \
                mock.patch.object(ca, "index", return_value=(CARTES, {}, find)), \
                mock.patch.object(ca, "liste_decks", return_value=[{"nom": "G", "en_cours": False}]), \
                mock.patch.object(ca, "fiche", return_value=goby()), \
                mock.patch.object(ca, "resume", return_value={"cartes": 1, "terrains": 0, "mvs": [2]}), \
                mock.patch.object(ca, "chemin", return_value=Path("originaux/G.txt")), \
                mock.patch.object(va, "accueil", side_effect=[("deck", "G"), None]), \
                mock.patch.object(va, "fiche", side_effect=["c", None]), \
                mock.patch.object(la, "lancer", side_effect=lambda cmd: lances.append(cmd) or True), \
                redirect_stdout(io.StringIO()):
            la.atelier()
        self.assertEqual(lances, [["chaine", "originaux/G.txt", "--commander", "Grandmother Goby", "--interactif"]])

    def test_resume_de_l_accueil(self):
        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)
        with mock.patch.object(ca, "fiche", return_value=goby(buts=[{"sorte": "landfall"}])), \
                mock.patch.object(ca, "resume", return_value={"cartes": 99, "terrains": 37, "mvs": [2, 4]}), \
                mock.patch.object(ca, "dernier_passage", return_value=("2026-12-21", "manabase")):
            lignes = la.infos_deck("G", CARTES, find, {})
        self.assertEqual(lignes, ["Commandant : Grandmother Goby", "Buts : landfall",
                                  "99 cartes · 37 terrains · MV moy. 3.00", "Dernier passage : 2026-12-21 (manabase)"])


if __name__ == "__main__":
    unittest.main()
