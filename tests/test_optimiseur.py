"""Briques mathématiques de l'optimiseur : probabilités hypergéométriques et paiement d'un coût."""

import math
import unittest

from aide import carte

import manabase as mb
import manabase_optim as mo


class Hypergeometrique(unittest.TestCase):
    def test_zero_requis_toujours_vrai(self):
        self.assertEqual(mo.hyper_sf(99, 0, 7, 0), 1.0)

    def test_impossible_si_pas_assez_de_sources_ou_de_pioches(self):
        self.assertEqual(mo.hyper_sf(99, 2, 10, 3), 0.0)
        self.assertEqual(mo.hyper_sf(99, 40, 2, 3), 0.0)

    def test_tout_pioche(self):
        self.assertAlmostEqual(mo.hyper_sf(10, 3, 10, 3), 1.0)

    def test_valeur_connue(self):
        # 1 source dans 10 cartes, 1 pioche : 1/10
        self.assertAlmostEqual(mo.hyper_sf(10, 1, 1, 1), 0.1)
        # au moins 1 source sur 7 pioches, 17 sources dans 99
        attendu = 1 - math.comb(82, 7) / math.comb(99, 7)
        self.assertAlmostEqual(mo.hyper_sf(99, 17, 7, 1), attendu)

    def test_plus_de_sources_jamais_pire(self):
        valeurs = [mo.hyper_sf(99, k, 10, 2) for k in range(40)]
        self.assertEqual(valeurs, sorted(valeurs))


class SourcesFractionnaires(unittest.TestCase):
    def test_entier_identique_a_hyper_sf(self):
        self.assertEqual(mo.p_sources(99, 17.0, 9, 1), mo.hyper_sf(99, 17, 9, 1))

    def test_interpolation_entre_deux_entiers(self):
        lo, hi = mo.hyper_sf(99, 17, 9, 1), mo.hyper_sf(99, 18, 9, 1)
        self.assertAlmostEqual(mo.p_sources(99, 17.5, 9, 1), (lo + hi) / 2)


class Groupes(unittest.TestCase):
    def test_sorts_identiques_regroupes_et_poids_additionnes(self):
        g = mo.build_groups(
            [{"pips": ["G", "U"], "cmc": 3, "weight": 1.0}, {"pips": ["U", "G"], "cmc": 3.2, "weight": 2.0}]
        )
        self.assertEqual(len(g), 1)
        self.assertEqual(g[0]["weight"], 3.0)

    def test_tour_borne(self):
        g = mo.build_groups([{"pips": [], "cmc": 0, "weight": 1}, {"pips": ["B"] * 3, "cmc": 15, "weight": 1}])
        tours = sorted(x["turn"] for x in g)
        self.assertEqual(tours, [1, mo.MAX_TURN])

    def test_score_sans_sort_colore(self):
        self.assertEqual(mo.exact_score([], 99, {}), 1.0)


class Paiement(unittest.TestCase):
    W, U, WU, C2 = frozenset("W"), frozenset("U"), frozenset("WU"), frozenset()

    def test_pas_assez_de_mana(self):
        self.assertFalse(mo.can_pay([(self.W, 1)], [], 2))

    def test_cout_incolore(self):
        self.assertTrue(mo.can_pay([(self.C2, 2)], [], 2))

    def test_reaffectation_des_sources(self):
        # W/U doit payer U et la source W payer W, quel que soit l'ordre des symboles
        self.assertTrue(mo.can_pay([(self.WU, 1), (self.W, 1)], ["W", "U"], 2))
        self.assertTrue(mo.can_pay([(self.W, 1), (self.WU, 1)], ["U", "W"], 2))

    def test_deux_symboles_une_seule_source_de_la_couleur(self):
        self.assertFalse(mo.can_pay([(self.W, 1), (self.U, 1)], ["W", "W"], 2))

    def test_une_source_double_paie_deux_symboles(self):
        gg = frozenset("G")
        self.assertTrue(mo.can_pay([(gg, 2)], ["G", "G"], 2))
        self.assertFalse(mo.can_pay([(gg, 2)], ["G", "G", "G"], 3))
        self.assertFalse(mo.can_pay([(gg, 2)], ["G", "U"], 2))

    def test_couleur_absente(self):
        self.assertFalse(mo.can_pay([(self.WU, 1), (self.WU, 1)], ["B"], 1))


