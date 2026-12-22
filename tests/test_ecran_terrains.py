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

from aide import AVEC_PT

import manabase as mb
import vues.terminal as vterm
from controleurs import config as cf
from controleurs import ecrans

TERRAINS = ["Island", "Plains", "Watery Grave", "Hallowed Fountain", "Steam Vents", "Sol Ring"]
CARDS = {
    n.lower(): {"name": n, "type": "Artifact" if n == "Sol Ring" else "Land", "cmc": 1 if n == "Sol Ring" else 0}
    for n in TERRAINS
}


def ligne(n, q=1, desc=""):
    return {"name": n, "qty": q, "desc": desc, "cats": [], "rank": None}


def texte(res):
    """Liste choisie par l'écran, telle que le contrôleur l'écrit."""
    return "\n".join(res["proposal"]) + "\n"


@AVEC_PT
class Ecran(unittest.TestCase):
    def clavier(self, touches, imposed=(), exclus=None, basics=(), planchers=None):
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output import DummyOutput

        retires = []
        with create_pipe_input() as inp:
            inp.send_text(touches)
            res = vterm.choose(
                {},
                [ligne("Watery Grave")],
                [ligne("Island", 2)],
                99,
                98,
                print,
                pt_input=inp,
                pt_output=DummyOutput(),
                title="Terrains",
                state="",
                imposed=[ligne(n) for n in imposed],
                on_retire=retires.append,
                preselect=True,
                on_exclude=exclus.append if exclus is not None else None,
                basics=basics,
                on_floor=(lambda n, q: planchers.append((n, q))) if planchers is not None else None,
            )
        return res, retires

    def test_f_cherche_par_nom_sans_declencher_les_touches(self):
        # f puis « water » : seule Watery Grave reste ; e et r tapés ne l'excluent ni ne retirent rien ;
        # Entrée garde le filtre, Espace décoche Watery Grave, Entrée valide (Island reste cochée, hors filtre)
        exclus = []
        res, retires = self.clavier("fwater\r \r", exclus=exclus)
        self.assertEqual((res, exclus, retires), ((["Island"], []), [], []))

    def test_f_correction_efface_le_filtre(self):
        res, _ = self.clavier("fzz\x7f\x7f\r\r")
        self.assertEqual(res, (["Island"], ["Watery Grave"]))

    def test_courbe_avec_des_terrains_coches(self):
        # Island cochée au retrait : absente de la courbe (terrain), l'écran s'affiche sans erreur
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output import DummyOutput

        with create_pipe_input() as inp:
            inp.send_text("\r")
            res = vterm.choose(
                {},
                [ligne("Watery Grave")],
                [ligne("Island", 2)],
                99,
                98,
                print,
                pt_input=inp,
                pt_output=DummyOutput(),
                title="Terrains",
                state="",
                preselect=True,
                curve={"deck": [1, 2], "mv": {"Sol Ring": 1}},
            )
        self.assertEqual(res, (["Island"], ["Watery Grave"]))

    def test_nombre_courant_de_terrains_en_tete(self):
        # 33 terrains : Island ×2 retirée et Watery Grave ajoutée -> 32 ; Island décochée -> 34
        import io

        from prompt_toolkit.data_structures import Size
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output.vt100 import Vt100_Output

        buf = io.StringIO()
        out = Vt100_Output(buf, lambda: Size(rows=30, columns=100), term="xterm")
        with create_pipe_input() as inp:
            inp.send_text(" \r")
            vterm.choose(
                {},
                [ligne("Watery Grave")],
                [ligne("Island", 2)],
                99,
                99,
                print,
                pt_input=inp,
                pt_output=out,
                title="Terrains",
                state="",
                preselect=True,
                lands=33,
            )
        ecran = buf.getvalue()
        self.assertIn("98 / 99 · 32 terrains", ecran)
        self.assertIn("100 / 99 · 34 terrains", ecran)

    def test_basiques_plus_moins_et_plancher(self):
        # ↓↓ sur Forest (5, plancher 5) : - - descend à 3 sous le plancher, p le mémorise, + remonte à 4 ;
        # + / - ailleurs (Island, retrait) : sans effet
        forest = {"name": "Forest", "qty": 5, "deck": 5, "proposed": 5, "floor": 5}
        planchers = []
        res = self.clavier("+\x1b[B\x1b[B--p+\r", basics=[forest], planchers=planchers)
        self.assertEqual(res, ((["Island"], ["Watery Grave"]), []))
        self.assertEqual((forest["qty"], forest["floor"], planchers), (4, 3, [("Forest", 3)]))

    def test_d_deverrouille_seulement_un_verrouille(self):
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output import DummyOutput

        liberes = []
        with create_pipe_input() as inp:
            # d sur Island (retrait) : refusé ; ↓ sur Evendo (verrouillé) : Espace sans effet, d le déverrouille
            inp.send_text("d\x1b[B d\r")
            res = vterm.choose(
                {},
                [],
                [ligne("Island", 2)],
                99,
                98,
                print,
                pt_input=inp,
                pt_output=DummyOutput(),
                title="Terrains",
                state="",
                preselect=True,
                locked=[ligne("Evendo, Waking Haven", desc="mana payant")],
                on_unlock=liberes.append,
            )
        self.assertEqual((res, liberes), ((["Island"], []), ["Evendo, Waking Haven"]))

    def test_terrain_utilitaire_a_cocher_rendu_avec_les_ajouts(self):
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output import DummyOutput

        with create_pipe_input() as inp:
            # Page suivante : dernière ligne (Gingerbread Cabin), Espace la coche ; Arena reste décochée
            inp.send_text("\x1b[6~ \r")
            res = vterm.choose(
                {},
                [ligne("Watery Grave")],
                [],
                99,
                98,
                print,
                pt_input=inp,
                pt_output=DummyOutput(),
                title="Terrains",
                state="",
                preselect=True,
                extras=[ligne("Arena", desc="incolore"), ligne("Gingerbread Cabin", desc="une seule couleur")],
            )
        self.assertEqual(res, ([], ["Watery Grave", "Gingerbread Cabin"]))

    def test_ecran_ouvert_sans_proposition(self):
        from prompt_toolkit.input import create_pipe_input
        from prompt_toolkit.output import DummyOutput

        forest = {"name": "Forest", "qty": 5, "deck": 5, "proposed": 5, "floor": 3}
        with create_pipe_input() as inp:
            inp.send_text("-\r")
            res = vterm.choose(
                {},
                [],
                [],
                99,
                99,
                print,
                pt_input=inp,
                pt_output=DummyOutput(),
                title="Terrains",
                state="",
                basics=[forest],
            )
        self.assertEqual((res, forest["qty"]), (([], []), 4))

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
            res = vterm.choose(
                {},
                [],
                [ligne("Island", 2)],
                99,
                98,
                print,
                pt_input=inp,
                pt_output=DummyOutput(),
                title="Terrains",
                state="",
                preselect=True,
                option=option,
            )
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
        self.assertEqual(
            (res, init, mins),
            (
                (2, ["plains", "island"]),
                {"island": 1, "plains": 2, "command tower": 1},
                {"island": 1, "plains": 2, "command tower": 1},
            ),
        )

    def test_rien_a_retirer(self):
        init, mins = {"command tower": 1}, {"command tower": 1}
        self.assertEqual(mb.trim_slots(init, mins, 1, {"island"}), (0, []))


