"""Atelier : sessions de l'accueil et de la fiche (atelier.py), lecture des decks et des fiches
(controleurs/atelier.py), écrans pilotés au clavier (vues/atelier.py) et boucle du lanceur. Dossiers et index
factices ; ni réseau, ni données de l'utilisateur."""

import gzip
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
from test_decks_reference import prefs_vides

import atelier as at
import equilibrage as eq
import manabase as mb
from controleurs import atelier as ca
from controleurs import config, donnees, outils, vault
from vues import atelier as va

CARTES = {
    c["name"].lower(): c
    for c in (
        carte("Grandmother Goby", "Legendary Creature — Goblin", ""),
        carte("Grizzly Bears", "Creature — Bear", ""),
        {**carte("Sol Ring", "Artifact", "{T}: Add {C}{C}."), "cmc": 1},
        {**carte("Wrath of God", "Sorcery", "Destroy all creatures."), "cmc": 4},
        carte("Forest", "Basic Land — Forest", "", produced="G"),
        carte("Llanowar Elves", "Creature — Elf Druid", "", identity="U"),
    )
}
find = lambda n: CARTES.get(n.lower())


def goby(**k):
    return {"commandant": ["Grandmother Goby"], "buts": [], "options": [], **k}


class Resume(unittest.TestCase):
    def test_cartes_terrains_et_mv_des_sorts(self):
        r = at.resume(
            mb.parse_lines("1 Sol Ring\n1 Wrath of God\n10 Forest\n1 Carte Inconnue\n\nSIDEBOARD:\n1 Grizzly Bears\n"),
            find,
        )
        self.assertEqual(r, {"cartes": 13, "terrains": 10, "mvs": [1, 4]})
        self.assertEqual(at.mv_moyenne(r["mvs"]), 2.5)
        self.assertEqual(at.mv_moyenne([]), 0.0)


class Buts(unittest.TestCase):
    def test_texte_aller_retour(self):
        for b in ({"sorte": "tribal", "nom": "Elf"}, {"sorte": "mot-cle", "nom": "mutate"}):
            self.assertEqual(at.but_depuis_texte(at.but_texte(b)), b)
        self.assertEqual(
            at.but_texte({"sorte": "style", "nom": "flash"}), "style flash « Flash (jeu au tour adverse) »"
        )
        with self.assertRaisesRegex(ValueError, "sortes"):
            at.but_depuis_texte("couleur bleu")
        # ancienne sorte sans nom (fiches écrites avant --style landfall) : lue comme le style
        self.assertEqual(at.but_depuis_texte("gain-vie"), {"sorte": "style", "nom": "lifegain"})

    def test_completions_sorte_puis_nom(self):
        self.assertEqual(at.completions_but("ga", [], []), [])  # anciennes sortes plus proposées
        self.assertEqual(at.completions_but("tribal el", ["Bear", "Elf", "Shapeshifter"], []), [("tribal Elf", "Elf")])
        flash = at.completions_but("style flash", [], [])
        self.assertEqual(flash[0], ("style flash", "flash · Flash (jeu au tour adverse)"))
        self.assertEqual(at.completions_but("landfall x", [], []), [])


class ListeAValider(unittest.TestCase):
    def test_proposition_la_plus_recente_seulement_si_plus_recente_que_la_liste(self):
        base = ("decklist/D.txt", 100)
        self.assertEqual(at.liste_a_valider(base, []), "decklist/D.txt")  # aucune proposition
        self.assertEqual(at.liste_a_valider(base, [("m.txt", 50)]), "decklist/D.txt")  # plus ancienne
        self.assertEqual(at.liste_a_valider(base, [("m.txt", 150), ("e.txt", 120)]), "m.txt")