def petit_cas(**k):
    """Trois basiques, un sort W et un sort UU, 10 places parties de Wastes : arguments de mo.optimize."""
    opts = [
        {"name": n, "colors": frozenset(c), "status": "untapped", "max_qty": None, "allowed_in": True, "basic": True}
        for n, c in (("Plains", "W"), ("Island", "U"), ("Wastes", ""))
    ]
    groups = mo.build_groups([{"pips": ["W"], "cmc": 1, "weight": 1.0}, {"pips": ["U", "U"], "cmc": 2, "weight": 1.0}])
    return dict(
        opts=opts,
        fixed_k={},
        groups=groups,
        N=40,
        init={"Wastes": 10},
        min_counts={},
        orig={"Wastes": 10},
        iters=300,
        **k,
    )


class Recuit(unittest.TestCase):
    def test_meme_graine_meme_resultat(self):
        # plus de limite de temps : deux lancements identiques donnent la même manabase
        self.assertEqual(mo.optimize(**petit_cas(seed=4)), mo.optimize(**petit_cas(seed=4)))

    def test_plus_de_parametre_time_limit(self):
        # un appelant oublié échoue au lieu de voir sa limite ignorée
        with self.assertRaises(TypeError):
            mo.optimize(**petit_cas(time_limit=1))

    def test_relances_paralleles_identiques_aux_relances_en_serie(self):
        k = petit_cas()
        self.assertEqual(mo.best_of_restarts(k, range(1, 7), workers=1), mo.best_of_restarts(k, range(1, 7), workers=3))