class GardeFou(unittest.TestCase):
    """Repli du garde-fou : terrains du deck, minimums imposés, puis ajustés au nombre de places par le score."""

    OPTS = [
        {"name": n, "allowed_in": a, "max_qty": q}
        for n, a, q in (
            ("fetch", True, 1),
            ("dual", True, 1),
            ("urborg", True, 1),
            ("waste", False, 1),
            ("island", True, None),
        )
    ]

    @staticmethod
    def score(cfg) -> int:
        return 2 * cfg.get("fetch", 0) + 3 * cfg.get("dual", 0) + cfg.get("island", 0)

    def test_terrain_impose_prend_la_place_du_moins_utile(self):
        res = mb.guard_start({"fetch": 1, "dual": 1, "island": 2}, {"urborg": 1, "island": 0}, 4, self.OPTS, self.score)
        self.assertEqual(res, {"fetch": 1, "dual": 1, "island": 1, "urborg": 1})

    def test_terrain_refuse_retire_et_place_comblee(self):
        res = mb.guard_start({"waste": 1, "dual": 1}, {}, 3, self.OPTS, self.score)
        self.assertEqual(res, {"dual": 1, "fetch": 1, "island": 1})

    def test_minimums_trop_nombreux(self):
        self.assertIsNone(mb.guard_start({"dual": 1}, {"urborg": 1, "fetch": 1}, 1, self.OPTS, self.score))


