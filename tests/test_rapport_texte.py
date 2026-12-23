"""Vue texte du rapport de manabase (vues/texte.py) : branches que les decks réels ne déclenchent pas
(médaillons, verdict sans symbole, places restées libres) et lignes réservées à la console ou au fichier."""

import unittest

import aide

import manabase as mb
import vues.texte as vt


def rapport(**k):
    r = {
        "deck": "Deck",
        "identite": ["Blanc"],
        "commandant_option": None,
        "vue": {
            "cartes": 99,
            "terrains": 36,
            "basiques": 10,
            "cailloux": 2,
            "leyline": 0,
            "medaillons": ["Pearl Medallion"],
            "medaillons_qte": 1,
            "mv_moyenne": 3.0,
            "ramp": 8,
            "terrains_conseilles": 36,
        },
        "couleurs": [
            {
                "nom": "Blanc",
                "symboles": 0,
                "ideal": 0,
                "cible": 0,
                "sources": 12.0,
                "ratio": 99,
                "verdict": mb.color_verdict(99, 0),
            }
        ],
        "synergies": {"familles": [], "effets": [], "mots_cles": []},
        "retires": [],
        "remplacables": [],
        "exclus": [{"raison": "hors identité", "terrains": 7}],
        "verrouilles": [],
        "echanges": {
            "score_avant": 0.5,
            "score_apres": 0.5,
            "multicolores": [0, 0],
            "familles": [],
            "fetch_pv": None,
            "retraits": [],
            "ajouts": [],
        },
        "avant_apres": [],
        "basiques_finaux": None,
        "simulation": None,
        "taille": {
            "cartes": 97,
            "cible": 99,
            "en_trop": 0,
            "retires": 0,
            "basiques_baisses": [],
            "manquantes": 2,
            "ajoutes": 0,
            "terrains_conseilles": 36,
            "marge": 3,
            "plafond": 39,
        },
        "utilitaires": {"places": 2, "ajouts": [{"nom": "Mind Stone", "mv": 2, "desc": "caillou"}]},
    }
    r.update(k)
    return r


class VueTexte(unittest.TestCase):
    def setUp(self):
        self.lignes = vt.manabase_lignes(rapport())
        self.fichier = [s for s, _, ou in self.lignes if ou != "console"]
        self.console = [s for s, _, ou in self.lignes if ou != "fichier"]

    def test_medaillons(self):
        self.assertIn("Utilitaires de mana : 2 cailloux / créatures, médaillons ×1 (Pearl Medallion)", self.fichier)

    def test_couleur_sans_symbole(self):
        ligne = next(x for x in self.lignes if x[0].startswith("Blanc"))
        self.assertEqual(
            ligne, ("Blanc           0      0       0     12.0  99.00  aucun symbole, sources inutiles ?", "33", "tout")
        )

    def test_candidats_raison_du_zero(self):
        c = {"n": 0, "fetchs": 0, "couleurs": 1, "utilitaires": 137, "interactif": False, "ecartes": [["interdit", 2]]}
        self.assertEqual(
            vt.candidats_ligne(c),
            "Terrains candidats à l'ajout : 0 (une seule couleur : aucun "
            "non-basique n'apporte plus de couleurs qu'un basique ; 137 terrains utilitaires à cocher "
            "dans l'écran (--interactif))",
        )
        c.update(couleurs=2, interactif=True)  # plusieurs couleurs : les vraies raisons, pas « mono »
        self.assertEqual(
            vt.candidats_ligne(c),
            "Terrains candidats à l'ajout : 0 (aucun terrain d'au moins deux "
            "couleurs de l'identité n'est libre ; écartés surtout : interdit (2) ; 137 terrains "
            "utilitaires à cocher dans l'écran)",
        )
        c.update(n=12, fetchs=3)
        self.assertEqual(vt.candidats_ligne(c), "Terrains candidats à l'ajout : 12 (dont 3 fetchlands)")
        self.assertNotIn("Terrains candidats", " ".join(self.fichier))  # rapport JSON d'avant : rien

    def test_terrains_utilitaires_dans_le_fichier_seulement(self):
        r = rapport(
            candidats={"n": 3, "fetchs": 0, "couleurs": 2, "utilitaires": 137, "interactif": False, "ecartes": []},
            terrains_utilitaires=[{"nom": "Arena", "raison": "sans mana · combat"}],
        )
        lignes = vt.manabase_lignes(r)
        fichier = [s for s, _, ou in lignes if ou != "console"]
        console = [s for s, _, ou in lignes if ou != "fichier"]
        i = fichier.index("Terrains utilitaires (à choisir)")
        self.assertEqual(
            fichier[i + 2 : i + 4],
            [
                "  Arena  (sans mana · combat)",
                "  … et 136 autre(s), tous à cocher dans l'écran des terrains (--interactif)",
            ],
        )
        self.assertNotIn("Terrains utilitaires (à choisir)", console)
        self.assertNotIn("Terrains utilitaires (à choisir)", self.fichier)  # rapport JSON d'avant : rien

    def test_places_restees_libres(self):
        self.assertIn("  1 place(s) restent libres : aucun autre utilitaire pertinent.", self.fichier)

    def test_detail_des_exclusions_dans_le_fichier_seulement(self):
        detail = "    7 terrain(s) jamais proposé(s) : hors identité"
        resume = "  7 terrain(s) jamais proposé(s) (détail par raison dans le rapport)."
        self.assertEqual((detail in self.fichier, detail in self.console), (True, False))
        self.assertEqual((resume in self.fichier, resume in self.console), (False, True))

    def test_aucun_echange_en_console_seulement(self):
        self.assertIn("Aucun échange : la mana base est déjà cohérente.", self.console)
        self.assertNotIn("Aucun échange : la mana base est déjà cohérente.", self.fichier)