class FetchsEtSymbolesMultiples(unittest.TestCase):
    """Une fetch compte comme source de chaque couleur qu'elle atteint, mais ne crée pas de terrain : un sort BB
    demande deux terrains noirs distincts, quel que soit le nombre de fetchs."""

    BB = mo.build_groups([{"pips": ["B", "B"], "cmc": 2, "weight": 1.0}])
    OPTS = [
        {
            "name": "Swamp",
            "colors": frozenset("B"),
            "status": "untapped",
            "max_qty": None,
            "allowed_in": True,
            "basic": True,
        },
        {
            "name": "Fetch",
            "colors": frozenset("BR"),
            "status": "untapped",
            "max_qty": None,
            "allowed_in": True,
            "basic": False,
            "fetch": True,
        },
        {
            "name": "Mountain",
            "colors": frozenset("R"),
            "status": "untapped",
            "max_qty": None,
            "allowed_in": True,
            "basic": True,
        },
    ]

    def test_plafond_des_sources_distinctes(self):
        caps = mo.land_caps({"Swamp": 1, "Fetch": 14, "Mountain": 3}, self.OPTS, {"B": 1})
        self.assertEqual((caps["B"], caps["R"]), (2, 3))  # Swamp + 1 fixe ; les fetchs ne comptent pas

    def test_sort_injouable_au_dela_du_plafond(self):
        k = {"B": 15.0}
        self.assertGreater(mo.exact_score(self.BB, 40, k), 0.5)  # sans plafond : ancien calcul
        self.assertEqual(mo.exact_score(self.BB, 40, k, caps={"B": 1}), 0.0)
        self.assertGreater(mo.exact_score(self.BB, 40, k, caps={"B": 2}), 0.5)

    def test_l_optimiseur_garde_deux_swamps(self):
        # 16 places : sans plafond, une fetch dégagée vaut un Swamp (rien ne bouge) ; avec, il faut 2 Swamps
        cas = {
            "opts": self.OPTS,
            "fixed_k": {},
            "groups": self.BB,
            "N": 40,
            "init": {"Fetch": 15, "Swamp": 1},
            "min_counts": {},
            "orig": {"Fetch": 15, "Swamp": 1},
            "iters": 2000,
            "seed": 1,
            "fixed_n": {},
        }
        cfg, score, _, _ = mo.optimize(**cas)
        self.assertGreaterEqual(cfg.get("Swamp", 0), 2)
        self.assertGreater(score, 0.5)

    def test_pas_plus_de_fetchs_que_de_basiques(self):
        wubrg = mo.build_groups([{"pips": list("WUBRG"), "cmc": 5, "weight": 1.0}])
        opts = [
            {
                "name": b,
                "colors": frozenset(c),
                "status": "untapped",
                "max_qty": None,
                "allowed_in": True,
                "basic": True,
            }
            for b, c in zip(("Plains", "Island", "Swamp", "Mountain", "Forest"), "WUBRG", strict=True)
        ]
        # bonus 5 couleurs
        opts.append(
            {
                "name": "Fetch",
                "colors": frozenset("WUBRG"),
                "status": "untapped",
                "max_qty": None,
                "allowed_in": True,
                "basic": False,
                "fetch": True,
                "bonus": 1.2,
            }
        )
        limite = {
            "names": {"Fetch"},
            "ratio": 1.0,
            "base": {o["name"] for o in opts if o["basic"]},
            "weight": 2.2 / mo.LIB_FORCED_PENALTY,
        }
        cas = {
            "opts": opts,
            "fixed_k": {},
            "groups": wubrg,
            "N": 40,
            "init": {"Fetch": 11, "Mountain": 5},
            "min_counts": {},
            "orig": {"Fetch": 11, "Mountain": 5},
            "iters": 3000,
            "seed": 1,
            "fixed_n": {},
        }
        libre, _, _, _ = mo.optimize(**cas)
        borne, _, _, _ = mo.optimize(**cas, limits=[limite])
        self.assertGreater(libre.get("Fetch", 0), 8)
        self.assertLessEqual(borne.get("Fetch", 0), 16 - borne.get("Fetch", 0))

    def test_pas_de_bonus_multicolore_pour_une_fetch(self):
        # deck blanc : une fetch à 3 couleurs (cibles typées) ne passe pas devant les Plains grâce au bonus
        # multicolore, elle ne pose qu'un terrain
        w = mo.build_groups([{"pips": ["W"], "cmc": 2, "weight": 1.0}])
        opts = [
            {
                "name": "Plains",
                "colors": frozenset("W"),
                "status": "untapped",
                "max_qty": None,
                "allowed_in": True,
                "basic": True,
                "bonus": 0.0,
            },
            {
                "name": "Fetch",
                "colors": frozenset("WBR"),
                "status": "untapped",
                "max_qty": None,
                "mult": 0.95,
                "allowed_in": True,
                "basic": False,
                "fetch": True,
                "bonus": 0.0,
            },
        ]
        cfg, _, _, _ = mo.optimize(
            opts, {}, w, 40, {"Plains": 10}, {}, {"Plains": 10}, iters=2000, seed=1, multi_bonus=0.5
        )
        self.assertEqual(cfg, {"Plains": 10})

    def test_une_fetch_partagee_entre_les_couleurs_d_un_sort(self):
        ub = mo.build_groups([{"pips": ["U", "B"], "cmc": 2, "weight": 1.0}])[0]
        u = mo.build_groups([{"pips": ["U"], "cmc": 2, "weight": 1.0}])[0]
        k = {"U": 6.0, "B": 6.0}  # 6 fetchs Island / Swamp, rien d'autre
        kf = {frozenset("UB"): 6.0}
        self.assertAlmostEqual(mo.group_p(ub, 40, k, k_fetch=kf), mo.group_p(ub, 40, {"U": 3.0, "B": 3.0}))
        self.assertAlmostEqual(mo.group_p(u, 40, k, k_fetch=kf), mo.group_p(u, 40, k))  # une couleur : entière
        self.assertEqual(mo.fetch_k({"Fetch": 2, "Swamp": 3}, self.OPTS), {frozenset("BR"): 2.0})


class CommandantSourceDeMana(unittest.TestCase):
    """Un commandant qui produit du mana (The Unluckiest Planeswalker) paie un symbole après son tour."""

    def groupe(self, pips, cmc):
        return mo.build_groups([{"pips": pips, "cmc": cmc, "weight": 1.0}])[0]

    def test_paie_le_symbole_qui_manque_au_plafond(self):
        bb4 = self.groupe(["B", "B"], 4)
        cmd = (frozenset("WUBRG"), 3)
        self.assertEqual(mo.group_p(bb4, 40, {"B": 8.0}, caps={"B": 1}), 0.0)
        self.assertGreater(mo.group_p(bb4, 40, {"B": 8.0}, caps={"B": 1}, cmd_src=cmd), 0.5)
        bb2 = self.groupe(["B", "B"], 2)  # avant le tour du commandant : pas d'aide
        self.assertEqual(mo.group_p(bb2, 40, {"B": 8.0}, caps={"B": 1}, cmd_src=cmd), 0.0)

    def test_paie_la_couleur_goulot(self):
        g = self.groupe(["U", "R"], 5)
        k = {"U": 2.0, "R": 15.0}
        sans = mo.group_p(g, 40, k)
        avec = mo.group_p(g, 40, k, cmd_src=(frozenset("WUBRG"), 3))
        self.assertGreater(avec, sans)
        self.assertAlmostEqual(avec, mo.p_sources(40, 15.0, 12, 1))  # le bleu est payé par le commandant

    def test_simulation_mana_du_commandant(self):
        lib = [("L", frozenset("R"), "untapped", 1)] * 16 + [("X",)] * 24
        groups = mo.build_groups([{"pips": ["U"], "cmc": 5, "weight": 1.0}])
        cmd = {"pips": ["R"], "cmc": 3}
        sans = mo.simulate(lib, groups, cmd, ["R", "U"], sims=300)["castable"]
        avec = mo.simulate(lib, groups, dict(cmd, produced=frozenset("WUBRG")), ["R", "U"], sims=300)["castable"]
        self.assertEqual(sans, 0.0)
        self.assertGreater(avec, 0.5)


