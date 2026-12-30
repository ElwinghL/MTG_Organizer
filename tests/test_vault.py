"""Vault Obsidian : lecture des decklists, noms de fichiers, et liste des decks de chaque carte
et de chaque mot-clé calculée sur TOUTES les decklists (fixtures/vault_deck_a.txt, vault_deck_b.txt)."""

import gzip
import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from aide import FIXTURES, index_reel
from test_rapport_texte import rapport

import esthetique as es
import scryfall_bulk as sb
import vault_obsidian as vo
from controleurs import config as cf
from controleurs import donnees
from controleurs import vault as cv
from erreurs import EntreeInvalideError
from vues import notes as vn

A, B = FIXTURES / "vault_deck_a.txt", FIXTURES / "vault_deck_b.txt"
SB = FIXTURES / "moxfield_sideboard.txt"

CARTES = {
    "sol ring": {"name": "Sol Ring", "kw": [], "text": ""},
    "yavimaya, cradle of growth": {"name": "Yavimaya, Cradle of Growth", "kw": [], "text": ""},
    "mist dancer": {"name": "Mist Dancer", "kw": ["Flying"], "text": "Flying"},
    "llanowar elves": {"name": "Llanowar Elves", "kw": [], "text": ""},
    "krav, the unredeemed": {"name": "Krav, the Unredeemed", "kw": [], "text": ""},
    "regna's sanction": {"name": "Regna's Sanction", "kw": ["Flying"], "text": ""},
}
ALIAS = {"fangorn forest": "yavimaya, cradle of growth"}


def find(n):
    k = n.lower()
    return CARTES.get(k) or CARTES.get(ALIAS.get(k, ""))


class HistoriqueDuLanceur(unittest.TestCase):
    def test_historique_ancien_et_nouveau_format(self):
        # avant la refonte : [python, chemin du script, ...] ; depuis : [entrée, deck, options...]
        avant = ["python3", "/x/src/chaine.py", "decklist/D.txt", "--gate", "--commander", "Chef"]
        apres = ["chaine", "decklist/D.txt", "--gate", "--commander", "Chef"]
        attendu = ("chaine", [("--gate", ""), ("--commander", "Chef")])
        self.assertEqual((vo.split_cmd(avant), vo.split_cmd(apres)), (attendu, attendu))


class Lecture(unittest.TestCase):
    def test_meme_lecteur_que_les_autres_scripts(self):
        self.assertIs(vo.LINE_RE, sb.LINE_RE)

    def test_deux_marqueurs(self):
        noms = [n for _q, n, _s, _nm in cv.parse_deck(A)]
        self.assertIn("Sol Ring", noms)
        self.assertEqual(cv.parse_deck(A)[0], (1, "Sol Ring", "CMM", "400"))

    def test_commentaires_et_entetes_ignores(self):
        noms = [n for _q, n, _s, _nm in cv.parse_deck(A)]
        self.assertNotIn("COMMANDER:", noms)
        self.assertFalse([n for n in noms if n.startswith("//")])

    def test_sans_set(self):
        self.assertEqual(cv.parse_deck(B)[0], (1, "Sol Ring", None, None))


class NomsDeFichiers(unittest.TestCase):
    def test_caracteres_interdits_remplaces(self):
        self.assertEqual(vo.safe("Fire // Ice"), "Fire -- Ice")
        self.assertEqual(vo.safe('A:B*C?"D<E>F|G#H^I[J]'), "A-B-C--D-E-F-G-H-I-J-")

    def test_nom_normal_inchange(self):
        self.assertEqual(vo.safe("Yavimaya, Cradle of Growth"), "Yavimaya, Cradle of Growth")


class AppartenanceAuxDecks(unittest.TestCase):
    def setUp(self):
        self.cartes, self.kw_cartes, self.kw_decks, self.side = cv.deck_membership([A, B, SB], find, ["Flying"])

    def test_carte_commune_liste_les_deux_decks(self):
        self.assertEqual(self.cartes["Sol Ring"], {"vault_deck_a", "vault_deck_b", "moxfield_sideboard"})

    def test_nom_alternatif_regroupe_sous_le_nom_scryfall(self):
        self.assertEqual(self.cartes["Yavimaya, Cradle of Growth"], {"vault_deck_a", "vault_deck_b"})
        self.assertNotIn("Fangorn Forest", self.cartes)

    def test_carte_d_un_seul_deck(self):
        self.assertEqual(self.cartes["Llanowar Elves"], {"vault_deck_b"})

    def test_carte_introuvable_ignoree(self):
        self.assertNotIn("Carte Inconnue Zzz", self.cartes)

    def test_mots_cles(self):
        self.assertEqual(self.kw_cartes["Flying"], {"Mist Dancer"})
        self.assertEqual(self.kw_decks["Flying"], {"vault_deck_a"})

    def test_ordre_des_decks_sans_effet(self):
        self.assertEqual(
            cv.deck_membership([SB, B, A], find, ["Flying"]), (self.cartes, self.kw_cartes, self.kw_decks, self.side)
        )

    def test_aucun_deck(self):
        self.assertEqual(cv.deck_membership([], find, ["Flying"]), ({}, {}, {}, {}))

    def test_sideboard_a_part(self):
        self.assertEqual(
            self.side, {"Krav, the Unredeemed": {"moxfield_sideboard"}, "Regna's Sanction": {"moxfield_sideboard"}}
        )
        self.assertNotIn("Krav, the Unredeemed", self.cartes)

    def test_carte_du_deck_et_du_sideboard_comptee_dans_le_deck(self):
        self.assertNotIn("Sol Ring", self.side)

    def test_mots_cles_du_sideboard_ignores(self):
        self.assertNotIn("moxfield_sideboard", self.kw_decks["Flying"])


def sort(name, text, type_line="Sorcery"):
    return {"name": name, "type": type_line, "cost": "", "cmc": 2, "text": text, "kw": [], "gc": False}