class Commande(unittest.TestCase):
    def test_options_triees_par_entree_et_ecrans_ouverts(self):
        f = goby(buts=[{"sorte": "tribal", "nom": "Merfolk"}], options=["--gate", "--favoriser-type", "instant"])
        # --gate : manabase seulement
        self.assertEqual(
            at.commande("e", "G", f, "decklist/G.txt", eq.parser()),
            [
                "equilibrage",
                "decklist/G.txt",
                "--commander",
                "Grandmother Goby",
                "--tribal",
                "Merfolk",
                "--favoriser-type",
                "instant",
                "--interactif",
            ],
        )
        self.assertEqual(
            at.commande("m", "G", f, "originaux/G.txt", mb.parser())[-3:], ["Merfolk", "--gate", "--interactif"]
        )
        # atelier du navigateur : sans les écrans à cocher
        self.assertEqual(
            at.commande("m", "G", f, "originaux/G.txt", mb.parser(), interactif=False)[-2:], ["Merfolk", "--gate"]
        )
        self.assertEqual(
            at.commande("v", "G", f, "decklist/G.txt", None),
            ["homogeneise", "decklist/G.txt", "--commandant", "Grandmother Goby", "--nom", "G.txt", "--ecraser"],
        )


class Accueil(unittest.TestCase):
    def test_selection_tourne_nouveau_deck_puis_outils(self):
        s = at.AccueilSession([{"nom": "A", "en_cours": False}, {"nom": "B", "en_cours": True}], choisi="B")
        self.assertEqual(s.choix(), ("deck", "B"))
        s.bouger(1)
        self.assertEqual(s.choix(), ("nouveau", None))
        s.bouger(1)
        self.assertEqual(s.choix(), ("outils", None))
        s.bouger(1)
        self.assertEqual(s.choix(), ("deck", "A"))
        s.aller("outils")
        self.assertEqual(s.choix(), ("outils", None))
        self.assertEqual(at.AccueilSession([], "X").choix(), ("nouveau", None))


class NouveauDeck(unittest.TestCase):
    def test_nom_et_commandant_verifies(self):
        self.assertEqual(
            at.nouveau_deck(" Goby Merfolk ", '"grandmother goby"', ["Autre"], find), ("Goby Merfolk", goby())
        )
        for nom, cmd, motif in (
            ("../x", "Grandmother Goby", "nom"),
            ("", "Grandmother Goby", "nom"),
            ("autre", "Grandmother Goby", "existe déjà"),
            ("Ours", "Grizzly Bears", "ne peut pas être commandant"),
        ):
            with self.assertRaisesRegex(ValueError, motif):
                at.nouveau_deck(nom, cmd, ["Autre"], find)


class Quantites(unittest.TestCase):
    LIGNES = ["1 Sol Ring (CMM) 400", "2 Forest", "", "SIDEBOARD:", "1 Grizzly Bears"]

    def test_ligne_changee_retiree_ou_ajoutee_avant_le_sideboard(self):
        self.assertEqual(at.changer_quantite(self.LIGNES, "Forest", 1)[1], "3 Forest")
        self.assertEqual(at.changer_quantite(self.LIGNES, "Sol Ring", -1), self.LIGNES[1:])
        self.assertEqual(
            at.changer_quantite(self.LIGNES, "Fire // Ice", 1),
            ["1 Sol Ring (CMM) 400", "2 Forest", "1 Fire / Ice", "", "SIDEBOARD:", "1 Grizzly Bears"],
        )
        # export avec le commandant en dernier bloc : l'ajout reste hors de son bloc
        export = ["1 Sol Ring", "", "1 Grandmother Goby"]
        self.assertEqual(
            at.changer_quantite(export, "Forest", 1, ["Grandmother Goby"]),
            ["1 Sol Ring", "1 Forest", "", "1 Grandmother Goby"],
        )
        self.assertEqual(at.changer_quantite(["1 Fire / Ice"], "Fire // Ice", -1), [])
        self.assertEqual(at.changer_quantite(["1 Forest"], "Absente", -1), ["1 Forest"])
        self.assertEqual(at.changer_quantite([], "Sol Ring", 1), ["1 Sol Ring"])