class Simulation(unittest.TestCase):
    def test_ecart_arrondi_a_zero_ni_rouge_ni_negatif(self):
        # 97.1 % -> 97.08 % : affiché +0.0 pt, donc pas une baisse (vert)
        sim = {
            "parties": 10,
            "lignes": [
                {
                    "metrique": "Commandant jouable au tour 3",
                    "avant": 0.971,
                    "apres": 0.9708,
                    "plus_haut_mieux": True,
                    "type": "pct",
                },
                {
                    "metrique": "Mana disponible au tour 4 (moyenne)",
                    "avant": 3.52,
                    "apres": 3.511,
                    "plus_haut_mieux": True,
                    "type": "num",
                },
            ],
        }
        lignes = vt.manabase_lignes(rapport(simulation=sim))
        ligne = next(x for x in lignes if x[0].startswith("Commandant"))
        self.assertEqual((ligne[0].split()[-2:], ligne[1]), (["+0.0", "pt"], "32"))
        ligne = next(x for x in lignes if x[0].startswith("Mana disponible"))
        self.assertEqual((ligne[0].split()[-1], ligne[1]), ("-0.01", "31"))


class Empreinte(unittest.TestCase):
    def test_memes_options_dans_un_autre_ordre(self):
        self.assertEqual(
            mb.options_hash({"taille": 99, "mot_cle": ["a"]}), mb.options_hash({"mot_cle": ["a"], "taille": 99})
        )
        self.assertNotEqual(mb.options_hash({"taille": 99}), mb.options_hash({"taille": 100}))

    def test_empreinte_stable(self):
        # empreinte notée dans les journaux et rapports déjà écrits : elle ne doit pas changer d'une version à l'autre
        self.assertEqual(mb.options_hash({"a": 1, "b": ["é", 2]}), "00c2539efac74be392949cd3a6ce59b86a496570")


if __name__ == "__main__":
    unittest.main()


class VueHomogeneisation(unittest.TestCase):
    """Textes des rapports d'homogénéisation : états que les decks réels ne déclenchent pas, et fichiers sans
    sets préférés ni bannis (formats repris des anciens f-strings de homogeneise_sets.main)."""

    def rapport(self, lignes, **sets):
        s = {"preferes": [], "nb_preferes": 0, "autorises": [["cmm", 3]], "bannis": []}
        s.update(sets)
        return {
            "deck": "D",
            "changes": 1,
            "optimales": 0,
            "introuvables": 1,
            "sets": s,
            "couvertes": 3,
            "cartes": 4,
            "lignes": lignes,
        }

    def test_etats_rares(self):
        r = self.rapport(
            [
                {"etat": "non_parse", "brut": "// Commentaire"},
                {"etat": "personnalisee", "carte": "Chat Pelle"},
                {"etat": "basique_absent", "carte": "Wastes", "set": "SOS"},
                {"etat": "introuvable", "carte": "Xyz", "avant": ["abc", "12"]},
                {"etat": "optimal", "carte": "Sol Ring", "set": "CMM", "banni": True},
            ]
        )
        self.assertEqual(
            vt.homogeneisation_texte(r).split("\n"),
            [
                "Rapport — 1 changements, 0 déjà optimales, 1 introuvables",
                "=" * 80,
                "[IGNORÉ - non parsé] // Commentaire",
                "[CARTE PERSONNALISÉE - inchangée] Chat Pelle",
                "[TERRAIN DE BASE - aucun SOS trouvé, inchangé] Wastes",
                "[INTROUVABLE] Xyz — reste en (abc) 12",
                "[DÉJÀ OPTIMAL] Sol Ring (CMM) [SET BANNI - aucune alternative]",
            ],
        )

    def test_sets_sans_preferes_ni_bannis(self):
        self.assertEqual(
            vt.sets_choisis_texte(self.rapport([])),
            "Sets AUTORISÉS retenus pour le reste (ordre de sélection) :\n"
            "CMM\t(couvrait 3 carte(s) restante(s))\n\n"
            "Total : 0 préféré(s) + 1 autre(s) autorisé(s) + 0 banni(s)/repli, 3/4 cartes couvertes.\n",
        )

    def test_sets_preferes_et_bannis(self):
        r = self.rapport([], preferes=[["sos", 2]], nb_preferes=2, bannis=[["sld", 1]])
        self.assertEqual(
            vt.sets_choisis_texte(r),
            "Sets PRÉFÉRÉS (priorité forcée, hors calcul glouton) :\nSOS\t(2 carte(s))\n\n"
            "Sets AUTORISÉS retenus pour le reste (ordre de sélection) :\n"
            "CMM\t(couvrait 3 carte(s) restante(s))\n\n"
            "Sets BANNIS/repli utilisés en dernier recours :\nSLD\t(seule option pour 1 carte(s))\n\n"
            "Total : 2 préféré(s) + 1 autre(s) autorisé(s) + 1 banni(s)/repli, 3/4 cartes couvertes.\n",
        )
