"""Entrée « tts » : les étapes à copier (dos, liste, playmat) et leur déroulé. Index, deck et config/tts.json
factices dans un dossier temporaire ; ni réseau, ni presse-papier, ni données de l'utilisateur."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from aide import carte

from controleurs import config, donnees, presse_papier, tts
from controleurs import vault as cv

ORACLE = {
    c["name"].lower(): {**c, "prints": [], "oid": c["name"], "kw": []}
    for c in (
        carte("Kenrith, the Returned King", "Legendary Creature — Human Noble", "", identity="WUBRG"),
        carte("Sol Ring", "Artifact", "{T}: Add {C}{C}."),
        carte("Island", "Basic Land — Island", "", produced="U"),
    )
}


class Etapes(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.racine = Path(d.name)
        (self.racine / "config").mkdir()
        self.deck = self.racine / "Kenrith.txt"
        self.deck.write_text("1 Sol Ring\n1 Island\n", encoding="utf-8")
        for p in (
            mock.patch.object(donnees, "get_shared_index", return_value=(ORACLE, {})),
            mock.patch.object(donnees, "get_token_index", return_value=({}, {})),
            mock.patch.object(cv, "last_manabase_cmd", return_value=None),
            mock.patch.object(config, "load_commanders", return_value={}),
            mock.patch.object(tts, "ROOT", self.racine),
        ):
            p.start()
            self.addCleanup(p.stop)

    def tts_json(self, conf):
        (self.racine / "config" / "tts.json").write_text(json.dumps(conf), encoding="utf-8")

    def etapes(self):
        return tts.steps(self.deck, "Kenrith, the Returned King")

    def test_dos_de_l_identite_liste_puis_playmat_du_deck(self):
        self.tts_json({"WUBRG": {"dos": "https://dos5c"}, "Kenrith": {"playmat": "https://tapis"}})
        (l_dos, dos), (l_liste, liste), (l_tapis, tapis) = self.etapes()
        self.assertEqual(dos, "https://dos5c")
        self.assertIn("commandant : Kenrith, the Returned King", l_liste)
        self.assertIn("Kenrith, the Returned King", liste)
        self.assertIn("Sol Ring", liste)
        self.assertEqual(tapis, "playmat https://tapis")

    def test_sans_dos_ni_playmat(self):
        (l_dos, dos), (_, liste) = self.etapes()
        self.assertIsNone(dos)  # rien à copier : seulement annoncé
        self.assertIn("aucune URL dans config/tts.json", l_dos)
        self.assertIn("« WUBRG »", l_dos)

    def lancer(self, *opts, entrees=(), copie="xclip"):
        sortie, saisies = io.StringIO(), iter(entrees)

        def saisir(_invite):
            r = next(saisies)
            if isinstance(r, BaseException):
                raise r
            return r

        with (
            mock.patch.object(donnees, "find_deck", return_value=self.deck),
            mock.patch("builtins.input", saisir),
            mock.patch.object(presse_papier, "copier", return_value=copie) as copier,
            redirect_stdout(sortie),
        ):
            code = tts.main(["Kenrith", "--commander", "Kenrith, the Returned King", *opts])
        return code, sortie.getvalue(), copier

    def test_no_clipboard_affiche_chaque_etape(self):
        self.tts_json({"Kenrith": {"dos": "https://dos", "playmat": "https://tapis"}})
        code, sortie, copier = self.lancer("--no-clipboard", entrees=["", ""])
        self.assertEqual(code, 0)
        copier.assert_not_called()
        self.assertIn("Dos de carte :\nhttps://dos", sortie)
        self.assertIn("playmat https://tapis", sortie)

    def test_copie_puis_arret_entre_deux_etapes(self):
        self.tts_json({"Kenrith": {"dos": "https://dos", "playmat": "https://tapis"}})
        for arret in (EOFError(), KeyboardInterrupt()):
            with self.subTest(type(arret).__name__):
                code, sortie, copier = self.lancer(entrees=[arret])
                self.assertEqual(code, 0)
                copier.assert_called_once_with("https://dos")  # étape 1 seulement
                self.assertIn("copié dans le presse-papier (xclip)", sortie)

    def test_presse_papier_indisponible_affiche_le_texte(self):
        self.tts_json({"Kenrith": {"dos": "https://dos"}})
        _, sortie, _ = self.lancer(entrees=[""], copie=None)
        self.assertIn("copie impossible (aucun outil de presse-papier), le voici :\nhttps://dos", sortie)

    def test_deck_introuvable_arrete(self):
        with (
            mock.patch.object(donnees, "find_deck", side_effect=ValueError("deck « X » : aucun")),
            self.assertRaises(SystemExit) as e,
        ):
            tts.main(["X"])
        self.assertIn("aucun", str(e.exception))


class ChoixDuDeck(unittest.TestCase):
    def test_redemande_jusqu_a_un_numero_valide(self):
        decks = [Path("A.txt"), Path("B.txt")]
        with mock.patch("builtins.input", side_effect=["x", "3", "2"]), redirect_stdout(io.StringIO()) as out:
            self.assertEqual(tts.choose_deck(decks), Path("B.txt"))
        self.assertEqual(out.getvalue().count("Entre un numéro entre 1 et 2."), 2)

    def test_aucun_deck(self):
        with self.assertRaises(SystemExit):
            tts.choose_deck([])


if __name__ == "__main__":
    unittest.main()
