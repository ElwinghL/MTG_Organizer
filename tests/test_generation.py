"""Génération d'un deck à partir de zéro : buts tirés du texte libre, cartes essentielles, cœur par synergie."""

import unittest
from unittest import mock

from aide import carte

import generation as gen

TYPES = ["Bear", "Elf", "Human", "Noble"]
MOTS_CLES = ["Flying", "Trample", "Double strike", "First strike"]


def buts(texte):
    return gen.mots_du_texte(texte, TYPES, MOTS_CLES)


class MotsDuTexte(unittest.TestCase):
    def test_exemple_du_joueur(self):
        texte = (
            "Je veux faire entrer un maximum d'ours sur le champ de bataille pour déclencher les effets de mon "
            "commandant. Je peux donc favoriser le blink, la génération de jetons ours ou la duplication d'effets "
            "d'entrée."
        )
        self.assertEqual(
            buts(texte),
            [
                {"sorte": "style", "nom": "etb"},
                {"sorte": "tribal", "nom": "Bear"},
                {"sorte": "style", "nom": "blink"},
                {"sorte": "style", "nom": "tokens"},
            ],
        )

    def test_types_francais_de_l_index(self):
        # « baleine » : absent de MOTS, appris des lignes de type imprimées (mtgjson.types_fr) ; MOTS l'emporte
        types_fr = {"baleine": "Whale", "ours": "Wolf", "chien de chasse": "Dog"}
        self.assertEqual(
            gen.mots_du_texte("des baleines, des chiens de chasse et des ours", TYPES, MOTS_CLES, types_fr),
            [
                {"sorte": "tribal", "nom": "Whale"},
                {"sorte": "tribal", "nom": "Dog"},
                {"sorte": "tribal", "nom": "Bear"},
            ],
        )

    def test_blink_et_etb(self):
        # le style etb (doubleurs d'effets d'entrée) n'absorbe pas « blink » : le joueur qui le nomme garde ce style
        self.assertEqual(buts("blink"), [{"sorte": "style", "nom": "blink"}])
        self.assertEqual(buts("la duplication d'effets d'entrée"), [{"sorte": "style", "nom": "etb"}])

    def test_sans_casse_ni_accents_et_en_anglais(self):
        self.assertEqual(buts("JETONS ÉLFES"), [{"sorte": "style", "nom": "tokens"}, {"sorte": "tribal", "nom": "Elf"}])
        self.assertEqual(
            buts("Bears with trample"), [{"sorte": "tribal", "nom": "Bear"}, {"sorte": "mot-cle", "nom": "Trample"}]
        )

    def test_expression_la_plus_longue_d_abord(self):
        self.assertEqual(buts("double initiative"), [{"sorte": "mot-cle", "nom": "Double strike"}])
        self.assertEqual(buts("gain de vie"), [{"sorte": "style", "nom": "lifegain"}])

    def test_mots_courants_ignores(self):
        # « des » est le libellé du style dice et « fort » celui de pillow-fort : ce sont aussi des mots courants
        self.assertEqual(buts("des créatures fort utiles"), [])
        self.assertEqual(buts("un jet de dé"), [{"sorte": "style", "nom": "dice"}])


class Essentielles(unittest.TestCase):
    def setUp(self):
        self.index = {
            "ok": carte("Ok", "Creature — Bear", "", identity="G"),
            "rouge": carte("Rouge", "Instant", "", identity="R"),
            "bannie": carte("Bannie", "Sorcery", "", identity="G", legal=False),
        }
        self.find = lambda n: self.index.get(n.lower())

    def test_cartes_gardees_sans_doublon(self):
        self.assertEqual(gen.cartes_essentielles(["Ok", "ok"], self.find, {"G"}), [self.index["ok"]])

    def test_refus_avec_raison(self):
        for nom, raison in (("Absente", "introuvable"), ("Rouge", "hors de l'identité"), ("Bannie", "pas légale")):
            with self.subTest(nom=nom), self.assertRaisesRegex(ValueError, raison):
                gen.cartes_essentielles([nom], self.find, {"G"})


class Coeur(unittest.TestCase):
    def test_une_carte_a_la_fois_jusqu_a_n(self):
        index = {n.lower(): carte(n, "Creature — Bear", "") for n in ("E", "A", "B", "C")}
        vus = []

        def synergie(ctx, cartes):
            vus.append([c["name"] for _, c in cartes])
            reste = [n for n in ("A", "B", "C") if n not in vus[-1]]
            return [{"name": n} for n in reste]

        out = gen.coeur(None, [index["e"]], 2, lambda n: index[n.lower()], synergie)
        self.assertEqual([c["name"] for c in out], ["A", "B"])
        self.assertEqual(vus, [["E"], ["E", "A"]])  # recalculée après chaque ajout

    def test_moins_de_n_si_plus_de_suggestion(self):
        self.assertEqual(gen.coeur(None, [], 5, lambda n: None, lambda ctx, cartes: []), [])

    def test_complement_jusqu_aux_places_des_sorts_sans_depasser_un_maximum(self):
        # sans complément, la manabase comblait la liste courte avec des terrains (79 pour Karador) ; pris sans
        # borne, les ajouts donnaient 15 à 18 cartes de ramp pour 10 à 12
        index = {n.lower(): carte(n, "Instant", "") for n in ("C1", "C2", "A1", "A2", "A3", "A4")}
        b = {"ramp": {"n": 11, "max": 12}, "utilitaire": {"n": 0, "max": None}}
        ajouts = [{"name": "A1", "cats": ["ramp"]}, {"name": "A2", "cats": ["ramp", "pioche"]}]
        ajouts += [{"name": "A3", "cats": ["utilitaire"]}, {"name": "A4", "cats": []}]
        with (
            mock.patch.object(gen.mb, "list_needs", return_value={"terrains": 95}),
            mock.patch.object(gen.eq, "analyse", return_value=(b, ajouts, [], [], [], 2)) as analyse,
        ):
            out = gen.complement([index["c1"], index["c2"]], [], index, {}, None, {}, "deck")
        # 99 - 95 terrains - 2 cartes = 2 places ; A2 sautée : la ramp atteint son maximum avec A1
        self.assertEqual([c["name"] for c in out], ["A1", "A3"])
        self.assertEqual([e["name"] for e in analyse.call_args.args[0]], ["C1", "C2"])

    def test_lignes(self):
        self.assertEqual(
            gen.lignes([carte("Fire // Ice", "Instant", ""), carte("Ok", "Bear", "")]), ["1 Fire / Ice", "1 Ok"]
        )
