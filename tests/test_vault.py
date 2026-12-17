"""Vault Obsidian : lecture des decklists, noms de fichiers, et liste des decks de chaque carte
et de chaque mot-clé calculée sur TOUTES les decklists (fixtures/vault_deck_a.txt, vault_deck_b.txt)."""
import unittest

from aide import FIXTURES
import scryfall_bulk as sb
import vault_obsidian as vo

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


class Lecture(unittest.TestCase):
    def test_meme_lecteur_que_les_autres_scripts(self):
        self.assertIs(vo.LINE_RE, sb.LINE_RE)

    def test_deux_marqueurs(self):
        noms = [n for _q, n, _s, _nm in vo.parse_deck(A)]
        self.assertIn("Sol Ring", noms)
        self.assertEqual(vo.parse_deck(A)[0], (1, "Sol Ring", "CMM", "400"))

    def test_commentaires_et_entetes_ignores(self):
        noms = [n for _q, n, _s, _nm in vo.parse_deck(A)]
        self.assertNotIn("COMMANDER:", noms)
        self.assertFalse([n for n in noms if n.startswith("//")])

    def test_sans_set(self):
        self.assertEqual(vo.parse_deck(B)[0], (1, "Sol Ring", None, None))


class NomsDeFichiers(unittest.TestCase):
    def test_caracteres_interdits_remplaces(self):
        self.assertEqual(vo.safe("Fire // Ice"), "Fire -- Ice")
        self.assertEqual(vo.safe('A:B*C?"D<E>F|G#H^I[J]'), "A-B-C--D-E-F-G-H-I-J-")

    def test_nom_normal_inchange(self):
        self.assertEqual(vo.safe("Yavimaya, Cradle of Growth"), "Yavimaya, Cradle of Growth")


class AppartenanceAuxDecks(unittest.TestCase):
    def setUp(self):
        self.cartes, self.kw_cartes, self.kw_decks, self.side = vo.deck_membership([A, B, SB], find, ["Flying"])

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
        self.assertEqual(vo.deck_membership([SB, B, A], find, ["Flying"]), (self.cartes, self.kw_cartes,
                                                                           self.kw_decks, self.side))

    def test_aucun_deck(self):
        self.assertEqual(vo.deck_membership([], find, ["Flying"]), ({}, {}, {}, {}))

    def test_sideboard_a_part(self):
        self.assertEqual(self.side, {"Krav, the Unredeemed": {"moxfield_sideboard"},
                                     "Regna's Sanction": {"moxfield_sideboard"}})
        self.assertNotIn("Krav, the Unredeemed", self.cartes)

    def test_carte_du_deck_et_du_sideboard_comptee_dans_le_deck(self):
        self.assertNotIn("Sol Ring", self.side)

    def test_mots_cles_du_sideboard_ignores(self):
        self.assertNotIn("moxfield_sideboard", self.kw_decks["Flying"])


def sort(name, text, type_line="Sorcery"):
    return {"name": name, "type": type_line, "cost": "", "cmc": 2, "text": text, "kw": [], "gc": False}


# textes Oracle réels
LOAM = sort("Life from the Loam", "Return up to three target land cards from your graveyard to your hand.\n"
            "Dredge 3 (If you would draw a card, you may mill three cards instead. If you do, return this card "
            "from your graveyard to your hand.)")
EPHEMERATE = sort("Ephemerate", "Exile target creature you control, then return it to the battlefield under its "
                  "owner's control.\nRebound (If you cast this spell from your hand, exile it as it resolves.)", "Instant")
SWORDS = sort("Swords to Plowshares", "Exile target creature. Its controller gains life equal to its power.", "Instant")
DIVINATION = sort("Divination", "Draw two cards.")
GREAVES = sort("Lightning Greaves", "Equipped creature has haste and shroud. (It can't be the target of spells or "
               "abilities.)\nEquip {0}", "Artifact — Equipment")
PARIAH = sort("Pariah", "Enchant creature\nAll damage that would be dealt to you is dealt to enchanted creature "
              "instead.", "Enchantment — Aura")