# textes Oracle réels
LOAM = sort(
    "Life from the Loam",
    "Return up to three target land cards from your graveyard to your hand.\n"
    "Dredge 3 (If you would draw a card, you may mill three cards instead. If you do, return this card "
    "from your graveyard to your hand.)",
)
EPHEMERATE = sort(
    "Ephemerate",
    "Exile target creature you control, then return it to the battlefield under its "
    "owner's control.\nRebound (If you cast this spell from your hand, exile it as it resolves.)",
    "Instant",
)
SWORDS = sort("Swords to Plowshares", "Exile target creature. Its controller gains life equal to its power.", "Instant")
DIVINATION = sort("Divination", "Draw two cards.")
GREAVES = sort(
    "Lightning Greaves",
    "Equipped creature has haste and shroud. (It can't be the target of spells or abilities.)\nEquip {0}",
    "Artifact — Equipment",
)
PARIAH = sort(
    "Pariah",
    "Enchant creature\nAll damage that would be dealt to you is dealt to enchanted creature instead.",
    "Enchantment — Aura",
)
HIDDEN_CRUELTY = sort(
    "Go-Shintai of Hidden Cruelty",
    "Deathtouch\nAt the beginning of your end step, you may pay {1}. "
    "When you do, destroy target creature with toughness X or less, where X is the number of "
    "Shrines you control.",
    "Legendary Enchantment Creature — Shrine",
)
SKYCOACH = sort(
    "Skycoach Conductor // All Aboard",
    "Flash\nFlying, vigilance\nThis creature enters prepared.\n"
    "Exile target non-Pilot creature you control, then return that card to the battlefield under its "
    "owner's control.",
    "Creature — Human Pilot",
)
GLASSWRIGHT = sort(
    "Goblin Glasswright // Craft with Pride",
    "This creature enters prepared.\nCreate a Treasure token. "
    '(It\'s an artifact with "{T}, Sacrifice this token: Add one mana of any color.")',
    "Creature — Goblin",
)
SHREDDER = sort(
    "Ledger Shredder",
    "Flying\nWhenever a player casts their second spell each turn, this creature "
    "connives. (Draw a card, then discard a card.)",
    "Creature — Bird Advisor",
)
SPLITTER = sort("Bonesplitter", "Equipped creature gets +2/+0.\nEquip {1}", "Artifact — Equipment")


class Roles(unittest.TestCase):
    def roles(self, *cartes):
        return dict(vo.detect_roles([(1, c["name"], c) for c in cartes]))

    def test_exil_de_sa_propre_creature_n_est_pas_une_suppression(self):
        r = self.roles(EPHEMERATE, SWORDS)
        self.assertEqual(r["Suppression ciblée"], ["Swords to Plowshares"])

    def test_exil_de_sa_propre_creature_avec_adjectif(self):
        self.assertNotIn("Suppression ciblée", self.roles(SKYCOACH))

    def test_you_control_ailleurs_dans_la_phrase_reste_une_suppression(self):
        self.assertEqual(self.roles(HIDDEN_CRUELTY)["Suppression ciblée"], ["Go-Shintai of Hidden Cruelty"])

    def test_pioche(self):
        self.assertEqual(self.roles(DIVINATION)["Pioche"], ["Divination"])

    def test_pioche_du_rappel_de_dredge_ignoree(self):
        self.assertNotIn("Pioche", self.roles(LOAM))

    def test_rappel_utile_conserve(self):
        # Treasure et connive ne disent « Add » / « Draw » que dans leur rappel : ils restent ramp / pioche
        self.assertEqual(self.roles(GLASSWRIGHT)["Ramp"], ["Goblin Glasswright // Craft with Pride"])
        self.assertEqual(self.roles(SHREDDER)["Pioche"], ["Ledger Shredder"])


class Presentation(unittest.TestCase):
    def setUp(self):
        self._cfg = tempfile.TemporaryDirectory()

    def tearDown(self):
        self._cfg.cleanup()

    def bloc(self, *cartes):
        groups = {"Sorcery": [(1, c["name"], c, None, None) for c in cartes]}
        return "\n".join(vn.presentation_block([], groups, {}, cv.read_presentation("test", self._cfg.name))[0])

    def test_carte_d_origine_non_modifiee(self):
        self.bloc(LOAM)
        self.assertIn("Dredge 3 (If you would draw a card", LOAM["text"])


class Voltron(unittest.TestCase):
    def test_protection_seule_pas_voltron(self):
        allc = [(1, c["name"], c) for c in (GREAVES, PARIAH, SPLITTER)]
        self.assertEqual(vo.voltron_pieces(allc), ["Bonesplitter"])


class OrdreDesArchetypes(unittest.TestCase):
    def test_meme_cout_trie_par_nom(self):
        # Sans le nom en clé secondaire, l'ordre suivait le hachage de l'ensemble et changeait à chaque lancement.
        noms = ["Zeta", "Alpha", "Mu", "Beta", "Omega", "Kappa", "Delta"]
        allc = [(1, n, {"name": n, "cmc": 2, "type": "Creature", "text": "lifelink"}) for n in noms]
        arch = {k: ns for k, _n, ns in vo.detect_archetypes(allc, [], {})}
        self.assertEqual(arch["gain de vie"], sorted(noms))