class Ajout(unittest.TestCase):
    def setUp(self):
        self.ecrites, self.appels = [], []

        def synergie(cartes):
            self.appels.append([c["name"] for _, c in cartes])
            return [{"name": "Wrath of God", "syn": ["thème du deck"]}]

        cands = at.jouables(CARTES, {"G"})
        self.s = at.AjoutSession("G", ["1 Sol Ring"], cands, find, synergie, 99, self.ecrites.append)

    def test_jouables_tries_par_rang(self):
        cartes = {
            "a": {**carte("A", "Sorcery", ""), "edhrec": 5},
            "b": {**carte("B", "Sorcery", ""), "edhrec": 1},
            "c": carte("C", "Sorcery", ""),
            "d": {**carte("D", "Sorcery", "", identity="U")},
            "e": {**carte("E", "Sorcery", ""), "legal": False},
        }
        cartes["b2"] = cartes["b"]  # face avant d'une carte double : une seule fois
        self.assertEqual([c["name"] for c in at.jouables(cartes, {"G"})], ["B", "A", "C"])

    def test_filtre_ajout_retrait_et_synergie_recalculee(self):
        self.s.taper("for")
        self.assertEqual([c["name"] for c in self.s.gauche()], ["Forest"])
        self.assertTrue(self.s.ajouter())
        self.assertTrue(self.s.ajouter())  # basique : plusieurs exemplaires
        self.assertEqual(self.ecrites[-1], ["1 Sol Ring", "2 Forest"])
        self.assertEqual(self.s.compte(), 3)
        self.assertEqual(self.appels[-1], ["Sol Ring", "Forest"])
        self.assertTrue(self.s.retirer())
        self.assertEqual(self.s.lignes, ["1 Sol Ring", "1 Forest"])
        self.s.taper("sol")
        self.assertFalse(self.s.ajouter())
        self.assertIn("déjà dans le deck", self.s.message)
        self.s.changer_de_liste()
        self.assertEqual(self.s.choisie(), "Wrath of God")
        self.assertFalse(self.s.retirer())
        self.assertIn("n'est pas dans le deck", self.s.message)
        self.assertTrue(self.s.ajouter())
        self.assertEqual(self.s.mvs(), [1, 4])
        self.s.bouger(5)
        self.assertEqual(self.s.i["droite"], 0)
        self.s.taper("zzz")
        self.s.changer_de_liste()
        self.assertIsNone(self.s.choisie())
        self.assertFalse(self.s.ajouter())

    def test_changer_par_nom(self):
        # la page web envoie un nom : seules les cartes jouables du deck, ou déjà dans sa liste, passent
        self.assertTrue(self.s.changer("wrath of god", 1))
        self.assertEqual(self.ecrites[-1], ["1 Sol Ring", "1 Wrath of God"])
        self.assertTrue(self.s.changer("Sol Ring", -1))
        self.assertEqual(self.s.lignes, ["1 Wrath of God"])
        for nom in ("Carte Inconnue", "Llanowar Elves"):
            with self.assertRaisesRegex(ValueError, "ni jouable"):
                self.s.changer(nom, 1)
        self.assertEqual(len(self.ecrites), 2)

    def test_relire_repart_de_la_liste(self):
        self.s.relire(["1 Grizzly Bears", "1 Wrath of God"])
        self.assertEqual((self.s.compte(), self.appels[-1]), (2, ["Grizzly Bears", "Wrath of God"]))
        self.assertEqual(self.ecrites, [])  # relire n'écrit rien


class Fiche(unittest.TestCase):
    def setUp(self):
        self.ecrites = []
        self.s = at.FicheSession("G", goby(), find, self.ecrites.append)

    def test_changement_valide_enregistre(self):
        self.assertTrue(self.s.ajouter_but("tribal Merfolk"))
        self.assertTrue(self.s.options("--gate --taille 99"))
        self.assertTrue(self.s.commandant('"grandmother goby"'))
        self.assertEqual(
            self.s.fiche, goby(buts=[{"sorte": "tribal", "nom": "Merfolk"}], options=["--gate", "--taille", "99"])
        )
        self.assertEqual(len(self.ecrites), 3)
        self.assertTrue(self.s.retirer_but(0))
        self.assertEqual(self.s.fiche["buts"], [])

    def test_changement_refuse_rien_d_ecrit(self):
        for appel, motif in (
            (lambda: self.s.commandant("Grizzly Bears"), "ne peut pas être commandant"),
            (lambda: self.s.ajouter_but("style inconnu"), "style inconnu"),
            (lambda: self.s.ajouter_but("couleur bleu"), "sortes"),
            (lambda: self.s.options("--tribal Elf"), "--tribal"),
            (lambda: self.s.options('"ouvert'), "options"),
        ):
            self.assertFalse(appel())
            self.assertIn(motif, self.s.message)
        self.assertFalse(self.s.retirer_but(3))
        self.s.ajouter_but("landfall")
        self.assertFalse(self.s.ajouter_but("landfall"))
        self.assertEqual(self.s.message, "but déjà présent")
        self.assertEqual(self.s.fiche, goby(buts=[{"sorte": "style", "nom": "landfall"}]))
        self.assertEqual(len(self.ecrites), 1)


