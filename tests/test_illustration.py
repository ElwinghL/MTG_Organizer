"""Homogénéisation par motif d'illustration : recherche Scryfall art: et son cache, choix des impressions."""

import io
import json
import tempfile
import unittest
from pathlib import Path
from typing import Self
from urllib.error import HTTPError

import aide

import homogeneise_sets as hs
import sets_config as sc
from controleurs import donnees


class FausseReponse(io.BytesIO):
    def __enter__(self) -> Self:
        return self

    def __exit__(self, *a) -> bool:
        return False


DEFAUTS = hs.reglages(sc.DEFAULTS)


def vue(**tables):
    """Vue vide de build_index, avec les tables données (motif_ok, motif_rejected...)."""
    return hs.build_index({}, {}, DEFAUTS, dire=lambda *_: None)._replace(**tables)


def page(cartes, suivante=None):
    data = {
        "data": [{"name": n, "set": s, "collector_number": c} for n, s, c in cartes],
        "has_more": bool(suivante),
        "next_page": suivante,
    }
    return FausseReponse(json.dumps(data).encode())


class RechercheArt(unittest.TestCase):
    def setUp(self):
        self._dossier = tempfile.TemporaryDirectory()
        self._vrais = donnees.ART_CACHE_FILE, donnees.urlopen, donnees.time.sleep
        donnees.ART_CACHE_FILE = Path(self._dossier.name) / "illustrations.json"
        donnees.time.sleep = lambda s: None
        self.urls = []

    def tearDown(self):
        donnees.ART_CACHE_FILE, donnees.urlopen, donnees.time.sleep = self._vrais
        self._dossier.cleanup()

    def reseau(self, *reponses):
        rep = list(reponses)

        def fausse(req, timeout=None):
            self.urls.append(req.full_url)
            r = rep.pop(0)
            if isinstance(r, Exception):
                raise r
            return r

        donnees.urlopen = fausse

    def test_deux_pages_puis_cache_sans_reseau(self):
        self.reseau(page([("Chat", "mh3", "12")], "https://suite"), page([("Chien", "one", "5")]))
        date, prints = donnees.art_search("Cat")
        self.assertEqual(prints, {("mh3", "12"), ("one", "5")})
        cache = json.loads(donnees.ART_CACHE_FILE.read_text(encoding="utf-8"))
        self.assertEqual(cache["cat"]["prints"], [["Chat", "mh3", "12"], ["Chien", "one", "5"]])
        self.assertEqual(cache["cat"]["date"], date)
        self.reseau(OSError("pas de réseau"))
        self.assertEqual(donnees.art_search(" CAT ")[1], prints)
        self.assertEqual(len(self.urls), 2)

    def test_refresh_refait_la_recherche(self):
        self.reseau(page([("Chat", "mh3", "12")]), page([("Chat", "mh3", "13")]))
        donnees.art_search("cat")
        self.assertEqual(donnees.art_search("cat", refresh=True)[1], {("mh3", "13")})

    def test_aucun_resultat_mis_en_cache(self):
        self.reseau(HTTPError("u", 404, "Not Found", {}, None))
        self.assertEqual(donnees.art_search("zzz")[1], set())
        self.assertEqual(json.loads(donnees.ART_CACHE_FILE.read_text(encoding="utf-8"))["zzz"]["prints"], [])

    def test_mot_avec_espaces_entre_guillemets(self):
        self.reseau(page([]))
        donnees.art_search(" Black  Cat ")
        self.assertIn("q=art%3A%22black+cat%22", self.urls[0])
        self.assertIn("unique=prints", self.urls[0])
        self.assertIn("black cat", json.loads(donnees.ART_CACHE_FILE.read_text(encoding="utf-8")))

    def test_reseau_indisponible_sans_cache_arrete(self):
        self.reseau(OSError("pas de réseau"))
        with self.assertRaises(SystemExit):
            donnees.art_search("cat")
        self.assertFalse(donnees.ART_CACHE_FILE.exists())

    def test_cache_invalide_arrete_sans_ecraser(self):
        donnees.ART_CACHE_FILE.write_text("{oups", encoding="utf-8")
        with self.assertRaises(SystemExit):
            donnees.art_search("cat")
        self.assertEqual(donnees.ART_CACHE_FILE.read_text(encoding="utf-8"), "{oups")


def impression(set_code, num, **k):
    p = {
        "set": set_code,
        "num": num,
        "frame": "2015",
        "border_color": "black",
        "full_art": False,
        "textless": False,
        "frame_effects": [],
        "finishes": ["nonfoil", "foil"],
        "promo_types": [],
        "digital": False,
        "set_type": "expansion",
        "usd": None,
    }
    p.update(k)
    return p


