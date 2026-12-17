"""Écran des terrains de manabase.py (--interactif) : liste à cocher (equilibrage.choose) et boucle
choose_lands (changements cochés appliqués, nouvelles propositions tant que le compte est faux).
run est remplacé par un faux : pas d'index Scryfall ni d'optimisation ; la configuration écrite
(touches b et r) est un fichier temporaire."""
import argparse
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import aide  # noqa: F401
import equilibrage as eq
import manabase as mb
import sets_config as sc

try:
    import prompt_toolkit  # noqa: F401  (venv du lanceur seulement)
    PT = True
except ImportError:
    PT = False

TERRAINS = ["Island", "Plains", "Watery Grave", "Hallowed Fountain", "Steam Vents", "Sol Ring"]
CARDS = {n.lower(): {"name": n} for n in TERRAINS}


def ligne(n, q=1, desc=""):
    return {"name": n, "qty": q, "desc": desc, "cats": [], "rank": None}


@unittest.skipUnless(PT, "prompt_toolkit absent (venv du lanceur)")
class Ecran(unittest.TestCase):
    def clavier(self, touches, imposed=()):
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output import DummyOutput
        retires = []
        with create_pipe_input() as inp:
            inp.send_text(touches)
            res = eq.choose({}, [ligne("Watery Grave")], [ligne("Island", 2)], 99, 98, print,
                            pt_input=inp, pt_output=DummyOutput(), title="Terrains", state="",
                            imposed=[ligne(n) for n in imposed], on_retire=retires.append, preselect=True)
        return res, retires

    def test_tout_coche_au_depart(self):
        self.assertEqual(self.clavier("\r"), ((["Island"], ["Watery Grave"]), []))

    def test_espace_decoche(self):
        self.assertEqual(self.clavier(" \r"), (([], ["Watery Grave"]), []))

    def test_r_seulement_sur_un_impose_qui_ne_se_coche_pas(self):
        # r sur Island (retrait) : refusé ; ↓↓ sur Urborg (imposé) : Espace sans effet, r le retire
        res = self.clavier("r\x1b[B\x1b[B r\r", imposed=["Urborg, Tomb of Yawgmoth"])
        self.assertEqual(res, ((["Island"], ["Watery Grave"]), ["Urborg, Tomb of Yawgmoth"]))


class Boucle(unittest.TestCase):
    """choose_lands avec un faux run et un faux écran (réponses données d'avance)."""

    def setUp(self):
        self._dossier = tempfile.TemporaryDirectory()
        self.tmp = Path(self._dossier.name)
        self._vrai = sc.CONFIG_FILE
        sc.CONFIG_FILE = self.tmp / "sets_config.json"
        self._run, self._choose = mb.run, eq.choose
        self.relances = []

    def tearDown(self):
        mb.run, eq.choose = self._run, self._choose
        sc.CONFIG_FILE = self._vrai
        self._dossier.cleanup()

    def res(self, deck, cuts, adds, imposed=()):
        """Faux résultat de run : deck = {nom : qté} de la liste d'entrée."""
        prop = self.tmp / "Deck.manabase_proposee.txt"

        def apply(cut_q, add_q, path):
            q = Counter(deck)
            q.subtract(cut_q)
            q.update(add_q)
            Path(path).write_text("".join(f"{v} {n}\n" for n, v in q.items() if v > 0), encoding="utf-8")
            return sum(deck.values()) - sum(cut_q.values()) + sum(add_q.values())
        apply(cuts, adds, prop)
        return {"prop_path": prop, "rep_dir": self.tmp, "cuts": Counter(cuts), "adds": Counter(adds),
                "desc": {}, "apply": apply, "total": sum(deck.values()), "state": "",
                "imposed": [(n, "imposé") for n in imposed]}

    def lancer(self, premier, reponses, suivants):
        """reponses : (retraits, ajouts) cochés, ou un callable(on_retire) ; suivants : résultats des relances."""
        reponses, suivants = iter(reponses), iter(suivants)

        def choose(*a, on_retire=None, **k):
            r = next(reponses)
            return r(on_retire) if callable(r) else r

        def run(args, path, name, cards, alias, keep, refuse, trim):
            self.relances.append((Path(path).read_text(encoding="utf-8"), dict(keep), set(refuse), trim))
            return next(suivants)
        eq.choose, mb.run = choose, run
        return mb.choose_lands(argparse.Namespace(), Path("Deck.txt"), "Deck.txt", CARDS, {}, premier)

    def test_compte_juste_liste_cochee_sans_relance(self):
        r = self.lancer(self.res({"Island": 3}, {"Island": 1}, {"Watery Grave": 1}),
                        [(["Island"], ["Watery Grave"])], [])
        self.assertEqual((self.relances, r["prop_path"].read_text(encoding="utf-8")),
                         ([], "2 Island\n1 Watery Grave\n"))

    def test_ajout_decoche_refuse_puis_nouvelle_proposition(self):
        premier = self.res({"Island": 3}, {"Island": 1}, {"Watery Grave": 1})
        second = self.res({"Island": 2}, {}, {"Steam Vents": 1})
        r = self.lancer(premier, [(["Island"], []), ([], ["Steam Vents"])], [second])
        # liste appliquée (2 Island) relancée : Island gardée à 2, Watery Grave refusée, deck trop court
        self.assertEqual(self.relances, [("2 Island\n", {}, {"watery grave"}, True)])
        self.assertEqual(r["prop_path"].read_text(encoding="utf-8"), "2 Island\n1 Steam Vents\n")

    def test_retrait_accepte_ne_revient_pas_en_ajout_sauf_basique(self):
        premier = self.res({"Island": 3, "Watery Grave": 1}, {"Island": 1, "Watery Grave": 1}, {"Steam Vents": 1})
        second = self.res({"Island": 2}, {}, {})
        self.lancer(premier, [(["Island", "Watery Grave"], [])], [second])
        self.assertEqual(self.relances[0][2], {"steam vents", "watery grave"})

    def test_retrait_decoche_garde_le_terrain(self):
        premier = self.res({"Island": 3}, {"Island": 1}, {"Watery Grave": 1})
        second = self.res({"Island": 3, "Watery Grave": 1}, {}, {})
        self.lancer(premier, [([], ["Watery Grave"])], [second])
        self.assertEqual(self.relances[0][1:], ({"island": 3, "watery grave": 1}, set(), True))

    def test_impose_retire_sort_du_deck_et_relance(self):
        premier = self.res({"Island": 3, "Watery Grave": 1}, {}, {}, imposed=["Watery Grave"])
        second = self.res({"Island": 3}, {}, {})

        def retirer(on_retire):
            on_retire("Watery Grave")
            return [], []
        self.lancer(premier, [retirer], [second])
        self.assertEqual(self.relances[0][0], "3 Island\n")
        self.assertEqual(sc.load_config()["terrains_retires"], {"Deck": ["Watery Grave"]})

    def test_echap_garde_la_liste_d_entree(self):
        r = self.lancer(self.res({"Island": 3}, {"Island": 1}, {"Watery Grave": 1}), [None], [])
        self.assertEqual(r["prop_path"].read_text(encoding="utf-8"), "3 Island\n")


if __name__ == "__main__":
    unittest.main()