class Dossiers(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.racine = Path(d.name)
        for dossier, noms in (("decklist", ("Final", "Les_deux")), ("originaux", ("Les_deux", "en_cours"))):
            (self.racine / dossier).mkdir()
            for n in noms:
                (self.racine / dossier / f"{n}.txt").write_text(
                    f"1 Sol Ring\n2 Forest\n# {dossier}\n", encoding="utf-8"
                )
        (self.racine / "config").mkdir()
        self.decks = self.racine / "config" / "decks.json"
        for p in (
            mock.patch.object(donnees, "ROOT", self.racine),
            mock.patch.object(config, "DECKS_FILE", self.decks),
            mock.patch.object(config, "load_commanders", return_value={}),
            mock.patch.object(vault, "ROOT", self.racine),
        ):
            p.start()
            self.addCleanup(p.stop)

    def test_decks_des_deux_dossiers(self):
        self.assertEqual(
            ca.liste_decks(),
            [
                {"nom": "en_cours", "en_cours": True},
                {"nom": "Final", "en_cours": False},
                {"nom": "Les_deux", "en_cours": False},
            ],
        )

    def test_liste_lue_selon_l_entree(self):
        self.assertEqual(ca.chemin("Les_deux", "chaine").parent.name, "originaux")
        self.assertEqual(ca.chemin("Les_deux", "equilibrage").parent.name, "decklist")
        self.assertEqual(ca.chemin("en_cours", "tts").parent.name, "originaux")  # pas encore dans decklist/
        self.assertEqual(ca.chemin("Final", "manabase").parent.name, "decklist")
        with self.assertRaisesRegex(ValueError, "ni dans decklist/ ni dans originaux/"):
            ca.chemin("Absent", "chaine")
        self.assertEqual(ca.resume("Final", find), {"cartes": 3, "terrains": 2, "mvs": [1]})

    def test_dernier_passage_le_plus_recent(self):
        self.assertIsNone(ca.dernier_passage("Final"))
        rap = self.racine / "rapports"
        rap.mkdir()
        for suf, t in (
            ("manabase.json", 1_800_000_000),
            ("homogeneisation.json", 1_800_100_000),
            ("equilibrage.txt", 1_900_000_000),
        ):  # .txt : pas un passage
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
        self.assertEqual(
            json.loads(self.decks.read_text(encoding="utf-8")), {"Final": goby(), "en_cours": goby(options=["--gate"])}
        )

    def test_v_valide_la_proposition_plus_recente_que_decklist(self):
        rap = self.racine / "rapports"
        rap.mkdir()
        final = self.racine / "decklist" / "Final.txt"
        self.assertEqual(ca.chemin("Final", "homogeneise"), final)  # aucune proposition
        prop = rap / "Final.manabase_proposee.txt"
        prop.write_text("1 Sol Ring\n", encoding="utf-8")
        t = final.stat().st_mtime
        os.utime(prop, (t - 60, t - 60))
        self.assertEqual(ca.chemin("Final", "homogeneise"), final)  # plus ancienne : decklist/ gardée
        os.utime(prop, (t + 60, t + 60))
        self.assertEqual(ca.chemin("Final", "homogeneise"), prop)
        self.assertEqual(ca.chemin("Final", "equilibrage"), final)  # les autres entrées ne changent pas

    def test_creation_d_un_deck_genere(self):
        ca.creer("Genere", goby(), ["1 Sol Ring", "1 Wrath of God"])
        self.assertEqual(
            (self.racine / "originaux" / "Genere.txt").read_text(encoding="utf-8"), "1 Sol Ring\n1 Wrath of God\n"
        )

    def test_generer_buts_essentielles_et_complement(self):
        aides = {"types": ["Bear", "Goblin"], "mots": []}
        with mock.patch.object(config, "load_choix", return_value=prefs_vides()):
            f, cartes = ca.generer("G", goby(), "Des ours", "Sol Ring", CARTES, {}, find, aides)
            self.assertEqual(f["buts"], [{"sorte": "tribal", "nom": "Bear"}])
            self.assertEqual(cartes[0]["name"], "Sol Ring")  # les essentielles d'abord
            self.assertEqual(len({c["name"] for c in cartes}), len(cartes))
            self.assertFalse(any(eq.is_land_card(c) for c in cartes))  # la chaîne pose les terrains
            with self.assertRaisesRegex(ValueError, "hors de l'identité"):
                ca.generer("G", goby(), "", "Llanowar Elves", CARTES, {}, find, aides)

    def test_creation_puis_ajout_ecrit_dans_originaux(self):
        ca.creer("Neuf", goby())
        self.assertEqual((self.racine / "originaux" / "Neuf.txt").read_text(encoding="utf-8"), "")
        self.assertEqual(json.loads(self.decks.read_text(encoding="utf-8")), {"Neuf": goby()})
        with self.assertRaisesRegex(ValueError, "existe déjà"):
            ca.creer("Neuf", goby())
        with (
            mock.patch.object(
                config, "load_choix", return_value={"suggestions_bannies": {}, "suggestions_bannies_partout": []}
            ),
            mock.patch.object(at, "synergie", return_value=[]),
        ):
            s = ca.ajout("Final", goby(options=["--taille", "60"]), CARTES, find)  # decklist/ seulement
            self.assertEqual(s.taille, 60)
            s.taper("wrath")
            s.ajouter()
        self.assertEqual(
            (self.racine / "originaux" / "Final.txt").read_text(encoding="utf-8"),
            "1 Sol Ring\n2 Forest\n1 Wrath of God\n# decklist\n",
        )
        self.assertTrue((self.racine / "decklist" / "Final.txt").read_text(encoding="utf-8").endswith("# decklist\n"))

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

        with create_pipe_input() as inp:
            inp.send_text(touches)
            return getattr(va, ecran)(*args, pt_input=inp, pt_output=DummyOutput())

    def test_accueil(self):
        decks = [{"nom": "A", "en_cours": False}, {"nom": "B", "en_cours": True}]
        infos = lambda nom: [f"infos {nom}"]
        self.assertEqual(self.piloter("accueil", "\x1b[B\r", at.AccueilSession(decks), infos), ("deck", "B"))
        self.assertEqual(self.piloter("accueil", "o", at.AccueilSession(decks), infos), ("outils", None))
        self.assertEqual(self.piloter("accueil", "w", at.AccueilSession(decks), infos), ("web", None))
        self.assertIsNone(self.piloter("accueil", "\x1b", at.AccueilSession(decks), infos))

    def test_nouveau(self):
        aides = {"commandants": {"Grandmother Goby": CARTES["grandmother goby"]}}
        self.assertEqual(
            self.piloter("nouveau", "Goby\rGrandmother Goby\r\r\r", aides, "refus"),
            ("Goby", "Grandmother Goby", "", ""),
        )
        self.assertEqual(
            self.piloter("nouveau", "Goby\rGrandmother Goby\rdes ours\rSol Ring\r", aides),
            ("Goby", "Grandmother Goby", "des ours", "Sol Ring"),
        )
        self.assertIsNone(self.piloter("nouveau", "\x1b", aides))

    def test_generation(self):
        cartes = [CARTES["sol ring"], CARTES["wrath of god"]]
        f = goby(buts=[{"sorte": "tribal", "nom": "Bear"}])
        self.assertTrue(self.piloter("generation", "\x1b[B\r", f, cartes))
        self.assertFalse(self.piloter("generation", "\x1b", f, cartes))

    def test_ajout_au_clavier(self):
        ecrites = []
        s = at.AjoutSession("G", [], at.jouables(CARTES, {"G"}), find, lambda cartes: [], 99, ecrites.append)
        # lettres : filtre ; Entrée ajoute ; Tab puis lettres : sans effet sur le filtre (liste de droite)
        self.piloter("ajout", "wrath\r\tx\x1b", s)
        self.assertEqual(ecrites, [["1 Wrath of God"]])
        self.assertEqual(s.filtre, "wrath")

    def test_fiche_but_ajoute_puis_action(self):
        ecrites = []
        s = at.FicheSession("G", goby(options=["--gate"]), find, ecrites.append)
        aides = {
            "commandants": {},
            "types": ["Elf"],
            "mots": [],
            "options": [("--gate", "", "aide", False)],
            "valeurs": {},
        }
        # Tab : Actions -> Commandant ; ↓ : liste des buts ; Tab : nouveau but ; saisie, Entrée ; Maj+Tab x3 :
        # Actions ; c. Échap à la fin : une touche mal routée fait échouer le test au lieu de le bloquer
        touches = "\t\x1b[B\ttribal Elf\r\x1b[Z\x1b[Z\x1b[Zc\x1b"
        self.assertEqual(self.piloter("fiche", touches, s, [1, 4], aides), "c")
        self.assertEqual(s.fiche["buts"], [{"sorte": "tribal", "nom": "Elf"}])
        self.assertEqual(len(ecrites), 1)
        self.assertIsNone(self.piloter("fiche", "\x1b", s, [], aides))


class BoucleDuLanceur(unittest.TestCase):
    def test_nouveau_deck_genere_ecrit_seulement_apres_validation(self):
        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)

        messages, crees = [], []
        f = goby(buts=[{"sorte": "tribal", "nom": "Bear"}])
        with (
            mock.patch.object(
                va,
                "nouveau",
                side_effect=lambda aides, m: messages.append(m) or ("Neuf", "Grandmother Goby", "ours", ""),
            ),
            mock.patch.object(ca, "generer", return_value=(f, [CARTES["sol ring"]])),
            mock.patch.object(va, "generation", side_effect=[False, True]),
            mock.patch.object(ca, "creer", side_effect=lambda nom, f, lignes: crees.append((nom, f, lignes))),
            redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(la.nouveau_deck([], {}, CARTES, {}, find), "Neuf")
        self.assertEqual(messages, ["", "génération annulée : rien n'a été écrit"])  # Échap : rien d'écrit
        self.assertEqual(crees, [("Neuf", f, ["1 Sol Ring"])])

    def test_bulk_tronque_completion_vide(self):
        # gzip coupé avant sa fin : EOFError, ni OSError ni ValueError ; l'atelier doit démarrer sans complétion

        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)
        with tempfile.TemporaryDirectory() as d:
            bulk = Path(d) / "bulk.jsonl.gz"
            bulk.write_bytes(gzip.compress(b'{"name": "Sol Ring"}\n' * 50)[:-12])
            with mock.patch.object(donnees, "CACHE_FILE", bulk):
                self.assertEqual(ca.load_card_data(), ({}, [], [], []))

    def test_nouveau_deck_refuse_puis_cree_et_ajout_ouvert(self):
        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)

        messages, crees = [], []
        saisies = iter([("A", "Grandmother Goby", "", ""), ("Neuf", "Grandmother Goby", "", "")])
        with (
            mock.patch.object(va, "nouveau", side_effect=lambda aides, m: messages.append(m) or next(saisies)),
            mock.patch.object(ca, "creer", side_effect=lambda nom, f, lignes: crees.append((nom, f, lignes))),
        ):
            self.assertEqual(la.nouveau_deck(["A"], {}, CARTES, {}, find), "Neuf")
        self.assertEqual(messages, ["", "le deck A existe déjà"])
        self.assertEqual(crees, [("Neuf", goby(), [])])
        with (
            mock.patch.object(ca, "fiche", return_value=goby()),
            mock.patch.object(ca, "resume", return_value={"mvs": []}),
            mock.patch.object(ca, "chemin", return_value=Path("decklist/Neuf.txt")),
            mock.patch.object(ca, "ajout", return_value="session") as ajout,
            mock.patch.object(va, "ajout") as ecran,
            mock.patch.object(va, "fiche", return_value=None),
            redirect_stdout(io.StringIO()),
        ):
            self.assertTrue(la.fiche_deck("Neuf", CARTES, find, {}, ajouter=True))
        ajout.assert_called_once()
        ecran.assert_called_once_with("session")

    def test_fiche_relue_apres_une_action(self):
        # l'écran des catégories (touche e) écrit --sans-categorie dans decks.json : la fiche en mémoire est relue,
        # sinon le changement de but suivant enregistrait l'ancienne fiche et effaçait ce choix
        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)

        ecrite = goby(options=["--sans-categorie", "ramp"])
        enregistrees = []

        affichages = []

        def ecran(session, mvs, aides):
            affichages.append(session.fiche)
            if len(affichages) == 1:
                return "e"
            session.ajouter_but("landfall")  # deuxième affichage, après l'action ; puis retour à l'accueil
            return None

        with (
            mock.patch.object(ca, "fiche", side_effect=[goby(), ecrite]),
            mock.patch.object(ca, "enregistrer", side_effect=lambda nom, f: enregistrees.append(f)),
            mock.patch.object(ca, "resume", return_value={"mvs": []}),
            mock.patch.object(ca, "chemin", return_value=Path("decklist/G.txt")),
            mock.patch.object(va, "fiche", side_effect=ecran),
            mock.patch.object(la, "lancer", return_value=True),
        ):
            self.assertTrue(la.fiche_deck("G", CARTES, find, {}))
        self.assertEqual(affichages[1], ecrite)
        self.assertEqual(enregistrees, [{**ecrite, "buts": [{"sorte": "style", "nom": "landfall"}]}])

    def test_accueil_fiche_action_puis_quitter(self):
        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)

        lances = []
        with (
            mock.patch.object(ca, "migrer_si_absent"),
            mock.patch.object(ca, "load_card_data", return_value=({}, [], [], [])),
            mock.patch.object(ca, "index", return_value=(CARTES, {}, find)),
            mock.patch.object(ca, "liste_decks", return_value=[{"nom": "G", "en_cours": False}]),
            mock.patch.object(ca, "fiche", return_value=goby()),
            mock.patch.object(ca, "resume", return_value={"cartes": 1, "terrains": 0, "mvs": [2]}),
            mock.patch.object(ca, "chemin", return_value=Path("originaux/G.txt")),
            mock.patch.object(va, "accueil", side_effect=[("web", None), ("deck", "G"), None]),
            mock.patch.object(va, "fiche", side_effect=["c", None]),
            mock.patch.object(la, "lancer", side_effect=lambda cmd: lances.append(cmd) or True),
            redirect_stdout(io.StringIO()),
        ):
            la.atelier()
        self.assertEqual(
            lances, [["web"], ["chaine", "originaux/G.txt", "--commander", "Grandmother Goby", "--interactif"]]
        )

    def test_resume_de_l_accueil(self):
        spec = importlib.util.spec_from_file_location("lanceur", RACINE / "lanceur.py")
        la = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(la)
        with (
            mock.patch.object(ca, "fiche", return_value=goby(buts=[{"sorte": "landfall"}])),
            mock.patch.object(ca, "resume", return_value={"cartes": 99, "terrains": 37, "mvs": [2, 4]}),
            mock.patch.object(ca, "dernier_passage", return_value=("2026-12-21", "manabase")),
        ):
            lignes = la.infos_deck("G", CARTES, find, {})
        self.assertEqual(
            lignes,
            [
                "Commandant : Grandmother Goby",
                "Buts : landfall",
                "99 cartes · 37 terrains · MV moy. 3.00",
                "Dernier passage : 2026-12-21 (manabase)",
            ],
        )


if __name__ == "__main__":
    unittest.main()