class IdentiteDuDeck(unittest.TestCase):
    """Identité de la note de deck : vide autrefois quand le commandant était inconnu."""

    TERRAIN = {"type": "Land", "identity": "R"}
    SORT = {"type": "Instant", "identity": "UG"}

    def test_celle_du_commandant(self):
        self.assertEqual(vo.deck_identity([{"type": "Creature", "identity": "WB"}], [self.SORT]), "WB")

    def test_commandant_inconnu_deduite_des_non_terrains(self):
        self.assertEqual(vo.deck_identity([], [self.TERRAIN, None, self.SORT]), "UG")

    def test_incolore(self):
        self.assertEqual(vo.deck_identity([{"type": "Artifact", "identity": ""}], []), "C")

    def test_commandant_note_dans_commandants_json(self):
        vrai = cf.COMMANDERS_FILE
        with tempfile.TemporaryDirectory() as d:
            cf.COMMANDERS_FILE = Path(d) / "commandants.json"
            cf.COMMANDERS_FILE.write_text(json.dumps({"Deck_Sans_Rapport": ["Krav, the Unredeemed", "", ""]}))
            try:
                nom, carte = cv.deck_commander("Deck_Sans_Rapport", None, None, CARTES, find)
            finally:
                cf.COMMANDERS_FILE = vrai
        self.assertEqual((nom, carte), (["Krav, the Unredeemed"], [CARTES["krav, the unredeemed"]]))

    def test_partenaires_notes_dans_commandants_json(self):
        vrai = cf.COMMANDERS_FILE
        with tempfile.TemporaryDirectory() as d:
            cf.COMMANDERS_FILE = Path(d) / "commandants.json"
            cf.COMMANDERS_FILE.write_text(json.dumps({"P": [["Krav, the Unredeemed", "", ""], ["Inconnu", "", ""]]}))
            try:
                noms, cartes = cv.deck_commander("P", None, None, CARTES, find)
            finally:
                cf.COMMANDERS_FILE = vrai
        self.assertEqual((noms, cartes), (["Krav, the Unredeemed", "Inconnu"], [CARTES["krav, the unredeemed"]]))
        self.assertEqual(
            cv.deck_commander("P", "krav, the unredeemed ; regna's sanction", None, CARTES, find)[0],
            ["krav, the unredeemed", "regna's sanction"],
        )


class RapportManabaseJson(unittest.TestCase):
    """La note de rapport et le commandant viennent de rapports/<deck>.manabase.json, plus du texte."""

    def data(self, **k):
        return {
            "version": 1,
            "commandant": "Krav, the Unredeemed",
            "options": {},
            "empreinte": "x",
            "rapport": rapport(**k),
        }

    def test_note_depuis_les_donnees(self):
        note = vn.synth_manabase(
            self.data(
                echanges={
                    "score_avant": 0.8,
                    "score_apres": 0.85,
                    "multicolores": [0, 1],
                    "familles": [],
                    "fetch_pv": None,
                    "retraits": [{"nom": "Plains", "qte": 1}],
                    "ajouts": [{"nom": "Mistveil Plains", "qte": 1, "desc": "dual"}],
                }
            )
        )
        for attendu in (
            "commandant : Krav, the Unredeemed",
            "80.0% → 85.0%",
            "- **−1** Plains",
            "- **+1** Mistveil Plains _dual_",
            "| Blanc | 0 | 0 | 12.0 | | aucun symbole, sources inutiles ? |",
            "- **+1** Mind Stone (MV 2, caillou)",
            "7 terrains jamais proposés.",
            "cailloux / créatures de mana : 2, médaillons ×1 (Pearl Medallion)",
        ):
            self.assertIn(attendu, note)

    def test_version_inconnue_arrete(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "Deck.manabase.json"
            f.write_text(json.dumps({"version": 2}), encoding="utf-8")
            with self.assertRaises(SystemExit):
                cv.load_manabase_json(f)

    def test_commandant_lu_dans_le_json(self):
        avant = Path.cwd()
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "rapports").mkdir()
            (Path(d) / "rapports" / "Deck_Json_Seul.manabase.json").write_text(
                json.dumps(self.data()), encoding="utf-8"
            )
            os.chdir(d)
            try:
                with mock.patch.object(cv, "RAPPORTS_DIRS", (Path("rapports"),)):  # rapports/ du dossier courant
                    nom, carte = cv.deck_commander("Deck_Json_Seul", None, None, CARTES, find)
            finally:
                os.chdir(avant)
        self.assertEqual((nom, carte), (["Krav, the Unredeemed"], [CARTES["krav, the unredeemed"]]))


class ListeDuDeck(unittest.TestCase):
    def test_lien_vers_la_note_au_nom_scryfall(self):
        # « Fangorn Forest » (nom de la decklist) : la note est celle de Yavimaya ; un lien vers une note
        # absente créait une note vide au clic (Cheerful Osteomancer / Raise Dead contre // Raise Dead)
        self.assertEqual(vn.card_link("Fangorn Forest", find), "[[Cartes/Yavimaya, Cradle of Growth|Fangorn Forest]]")
        self.assertEqual(vn.card_link("Carte Inconnue", find), "Carte Inconnue")
        self.assertEqual(vn.card_link("Fangorn Forest", None), "Fangorn Forest")  # sans --cartes : pas de note

    def test_sections_de_la_note_de_deck_sont_des_types_connus(self):
        # un TYPE_ORDER redéfini en paires (nom, libellé) vidait la liste des notes de deck
        self.assertTrue(all(t in vn.TYPE_FR and (t == "Commandant" or t in vn.TYPE_TAG) for t in vn.TYPE_ORDER))


