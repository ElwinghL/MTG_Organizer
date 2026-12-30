"""Relance de tous les decks (controleurs/relance.py) : options de chaque deck, decks en parallèle sans écrans puis
impressions et vault dans le processus parent, mode avec écrans un deck après l'autre, impressions seules, nombre de
decks à la fois. Les chaînes sont remplacées par des faux, sauf le lancement d'un processus (faux lanceur)."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import aide

from controleurs import config, deck, donnees, memoire, relance, vault

GO = 1024**3


class RelanceDeTousLesDecks(unittest.TestCase):
    def setUp(self):
        self._dossier = tempfile.TemporaryDirectory()
        root = Path(self._dossier.name)
        (root / "decklist").mkdir()
        (root / "rapports").mkdir()
        for nom in ("A", "B"):
            (root / "decklist" / f"{nom}.txt").write_text("1 Forest\n", encoding="utf-8")
        self.root = root
        self.lances, self.impressions, self.vault = [], [], []

        def faux_processus(cmd, journal):
            self.lances.append(cmd)
            journal.write_text("sortie\n", encoding="utf-8")
            return 1 if cmd[0].endswith("A.txt") else 0

        def fausses_impressions(source, nom, cmds, *, no_clipboard, no_vault, ecraser):
            self.impressions.append((Path(source).name, nom, cmds, no_clipboard, no_vault, ecraser))

        self._patches = [
            mock.patch.object(deck, "ROOT", root),
            mock.patch.object(deck, "HISTORY_FILE", root / "vault" / ".historique.jsonl"),
            mock.patch.object(config, "DECKS_FILE", root / "decks.json"),  # jamais la fiche de l'utilisateur
            mock.patch.object(donnees, "reports_dir", return_value=root / "rapports"),
            mock.patch.object(donnees, "get_shared_index", return_value=({}, {})),
            mock.patch.object(relance, "lancer_deck", side_effect=faux_processus),
            mock.patch.object(relance, "memoire_disponible", return_value=None),  # un deck à la fois : ordre fixe
            mock.patch.object(deck, "impressions", side_effect=fausses_impressions),
            mock.patch.object(deck, "commandants_de_la_chaine", side_effect=lambda d, full: [d.stem]),
            mock.patch.object(vault, "main", side_effect=self.vault.append),
        ]
        for p in self._patches:
            p.start()
        config.DECKS_FILE.write_text("{}", encoding="utf-8")

    def tearDown(self):
        for p in self._patches:
            p.stop()
        self._dossier.cleanup()

    def relancer(self, *argv):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            code = relance.relance(list(argv))
        return code, out.getvalue()

    def test_echec_d_un_deck_les_autres_vont_jusqu_au_vault(self):
        code, out = self.relancer()
        self.assertEqual(code, 1)
        self.assertEqual([Path(c[0]).stem for c in self.lances], ["A", "B"])
        # sans écrans ni impressions dans les processus ; impressions et vault ensuite, ici, pour B seul
        self.assertEqual(self.lances[1][1:], ["--no-clipboard", "--no-homogeneise"])
        self.assertEqual(self.impressions, [("B.manabase_proposee.txt", "B.txt", ["B"], True, True, False)])
        self.assertEqual(self.vault, [[str(self.root / "decklist" / "B.txt"), "--cartes", "--rulings"]])
        self.assertIn("1 deck(s) à la fois", out)
        self.assertIn("1/2 deck(s) traité(s) avec succès.", out)

    def test_stop_au_premier_echec(self):
        self.assertEqual(self.relancer("--stop")[0], 1)
        self.assertEqual([Path(c[0]).stem for c in self.lances], ["A"])

    def test_options_de_la_fiche_et_deck_sans_fiche_signale(self):
        config.DECKS_FILE.write_text(
            '{"B": {"commandant": ["Kraum ; Tymna"], "buts": [{"sorte": "landfall"}], "options": ["--gate"]}}',
            encoding="utf-8",
        )
        _code, out = self.relancer("--sans-equilibrage", "--opts", "--taille 99")
        self.assertIn("A" + " " * 39 + " --taille 99   [ni fiche ni historique : options par défaut]", out)
        self.assertEqual(
            self.lances[1][1:],
            [
                "--commander",
                "Kraum ; Tymna",
                "--style",
                "landfall",
                "--gate",
                "--taille",
                "99",
                "--no-clipboard",
                "--sans-equilibrage",
                "--no-homogeneise",
            ],
        )

    def test_deck_sans_fiche_reprend_l_historique_et_chaque_lancement_historise(self):
        deck.log(["chaine", "decklist/A.txt", "--commander", "Kraum", "--sans-basiques"])
        _code, out = self.relancer()
        self.assertIn("[sans fiche : options de l'historique]", out)
        self.assertEqual(self.lances[0][1:3], ["--commander", "Kraum"])
        self.assertEqual(deck.last_manabase(deck.load_history(), Path("B.txt")), [])

    def test_sans_decks_json_arret_avant_tout_lancement(self):
        config.DECKS_FILE.unlink()
        with self.assertRaises(SystemExit) as e:
            self.relancer()
        self.assertIn("lanceur.py fiches", str(e.exception.code))
        self.assertEqual(self.lances, [])

    def test_dry_ne_lance_rien(self):
        self.assertEqual(self.relancer("--dry")[0], 0)
        self.assertEqual((self.lances, self.impressions, self.vault), ([], [], []))

    def test_impressions_seules_sur_place_puis_vault(self):
        self.assertEqual(self.relancer("--impressions")[0], 0)
        self.assertEqual(self.lances, [])
        self.assertEqual(
            [(i[0], i[1], i[5]) for i in self.impressions], [("A.txt", "A.txt", True), ("B.txt", "B.txt", True)]
        )
        self.assertEqual(len(self.vault[0]), 4)

    def test_echec_des_impressions_compte_dans_le_recapitulatif(self):
        deck.impressions.side_effect = SystemExit("Fichier introuvable")
        code, out = self.relancer("--impressions")
        self.assertEqual(code, 1)
        self.assertIn("ÉCHEC (Fichier introuvable)", out)
        self.assertEqual(self.vault, [])

    def test_echec_du_vault_compte_dans_le_recapitulatif(self):
        vault.main.side_effect = SystemExit(2)
        code, out = self.relancer("--impressions")
        self.assertEqual(code, 1)  # decks ok, mais la relance n'a pas tout fait
        self.assertIn("2/2 deck(s) traité(s) avec succès.", out)
        self.assertRegex(out, r"✘ \(vault Obsidian\) +ÉCHEC \(2\)")

    def test_interactif_un_deck_apres_l_autre_dans_ce_processus(self):
        vus = []

        def chaine(argv):
            vus.append(argv)
            if argv[0].endswith("A.txt"):
                raise KeyError("prints")

        with mock.patch.object(deck, "chaine", side_effect=chaine):
            err = io.StringIO()
            with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(relance.relance(["--interactif"]), 1)
        self.assertEqual([Path(a[0]).stem for a in vus], ["A", "B"])
        self.assertEqual(vus[1][-1], "--interactif")
        self.assertIn("A : erreur inattendue, KeyError : 'prints'", err.getvalue())
        self.assertIn("ÉCHEC (KeyError", out.getvalue())
        self.assertEqual((self.lances, self.impressions), ([], []))  # la chaîne fait tout elle-même


class Parallelisme(unittest.TestCase):
    def test_borne_par_les_processeurs_la_memoire_et_les_decks(self):
        self.assertEqual(relance.degre(8, 8, int(3.5 * GO)), 2)  # 1 Go laissé, 1 Go par chaîne
        self.assertEqual(relance.degre(8, 2, 20 * GO), 2)
        self.assertEqual(relance.degre(3, 8, 20 * GO), 3)
        self.assertEqual(relance.degre(8, 8, GO // 2), 1)  # toujours au moins un
        self.assertEqual(relance.degre(8, 8, None), 1)  # mémoire inconnue (hors Linux)

    def test_processus_de_l_optimiseur_bornes_par_la_memoire(self):
        mo = memoire.PROCESSUS
        self.assertEqual(memoire.processus(8, GO + 3 * mo, 8), 3)  # 1 Go laissé, un processus par 235 Mo
        self.assertEqual(memoire.processus(2, 20 * GO, 8), 2)  # processeurs
        self.assertEqual(memoire.processus(8, 20 * GO, 4), 4)  # essais
        self.assertEqual(memoire.processus(8, GO // 2, 8), 1)  # toujours au moins un
        self.assertEqual(memoire.processus(8, None, 8), 8)  # mémoire inconnue : comme avant

    def test_memoire_lue_dans_proc_meminfo(self):
        m = relance.memoire_disponible()
        if Path("/proc/meminfo").exists():
            self.assertGreater(m, 0)
        else:
            self.assertIsNone(m)

    def test_processus_du_deck_sortie_dans_son_journal(self):
        with tempfile.TemporaryDirectory() as d:
            faux = Path(d) / "lanceur.py"
            faux.write_text("import sys\nprint(' '.join(sys.argv[1:]))\nsys.exit(3)\n", encoding="utf-8")
            journal = Path(d) / "X.relance.log"
            with mock.patch.object(relance, "LANCEUR", faux):
                self.assertEqual(relance.lancer_deck(["X.txt", "--gate"], journal), 3)
            self.assertEqual(journal.read_text(encoding="utf-8"), "chaine X.txt --gate\n")
        self.assertEqual(relance._EN_COURS, set())


if __name__ == "__main__":
    unittest.main()