class ImpressionsMotif(unittest.TestCase):
    ORACLE = {
        "x": {
            "name": "X",
            "type": "Creature — Cat",
            "prints": [impression("mh3", "12"), impression("one", "5", finishes=["foil"]), impression("dmu", "7")],
        },
        "a // b": {"name": "A // B", "type": "Instant // Instant", "prints": [impression("snc", "3")]},
    }

    RG = hs.reglages(sc.normalise({"esthetique": {"cartes": {"foil_seul": {"dernier": ["oui"]}}}}))

    def test_retenues_et_ecartees(self):
        v = hs.build_index(
            self.ORACLE, {}, self.RG, motif={("mh3", "12"), ("one", "5"), ("snc", "3")}, dire=lambda *_: None
        )
        self.assertEqual(v.motif_ok["x"], {"mh3": "12"})
        self.assertEqual(v.motif_ok["a // b"], {"snc": "3"})
        self.assertEqual(v.motif_ok["a"], {"snc": "3"})  # face avant, comme l'index primary
        self.assertEqual(v.motif_rejected["x"], [("one", "5", "hors critères (foil_seul oui)")])

    def test_sans_motif_rien(self):
        hs.build_index(self.ORACLE, {}, self.RG, motif={("mh3", "12")}, dire=lambda *_: None)
        v = hs.build_index(self.ORACLE, {}, self.RG, dire=lambda *_: None)
        self.assertEqual((v.motif_ok, v.motif_rejected), ({}, {}))


class RestrictionEtCalcul(unittest.TestCase):
    def test_carte_limitee_a_ses_impressions_motif(self):
        self.assertEqual(
            hs.restrict_to_motif(
                {"Llanowar Elves": {"m19": "314", "mh3": "1"}, "Island": {"sos": "268"}},
                DEFAUTS,
                vue(motif_ok={"llanowar elves": {"mh3": "12"}}),
            ),
            ({"Llanowar Elves": {"mh3": "12"}, "Island": {"sos": "268"}}, {"Llanowar Elves"}),
        )

    def test_impression_forcee_prioritaire(self):
        rg = hs.reglages(sc.normalise({"impressions": {"bojuka bog": ["ltc", "358"]}}))
        allowed = {"Barrow-Downs": {"ltc": "358", "mh3": "1"}}
        self.assertEqual(
            hs.restrict_to_motif(allowed, rg, vue(motif_ok={"bojuka bog": {"mh3": "9"}})), (allowed, set())
        )

    def test_carte_double_face_au_format_decklist(self):
        self.assertEqual(
            hs.restrict_to_motif(
                {"Fire / Ice": {"mh2": "290", "apc": "128"}}, DEFAUTS, vue(motif_ok={"fire // ice": {"apc": "128"}})
            )[1],
            {"Fire / Ice"},
        )

    def test_calcul_des_sets(self):
        r = hs.choose_coverage(
            {"A": {"zzz": "1", "yyy": "2"}, "B": {"zzz": "3"}, "C": {}},
            {"C": {"xxx": "4"}},
            DEFAUTS,
            vue(),
            dire=lambda *_: None,
        )
        self.assertEqual(r["coverage"], {"A": "zzz", "B": "zzz", "C": "xxx"})
        self.assertEqual(r["fallback_used"], {"C"})
        self.assertEqual([s for s, _ in r["chosen_order"]], ["zzz"])


class RapportIllustration(unittest.TestCase):
    def res(self, cov):
        return {"coverage": cov, "fallback_used": set()}

    def test_cout_choix_ecarts_et_forcees(self):
        full = {
            "Llanowar Elves": {"m19": "314", "mh3": "1", "one": "2"},
            "Barrow-Downs": {"ltc": "358"},
            "Island": {"sos": "268"},
        }
        motif = {"Llanowar Elves": {"mh3": "1", "one": "2"}, "Barrow-Downs": {"ltc": "358"}, "Island": {"sos": "268"}}
        texte = "\n".join(
            hs.illustration_report(
                "cat",
                "2026-12-17",
                {"Llanowar Elves"},
                self.res({"Llanowar Elves": "mh3", "Barrow-Downs": "ltc", "Island": "sos"}),
                self.res({"Llanowar Elves": "m19", "Barrow-Downs": "ltc", "Island": "sos"}),
                motif,
                full,
                {},
                vue(
                    motif_ok={"llanowar elves": {"mh3": "1", "one": "2"}, "bojuka bog": {"ltc": "358"}},
                    motif_rejected={"island": [("sld", "9", "set banni")]},
                ),
            )
        )
        self.assertIn("3 set(s) avec motif, 3 sans", texte)
        self.assertIn("- Llanowar Elves : MH3 1 ; sans motif : M19 314 ; autres : ONE 2", texte)
        self.assertIn("- Island : SLD 9 (set banni)", texte)
        self.assertIn("- Barrow-Downs : motif disponible en LTC 358", texte)

    def test_aucune_carte(self):
        r = self.res({"Island": "sos"})
        texte = "\n".join(
            hs.illustration_report(
                "zzz", "2026-12-17", set(), r, r, {"Island": {"sos": "268"}}, {"Island": {"sos": "268"}}, {}, vue()
            )
        )
        self.assertIn("Aucune carte du deck", texte)
        self.assertIn("1 set(s) avec motif, 1 sans", texte)


if __name__ == "__main__":
    unittest.main()