class FetchsDansLaSimulation(unittest.TestCase):
    def test_une_fetch_sans_cible_ne_donne_rien(self):
        fetch = ("L", frozenset("WUBRG"), "untapped", 1, "fetch", True)
        cmd = {"pips": ["R"], "cmc": 1}
        groups = mo.build_groups([{"pips": ["R"], "cmc": 1, "weight": 1.0}])
        seules = mo.simulate([fetch] * 16 + [("X",)] * 24, groups, cmd, ["R"], sims=300)
        self.assertEqual(seules["commander_on_curve"], 0.0)
        avec_basique = [fetch] * 15 + [("L", frozenset("R"), "untapped", 1, "basic", False)] + [("X",)] * 24
        self.assertGreater(mo.simulate(avec_basique, groups, cmd, ["R"], sims=300)["commander_on_curve"], 0.0)

    def test_fetch_melange_la_bibliotheque(self):
        # la fetch prend la cible la plus proche du dessus : sans mélange, elle retirait le prochain terrain pioché,
        # et un deck dont les fetchs ont plus de cibles avait moins de terrains au tour 4 (47.7 % contre 52.9 %)
        fetch = ("L", frozenset("R"), "untapped", 1, "fetch", False)
        rouge, blanc = (
            ("L", frozenset("R"), "untapped", 1, "basic", False),
            ("L", frozenset("W"), "untapped", 1, "basic", False),
        )
        groups = mo.build_groups([{"pips": ["R"], "cmc": 1, "weight": 1.0}])
        vingt = mo.simulate([fetch] * 10 + [rouge] * 20 + [("X",)] * 69, groups, None, ["R"], sims=5000)
        dix = mo.simulate([fetch] * 10 + [rouge] * 10 + [blanc] * 10 + [("X",)] * 69, groups, None, ["R"], sims=5000)
        self.assertAlmostEqual(vingt["four_lands_t4"], dix["four_lands_t4"], delta=0.02)

    def test_fetch_non_engagee_prend_le_statut_de_sa_cible(self):
        # une fetch non engagée (statut « conditional » de land_status) se joue pour 1 PV : elle n'entre pas engagée
        # 30 % du temps ; c'est le terrain cherché qui décide (basique : non engagé, tri-terrain : engagé)
        groups = mo.build_groups([{"pips": ["R"], "cmc": 2, "weight": 1.0}])

        def jouable(statut_fetch, cible):
            lib = [("L", frozenset("R"), statut_fetch, 1, "fetch", False)] * 12 + [cible] * 20 + [("X",)] * 67
            return mo.simulate(lib, groups, None, ["R"], sims=3000)["castable"]

        basique = ("L", frozenset("R"), "untapped", 1, "basic", False)
        self.assertAlmostEqual(jouable("conditional", basique), jouable("untapped", basique), delta=0.02)
        engage = ("L", frozenset("R"), "tapped", 1, "other", False)
        self.assertLess(jouable("conditional", engage), jouable("conditional", basique) - 0.05)

    def test_fetch_typee_cherche_par_type_pas_par_couleur(self):
        # Flooded Strand (Plains ou Island) : une double bleue sans type de base n'est pas une cible
        fetch = ("L", frozenset("WU"), "untapped", 1, "fetch", False, frozenset(), frozenset({"Plains", "Island"}))
        cmd = {"pips": ["U"], "cmc": 1}
        groups = mo.build_groups([{"pips": ["U"], "cmc": 1, "weight": 1.0}])
        sans_type = ("L", frozenset("UB"), "untapped", 1, "other", False, frozenset())
        typee = ("L", frozenset("UB"), "untapped", 1, "other", False, frozenset({"Island", "Swamp"}))
        # sans type, seule la double tirée elle-même sert ; typée, chaque fetch la va chercher
        taux = {
            c[6]: mo.simulate([fetch] * 15 + [c] + [("X",)] * 24, groups, cmd, ["U"], sims=300)["commander_on_curve"]
            for c in (sans_type, typee)
        }
        self.assertLess(taux[frozenset()], 0.3)
        self.assertGreater(taux[frozenset({"Island", "Swamp"})], 0.6)

    def test_bibliotheque_porte_les_types(self):
        strand = carte(
            "Flooded Strand",
            "Land",
            "{T}, Pay 1 life, Sacrifice Flooded Strand: Search your library "
            "for a Plains or Island card, put it onto the battlefield, then shuffle.",
        )
        fountain = carte("Hallowed Fountain", "Land — Plains Island", "({T}: Add {W} or {U}.)", "WU")
        lib = mb.build_library({"a": (strand, 1), "b": (fountain, 1)}, [], set("WU"), 2)
        self.assertEqual(lib[0][6:], (frozenset(), frozenset({"Plains", "Island"})))
        self.assertEqual(lib[1][6:], (frozenset({"Plains", "Island"}), None))
        self.assertTrue(mb.fetch_spec(strand)["typed"])  # « Island card » n'est pas « land card »
        wilds = carte(
            "Evolving Wilds",
            "Land",
            "{T}, Sacrifice Evolving Wilds: Search your library for a basic "
            "land card, put it onto the battlefield tapped, then shuffle.",
        )
        self.assertFalse(mb.fetch_spec(wilds)["typed"])