class ImporteurTTS(unittest.TestCase):
    """Format vérifié par import réel (tests/tts/FORMAT.md, test 5) : « 1 Storm Crow (9ED) 100 », en-têtes Arena
    Commander / Deck / Sideboard séparés par une ligne vide, « A // B » pour une carte double face."""

    def liste(self, cartes, commandant=None, side=()):
        with tempfile.TemporaryDirectory() as cfg:
            L = vn.tts_block(
                "G", [commandant] if commandant else [], cartes, find, cv.tts_urls("G", None, cfg), side=side
            )
        i = L.index("```")
        return L[i + 1 : L.index("```", i + 1)]

    def test_format_arena_sans_commandant(self):
        self.assertEqual(self.liste([(1, "Sol Ring", "CMM", "400")]), ["1 Sol Ring (CMM) 400"])

    def test_double_face_avec_deux_barres(self):
        self.assertEqual(
            self.liste([(1, "Blazing Firesinger / Seething Song", "SOS", "109")]),
            ["1 Blazing Firesinger // Seething Song (SOS) 109"],
        )

    def test_commandant_absent_de_la_liste(self):
        self.assertEqual(
            self.liste([(1, "Sol Ring", None, None)], "Kenrith, the Returned King"),
            ["Commander", "1 Kenrith, the Returned King", "", "Deck", "1 Sol Ring"],
        )

    def test_commandant_de_la_liste_sorti_du_deck_avec_son_impression(self):
        cartes = [(1, "Llanowar Elves", "M19", "314"), (1, "Kenrith, the Returned King", "PLST", "ELD-303")]
        self.assertEqual(
            self.liste(cartes, "kenrith, the returned king"),
            ["Commander", "1 Kenrith, the Returned King (PLST) ELD-303", "", "Deck", "1 Llanowar Elves (M19) 314"],
        )

    def test_sideboard(self):
        self.assertEqual(
            self.liste(
                [(1, "Sol Ring", None, None)],
                "Kenrith, the Returned King",
                side=[(1, "Krav, the Unredeemed", "BBD", "4")],
            ),
            [
                "Commander",
                "1 Kenrith, the Returned King",
                "",
                "Deck",
                "1 Sol Ring",
                "",
                "Sideboard",
                "1 Krav, the Unredeemed (BBD) 4",
            ],
        )

    def test_deux_partenaires_hors_de_la_liste(self):
        table = {"G": [["Krav, the Unredeemed", "BBD", "4"], ["Regna, the Redeemer", "BBD", "3"]]}

        with tempfile.TemporaryDirectory() as cfg:
            L = vn.tts_block(
                "G",
                ["Krav, the Unredeemed", "Regna, the Redeemer"],
                [(1, "Sol Ring", None, None)],
                find,
                cv.tts_urls("G", None, cfg),
                stem="G",
                table=table,
            )
        i = L.index("```")
        self.assertEqual(
            L[i + 1 : L.index("```", i + 1)],
            ["Commander", "1 Krav, the Unredeemed (BBD) 4", "1 Regna, the Redeemer (BBD) 3", "", "Deck", "1 Sol Ring"],
        )

    def test_impression_du_commandant_choisie_par_la_chaine(self):
        table = {"K": [["Kenrith, the Returned King", "ELD", "303"]]}
        self.assertEqual(
            vo.commander_entry("K", "kenrith, the returned king", table),
            (1, "Kenrith, the Returned King", "ELD", "303"),
        )
        self.assertEqual(vo.commander_entry("K", "Karador", table), (1, "Karador", None, None))  # autre commandant
        self.assertEqual(vo.commander_entry("X", "Karador", table), (1, "Karador", None, None))  # deck absent

    def test_deck_trie_par_type(self):
        types = {
            "a": "Artifact Land",
            "b": "Sorcery // Land",
            "c": "Artifact Creature — Golem",
            "d": "Instant",
            "e": "Legendary Planeswalker — Ajani",
            "f": "Enchantment",
            "g": "Artifact",
        }
        cartes = {n: {"name": n, "type": t} for n, t in types.items()}
        with __import__("tempfile").TemporaryDirectory() as cfg:
            L = vn.tts_block("G", [], [(1, n, None, None) for n in "abcdefg"], cartes.get, cv.tts_urls("G", None, cfg))
        i = L.index("```")
        self.assertEqual(L[i + 1 : L.index("```", i + 1)], [f"1 {n}" for n in "ecgfdba"])


class JetonsDuDeck(unittest.TestCase):
    """Impression des jetons : set de jetons d'un set du deck (le plus utilisé), sinon celle liée par Scryfall."""

    LINKS = {
        ("snc", "1"): [("tresor", "tsnc", "17")],
        ("cmm", "5"): [("tresor", "tcmm", "40")],
        ("ltc", "3"): [("anneau", "tltr", "H13")],
        ("m19", "2"): [("ours", "tm19", "8")],
    }
    PRINTS = {
        "tresor": {"name": "Treasure", "prints": [("tsnc", "17"), ("tcmm", "40"), ("tkhm", "19")]},
        "anneau": {"name": "The Ring // The Ring Tempts You", "prints": [("tltr", "H13")]},
        "ours": {"name": "Bear", "prints": [("tm19", "8")]},
    }
    CARTES = {"maker": {"name": "Maker", "prints": [{"set": "m19", "num": "2"}]}}

    def jetons(self, entries):
        return vo.deck_tokens(entries, lambda n: self.CARTES.get(n.lower()), self.LINKS, self.PRINTS)

    def test_set_du_deck_prefere(self):
        self.assertEqual(
            self.jetons([(1, "A", "SNC", "1"), (1, "B", "KHM", "7"), (1, "C", "KHM", "8")]), ["1 Treasure (TKHM) 19"]
        )

    def test_un_seul_exemplaire_par_jeton(self):
        self.assertEqual(self.jetons([(1, "A", "SNC", "1"), (1, "B", "CMM", "5")]), ["1 Treasure (TSNC) 17"])

    def test_sinon_impression_liee_par_scryfall(self):
        self.assertEqual(self.jetons([(1, "G", "LTC", "3")]), ["1 The Ring // The Ring Tempts You (TLTR) H13"])

    def test_carte_sans_set_premiere_impression_connue(self):
        self.assertEqual(self.jetons([(1, "Maker", None, None)]), ["1 Bear (TM19) 8"])

    def test_jeton_force_prime(self):
        self.assertEqual(
            vo.deck_tokens(
                [(1, "A", "SNC", "1")],
                lambda n: None,
                self.LINKS,
                self.PRINTS,
                forced={"tresor": ["tkhm", "19", "Treasure"]},
            ),
            ["1 Treasure (TKHM) 19"],
        )

    def test_reglages_esthetiques_avant_le_set_du_deck(self):
        prints = {
            "tresor": dict(
                self.PRINTS["tresor"],
                look={("tsnc", "17"): {"set": "tsnc", "border_color": "borderless"}, ("tkhm", "19"): {"set": "tkhm"}},
            )
        }
        regles = es.Regles(es.normalise({"cartes": {"bordure": {"ecarter": ["borderless"]}}}))
        entries = [(1, "A", "SNC", "1")]
        self.assertEqual(vo.deck_tokens(entries, lambda n: None, self.LINKS, prints), ["1 Treasure (TSNC) 17"])
        self.assertEqual(
            vo.deck_tokens(entries, lambda n: None, self.LINKS, prints, regles=regles), ["1 Treasure (TCMM) 40"]
        )

    def test_carte_sans_jeton_ou_inconnue(self):
        self.assertEqual(self.jetons([(1, "Sol Ring", "CMM", "400"), (1, "Zzz", None, None)]), [])

    def test_jetons_dans_le_bloc_sideboard_apres_un_commentaire(self):
        with tempfile.TemporaryDirectory() as cfg:
            L = vn.tts_block(
                "G", [], [(1, "Sol Ring", None, None)], find, cv.tts_urls("G", None, cfg), tokens=["1 Bear (TM19) 8"]
            )
        self.assertEqual(
            L[L.index("```") + 1 : L.index("```", L.index("```") + 1)],
            ["1 Sol Ring", "", "Sideboard", "// Jetons", "1 Bear (TM19) 8"],
        )


