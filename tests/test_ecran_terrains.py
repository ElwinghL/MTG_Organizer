"""Écran des terrains de manabase.py (--interactif) : liste à cocher (equilibrage.choose) et boucle
controleurs/ecrans.terrains (changements cochés appliqués, nouvelles propositions tant que le compte est faux).
run est remplacé par un faux : pas d'index Scryfall ni d'optimisation ; la configuration écrite
(touches b et r) est un fichier temporaire."""
import argparse
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import aide  # noqa: F401
import vues.terminal as vterm
from controleurs import ecrans
import manabase as mb
import sets_config as sc

try:
    import prompt_toolkit  # noqa: F401  (venv du lanceur seulement)
    PT = True
except ImportError:
    PT = False

TERRAINS = ["Island", "Plains", "Watery Grave", "Hallowed Fountain", "Steam Vents", "Sol Ring"]
CARDS = {n.lower(): {"name": n, "type": "Artifact" if n == "Sol Ring" else "Land"} for n in TERRAINS}


def ligne(n, q=1, desc=""):
    return {"name": n, "qty": q, "desc": desc, "cats": [], "rank": None}


@unittest.skipUnless(PT, "prompt_toolkit absent (venv du lanceur)")
class Ecran(unittest.TestCase):
    def clavier(self, touches, imposed=(), exclus=None):
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output import DummyOutput
        retires = []
        with create_pipe_input() as inp:
            inp.send_text(touches)
            res = vterm.choose({}, [ligne("Watery Grave")], [ligne("Island", 2)], 99, 98, print,
                            pt_input=inp, pt_output=DummyOutput(), title="Terrains", state="",
                            imposed=[ligne(n) for n in imposed], on_retire=retires.append, preselect=True,
                            on_exclude=exclus.append if exclus is not None else None)
        return res, retires

    def test_e_exclut_un_ajout_seulement(self):
        exclus = []
        # e sur Island (retrait) : refusé ; ↓ sur Watery Grave (ajout) : exclu, ligne retirée et décochée
        self.assertEqual(self.clavier("e\x1b[Be\r", exclus=exclus), ((["Island"], []), []))
        self.assertEqual(exclus, ["Watery Grave"])

    def test_case_en_tete_espace_la_coche_sans_toucher_aux_lignes(self):
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output import DummyOutput
        option = {"name": "J'accepte plus de 3 terrains", "checked": False}
        with create_pipe_input() as inp:
            inp.send_text(" \r")
            res = vterm.choose({}, [], [ligne("Island", 2)], 99, 98, print, pt_input=inp, pt_output=DummyOutput(),
                            title="Terrains", state="", preselect=True, option=option)
        self.assertEqual((res, option["checked"]), ((["Island"], []), True))

    def test_tout_coche_au_depart(self):
        self.assertEqual(self.clavier("\r"), ((["Island"], ["Watery Grave"]), []))

    def test_espace_decoche(self):
        self.assertEqual(self.clavier(" \r"), (([], ["Watery Grave"]), []))

    def test_r_seulement_sur_un_impose_qui_ne_se_coche_pas(self):
        # r sur Island (retrait) : refusé ; ↓↓ sur Urborg (imposé) : Espace sans effet, r le retire
        res = self.clavier("r\x1b[B\x1b[B r\r", imposed=["Urborg, Tomb of Yawgmoth"])
        self.assertEqual(res, ((["Island"], ["Watery Grave"]), ["Urborg, Tomb of Yawgmoth"]))


class Reduction(unittest.TestCase):
    """Deck trop long après l'écran (retrait de Command Tower refusé) : terrains retirés, basiques compris."""

    def test_au_dessus_des_minimums_d_abord(self):
        init, mins = {"island": 5, "plains": 3, "command tower": 1}, {"island": 3, "plains": 3, "command tower": 1}
        self.assertEqual(mb.trim_slots(init, mins, 1, {"island", "plains"}), (1, []))
        self.assertEqual(init["island"], 4)

    def test_basique_garde_a_l_ecran_retire_quand_meme(self):
        # tout au minimum (plancher, choix gardés, Command Tower) : 3 Plains passent à 2 plutôt que deck
        # trop long, puis le basique le plus nombreux suivant (Island)
        init = {"island": 2, "plains": 3, "command tower": 1}
        mins = dict(init)
        res = mb.trim_slots(init, mins, 2, {"island", "plains"})
        self.assertEqual((res, init, mins), ((2, ["plains", "island"]),
                                             {"island": 1, "plains": 2, "command tower": 1},
                                             {"island": 1, "plains": 2, "command tower": 1}))

    def test_rien_a_retirer(self):
        init, mins = {"command tower": 1}, {"command tower": 1}
        self.assertEqual(mb.trim_slots(init, mins, 1, {"island"}), (0, []))