class FetchsDeBasiquesDansLOptimiseur(unittest.TestCase):
    WILDS = carte(
        "Evolving Wilds",
        "Land",
        "{T}, Sacrifice Evolving Wilds: Search your library for a basic land "
        "card, put it onto the battlefield tapped, then shuffle.",
    )
    CULTIVATE = carte(
        "Cultivate",
        "Sorcery",
        "Search your library for up to two basic land cards, reveal those "
        "cards, put one onto the battlefield tapped and the other into your hand, then shuffle.",
        "G",
    )
    GROWTH = carte(
        "Rampant Growth",
        "Sorcery",
        "Search your library for a basic land card, put that card onto the battlefield tapped, then shuffle.",
        "G",
    )

    def limite(self, locked=(), spells=()):
        cards = {"wilds": self.WILDS, "forest": mb.make_basic_card("G")}
        opts = [{"name": "wilds", "fetch": True, "basic": False}, {"name": "forest", "fetch": False, "basic": True}]
        return mb.basic_fetch_limits(opts, cards, dict(locked), list(spells), weight_of=lambda names: 1.0)

    def test_options_seules(self):
        self.assertEqual(
            self.limite(), [{"names": {"wilds"}, "ratio": 1.0, "base": {"forest"}, "fixed_base": 0, "weight": 1.0}]
        )

    def test_verrouilles_de_chaque_cote(self):
        neige = carte("Snow-Covered Forest", "Basic Snow Land — Forest", "", "G")
        L = self.limite({"neige": (neige, 4), "wilds_v": (self.WILDS, 1)})[0]
        self.assertEqual(L["fixed_base"], 4 - 1)

    def test_sorts_qui_cherchent_des_basiques(self):
        self.assertEqual((mb.basics_searched(self.CULTIVATE), mb.basics_searched(self.GROWTH)), (2, 1))
        L = self.limite(spells=[(self.CULTIVATE, 1), (self.GROWTH, 2)])[0]
        self.assertEqual(L["fixed_base"], -(2 + 2))

    def test_sans_fetch_de_basiques_pas_de_contrainte(self):
        opts = [{"name": "forest", "fetch": False, "basic": True}]
        self.assertEqual(
            mb.basic_fetch_limits(
                opts, {"forest": mb.make_basic_card("G")}, {}, [(self.CULTIVATE, 1)], weight_of=lambda names: 1.0
            ),
            [],
        )