if __name__ == "__main__":
    unittest.main()


class DocumentationDuCode(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.tmp / "alpha.py").write_text(
            '"""alpha.py — lit les [[wiki]] des decks."""\nimport json\n'
            'def f():\n    """Fait f.\n    Suite."""\n    import beta\n'
        )
        (self.tmp / "beta.py").write_text("class B: pass\n")
        (self.tmp / "test_a.py").write_text("import alpha\n")
        self.notes = cv.code_notes([self.tmp / "alpha.py", self.tmp / "beta.py"], [self.tmp / "test_a.py"])

    def test_liens_seulement_entre_modules_du_projet(self):
        a = self.notes["alpha"]
        self.assertIn("- [[Projet/Code/beta|beta]]", a)  # import local, dans une fonction
        self.assertNotIn("Code/json", a)  # bibliothèque standard : pas de note
        self.assertIn("```text\nalpha.py — lit les [[wiki]] des decks.\n```", a)  # bloc : pas de lien vers « wiki »
        self.assertIn("## Fonctions\n\n### f\n\n```python\ndef f()\n```\n", a)
        self.assertIn("```text\nFait f.\nSuite.\n```", a)  # docstring complète, plus seulement sa 1re ligne
        self.assertIn("- `tests/test_a.py`", a)
        self.assertNotIn("## Tests", self.notes["beta"])

    def test_index(self):
        self.assertIn("| [[Projet/Code/alpha\\|alpha]] | lit les [[wiki]] des decks. |", self.notes["Index du code"])

    def test_couleurs_du_graphe_gardent_les_reglages(self):
        g = self.tmp / ".obsidian" / "graph.json"
        g.parent.mkdir()
        g.write_text(
            json.dumps(
                {
                    "showTags": True,
                    "colorGroups": [
                        {"query": "path:Notes", "color": {"a": 1, "rgb": 1}},
                        {"query": "tag:#code", "color": {"a": 1, "rgb": 2}},
                        {"query": "tag:#mtg", "color": {"a": 1, "rgb": 3}},
                    ],
                }
            )
        )
        cv.write_graph_colors(self.tmp)
        cv.write_graph_colors(self.tmp)
        cfg = json.loads(g.read_text())
        self.assertTrue(cfg["showTags"])
        q = [x["query"] for x in cfg["colorGroups"]]
        # nos groupes d'abord, ceux de l'utilisateur gardés
        self.assertEqual((q[0], q[-1]), ("tag:#code", "path:Notes"))
        self.assertIn("tag:#land", q)
        self.assertNotIn("tag:#mtg", q)

    def test_s_ouvre_sur_le_graphe_en_gardant_les_panneaux(self):
        w = self.tmp / ".obsidian" / "workspace.json"
        w.parent.mkdir()
        w.write_text(json.dumps({"left": {"id": "x"}, "main": {"id": "y", "children": []}, "active": "z"}))
        cv.write_graph_startup(self.tmp)
        cfg = json.loads(w.read_text())
        self.assertEqual(cfg["left"], {"id": "x"})
        leaf = cfg["main"]["children"][0]["children"][0]
        self.assertEqual((leaf["state"]["type"], leaf["id"]), ("graph", cfg["active"]))

    def test_types_de_creature_en_tags(self):
        self.assertEqual(vo.creature_tags({"type": "Artifact Creature — Merfolk Wizard"}), ["merfolk", "wizard"])
        self.assertEqual(vo.creature_tags({"type": "Kindred Instant — Goblin"}), ["goblin"])
        self.assertEqual(vo.creature_tags({"type": "Legendary Creature — Time Lord Doctor"}), ["time-lord", "doctor"])
        self.assertEqual(vo.creature_tags({"type": "Basic Land — Forest"}), [])
        self.assertEqual(
            vo.creature_tags({"type": "Creature — Shapeshifter Elf Goblin", "printed_type": "Creature — Shapeshifter"}),
            ["shapeshifter"],
        )
        self.assertEqual(vo.creature_tags({"type": "Instant // Creature — Elf"}), [])  # face avant seule

    def test_une_note_par_type_de_creature(self):
        cartes = {
            "Forest": {"type": "Basic Land — Forest"},
            "Elf": {"type": "Creature — Elf Druid"},
            "Doc": {"type": "Legendary Creature — Time Lord Doctor"},
            "Bear": {"type": "Creature — Elf"},
        }
        cv.write_creature_type_notes(
            self.tmp, {"Forest": {"A"}, "Elf": {"A"}, "Doc": {"B"}, "Bear": {"B"}}, cartes.get, with_cards=True
        )
        self.assertEqual(
            sorted(p.name for p in (self.tmp / "Types-creatures").iterdir()),
            ["Doctor.md", "Druid.md", "Elf.md", "Time Lord.md"],
        )
        t = (self.tmp / "Types-creatures" / "Elf.md").read_text()
        self.assertIn("tags: [creature-type]", t)
        self.assertIn("- [[Decks/A|A]] (1)", t)
        self.assertIn("- [[Cartes/Bear|Bear]]", t)
        self.assertEqual(vo.creature_types({"type": "Legendary Creature — Time Lord Doctor"}), ["Time Lord", "Doctor"])
        self.assertEqual(
            vo.creature_types({"type": "Creature — Human Time Lord Rogue // Instant"}), ["Human", "Time Lord", "Rogue"]
        )

    def test_une_note_par_type(self):
        cartes = {
            "Forest": {"type": "Basic Land — Forest"},
            "Elf": {"type": "Creature — Elf"},
            "Bear": {"type": "Artifact Creature — Bear"},
        }
        cv.write_type_notes(self.tmp, {"Forest": {"A"}, "Elf": {"A", "B"}, "Bear": {"B"}}, cartes.get, with_cards=True)
        self.assertEqual(sorted(p.name for p in (self.tmp / "Types").iterdir()), ["Créatures.md", "Terrains.md"])
        t = (self.tmp / "Types" / "Créatures.md").read_text()
        self.assertIn("tags: [type, creature]", t)
        self.assertIn("- [[Decks/B|B]] (2)", t)
        self.assertIn("- [[Cartes/Bear|Bear]]", t)