HIDDEN_CRUELTY = sort("Go-Shintai of Hidden Cruelty", "Deathtouch\nAt the beginning of your end step, you may pay {1}. "
                      "When you do, destroy target creature with toughness X or less, where X is the number of "
                      "Shrines you control.", "Legendary Enchantment Creature — Shrine")
SKYCOACH = sort("Skycoach Conductor // All Aboard", "Flash\nFlying, vigilance\nThis creature enters prepared.\n"
                "Exile target non-Pilot creature you control, then return that card to the battlefield under its "
                "owner's control.", "Creature — Human Pilot")
GLASSWRIGHT = sort("Goblin Glasswright // Craft with Pride", "This creature enters prepared.\nCreate a Treasure token. "
                   "(It's an artifact with \"{T}, Sacrifice this token: Add one mana of any color.\")", "Creature — Goblin")
SHREDDER = sort("Ledger Shredder", "Flying\nWhenever a player casts their second spell each turn, this creature "
                "connives. (Draw a card, then discard a card.)", "Creature — Bird Advisor")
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
        import argparse
        import tempfile
        self._args = getattr(vo, "ARGS", None)
        vo.ARGS = argparse.Namespace(cartes=False)
        self._cfg = tempfile.TemporaryDirectory()

    def tearDown(self):
        vo.ARGS = self._args
        self._cfg.cleanup()

    def bloc(self, *cartes):
        groups = {"Sorcery": [(1, c["name"], c, None, None) for c in cartes]}
        return "\n".join(vo.presentation_block("test", None, groups, {}, self._cfg.name))

    def test_carte_d_origine_non_modifiee(self):
        self.bloc(LOAM)
        self.assertIn("Dredge 3 (If you would draw a card", LOAM["text"])


class Voltron(unittest.TestCase):
    def test_protection_seule_pas_voltron(self):
        allc = [(1, c["name"], c) for c in (GREAVES, PARIAH, SPLITTER)]
        self.assertEqual(vo.voltron_pieces(allc), ["Bonesplitter"])


class IdentiteDuDeck(unittest.TestCase):
    """Identité de la note de deck : vide autrefois quand le commandant était inconnu."""
    TERRAIN = {"type": "Land", "identity": "R"}
    SORT = {"type": "Instant", "identity": "UG"}

    def test_celle_du_commandant(self):
        self.assertEqual(vo.deck_identity({"type": "Creature", "identity": "WB"}, [self.SORT]), "WB")

    def test_commandant_inconnu_deduite_des_non_terrains(self):
        self.assertEqual(vo.deck_identity(None, [self.TERRAIN, None, self.SORT]), "UG")

    def test_incolore(self):
        self.assertEqual(vo.deck_identity({"type": "Artifact", "identity": ""}, []), "C")

    def test_commandant_note_dans_commandants_json(self):
        import json, tempfile
        from pathlib import Path
        import sets_config as sc
        vrai = sc.COMMANDERS_FILE
        with tempfile.TemporaryDirectory() as d:
            sc.COMMANDERS_FILE = Path(d) / "commandants.json"
            sc.COMMANDERS_FILE.write_text(json.dumps({"Deck_Sans_Rapport": ["Krav, the Unredeemed", "", ""]}))
            try:
                nom, carte = vo.deck_commander("Deck_Sans_Rapport", None, None, CARTES, find)
            finally:
                sc.COMMANDERS_FILE = vrai
        self.assertEqual((nom, carte), ("Krav, the Unredeemed", CARTES["krav, the unredeemed"]))