class FetchsTypeesDansLOptimiseur(unittest.TestCase):
    """Karador : onze fetchs typées pour quelques Plains ; le score les comptait comme sources, sans cible."""

    STRAND = carte(
        "Flooded Strand",
        "Land",
        "{T}, Pay 1 life, Sacrifice Flooded Strand: Search your library for a "
        "Plains or Island card, put it onto the battlefield, then shuffle.",
    )
    HEATH = carte(
        "Windswept Heath",
        "Land",
        "{T}, Pay 1 life, Sacrifice Windswept Heath: Search your library for a "
        "Forest or Plains card, put it onto the battlefield, then shuffle.",
    )

    def limites(self, locked=()):
        cards = {
            "strand": self.STRAND,
            "heath": self.HEATH,
            "plains": mb.make_basic_card("W"),
            "forest": mb.make_basic_card("G"),
        }
        opts = [{"name": n, "fetch": n in ("strand", "heath")} for n in cards]
        return mb.typed_fetch_limits(opts, cards, dict(locked), weight_of=lambda names: 1.0)

    def test_condition_de_hall_par_ensemble_de_types(self):
        par_u = {frozenset(L["names"]): (L["base"], L["fixed_base"]) for L in self.limites()}
        # Strand seule (Island, Plains) : cibles = Plains ; Heath seule (Forest, Plains) : Plains et Forest
        self.assertEqual(par_u[frozenset({"strand"})], ({"plains"}, 0))
        self.assertEqual(par_u[frozenset({"heath"})], ({"plains", "forest"}, 0))
        self.assertEqual(par_u[frozenset({"strand", "heath"})], ({"plains", "forest"}, 0))

    def test_terrain_verrouille_type_compte_comme_cible(self):
        savane = carte("Savannah", "Land — Forest Plains", "({T}: Add {G} or {W}.)", "GW")
        fixes = {frozenset(L["names"]): L["fixed_base"] for L in self.limites({"savannah": (savane, 2)})}
        self.assertEqual(fixes[frozenset({"strand"})], 2)

    def test_fetchs_typees_verrouillees_consomment_des_cibles(self):
        # 3 Strand verrouillées pour 3 Plains possibles : aucune Strand de plus en option
        fixes = {frozenset(L["names"]): L["fixed_base"] for L in self.limites({"strand_v": (self.STRAND, 3)})}
        self.assertEqual(fixes[frozenset({"strand"})], -3)
        cards = {"strand": self.STRAND, "plains": mb.make_basic_card("W")}
        opts = [
            {
                "name": "strand",
                "colors": frozenset("W"),
                "status": "untapped",
                "max_qty": None,
                "allowed_in": True,
                "basic": False,
                "mult": 0.9,
                "fetch": True,
                "bonus": 0.0,
            },
            {
                "name": "plains",
                "colors": frozenset("W"),
                "status": "untapped",
                "max_qty": None,
                "allowed_in": True,
                "basic": True,
                "mult": 1.0,
                "fetch": False,
                "bonus": 0.0,
            },
        ]
        groups = mo.build_groups([{"pips": ["W"], "cmc": 2, "weight": 1.0}])
        limits = mb.typed_fetch_limits(
            opts, cards, {"strand_v": (self.STRAND, 3)}, weight_of=lambda names: 1.0 / mo.LIB_FORCED_PENALTY
        )
        final = mo.optimize(opts, {"W": 2.7}, groups, 99, {"strand": 3}, {}, {"strand": 3}, iters=2000, limits=limits)[
            0
        ]
        self.assertLessEqual(3 + final.get("strand", 0), final.get("plains", 0))

    def test_l_optimiseur_ne_garde_pas_plus_de_fetchs_que_de_cibles(self):
        # 3 emplacements : 3 Strand bleues et blanches n'ont qu'un Plains à chercher (pas d'Island dans le deck)
        cards = {"strand": self.STRAND, "plains": mb.make_basic_card("W")}
        opts = [
            {
                "name": "strand",
                "colors": frozenset("W"),
                "status": "untapped",
                "max_qty": None,
                "allowed_in": True,
                "basic": False,
                "mult": 0.9,
                "fetch": True,
                "bonus": 0.0,
            },
            {
                "name": "plains",
                "colors": frozenset("W"),
                "status": "untapped",
                "max_qty": None,
                "allowed_in": True,
                "basic": True,
                "mult": 1.0,
                "fetch": False,
                "bonus": 0.0,
            },
        ]
        groups = mo.build_groups([{"pips": ["W"], "cmc": 2, "weight": 1.0}])
        limits = mb.typed_fetch_limits(opts, cards, {}, weight_of=lambda names: 1.0 / mo.LIB_FORCED_PENALTY)
        final = mo.optimize(opts, {}, groups, 99, {"strand": 3}, {}, {"strand": 3}, iters=2000, limits=limits)[0]
        self.assertLessEqual(final.get("strand", 0), final.get("plains", 0))


if __name__ == "__main__":
    unittest.main()