class ImpressionsJouees(unittest.TestCase):
    """Notes de carte : impression jouée par deck, illustrations face par face sans doublon."""

    PINDEX = {
        ("m21", "1"): ("Core Set 2021", "2020-07-03", "s1", [["ill-a", "https://img/a.jpg"]]),
        ("2xm", "9"): ("Double Masters", "2020-08-07", "s9", [["ill-a", "https://img/a2.jpg"]]),
        ("mid", "5"): (
            "Midnight Hunt",
            "2021-09-24",
            "s5",
            [["ill-r", "https://img/r.jpg"], ["ill-v", "https://img/v.jpg"]],
        ),
    }

    def test_deck_prints_lit_set_et_numero_sideboard_compris(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / "A.txt").write_text("1 Bear (M21) 1\n1 Sans Set\n\nSIDEBOARD:\n1 Wolf (MID) 5\n")
        find = {"Bear": {"name": "Bear"}, "Sans Set": {"name": "Sans Set"}, "Wolf": {"name": "Wolf"}}.get
        self.assertEqual(
            cv.deck_prints([d / "A.txt"], find), {"Bear": {"A": ("m21", "1")}, "Wolf": {"A": ("mid", "5")}}
        )

    def test_illustration_partagee_affichee_une_fois_plus_jouee_d_abord(self):
        arts = vo.print_arts({"A": ("2xm", "9"), "B": ("m21", "1"), "C": ("2xm", "9")}, self.PINDEX)
        self.assertEqual(arts, ["![|300](https://img/a2.jpg)"])  # même illustration_id : une seule image

    def test_deux_faces_deux_illustrations(self):
        self.assertEqual(
            vo.print_arts({"A": ("mid", "5")}, self.PINDEX),
            ["![|300](https://img/r.jpg)", "![|300](https://img/v.jpg)"],
        )

    def test_impression_absente_de_l_index(self):
        self.assertEqual(vo.print_arts({"A": ("zzz", "1")}, self.PINDEX), [])
        self.assertEqual(vn.print_label(("zzz", "1"), self.PINDEX), "[ZZZ #1](https://scryfall.com/card/zzz/1)")
        self.assertEqual(
            vn.print_label(("m21", "1"), self.PINDEX), "[Core Set 2021 (M21 #1)](https://scryfall.com/card/m21/1)"
        )

    def test_index_des_impressions_une_illustration_par_face(self):
        f = Path(tempfile.mkdtemp()) / "bulk.jsonl.gz"
        self.addCleanup(shutil.rmtree, f.parent, True)
        carte = {
            "set": "MID",
            "collector_number": "5",
            "set_name": "Midnight Hunt",
            "released_at": "2021",
            "layout": "transform",
            "lang": "en",
            "card_faces": [
                {"illustration_id": "r", "image_uris": {"small": "s-r", "art_crop": "a-r"}},
                {"illustration_id": "v", "image_uris": {"small": "s-v", "art_crop": "a-v"}},
            ],
        }
        simple = {
            "set": "m21",
            "collector_number": "1",
            "set_name": "M21",
            "released_at": "2020",
            "layout": "normal",
            "illustration_id": "b",
            "image_uris": {"small": "s-b", "art_crop": "a-b"},
        }
        with gzip.open(f, "wt", encoding="utf-8") as g:
            g.write("[\n" + json.dumps(carte) + ",\n" + json.dumps(simple) + "\n]\n")
        idx = sb.build_prints(donnees.bulk_cards(f))
        self.assertEqual(idx[("mid", "5")], ("Midnight Hunt", "2021", "s-r", [["r", "a-r"], ["v", "a-v"]]))
        self.assertEqual(idx[("m21", "1")][3], [["b", "a-b"]])


class CommentairesDansLaNoteDeCarte(unittest.TestCase):
    CARTE = {"name": "Spore Frog", "type": "Creature — Frog", "cmc": 1, "cost": "{G}", "text": "", "custom": True}

    def note(self, commentaires):
        return vn.card_note(self.CARTE, {"karador"}, (), set(), {}, {}, commentaires=commentaires)

    def test_un_titre_par_deck(self):
        self.assertIn(
            "## Commentaires\n\n### [[Decks/karador|karador]]\n\n- Combo\n- Brouillard\n\n### [[Decks/ayula|ayula]]",
            self.note({"karador": ["Combo", "Brouillard"], "ayula": ["Rapide"]}),
        )

    def test_sans_commentaire_note_inchangee(self):
        self.assertEqual(self.note({}), self.note(None))
        self.assertNotIn("## Commentaires", self.note({}))