class RapportManabaseJson(unittest.TestCase):
    """La note de rapport et le commandant viennent de rapports/<deck>.manabase.json, plus du texte."""

    def data(self, **k):
        from test_rapport_texte import rapport
        return {"version": 1, "commandant": "Krav, the Unredeemed", "options": {}, "empreinte": "x",
                "rapport": rapport(**k)}

    def test_note_depuis_les_donnees(self):
        note = vo.synth_manabase(self.data(echanges={
            "score_avant": 0.8, "score_apres": 0.85, "multicolores": [0, 1], "familles": [], "fetch_pv": None,
            "retraits": [{"nom": "Plains", "qte": 1}], "ajouts": [{"nom": "Mistveil Plains", "qte": 1, "desc": "dual"}]}))
        for attendu in ("commandant : Krav, the Unredeemed", "80.0% → 85.0%", "- **−1** Plains",
                        "- **+1** Mistveil Plains _dual_", "| Blanc | 0 | 0 | 12.0 | | aucun symbole, sources inutiles ? |",
                        "- **+1** Mind Stone (MV 2, caillou)", "7 terrains jamais proposés.",
                        "cailloux / créatures de mana : 2, médaillons ×1 (Pearl Medallion)"):
            self.assertIn(attendu, note)

    def test_version_inconnue_arrete(self):
        import json, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "Deck.manabase.json"
            f.write_text(json.dumps({"version": 2}), encoding="utf-8")
            with self.assertRaises(SystemExit):
                vo.load_manabase_json(f)

    def test_commandant_lu_dans_le_json(self):
        import json, os, tempfile
        from pathlib import Path
        avant = os.getcwd()
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "rapports").mkdir()
            (Path(d) / "rapports" / "Deck_Json_Seul.manabase.json").write_text(json.dumps(self.data()),
                                                                                encoding="utf-8")
            os.chdir(d)
            try:
                nom, carte = vo.deck_commander("Deck_Json_Seul", None, None, CARTES, find)
            finally:
                os.chdir(avant)
        self.assertEqual((nom, carte), ("Krav, the Unredeemed", CARTES["krav, the unredeemed"]))


class ListeDuDeck(unittest.TestCase):
    def test_lien_vers_la_note_au_nom_scryfall(self):
        # « Fangorn Forest » (nom de la decklist) : la note est celle de Yavimaya ; un lien vers une note
        # absente créait une note vide au clic (Cheerful Osteomancer / Raise Dead contre // Raise Dead)
        import argparse
        ancien = getattr(vo, "ARGS", None), vo.FIND
        vo.ARGS, vo.FIND = argparse.Namespace(cartes=True), find
        try:
            self.assertEqual(vo.card_link("Fangorn Forest"), "[[Cartes/Yavimaya, Cradle of Growth|Fangorn Forest]]")
            self.assertEqual(vo.card_link("Carte Inconnue"), "Carte Inconnue")
        finally:
            vo.ARGS, vo.FIND = ancien

    def test_sections_de_la_note_de_deck_sont_des_types_connus(self):
        # un TYPE_ORDER redéfini en paires (nom, libellé) vidait la liste des notes de deck
        self.assertTrue(all(t in vo.TYPE_FR and (t == "Commandant" or t in vo.TYPE_TAG) for t in vo.TYPE_ORDER))