class NombreExact(unittest.TestCase):
    """Basique réglé à l'écran (+ / -) : départ de l'optimisation ramené à ce nombre."""

    BASIQUES = [
        {"name": "forest", "basic": True, "allowed_in": True, "max_qty": None},
        {"name": "island", "basic": True, "allowed_in": True, "max_qty": None},
    ]

    def test_copie_en_trop_vers_un_autre_basique(self):
        init = {"forest": 4}
        self.assertEqual((mb.cap_basics(init, {"forest": 3}, self.BASIQUES), init), (0, {"forest": 3, "island": 1}))

    def test_monocolore_sans_candidat_place_videe(self):
        # deck vert seul, aucun terrain candidat : plus d'arrêt (StopIteration), la place reste libre
        init = {"forest": 6}
        self.assertEqual((mb.cap_basics(init, {"forest": 5}, self.BASIQUES[:1]), init), (1, {"forest": 5}))


class TailleParDefaut(unittest.TestCase):
    def test_102_cartes_visent_99_grand_format_a_partir_de_150(self):
        # 102 cartes : un deck Commander trop long (cartes en trop à retirer), pas un format à 102
        self.assertEqual([mb.default_size(n) for n in (98, 102, 149, 150, 400)], [99, 99, 99, 150, 400])


class Boucle(unittest.TestCase):
    """ecrans.terrains avec un faux run et un faux écran (réponses données d'avance)."""

    def setUp(self):
        self._dossier = tempfile.TemporaryDirectory()
        self.tmp = Path(self._dossier.name)
        self._vrai = cf.CONFIG_FILE
        cf.CONFIG_FILE = self.tmp / "sets_config.json"
        self._run, self._choose = mb.run, vterm.choose
        self.relances = []

    def tearDown(self):
        mb.run, vterm.choose = self._run, self._choose
        cf.CONFIG_FILE = self._vrai
        self._dossier.cleanup()

    def store(self, args=None):
        """Écritures de l'écran : celles du contrôleur, dans la config de test (cf.CONFIG_FILE) ; le rapport des
        relances n'est pas affiché (les faux résultats de run n'en ont pas)."""
        from controleurs import deck

        st = deck.LandStore("Deck", [], args or argparse.Namespace())
        st.afficher = lambda res: None
        return st

    def res(self, deck, cuts, adds, imposed=(), cap=None, basics=()):
        """Faux résultat de run : deck = {nom : qté} de la liste d'entrée."""

        def apply(cut_q, add_q):
            q = Counter(deck)
            q.subtract(cut_q)
            q.update(add_q)
            return (
                [f"{v} {n}" for n, v in q.items() if v > 0],
                sum(deck.values()) - sum(cut_q.values()) + sum(add_q.values()),
            )

        return {
            "proposal": apply(cuts, adds)[0],
            "cuts": Counter(cuts),
            "adds": Counter(adds),
            "desc": {},
            "apply": apply,
            "total": sum(deck.values()),
            "state": "",
            "lands": 0,
            "imposed": [(n, "imposé") for n in imposed],
            "land_cap": cap,
            "cmds": [],
            "basics": [dict(b) for b in basics],
        }

    def lancer(self, premier, reponses, suivants):
        """reponses : (retraits, ajouts) cochés, ou un callable(on_retire) ; suivants : résultats des relances."""
        reponses, suivants = iter(reponses), iter(suivants)
        self.ecrans, self.options = [], []

        def choose(*a, on_retire=None, **k):
            self.ecrans.append(([r["name"] for r in a[2]], k.get("preselect")))
            self.options.append(dict(k["option"]) if k.get("option") else None)
            r = next(reponses)
            return r(on_retire, k.get("option"), k.get("basics")) if callable(r) else r

        def run(args, entries, name, cards, alias, prefs, keep, refuse, trim, basics=None):
            self.relances.append(("".join(e["raw"] + "\n" for e in entries), dict(keep), set(refuse), trim))
            self.exacts.append(dict(basics or {}))
            return next(suivants)

        self.exacts = []
        vterm.choose, mb.run = choose, run
        taille = premier["total"] - sum(premier["cuts"].values()) + sum(premier["adds"].values())
        s = mb.LandSession(argparse.Namespace(taille=taille), "Deck.txt", CARDS, {}, store=self.store(), res=premier)
        ecrans.terrains(s)
        return s.res

    def test_liste_cochee_sans_relance(self):
        r = self.lancer(
            self.res({"Island": 3}, {"Island": 1}, {"Watery Grave": 1}), [(["Island"], ["Watery Grave"])], []
        )
        self.assertEqual((self.relances, texte(r)), ([], "2 Island\n1 Watery Grave\n"))

    def test_ajout_decoche_sous_le_plafond_pas_de_relance(self):
        # la boucle suit le plafond de terrains, pas la taille du deck : la place va à l'équilibrage
        r = self.lancer(self.res({"Island": 3}, {"Island": 1}, {"Watery Grave": 1}, cap=3), [(["Island"], [])], [])
        self.assertEqual((self.relances, texte(r)), ([], "2 Island\n"))

    def test_retrait_accepte_ne_revient_pas_en_ajout_sauf_basique(self):
        premier = self.res(
            {"Island": 3, "Watery Grave": 1}, {"Island": 1, "Watery Grave": 1}, {"Steam Vents": 1}, cap=1
        )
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

        def retirer(on_retire, option, basics):
            on_retire("Watery Grave")
            return [], []

        self.lancer(premier, [retirer], [second])
        self.assertEqual(self.relances[0][0], "3 Island\n")
        self.assertEqual(cf.load_choix()["terrains_retires"], {"Deck": ["Watery Grave"]})

    def test_trop_de_terrains_case_decochee_on_retire_jusqu_au_plafond(self):
        # 5 terrains pour un plafond de 3 : case décochée, la relance retire 2 terrains ; le deck finit à
        # 3 cartes pour 5 (les places vont aux sorts de l'équilibrage)
        premier = self.res({"Island": 5}, {}, {}, cap=3)
        second = self.res({"Island": 5}, {"Island": 2}, {}, cap=3)
        r = self.lancer(premier, [([], []), (["Island"], [])], [second])
        self.assertEqual(
            self.options[0], {"name": "J'accepte plus de 3 terrains (plafond conseillé)", "checked": False}
        )
        self.assertEqual([x[3] for x in self.relances], [2])
        self.assertEqual(texte(r), "3 Island\n")

    def test_trop_de_terrains_case_cochee_accepte(self):
        def accepter(on_retire, option, basics):
            option["checked"] = True
            return [], []

        r = self.lancer(self.res({"Island": 5}, {}, {}, cap=3), [accepter], [])
        self.assertEqual((self.relances, texte(r)), ([], "5 Island\n"))

    def test_sous_le_plafond_pas_de_case(self):
        self.lancer(
            self.res({"Island": 3}, {"Island": 1}, {"Watery Grave": 1}, cap=3), [(["Island"], ["Watery Grave"])], []
        )
        self.assertEqual(self.options, [None])

    def test_session_pilotee_sans_ecran(self):
        # ce que fera la vue web : screen() puis submit(), sans prompt_toolkit ; case cochée : pas de relance
        def run(*a, **k):
            raise AssertionError("relance inattendue")

        mb.run = run
        s = mb.LandSession(
            argparse.Namespace(taille=5),
            "Deck.txt",
            CARDS,
            {},
            store=self.store(),
            res=self.res({"Island": 5}, {}, {}, cap=3),
        )
        sc = s.screen()
        self.assertEqual(
            (sc["option"], s.done),
            ({"name": "J'accepte plus de 3 terrains (plafond conseillé)", "checked": False}, False),
        )
        sc["option"]["checked"] = True
        s.submit(([], []))
        self.assertEqual((s.done, texte(s.res)), (True, "5 Island\n"))

    def test_choix_journalises(self):
        args = argparse.Namespace(taille=5)
        s = mb.LandSession(
            args,
            "Deck.txt",
            CARDS,
            {},
            store=self.store(args),
            res=self.res({"Island": 3}, {"Island": 1}, {"Watery Grave": 1, "Autre Terrain": 1}),
        )
        s.exclude("Autre Terrain")
        s.submit((["Island"], ["Watery Grave"]))
        session, *choix = (
            json.loads(x) for x in (self.tmp / "journal_choix.jsonl").read_text(encoding="utf-8").splitlines()
        )
        self.assertEqual((session["outil"], session["deck"], session["commandant"]), ("terrains", "Deck", None))
        self.assertEqual(
            sorted((c["carte"], c["sens"], c["action"], c["precochee"]) for c in choix),
            [
                ("Autre Terrain", "ajout", "exclue", True),
                ("Island", "retrait", "cochee", True),
                ("Watery Grave", "ajout", "cochee", True),
            ],
        )

    def regler(self, nom, q):
        def reponse(on_retire, option, basics):
            next(b for b in basics if b["name"] == nom)["qty"] = q
            return [], []

        return reponse

    def test_basique_baisse_la_relance_comble_la_place(self):
        forest = {"name": "Forest", "deck": 3, "proposed": 3, "floor": 3}
        premier = self.res({"Forest": 3, "Island": 1}, {}, {}, basics=[forest])
        second = self.res(
            {"Forest": 2, "Island": 1}, {}, {"Watery Grave": 1}, basics=[dict(forest, deck=2, proposed=2)]
        )
        r = self.lancer(premier, [self.regler("Forest", 2), ([], ["Watery Grave"])], [second])
        self.assertEqual(
            (self.relances[0][0], self.relances[0][3], self.exacts), ("2 Forest\n1 Island\n", None, [{"forest": 2}])
        )
        self.assertEqual(texte(r), "2 Forest\n1 Island\n1 Watery Grave\n")

    def test_basique_monte_deck_trop_long_retraits_jusqu_a_la_taille(self):
        # 4 cartes pour 4 ; une Forest de plus : 5 pour 4, la relance retire un terrain (trim 1) ; retrait
        # décoché : toujours trop long, nouvelle relance ; Échap sort
        forest = {"name": "Forest", "deck": 3, "proposed": 3, "floor": 3}
        premier = self.res({"Forest": 3, "Island": 1}, {}, {}, basics=[forest])
        b4 = [dict(forest, deck=4, proposed=4)]
        second = self.res({"Forest": 4, "Island": 1}, {"Island": 1}, {}, basics=b4)
        troisieme = self.res({"Forest": 4, "Island": 1}, {"Island": 1}, {}, basics=b4)
        self.lancer(premier, [self.regler("Forest", 4), ([], []), None], [second, troisieme])
        self.assertEqual(
            [(x[0], x[3]) for x in self.relances], [("4 Forest\n1 Island\n", 1), ("4 Forest\n1 Island\n", 1)]
        )
        self.assertEqual(self.exacts, [{"forest": 4}, {"forest": 4}])

    def test_deck_trop_long_case_cochee_garde_les_terrains(self):
        # 5 cartes pour 4 après une Forest de plus : la case garde ces terrains, les sorts sortiront à l'équilibrage
        forest = {"name": "Forest", "deck": 3, "proposed": 3, "floor": 3}
        premier = self.res({"Forest": 3, "Island": 1}, {}, {}, basics=[forest])
        second = self.res({"Forest": 4, "Island": 1}, {"Island": 1}, {}, basics=[dict(forest, deck=4, proposed=4)])

        def accepter(on_retire, option, basics):
            option["checked"] = True
            return [], []

        r = self.lancer(premier, [self.regler("Forest", 4), accepter], [second])
        self.assertEqual(
            self.options[1],
            {"name": "Garder ces terrains : 5 cartes pour 4, sorts à retirer ensuite (équilibrage)", "checked": False},
        )
        self.assertEqual((len(self.relances), texte(r)), (1, "4 Forest\n1 Island\n"))

    def test_basique_non_touche_pas_de_relance(self):
        forest = {"name": "Forest", "deck": 3, "proposed": 2, "floor": 2}
        r = self.lancer(self.res({"Forest": 3}, {"Forest": 1}, {}, basics=[forest]), [([], [])], [])
        self.assertEqual((self.relances, texte(r)), ([], "3 Forest\n"))

    def test_verrouille_debloque_memorise_et_relance(self):
        premier = self.res({"Island": 3, "Evendo": 1}, {}, {})
        second = self.res({"Island": 3, "Evendo": 1}, {"Evendo": 1}, {"Watery Grave": 1})

        def liberer(on_retire, option, basics):
            self.session.unlock("Evendo")
            return [], []

        mb_session = mb.LandSession
        test = self

        class Session(mb_session):
            def __init__(self, *a, **k) -> None:
                super().__init__(*a, **k)
                test.session = self

        mb.LandSession = Session
        try:
            r = self.lancer(premier, [liberer, (["Evendo"], ["Watery Grave"])], [second])
        finally:
            mb.LandSession = mb_session
        self.assertEqual(self.relances[0][0], "3 Island\n1 Evendo\n")
        self.assertEqual(cf.load_choix()["terrains_deverrouilles"], {"Deck": ["Evendo"]})
        self.assertEqual(texte(r), "3 Island\n1 Watery Grave\n")

    def test_terrain_utilitaire_coche_deck_trop_long_retraits(self):
        # 4 cartes pour 4 ; Arena cochée (hors propositions) : 5 pour 4, la relance retire un terrain (trim 1)
        premier = self.res({"Forest": 3, "Island": 1}, {}, {})
        second = self.res({"Forest": 3, "Island": 1, "Arena": 1}, {"Forest": 1}, {})
        r = self.lancer(premier, [([], ["Arena"]), (["Forest"], [])], [second])
        self.assertEqual([(x[0], x[3]) for x in self.relances], [("3 Forest\n1 Island\n1 Arena\n", 1)])
        self.assertEqual(texte(r), "2 Forest\n1 Island\n1 Arena\n")

    def test_courbe_des_sorts_en_tete(self):
        # écran des terrains : la courbe des sorts (Sol Ring), les terrains n'y comptent pas
        s = mb.LandSession(
            argparse.Namespace(taille=4),
            "Deck.txt",
            CARDS,
            {},
            store=self.store(),
            res=self.res({"Island": 3, "Sol Ring": 1}, {}, {}),
        )
        self.assertEqual(s.screen()["curve"], {"deck": [1], "mv": {"Sol Ring": 1}})

    def test_plancher_memorise_pour_ce_deck(self):
        s = mb.LandSession(
            argparse.Namespace(taille=3), "Deck.txt", CARDS, {}, store=self.store(), res=self.res({"Forest": 3}, {}, {})
        )
        s.floor("Forest", 2)
        self.assertEqual(cf.load_choix()["planchers"], {"Deck": {"Forest": 2}})

    def test_echap_garde_la_liste_d_entree(self):
        r = self.lancer(self.res({"Island": 3}, {"Island": 1}, {"Watery Grave": 1}), [None], [])
        self.assertEqual(texte(r), "3 Island\n")


if __name__ == "__main__":
    unittest.main()