class LiensCodeCartes(unittest.TestCase):
    """Commentaires « # [[Cartes/<note>]] : raison » du code, recopiés dans les notes Code et Cartes."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.tmp / "mod.py").write_text(
            '"""Module."""\nX = "[[Cartes/Pas un commentaire]]"\n'
            "# [[Cartes/Bojuka Bog]] ; [[Cartes/Urborg, Tomb of Yawgmoth]] : imposés\n"
            "Y = 1  # [[Cartes/Bojuka Bog|Barrow-Downs]]\n"
        )

    def test_lus_dans_les_commentaires_seulement(self):
        self.assertEqual(
            cv.card_refs([self.tmp / "mod.py"]),
            {"mod": [(3, "Bojuka Bog", "imposés"), (3, "Urborg, Tomb of Yawgmoth", "imposés"), (4, "Bojuka Bog", "")]},
        )

    def test_note_de_code_un_titre_par_carte(self):
        n = cv.code_notes([self.tmp / "mod.py"])["mod"]
        self.assertIn(
            "## Cartes particulières\n\n### Bojuka Bog\n\n[[Cartes/Bojuka Bog|Bojuka Bog]]\n\n"
            "- ligne 3 : imposés\n- ligne 4\n",
            n,
        )
        self.assertIn("### Urborg, Tomb of Yawgmoth", n)

    def test_lien_qui_ne_mene_a_aucune_note_arrete(self):
        cartes = {"bojuka bog": {"name": "Bojuka Bog"}, "a // b": {"name": "A // B"}}
        find = lambda n: cartes.get(n.lower())
        self.assertEqual(vo.resolve_card_refs({"A -- B": [("m", 1, "")]}, find), {"A -- B": "A // B"})
        for n in ("Inconnue", "bojuka bog"):  # nom absent ; casse différente du nom de la note
            with self.assertRaisesRegex(EntreeInvalideError, r"Lien \[\[Cartes/"):
                vo.resolve_card_refs({n: [("m", 1, "")]}, find)


class LiensDesSousDossiers(unittest.TestCase):
    def test_lien_dans_un_controleur_relie_a_la_carte(self):
        # avant : code_files ne lisait que src/*.py, un lien écrit dans un contrôleur n'était relié à rien

        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        tmp = Path(d.name)
        (tmp / "src" / "controleurs").mkdir(parents=True)
        (tmp / "src" / "controleurs" / "__init__.py").write_text("")
        (tmp / "src" / "controleurs" / "vault.py").write_text('"""C."""\n# [[Cartes/Bojuka Bog]] : imposé\n')
        (tmp / "src" / "vault.py").write_text('"""M."""\nfrom controleurs import vault\n')
        (tmp / "lanceur.py").write_text('"""L."""\n')
        with mock.patch.object(cv, "ROOT", tmp):
            fichiers = cv.code_files()
            self.assertEqual(
                vo.refs_by_card(cv.card_refs(fichiers)), {"Bojuka Bog": [("controleurs.vault", 2, "imposé")]}
            )
            notes = cv.code_notes(fichiers)
        self.assertEqual(sorted(notes), ["Index du code", "controleurs.vault", "lanceur", "vault"])
        self.assertIn("### Bojuka Bog", notes["controleurs.vault"])
        self.assertIn("[[Projet/Code/controleurs.vault|controleurs.vault]]", notes["vault"])


class LiensDuCodeValides(unittest.TestCase):
    def test_chaque_lien_du_code_mene_a_une_carte(self):
        oracle, _alias = index_reel()
        by = vo.refs_by_card(cv.card_refs(cv.code_files()))
        self.assertTrue(by)
        vo.resolve_card_refs(by, lambda n: oracle.get(n.lower()))


# Extrait au format des Comprehensive Rules (fichier TXT de Wizards) : sommaire, règles, glossaire.
CR = """Magic: The Gathering Comprehensive Rules

These rules are effective as of November 6, 2026.

Contents
702. Keyword Abilities
Glossary
Credits

207.2c An ability word appears in italics at the beginning of some abilities. Ability words have no special rules meaning. The ability words are adamant, landfall, and will of the council.

702. Keyword Abilities

702.9. Flying

702.9a Flying is an evasion ability.

Example: A creature with flying.

702.10. Haste

702.10a Haste is a static ability.

703. Turn-Based Actions

703.1. Rule.

Glossary

Flying
Keyword ability. See rule 702.9.

Multikicker
Multikicker is a variant of the kicker keyword ability.