class ImporteurTTS(unittest.TestCase):
    """Format vérifié par import réel (tests/tts/FORMAT.md, test 5) : « 1 Storm Crow (9ED) 100 », en-têtes Arena
    Commander / Deck / Sideboard séparés par une ligne vide, « A // B » pour une carte double face."""

    def liste(self, cartes, commandant=None, side=()):
        import tempfile
        with tempfile.TemporaryDirectory() as cfg:
            L = vo.tts_block("G", commandant, cartes, find, cfg, side=side)
        i = L.index("```")
        return L[i + 1:L.index("```", i + 1)]

    def test_format_arena_sans_commandant(self):
        self.assertEqual(self.liste([(1, "Sol Ring", "CMM", "400")]), ["1 Sol Ring (CMM) 400"])

    def test_double_face_avec_deux_barres(self):
        self.assertEqual(self.liste([(1, "Blazing Firesinger / Seething Song", "SOS", "109")]),
                         ["1 Blazing Firesinger // Seething Song (SOS) 109"])

    def test_commandant_absent_de_la_liste(self):
        self.assertEqual(self.liste([(1, "Sol Ring", None, None)], "Kenrith, the Returned King"),
                         ["Commander", "1 Kenrith, the Returned King", "", "Deck", "1 Sol Ring"])

    def test_commandant_de_la_liste_sorti_du_deck_avec_son_impression(self):
        cartes = [(1, "Llanowar Elves", "M19", "314"), (1, "Kenrith, the Returned King", "PLST", "ELD-303")]
        self.assertEqual(self.liste(cartes, "kenrith, the returned king"),
                         ["Commander", "1 Kenrith, the Returned King (PLST) ELD-303", "", "Deck",
                          "1 Llanowar Elves (M19) 314"])

    def test_sideboard(self):
        self.assertEqual(self.liste([(1, "Sol Ring", None, None)], "Kenrith, the Returned King",
                                    side=[(1, "Krav, the Unredeemed", "BBD", "4")]),
                         ["Commander", "1 Kenrith, the Returned King", "", "Deck", "1 Sol Ring", "",
                          "Sideboard", "1 Krav, the Unredeemed (BBD) 4"])

    def test_impression_du_commandant_choisie_par_la_chaine(self):
        table = {"K": ["Kenrith, the Returned King", "ELD", "303"]}
        self.assertEqual(vo.commander_entry("K", "kenrith, the returned king", table),
                         (1, "Kenrith, the Returned King", "ELD", "303"))
        self.assertEqual(vo.commander_entry("K", "Karador", table), (1, "Karador", None, None))   # autre commandant
        self.assertEqual(vo.commander_entry("X", "Karador", table), (1, "Karador", None, None))   # deck absent

    def test_deck_trie_par_type(self):
        types = {"a": "Artifact Land", "b": "Sorcery // Land", "c": "Artifact Creature — Golem", "d": "Instant",
                 "e": "Legendary Planeswalker — Ajani", "f": "Enchantment", "g": "Artifact"}
        cartes = {n: {"name": n, "type": t} for n, t in types.items()}
        with __import__("tempfile").TemporaryDirectory() as cfg:
            L = vo.tts_block("G", None, [(1, n, None, None) for n in "abcdefg"], cartes.get, cfg)
        i = L.index("```")
        self.assertEqual(L[i + 1:L.index("```", i + 1)], [f"1 {n}" for n in "ecgfdba"])


class JetonsDuDeck(unittest.TestCase):
    """Impression des jetons : set de jetons d'un set du deck (le plus utilisé), sinon celle liée par Scryfall."""
    LINKS = {("snc", "1"): [("tresor", "tsnc", "17")], ("cmm", "5"): [("tresor", "tcmm", "40")],
             ("ltc", "3"): [("anneau", "tltr", "H13")], ("m19", "2"): [("ours", "tm19", "8")]}
    PRINTS = {"tresor": {"name": "Treasure", "prints": [("tsnc", "17"), ("tcmm", "40"), ("tkhm", "19")]},
              "anneau": {"name": "The Ring // The Ring Tempts You", "prints": [("tltr", "H13")]},
              "ours": {"name": "Bear", "prints": [("tm19", "8")]}}
    CARTES = {"maker": {"name": "Maker", "prints": [{"set": "m19", "num": "2"}]}}

    def jetons(self, entries):
        return vo.deck_tokens(entries, lambda n: self.CARTES.get(n.lower()), self.LINKS, self.PRINTS)

    def test_set_du_deck_prefere(self):
        self.assertEqual(self.jetons([(1, "A", "SNC", "1"), (1, "B", "KHM", "7"), (1, "C", "KHM", "8")]),
                         ["1 Treasure (TKHM) 19"])

    def test_un_seul_exemplaire_par_jeton(self):
        self.assertEqual(self.jetons([(1, "A", "SNC", "1"), (1, "B", "CMM", "5")]), ["1 Treasure (TSNC) 17"])

    def test_sinon_impression_liee_par_scryfall(self):
        self.assertEqual(self.jetons([(1, "G", "LTC", "3")]), ["1 The Ring // The Ring Tempts You (TLTR) H13"])

    def test_carte_sans_set_premiere_impression_connue(self):
        self.assertEqual(self.jetons([(1, "Maker", None, None)]), ["1 Bear (TM19) 8"])

    def test_jeton_force_prime(self):
        self.assertEqual(vo.deck_tokens([(1, "A", "SNC", "1")], lambda n: None, self.LINKS, self.PRINTS,
                                        forced={"tresor": ["tkhm", "19", "Treasure"]}), ["1 Treasure (TKHM) 19"])

    def test_carte_sans_jeton_ou_inconnue(self):
        self.assertEqual(self.jetons([(1, "Sol Ring", "CMM", "400"), (1, "Zzz", None, None)]), [])

    def test_jetons_dans_le_bloc_sideboard_apres_un_commentaire(self):
        import tempfile
        with tempfile.TemporaryDirectory() as cfg:
            L = vo.tts_block("G", None, [(1, "Sol Ring", None, None)], find, cfg, tokens=["1 Bear (TM19) 8"])
        self.assertEqual(L[L.index("```") + 1:L.index("```", L.index("```") + 1)],
                         ["1 Sol Ring", "", "Sideboard", "// Jetons", "1 Bear (TM19) 8"])


