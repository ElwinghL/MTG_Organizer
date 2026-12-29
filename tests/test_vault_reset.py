"""vault --reset : ce qui est supprimé, et quand. Vault, deck et index factices dans un dossier temporaire ;
ni réseau ni écriture dans les données de l'utilisateur (index, jetons et liens Moxfield remplacés)."""

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

import aide

from controleurs import config, donnees
from controleurs import vault as cv
from vues import notes as vn

LISTES = ("Decks", "Cartes", "Mots-cles", "Types", "Types-creatures")
HORS_LISTE = ("Notes/n.md", "Projet/README.md", ".obsidian/app.json", ".historique.jsonl", "racine.md")
ORACLE = {n.lower(): {"name": n, "oid": n, "kw": []} for n in ("Sol Ring", "Island", "Arcane Signet")}
ORACLE_COMPLET = {
    k: dict(v, type="Artifact", cmc=1, colors=[], text="", produced=set(), identity="") for k, v in ORACLE.items()
}


class CoupureError(Exception):
    """Levée par le test juste après la suppression, pour ne pas générer tout le vault."""


class ResetDuVault(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        tmp = Path(d.name)
        self.vault, self.deck = tmp / "vault", tmp / "decks" / "Deck.txt"
        self.deck.parent.mkdir()
        self.deck.write_text("1 Sol Ring\n1 Island\n1 Arcane Signet\n", encoding="utf-8")
        for rel in [f"{x}/note.md" for x in LISTES] + list(HORS_LISTE):
            (self.vault / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.vault / rel).write_text("x", encoding="utf-8")
        for p in (
            mock.patch.object(donnees, "get_token_index", return_value=({}, {})),
            mock.patch.object(cv, "moxfield_links", return_value={}),
            mock.patch.object(vn, "FIND", vn.FIND),
        ):  # main() le remplace : rendu après le test
            p.start()
            self.addCleanup(p.stop)

    def lancer(self, *opts, index=None):
        with (
            mock.patch.object(donnees, "get_shared_index", **(index or {"return_value": (ORACLE, {})})),
            redirect_stdout(io.StringIO()),
            redirect_stderr(io.StringIO()),
        ):
            cv.main(["--reset", "--oui", *opts, "--vault", str(self.vault), str(self.deck)])

    def restants(self):
        return sorted(p.relative_to(self.vault).as_posix() for p in self.vault.rglob("*") if p.is_file())

    def test_lien_du_code_inconnu_arrete_avec_le_message(self):
        # l'index factice ne connaît pas les cartes citées par les commentaires [[Cartes/...]] du code
        (self.vault / ".historique.jsonl").unlink()  # « x » du décor : illisible, arrêterait avant les cartes
        with (
            mock.patch.object(donnees, "download_comp_rules", return_value=""),
            mock.patch.object(donnees, "get_print_index", return_value={}),
            self.assertRaisesRegex(SystemExit, r"Lien \[\[Cartes/.*carte inconnue de l'index Scryfall"),
        ):
            self.lancer("--cartes", index={"return_value": (ORACLE_COMPLET, {})})

    def test_carte_commentee_sortie_du_deck_dans_la_note_du_deck(self):
        commentaires = {"Deck": {"Sol Ring": ["Toujours"], "Brainstorm": ["Sortie : trop lente"]}}
        (self.vault / ".historique.jsonl").unlink()  # « x » du décor : illisible
        with (
            mock.patch.object(config, "load_commentaires", return_value=commentaires),
            mock.patch.object(donnees, "download_comp_rules", return_value=""),
            mock.patch.object(donnees, "get_shared_index", return_value=(ORACLE_COMPLET, {})),
            redirect_stdout(io.StringIO()),
        ):
            cv.main(["--vault", str(self.vault), str(self.deck)])  # sans --reset : pas de notes de cartes
        note = (self.vault / "Decks" / "Deck.md").read_text(encoding="utf-8")
        self.assertIn("## Cartes commentées sorties du deck", note)
        self.assertIn("- Brainstorm\n  - Sortie : trop lente\n", note)
        self.assertNotIn("Toujours", note)  # Sol Ring est encore dans le deck

    def test_index_illisible_rien_supprime(self):
        avant = self.restants()
        with self.assertRaises(OSError):
            self.lancer(index={"side_effect": OSError("index illisible")})
        self.assertEqual(self.restants(), avant)

    def test_cache_des_rulings_illisible_rien_supprime(self):
        racine = self.vault.parent / "racine"
        (racine / "scryfall_data").mkdir(parents=True)
        (racine / "scryfall_data" / "rulings_cache.json").write_text("{coupé", encoding="utf-8")
        avant = self.restants()
        with mock.patch.object(cv, "ROOT", racine), self.assertRaises(ValueError):
            self.lancer()
        self.assertEqual(self.restants(), avant)

    def reset_coupe(self, *opts):
        # coupe-circuit : load_commanders est le premier appel après les rmtree ; si vault.py change cet ordre,
        # CoupureError n'est plus levée (ou l'est avant la suppression) et le test échoue au lieu de passer à vide
        with mock.patch.object(config, "load_commanders", side_effect=CoupureError), self.assertRaises(CoupureError):
            self.lancer(*opts)
        self.assertEqual([p.name for p in self.vault.iterdir() if p.name in LISTES], ["Decks"])  # recréé vide

    def test_ne_supprime_que_les_dossiers_listes(self):
        self.reset_coupe()
        self.assertEqual(self.restants(), sorted(HORS_LISTE))

    def test_reset_historique_supprime_aussi_l_historique(self):
        self.reset_coupe("--reset-historique")
        self.assertEqual(self.restants(), sorted(set(HORS_LISTE) - {".historique.jsonl"}))


if __name__ == "__main__":
    unittest.main()