Credits
"""


class ReglesMotsCles(unittest.TestCase):
    def test_regle_complete_jusqu_a_la_suivante(self):
        self.assertEqual(
            vo.keyword_rule(CR, "flying"), ["702.9a Flying is an evasion ability.", "Example: A creature with flying."]
        )

    def test_derniere_regle_de_la_section(self):
        self.assertEqual(vo.keyword_rule(CR, "Haste"), ["702.10a Haste is a static ability."])

    def test_glossaire_sinon(self):
        self.assertEqual(
            vo.keyword_rule(CR, "Multikicker"), ["Multikicker is a variant of the kicker keyword ability."]
        )

    def test_mot_de_capacite(self):
        r = vo.keyword_rule(CR, "Landfall")
        self.assertEqual(
            r[0],
            "207.2c An ability word appears in italics at the beginning of some abilities. "
            "Ability words have no special rules meaning.",
        )

    def test_absent(self):
        self.assertIsNone(vo.keyword_rule(CR, "Treasure"))

    def test_note_de_mot_cle_sans_lien_wiki(self):
        with tempfile.TemporaryDirectory() as d:
            cv.write_keyword_notes(Path(d), {"Flying": ["Bird"]}, {"Flying": ["A"]}, with_cards=False, cr=CR)
            t = (Path(d) / "Mots-cles" / "Flying.md").read_text()
        self.assertNotIn("mtg.wiki", t)
        self.assertIn("## Règle\n\n702.9a Flying is an evasion ability.\n\nExample: A creature with flying.\n", t)


class RapportImpressionsJson(unittest.TestCase):
    """Section « Impressions (sets) » de la note de rapport : lue dans rapports/<deck>.homogeneisation.json."""

    def test_note_depuis_les_donnees(self):
        r = {
            "changes": 2,
            "optimales": 1,
            "introuvables": 0,
            "couvertes": 3,
            "cartes": 3,
            "sets": {
                "preferes": [["sos", 1]],
                "nb_preferes": 1,
                "autorises": [["cmm", 1], ["ltc", 1]],
                "bannis": [["ths", 1]],
            },
            "lignes": [
                {"etat": "change", "carte": "A", "avant": ["X", "1"], "apres": ["THS", "68"], "banni": True},
                {"etat": "change_meme_set", "carte": "B", "avant": ["THS", "1"], "apres": ["THS", "2"], "banni": True},
                {"etat": "change", "carte": "C", "avant": ["X", "1"], "apres": ["CMM", "4"], "banni": False},
            ],
        }
        # comme l'ancienne lecture du texte : [CHANGÉ] seulement, pas « même set »
        attendu = [
            "- 2 changements, 1 déjà optimales, 0 introuvables",
            "- Total : 1 préféré(s) + 2 autre(s) autorisé(s) + 1 banni(s)/repli, 3/3 cartes couvertes.",
            "- Sets préférés : SOS (1 carte(s))",
            "- Sets autorisés retenus (2) : CMM, LTC",
            "- Dernier recours (bannis/repli) : THS (seule option pour 1 carte(s))",
            "",
            "### Cartes imprimées dans un set banni (aucune alternative)",
            "",
            "- A → (THS) 68",
        ]
        self.assertEqual(vn.synth_sets({"version": 1, "rapport": r}), "\n".join(attendu) + "\n")

    def test_version_inconnue_arrete(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "Deck.homogeneisation.json"
            f.write_text(json.dumps({"version": 2}), encoding="utf-8")
            with self.assertRaises(SystemExit):
                cv.load_report_json(f, vo.HOMOGENEISATION_JSON_VERSION, "relancer l'homogénéisation")


class ResetPrudent(unittest.TestCase):
    def test_sans_deck_le_vault_reste_intact(self):
        # avant : --reset supprimait Decks/, Cartes/... puis s'arrêtait faute de deck, et le vault restait vide

        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        tmp = Path(d.name)
        (tmp / "vault" / "Decks").mkdir(parents=True)
        (tmp / "vault" / "Decks" / "X.md").write_text("note")
        (tmp / "vide").mkdir()
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cv.main(["--reset", "--oui", "--vault", str(tmp / "vault"), "--scan", str(tmp / "vide")])
        self.assertTrue((tmp / "vault" / "Decks" / "X.md").exists())


class EcrituresSuresDuVault(unittest.TestCase):
    def test_interruption_laisse_moxfield_intact(self):
        # avant : write_text tronquait config/moxfield.json si l'écriture était coupée (Ctrl+C, disque plein)

        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        p = Path(d.name) / "moxfield.json"
        p.write_text('{"A": "https://moxfield.com/decks/a"}\n', encoding="utf-8")
        with (
            mock.patch.object(Path, "replace", side_effect=KeyboardInterrupt),
            self.assertRaises(KeyboardInterrupt),
        ):
            cv.moxfield_links(d.name, "B", "https://moxfield.com/decks/b")
        self.assertEqual(p.read_text(encoding="utf-8"), '{"A": "https://moxfield.com/decks/a"}\n')
        self.assertEqual(sorted(x.name for x in Path(d.name).iterdir()), ["moxfield.json"])
        self.assertEqual(
            cv.moxfield_links(d.name, "B", "https://moxfield.com/decks/b/"),
            {"A": "https://moxfield.com/decks/a", "B": "https://moxfield.com/decks/b"},
        )


class HistoriqueDuVault(unittest.TestCase):
    """Historiques : absents, on fait sans ; présents mais cassés, arrêt avec le chemin (avant : les lignes
    illisibles étaient sautées sans le dire)."""

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.tmp = Path(d.name)
        for patch in (
            mock.patch.object(cv, "ROOT", self.tmp),  # config/ cherché aussi dans le dossier courant
            mock.patch.object(cv, "VAULT_DIR", self.tmp / "vault"),
            mock.patch("pathlib.Path.home", return_value=self.tmp),
        ):
            patch.start()
            self.addCleanup(patch.stop)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.tmp)
        self.deck = self.tmp / "decklist" / "D.txt"

    def ecrire(self, rel, texte):
        p = self.tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(texte, encoding="utf-8")
        return p

    def test_tout_absent_historique_vide(self):
        self.assertEqual(cv.load_history(self.deck), [])

    def test_historique_lu(self):
        self.ecrire(
            "vault/.historique.jsonl",
            '{"date": "1", "cmd": ["chaine", "D.txt"]}\n{"date": "2", "cmd": ["chaine", "Autre.txt"]}\n',
        )
        self.assertEqual(cv.load_history(self.deck), [{"date": "1", "cmd": ["chaine", "D.txt"]}])

    def test_historique_casse_arrete(self):
        p = self.ecrire("vault/.historique.jsonl", '{"date": "1", "cmd": ["chaine", "D.txt"]}\n{coupé\n')
        with self.assertRaises(SystemExit) as e:
            cv.load_history(self.deck)
        self.assertIn(f"{p}, ligne 2 illisible", str(e.exception.code))

    def test_memoire_de_l_ancien_menu_plus_lue(self):
        # la fiche (config/decks.json) la remplace ; lue, elle redonnait d'anciennes options au deck
        self.ecrire("config/lanceur.json", '{"memo_decks": {"D.txt": {"manabase.py": "--landfall"}}}')
        self.assertEqual(cv.load_history(self.deck), [])