if __name__ == "__main__":
    unittest.main()


class DocumentationDuCode(unittest.TestCase):
    def setUp(self):
        import tempfile
        from pathlib import Path
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "alpha.py").write_text('"""alpha.py — lit les [[wiki]] des decks."""\nimport json\n'
                                           'def f():\n    """Fait f.\n    Suite."""\n    import beta\n')
        (self.tmp / "beta.py").write_text("class B: pass\n")
        (self.tmp / "test_a.py").write_text("import alpha\n")
        self.notes = vo.code_notes([self.tmp / "alpha.py", self.tmp / "beta.py"], [self.tmp / "test_a.py"])

    def test_liens_seulement_entre_modules_du_projet(self):
        a = self.notes["alpha"]
        self.assertIn("- [[Code/beta|beta]]", a)                     # import local, dans une fonction
        self.assertNotIn("Code/json", a)                             # bibliothèque standard : pas de note
        self.assertIn("```text\nalpha.py — lit les [[wiki]] des decks.\n```", a)   # bloc : pas de lien vers « wiki »
        self.assertIn("- `f` (ligne 3) : Fait f.", a)
        self.assertIn("- `tests/test_a.py`", a)
        self.assertNotIn("## Tests", self.notes["beta"])

    def test_index(self):
        self.assertIn("| [[Code/alpha\\|alpha]] | lit les [[wiki]] des decks. |", self.notes["Index du code"])

    def test_couleurs_du_graphe_gardent_les_reglages(self):
        import json
        g = self.tmp / ".obsidian" / "graph.json"
        g.parent.mkdir()
        g.write_text(json.dumps({"showTags": True, "colorGroups": [{"query": "path:Notes", "color": {"a": 1, "rgb": 1}},
                                                                    {"query": "tag:#code", "color": {"a": 1, "rgb": 2}},
                                                                    {"query": "tag:#mtg", "color": {"a": 1, "rgb": 3}}]}))
        vo.write_graph_colors(self.tmp)
        vo.write_graph_colors(self.tmp)
        cfg = json.loads(g.read_text())
        self.assertTrue(cfg["showTags"])
        q = [x["query"] for x in cfg["colorGroups"]]
        self.assertEqual((q[0], q[-1]), ("tag:#code", "path:Notes"))   # nos groupes d'abord, ceux de l'utilisateur gardés
        self.assertIn("tag:#land", q)
        self.assertNotIn("tag:#mtg", q)

    def test_s_ouvre_sur_le_graphe_en_gardant_les_panneaux(self):
        import json
        w = self.tmp / ".obsidian" / "workspace.json"
        w.parent.mkdir()
        w.write_text(json.dumps({"left": {"id": "x"}, "main": {"id": "y", "children": []}, "active": "z"}))
        vo.write_graph_startup(self.tmp)
        cfg = json.loads(w.read_text())
        self.assertEqual(cfg["left"], {"id": "x"})
        leaf = cfg["main"]["children"][0]["children"][0]
        self.assertEqual((leaf["state"]["type"], leaf["id"]), ("graph", cfg["active"]))

    def test_types_de_creature_en_tags(self):
        self.assertEqual(vo.creature_tags({"type": "Artifact Creature — Merfolk Wizard"}), ["merfolk", "wizard"])
        self.assertEqual(vo.creature_tags({"type": "Kindred Instant — Goblin"}), ["goblin"])
        self.assertEqual(vo.creature_tags({"type": "Legendary Creature — Time Lord Doctor"}), ["time-lord", "doctor"])
        self.assertEqual(vo.creature_tags({"type": "Basic Land — Forest"}), [])
        self.assertEqual(vo.creature_tags({"type": "Creature — Shapeshifter Elf Goblin",
                                           "printed_type": "Creature — Shapeshifter"}), ["shapeshifter"])
        self.assertEqual(vo.creature_tags({"type": "Instant // Creature — Elf"}), [])   # face avant seule

    def test_une_note_par_type_de_creature(self):
        cartes = {"Forest": {"type": "Basic Land — Forest"}, "Elf": {"type": "Creature — Elf Druid"},
                  "Doc": {"type": "Legendary Creature — Time Lord Doctor"}, "Bear": {"type": "Creature — Elf"}}
        vo.write_creature_type_notes(self.tmp, {"Forest": {"A"}, "Elf": {"A"}, "Doc": {"B"}, "Bear": {"B"}},
                                     cartes.get, True)
        self.assertEqual(sorted(p.name for p in (self.tmp / "Types-creatures").iterdir()),
                         ["Doctor.md", "Druid.md", "Elf.md", "Time Lord.md"])
        t = (self.tmp / "Types-creatures" / "Elf.md").read_text()
        self.assertIn("tags: [creature-type]", t)
        self.assertIn("- [[Decks/A|A]] (1)", t)
        self.assertIn("- [[Cartes/Bear|Bear]]", t)
        self.assertEqual(vo.creature_types({"type": "Legendary Creature — Time Lord Doctor"}), ["Time Lord", "Doctor"])

    def test_une_note_par_type(self):
        cartes = {"Forest": {"type": "Basic Land — Forest"}, "Elf": {"type": "Creature — Elf"},
                  "Bear": {"type": "Artifact Creature — Bear"}}
        vo.write_type_notes(self.tmp, {"Forest": {"A"}, "Elf": {"A", "B"}, "Bear": {"B"}}, cartes.get, True)
        self.assertEqual(sorted(p.name for p in (self.tmp / "Types").iterdir()), ["Créatures.md", "Terrains.md"])
        t = (self.tmp / "Types" / "Créatures.md").read_text()
        self.assertIn("tags: [type, creature]", t)
        self.assertIn("- [[Decks/B|B]] (2)", t)
        self.assertIn("- [[Cartes/Bear|Bear]]", t)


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
        self.assertEqual(vo.keyword_rule(CR, "flying"),
                         ["702.9a Flying is an evasion ability.", "Example: A creature with flying."])

    def test_derniere_regle_de_la_section(self):
        self.assertEqual(vo.keyword_rule(CR, "Haste"), ["702.10a Haste is a static ability."])

    def test_glossaire_sinon(self):
        self.assertEqual(vo.keyword_rule(CR, "Multikicker"), ["Multikicker is a variant of the kicker keyword ability."])

    def test_mot_de_capacite(self):
        r = vo.keyword_rule(CR, "Landfall")
        self.assertEqual(r[0], "207.2c An ability word appears in italics at the beginning of some abilities. "
                               "Ability words have no special rules meaning.")

    def test_absent(self):
        self.assertIsNone(vo.keyword_rule(CR, "Treasure"))

    def test_note_de_mot_cle_sans_lien_wiki(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            vo.write_keyword_notes(Path(d), {"Flying": ["Bird"]}, {"Flying": ["A"]}, False, CR)
            t = (Path(d) / "Mots-cles" / "Flying.md").read_text()
        self.assertNotIn("mtg.wiki", t)
        self.assertIn("## Règle\n\n702.9a Flying is an evasion ability.\n\nExample: A creature with flying.\n", t)