class TailleParDefaut(unittest.TestCase):
    def test_102_cartes_visent_99_grand_format_a_partir_de_150(self):
        # 102 cartes : un deck Commander trop long (cartes en trop à retirer), pas un format à 102
        self.assertEqual([mb.default_size(n) for n in (98, 102, 149, 150, 400)], [99, 99, 99, 150, 400])


class Boucle(unittest.TestCase):
    """ecrans.terrains avec un faux run et un faux écran (réponses données d'avance)."""

    def setUp(self):
        self._dossier = tempfile.TemporaryDirectory()
        self.tmp = Path(self._dossier.name)
        self._vrai = sc.CONFIG_FILE
        sc.CONFIG_FILE = self.tmp / "sets_config.json"
        self._run, self._choose = mb.run, vterm.choose
        self.relances = []

    def tearDown(self):
        mb.run, vterm.choose = self._run, self._choose
        sc.CONFIG_FILE = self._vrai
        self._dossier.cleanup()

    def res(self, deck, cuts, adds, imposed=(), cap=None):
        """Faux résultat de run : deck = {nom : qté} de la liste d'entrée."""
        prop = self.tmp / f"Deck{len(list(self.tmp.glob('Deck*.manabase_proposee.txt')))}.manabase_proposee.txt"

        def apply(cut_q, add_q, path):
            q = Counter(deck)
            q.subtract(cut_q)
            q.update(add_q)
            Path(path).write_text("".join(f"{v} {n}\n" for n, v in q.items() if v > 0), encoding="utf-8")
            return sum(deck.values()) - sum(cut_q.values()) + sum(add_q.values())
        apply(cuts, adds, prop)
        return {"prop_path": prop, "rep_dir": self.tmp, "cuts": Counter(cuts), "adds": Counter(adds),
                "desc": {}, "apply": apply, "total": sum(deck.values()), "state": "",
                "imposed": [(n, "imposé") for n in imposed], "land_cap": cap, "cmd": None}

    def lancer(self, premier, reponses, suivants):
        """reponses : (retraits, ajouts) cochés, ou un callable(on_retire) ; suivants : résultats des relances."""
        reponses, suivants = iter(reponses), iter(suivants)
        self.ecrans, self.options = [], []

        def choose(*a, on_retire=None, **k):
            self.ecrans.append(([r["name"] for r in a[2]], k.get("preselect")))
            self.options.append(dict(k["option"]) if k.get("option") else None)
            r = next(reponses)
            return r(on_retire, k.get("option")) if callable(r) else r

        def run(args, path, name, cards, alias, keep, refuse, trim):
            self.relances.append((Path(path).read_text(encoding="utf-8"), dict(keep), set(refuse), trim))
            return next(suivants)
        vterm.choose, mb.run = choose, run
        taille = premier["total"] - sum(premier["cuts"].values()) + sum(premier["adds"].values())
        s = mb.LandSession(argparse.Namespace(taille=taille), "Deck.txt", CARDS, {}, premier)
        ecrans.terrains(s)
        return s.res

    def test_liste_cochee_sans_relance(self):
        r = self.lancer(self.res({"Island": 3}, {"Island": 1}, {"Watery Grave": 1}),
                        [(["Island"], ["Watery Grave"])], [])
        self.assertEqual((self.relances, r["prop_path"].read_text(encoding="utf-8")),
                         ([], "2 Island\n1 Watery Grave\n"))

    def test_ajout_decoche_sous_le_plafond_pas_de_relance(self):
        # la boucle suit le plafond de terrains, pas la taille du deck : la place va à l'équilibrage
        r = self.lancer(self.res({"Island": 3}, {"Island": 1}, {"Watery Grave": 1}, cap=3), [(["Island"], [])], [])
        self.assertEqual((self.relances, r["prop_path"].read_text(encoding="utf-8")), ([], "2 Island\n"))

    def test_retrait_accepte_ne_revient_pas_en_ajout_sauf_basique(self):
        premier = self.res({"Island": 3, "Watery Grave": 1}, {"Island": 1, "Watery Grave": 1}, {"Steam Vents": 1},
                           cap=1)
        second = self.res({"Island": 2}, {"Island": 1}, {}, cap=1)
        self.lancer(premier, [(["Island", "Watery Grave"], []), (["Island"], [])], [second])
        self.assertEqual(self.relances[0][2:], ({"steam vents", "watery grave"}, 1))

    def test_retrait_decoche_au_dessus_du_plafond_garde_le_terrain_puis_tout_a_cocher(self):
        # retrait refusé : 4 terrains pour 3 ; la relance (Island gardée à 3) ne trouve rien à retirer :
        # pas de sortie sans Échap, tous les terrains à cocher, décochés
        premier = self.res({"Island": 3}, {"Island": 1}, {"Watery Grave": 1}, cap=3)
        second = self.res({"Island": 3, "Watery Grave": 1, "Sol Ring": 1}, {}, {}, cap=3)
        self.lancer(premier, [([], ["Watery Grave"]), None], [second])
        self.assertEqual(self.relances[0][1:], ({"island": 3, "watery grave": 1}, set(), 1))
        self.assertEqual(self.ecrans[1], (["Island", "Watery Grave"], False))

    def test_impose_retire_sort_du_deck_et_relance(self):
        premier = self.res({"Island": 3, "Watery Grave": 1}, {}, {}, imposed=["Watery Grave"])
        second = self.res({"Island": 3}, {}, {})

        def retirer(on_retire, option):
            on_retire("Watery Grave")
            return [], []
        self.lancer(premier, [retirer], [second])
        self.assertEqual(self.relances[0][0], "3 Island\n")
        self.assertEqual(sc.load_config()["terrains_retires"], {"Deck": ["Watery Grave"]})

    def test_trop_de_terrains_case_decochee_on_retire_jusqu_au_plafond(self):
        # 5 terrains pour un plafond de 3 : case décochée, la relance retire 2 terrains ; le deck finit à
        # 3 cartes pour 5 (les places vont aux sorts de l'équilibrage)
        premier = self.res({"Island": 5}, {}, {}, cap=3)
        second = self.res({"Island": 5}, {"Island": 2}, {}, cap=3)
        r = self.lancer(premier, [([], []), (["Island"], [])], [second])
        self.assertEqual(self.options[0], {"name": "J'accepte plus de 3 terrains (plafond conseillé)",
                                           "checked": False})
        self.assertEqual([x[3] for x in self.relances], [2])
        self.assertEqual(r["prop_path"].read_text(encoding="utf-8"), "3 Island\n")

    def test_trop_de_terrains_case_cochee_accepte(self):
        def accepter(on_retire, option):
            option["checked"] = True
            return [], []
        r = self.lancer(self.res({"Island": 5}, {}, {}, cap=3), [accepter], [])
        self.assertEqual((self.relances, r["prop_path"].read_text(encoding="utf-8")), ([], "5 Island\n"))

    def test_sous_le_plafond_pas_de_case(self):
        self.lancer(self.res({"Island": 3}, {"Island": 1}, {"Watery Grave": 1}, cap=3), [(["Island"], ["Watery Grave"])], [])
        self.assertEqual(self.options, [None])

    def test_session_pilotee_sans_ecran(self):
        # ce que fera la vue web : screen() puis submit(), sans prompt_toolkit ; case cochée : pas de relance
        def run(*a, **k):
            raise AssertionError("relance inattendue")
        mb.run = run
        s = mb.LandSession(argparse.Namespace(taille=5), "Deck.txt", CARDS, {}, self.res({"Island": 5}, {}, {}, cap=3))
        sc = s.screen()
        self.assertEqual((sc["option"], s.done), ({"name": "J'accepte plus de 3 terrains (plafond conseillé)",
                                                  "checked": False}, False))
        sc["option"]["checked"] = True
        s.submit(([], []))
        self.assertEqual((s.done, s.res["prop_path"].read_text(encoding="utf-8")), (True, "5 Island\n"))

    def test_choix_journalises(self):
        s = mb.LandSession(argparse.Namespace(taille=5), "Deck.txt", CARDS, {},
                           self.res({"Island": 3}, {"Island": 1}, {"Watery Grave": 1, "Autre Terrain": 1}))
        s.exclude("Autre Terrain")
        s.submit((["Island"], ["Watery Grave"]))
        session, *choix = (json.loads(x) for x in
                           (self.tmp / "journal_choix.jsonl").read_text(encoding="utf-8").splitlines())
        self.assertEqual((session["outil"], session["deck"], session["commandant"]), ("terrains", "Deck", None))
        self.assertEqual(sorted((c["carte"], c["sens"], c["action"], c["precochee"]) for c in choix),
                         [("Autre Terrain", "ajout", "exclue", True), ("Island", "retrait", "cochee", True),
                          ("Watery Grave", "ajout", "cochee", True)])

    def test_echap_garde_la_liste_d_entree(self):
        r = self.lancer(self.res({"Island": 3}, {"Island": 1}, {"Watery Grave": 1}), [None], [])
        self.assertEqual(r["prop_path"].read_text(encoding="utf-8"), "3 Island\n")


if __name__ == "__main__":
    unittest.main()
