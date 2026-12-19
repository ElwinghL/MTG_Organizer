#!/usr/bin/env python3
"""
Homogénéise les extensions (sets) d'une decklist Magic en utilisant le
"Bulk Data" de Scryfall : un unique fichier JSONL compressé en gzip
contenant TOUTES les impressions de TOUTES les cartes. Un seul
téléchargement, puis tout le calcul (recherche des impressions, set-cover)
se fait en local, sans aucune autre requête API -> plus aucun risque de
rate-limit (HTTP 429).

Depuis le 20 juillet 2026, Scryfall ne distribue plus ses bulk data qu'au
format JSONL gzippé (via le champ 'jsonl_download_uri'), le script est
adapté en conséquence : décompression + parsing en streaming, ligne par
ligne, sans jamais charger tout le fichier en mémoire d'un coup.

Principe (set-cover glouton) :
  1. Télécharge (une fois, puis cache sur disque) le fichier "default_cards"
     de Scryfall : une entrée par impression de chaque carte existante.
  2. Indexe localement, par nom de carte, toutes les impressions disponibles.
  3. Sépare pour chaque carte : impressions "autorisées" (hors BANNED_SETS)
     et impressions "de repli" (dans BANNED_SETS, utilisées SEULEMENT si
     aucune impression autorisée n'existe pour cette carte).
  4. Set-cover glouton sur les sets autorisés : à chaque étape, choisit le
     set qui couvre le plus de cartes encore non couvertes, jusqu'à épuisement.
  5. Pour les cartes restées non couvertes : second set-cover glouton, mais
     cette fois sur leurs impressions "de repli" uniquement (donc le moins
     de sets bannis possible, et seulement quand il n'y a pas le choix).

USAGE
-----
    lanceur.py homogeneise deck_filtre.txt

Fichiers produits à côté de l'entrée :
    - rapports/deck_filtre.sets_choisis.txt: sets retenus (autorisés + repli), et
      combien de cartes chacun couvre
    - rapports/deck_filtre.rapport.txt      : détail carte par carte
    - rapports/deck_filtre.homogeneisation.json : mêmes données en JSON (lu par le vault)
    - decklist/<même nom que l'entrée> : decklist mise à jour, prête pour Moxfield

Le fichier bulk (~400-600 Mo, ~100k+ cartes) est mis en cache dans
./scryfall_default_cards.json après le premier téléchargement — les lancements
suivants sont donc quasi instantanés (pas de retéléchargement, sauf --refresh).

Aucune dépendance externe (urllib + json suffisent).
"""

import sys
import shutil
import subprocess
import tempfile
import os
import re
import time
import json
import difflib
from collections import Counter
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen, Request
from scryfall_bulk import HEADERS, LINE_RE, art_search, download_bulk_file, get_shared_index, reports_dir, decklist_dir, lien  # index partagé
import vues.texte as vt

# ---------------------------------------------------------------------------
# Couleurs terminal (ANSI), désactivées automatiquement si la sortie n'est
# pas un vrai terminal (ex: redirection vers un fichier) ou si NO_COLOR est
# défini (convention standard : https://no-color.org). Palette volontairement
# sobre (pas de couleurs saturées/clignotantes) pour rester lisible longtemps.
# ---------------------------------------------------------------------------
_USE_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")


class _C:
    RESET = "\033[0m" if _USE_COLOR else ""
    DIM = "\033[2m" if _USE_COLOR else ""
    BOLD = "\033[1m" if _USE_COLOR else ""
    CYAN = "\033[36m" if _USE_COLOR else ""      # info
    YELLOW = "\033[33m" if _USE_COLOR else ""    # warning
    RED = "\033[31m" if _USE_COLOR else ""       # error
    GREEN = "\033[32m" if _USE_COLOR else ""     # succès


def info(msg, **kw):
    kw.setdefault("flush", True)
    print(f"{_C.CYAN}{msg}{_C.RESET}", **kw)


def warn(msg, **kw):
    kw.setdefault("flush", True)
    print(f"{_C.YELLOW}⚠ {msg}{_C.RESET}", **kw)


def error(msg, **kw):
    kw.setdefault("flush", True)
    print(f"{_C.RED}✗ {msg}{_C.RESET}", **kw)


def success(msg, **kw):
    kw.setdefault("flush", True)
    print(f"{_C.BOLD}{_C.GREEN}{msg}{_C.RESET}", **kw)


def muted(msg, **kw):
    kw.setdefault("flush", True)
    print(f"{_C.DIM}{msg}{_C.RESET}", **kw)

# ---------------------------------------------------------------------------
# Sets bannis "en dernier recours seulement", favoris (PREFERRED_SETS) et set des
# terrains de base : lus dans sets_config.json (modifiable avec sets_config.py).
# ---------------------------------------------------------------------------
from sets_config import load_config, set_commander, CONFIG_FILE   # gérés par sets_config.py
# remplis par apply_config (à l'import, puis à chaque homogénéisation)
BANNED_SETS = set()       # déconseillés : dernier recours
HARD_BANNED_SETS = set()  # dernier recours absolu

# ---------------------------------------------------------------------------
# Sets à PRIVILÉGIER explicitement, même si leurs impressions sont "spéciales"
# et échoueraient normalement au test de cohérence visuelle (is_visually_coherent
# ci-dessous). Ordre = priorité (le premier de la liste gagne en cas de choix
# entre plusieurs sets préférés pour une même carte).
#   - sos : Secrets of Strixhaven (set principal)
#   - sta : Secrets of Strixhaven Mystical Archive (le vrai code des cartes
#           individuelles ; traitement artistique japonais distinctif)
#   - soa : référence produit du Mystical Archive (parfois utilisé aussi)
# ---------------------------------------------------------------------------
PREFERRED_SETS = []

# ---------------------------------------------------------------------------
# Table de correspondance manuelle pour les cartes renommées (Scryfall
# renomme parfois rétroactivement une carte : errata, changement pour
# raisons de sensibilité, nom Un-set, etc.), ce qui casse la recherche par
# nom exact. Complète cette table toi-même quand le script te signale une
# carte introuvable avec une suggestion proche : {"ancien nom": "nouveau nom"}.
# ---------------------------------------------------------------------------
RENAME_MAP = {
    # "Ancien nom exact dans ta decklist": "Nom actuel sur Scryfall",
    # [[Cartes/Yavimaya, Cradle of Growth]] ; [[Cartes/Bojuka Bog]] ; [[Cartes/Urborg, Tomb of Yawgmoth]] : noms alternatifs LTC (Fangorn Forest, Barrow-Downs, The Dead Marshes)
    "Fangorn Forest": "Yavimaya, Cradle of Growth",     # noms alternatifs (flavor names LTC)
    "Barrow-Downs": "Bojuka Bog",
    "The Dead Marshes": "Urborg, Tomb of Yawgmoth",
}

# Impressions IMPOSÉES (nom Scryfall en minuscules -> (set, numéro)). Le numéro peut être
# None : l'impression non foil la plus simple du set est alors prise.
FORCED_PRINTS = {
    "yavimaya, cradle of growth": ("ltc", "377"),     # alias : Fangorn Forest
    "urborg, tomb of yawgmoth": ("ltc", "375"),       # alias : The Dead Marshes
    "bojuka bog": ("ltc", "358"),                     # alias : Barrow-Downs
    # Cailloux à mana : même style borderless « inversé »
    "sol ring": ("sld", "1494"),
    "arcane signet": ("sld", "1919"),
    "chromatic lantern": ("sld", "2314"),
    "chromatic orrery": ("lcc", "107"),
    "fellwar stone": ("cmm", "657"),                  # CMM borderless « inversé »
    "commander's sphere": ("cmm", "655"),             # même série CMM (borderless inversé)
    "thought vessel": ("sld", "2561"),                # même drop que Fellwar Stone (2557)
    "star compass": ("spg", "18"),
    "counterspell": ("sld", "1933"),
    "mind stone": ("soc", "352"),
    "swiftfoot boots": ("fdn", "355"),
    "emerald medallion": ("mh3", "345"),
    "jet medallion": ("mh3", "346"),
    "pearl medallion": ("mh3", "347"),
    "ruby medallion": ("mh3", "348"),
    "sapphire medallion": ("mh3", "349"),
}
_CODE_PRINTS = dict(FORCED_PRINTS)   # table du code ; les impressions de la config s'y ajoutent (apply_config)
# Autres cailloux : impression borderless « inversée » de ces sets, dans cet ordre, sinon The List.
ROCK_STYLE_SETS = ["lcc", "mh3", "spg", "cmm"]
# Artéfacts / enchantements (hors créatures) : CLB puis LTC en repli (jamais le style
# monochrome « showcase » de CLB, déjà écarté par le contrôle de cadre).
ARTENCH_FALLBACK_SETS = ["clb", "ltc"]

# ---------------------------------------------------------------------------
# Ici on ne bannit plus par set (PLST/SLD/promos peuvent tout à fait avoir
# des impressions au cadre parfaitement cohérent). On juge chaque IMPRESSION
# individuellement sur son apparence réelle :
#   - frame moderne (2015, le cadre standard actuel) uniquement
#   - bordure noire uniquement (pas blanche/or/argentée/sans bordure)
#   - pas de full art / textless (mise en page trop différente)
#   - pas de frame "showcase" (traitement volontairement différent du cadre normal)
# Une impression qui ne coche pas toutes ces cases part en pool de repli,
# peu importe le set dont elle vient.
# ---------------------------------------------------------------------------
ACCEPTABLE_FRAME = "2015"
UNWANTED_FRAME_EFFECTS = {"showcase", "inverted", "colorshifted"}


# Impressions JAMAIS utilisées (aucun pool, même en dernier recours) : cadre « futuriste » de Future Sight
# (frame "future", ex. Spellwild Ouphe FUT 151). Une carte qui n'existerait que sous ce cadre reste sans impression.
NEVER_FRAMES = {"future"}
NEVER_SKIPPED = set()


def is_never_print(card):
    return card.get("frame") in NEVER_FRAMES


def is_foil_only(card):
    finishes = card.get("finishes", []) or []
    return bool(finishes) and "nonfoil" not in finishes


def is_visually_coherent(card):
    if card.get("digital"):          # impression numérique (Arena/MTGO) : pas du papier
        return False
    if card.get("frame") != ACCEPTABLE_FRAME:
        return False
    if card.get("border_color") != "black":
        return False
    if card.get("full_art") or card.get("textless"):
        return False
    effects = set(card.get("frame_effects", []) or [])
    if effects & UNWANTED_FRAME_EFFECTS:
        return False
    # Foil-only impressions (pas de version non-foil disponible) sont évitées :
    # elles reflètent la lumière différemment, cassent la cohérence visuelle
    # à côté de cartes non-foil, et coûtent souvent plus cher pour rien.
    finishes = card.get("finishes", []) or []
    if finishes and "nonfoil" not in finishes:
        return False
    return True

# ---------------------------------------------------------------------------
# TERRAINS : critère de LISIBILITÉ supplémentaire. Les impressions "scène"
# (borderless / source material / texte blanc posé sur l'illustration, ex :
# Tarnished Citadel TLE 59) sont écartées pour les terrains, y compris dans les
# sets préférés. Elles ne servent qu'en dernier recours (pool de repli).
# Ajoute des codes de set dans BLOCKED_LAND_SETS pour en exclure d'autres.
# ---------------------------------------------------------------------------
LAND_UNWANTED_PROMO_TYPES = {"sourcematerial", "borderless", "fullart", "extendedart",
                             "showcase", "textless", "scroll", "thick", "serialized",
                             "concept", "storybook", "galaxyfoil", "surgefoil"}
BLOCKED_LAND_SETS = set()
LAND_UNWANTED_SET_TYPES = {"memorabilia", "alchemy", "treasure_chest"}
# Exception : 30th Anniversary Edition (type « memorabilia ») propose des terrains
# anciens (duals, Revised...) en cadre moderne lisible : accepté s'il est en cadre 2015.
LAND_MEMORABILIA_OK = {"30a"}


def _unwanted_set_type(card):
    st = card.get("set_type")
    if st not in LAND_UNWANTED_SET_TYPES:
        return False
    return not (card.get("set") in LAND_MEMORABILIA_OK
                and card.get("frame") == ACCEPTABLE_FRAME)


def is_ugly_land_print(card):
    """Impression à n'utiliser qu'en tout dernier recours : numérique, scène /
    borderless / full art, effets de cadre, promos exotiques. Contrairement à
    is_readable_land_print, un vieux cadre ou une bordure blanche restent acceptables."""
    if card.get("digital") or card.get("set") in BLOCKED_LAND_SETS:
        return True
    if card.get("full_art") or card.get("textless") or card.get("frame_effects"):
        return True
    if card.get("border_color") == "borderless":
        return True
    if _unwanted_set_type(card):
        return True
    finishes = card.get("finishes", []) or []
    if finishes and "nonfoil" not in finishes:
        return True
    return bool(set(card.get("promo_types", []) or []) & LAND_UNWANTED_PROMO_TYPES)


NONLAND_UGLY_PROMOS = {"sourcematerial", "borderless", "fullart", "textless", "scroll",
                       "thick", "serialized", "concept", "storybook", "galaxyfoil",
                       "surgefoil", "showcase"}


def is_ugly_print(card):
    """Impression illisible pour une carte NON-terrain (scène avec texte posé sur
    l'illustration, borderless, full art, showcase...), à n'utiliser que faute d'autre option."""
    if card.get("digital") or card.get("full_art") or card.get("textless"):
        return True
    if card.get("border_color") == "borderless":
        return True
    if set(card.get("frame_effects", []) or []) & UNWANTED_FRAME_EFFECTS:
        return True
    return bool(set(card.get("promo_types", []) or []) & NONLAND_UGLY_PROMOS)


def basic_relaxed(card):
    """Pour les terrains de BASE : le full art est autorisé (il ne compte plus comme
    un défaut de lisibilité). Renvoie une copie de l'impression sans ce critère."""
    q = dict(card)
    q["full_art"] = False
    promos = [t for t in (q.get("promo_types") or []) if t != "fullart"]
    q["promo_types"] = promos
    return q


def is_readable_land_print(card):
    if card.get("set") in BLOCKED_LAND_SETS:
        return False
    if not is_visually_coherent(card):
        return False
    if card.get("frame_effects"):    # aucun effet de cadre sur un terrain (légendaire, inversé...)
        return False
    if _unwanted_set_type(card):
        return False
    promos = set(card.get("promo_types", []) or [])
    return not (promos & LAND_UNWANTED_PROMO_TYPES)


# Alias -> nom Oracle actuel (rempli pendant l'indexation). Couvre les noms
# alternatifs que Scryfall conserve : flavor_name (ex : versions Universes
# Beyond / "Universes Within") et printed_name anglais différent du nom Oracle.
ALIASES = {}



SKIP_NAMES = {"island", "plains", "swamp", "mountain", "forest", "wastes"}

# Set imposé pour les TERRAINS : les terrains de base de ce set sont obligatoires
# (si le set en propose), et les terrains non-basiques y sont pris en priorité
# absolue quand une impression existe (avant même STA/SOA).
LAND_FORCED_SET = LAIR_FORCED_SET = None       # apply_config ; les Lairs (trilands à rebond) : DMR si possible


def apply_config(cfg):
    """Sets et impressions de config/sets_config.json dans les réglages du module. Relue à chaque homogénéisation :
    le lanceur et la relance enchaînent les entrées dans un seul processus (un set passé en favori par l'entrée
    « sets », une impression choisie dans l'aperçu valent pour la chaîne lancée ensuite)."""
    global LAND_FORCED_SET, LAIR_FORCED_SET
    BANNED_SETS.clear()
    BANNED_SETS.update(cfg["interdits"])
    HARD_BANNED_SETS.clear()
    HARD_BANNED_SETS.update(cfg["bannis"])
    PREFERRED_SETS[:] = cfg["favoris"]
    FORCED_PRINTS.clear()
    FORCED_PRINTS.update(_CODE_PRINTS)
    # impressions choisies dans la page d'aperçu : priment sur la table du code
    FORCED_PRINTS.update({k: tuple(v) for k, v in cfg.get("impressions", {}).items()})
    LAND_FORCED_SET = cfg["terrains"]
    LAIR_FORCED_SET = cfg.get("lairs", "dmr")


apply_config(load_config())

# Cailloux à mana (artefacts non-créature qui produisent du mana, ex : Sol Ring) :
# on privilégie leurs impressions The List (plst) quand elles existent. Les
# anciennes cartes y gardent parfois leur cadre d'origine : pour ce set on
# ignore donc le critère de cadre (bordure noire, non-foil, pas de full art /
# showcase restent exigés).
ROCK_PREFERRED_SET = "plst"
ROCK_NAMES = set()      # noms (minuscules) des cailloux à mana


def is_rock_print_ok(card):
    if card.get("border_color") != "black":
        return False
    if card.get("full_art") or card.get("textless"):
        return False
    if set(card.get("frame_effects", []) or []) & UNWANTED_FRAME_EFFECTS:
        return False
    finishes = card.get("finishes", []) or []
    return not finishes or "nonfoil" in finishes

# Remplis pendant l'indexation :
LAND_NAMES = set()      # noms (minuscules) de tous les terrains
ARTENCH_NAMES = set()    # artéfacts / enchantements hors créatures
STYLE_PICK = {}         # (nom, set) -> numéro de l'impression de style imposé
MOTIF_OK = {}           # --illustration : {carte: {set: numéro}} des impressions motif du pool primary
MOTIF_REJECTED = {}     # --illustration : {carte: [(set, numéro, raison)]} des impressions motif écartées
LAIR_NAMES = set()      # noms (minuscules) des terrains de type Lair
FORCED_BASICS = {}      # nom de basique (minuscules) -> impressions du set imposé


# ---------------------------------------------------------------------------
# Indexation locale : nom de carte -> {set_code: collector_number}
# ---------------------------------------------------------------------------

def build_index(motif=None):
    """Vue 'impressions' de l'index partagé (le bulk n'est parsé qu'une fois,
    par scryfall_bulk.py, pour tous les scripts). Ici on applique seulement
    NOS réglages (sets bannis, set préféré, critères visuels) : instantané.

    Pour chaque carte : deux pools de {set_code: collector_number}.
      "primary"  : impressions au cadre moderne cohérent (frame 2015, bordure
                   noire, pas de full art / showcase / foil seul) hors sets bannis.
      "fallback" : tout le reste -> utilisé SEULEMENT si "primary" est vide
                   pour cette carte.
    motif : {(set, numéro)} de --illustration ; remplit MOTIF_OK (impressions motif retenues par les
    mêmes critères que primary) et MOTIF_REJECTED (les autres, avec la raison)."""
    oracle, alias = get_shared_index()
    _ORACLE_CACHE.clear()
    _ORACLE_CACHE.update(oracle)
    ALIASES.clear()
    ALIASES.update(alias)
    LAND_NAMES.clear()
    ROCK_NAMES.clear()
    FORCED_BASICS.clear()
    LAIR_NAMES.clear()
    ARTENCH_NAMES.clear()
    STYLE_PICK.clear()
    MOTIF_OK.clear()
    MOTIF_REJECTED.clear()
    NEVER_SKIPPED.clear()
    motif = motif or set()
    primary, fallback, ugly, foil_only, hard = {}, {}, {}, {}, {}

    def add(pool, name, set_code, num):
        pool.setdefault(name.lower(), {}).setdefault(set_code, num)

    n_prints = n_fallback = 0
    for key, info in oracle.items():
        name = info["name"]
        front_type = info["type"]
        is_land = "Land" in front_type
        if is_land:
            LAND_NAMES.add(key)
        front = name.split(" // ")[0].strip() if " // " in name else None
        is_rock = (not is_land and "Artifact" in front_type
                   and "Creature" not in front_type and bool(info.get("produced")))
        if is_rock:
            ROCK_NAMES.add(key)
            if front:
                ROCK_NAMES.add(front.lower())
        forced_ok = is_land and "Basic" in front_type and "Snow" not in front_type
        is_basic_land = is_land and "Basic" in front_type
        if is_land and re.search(r"\bLair\b", front_type.split("—", 1)[1] if "—" in front_type else ""):
            LAIR_NAMES.add(key)
        if (not is_land and "Creature" not in front_type
                and ("Artifact" in front_type or "Enchantment" in front_type)):
            ARTENCH_NAMES.add(key)
        names = [name.lower()] + ([front.lower()] if front else [])
        for p in info["prints"]:
            if is_never_print(p):
                NEVER_SKIPPED.add(key)
                if (p["set"], p["num"]) in motif:
                    for n_ in names:
                        MOTIF_REJECTED.setdefault(n_, []).append((p["set"], p["num"], "jamais utilisé (cadre futuriste)"))
                continue
            n_prints += 1
            if is_basic_land:
                p = basic_relaxed(p)     # full art autorisé pour les basiques
            set_code = p["set"]
            if forced_ok and set_code == LAND_FORCED_SET:
                FORCED_BASICS.setdefault(key, []).append({
                    "num": p["num"],
                    "coherent": is_readable_land_print(p),
                    "foil": is_foil_only(p),
                    "plain": not (p["textless"] or p["frame_effects"]),
                })
            if is_rock and set_code == ROCK_PREFERRED_SET:
                is_fallback = not is_rock_print_ok(p)
            elif is_land:
                is_fallback = (set_code in BANNED_SETS
                               or not is_readable_land_print(p))
            else:
                is_fallback = (set_code in BANNED_SETS
                               or (set_code not in PREFERRED_SETS
                                   and not is_visually_coherent(p)))
            pool = fallback if is_fallback else primary
            fp = FORCED_PRINTS.get(key)
            exact = bool(fp and fp[0] == set_code and (fp[1] is None or fp[1] == p["num"]))
            style = bool(is_rock and key not in FORCED_PRINTS and set_code in ROCK_STYLE_SETS
                         and p.get("border_color") == "borderless"
                         and "inverted" in (p.get("frame_effects") or [])
                         and not is_foil_only(p))
            lair_forced = ((key in LAIR_NAMES and set_code == LAIR_FORCED_SET) or exact or style) \
                and not is_foil_only(p) and not p.get("digital")
            if (exact and fp[1] is not None) or style:
                STYLE_PICK.setdefault((key, set_code), p["num"])
            if lair_forced:
                is_fallback = False
                pool = primary           # Lairs : le set imposé passe avant tout (sets bannis compris)
            # Impressions illisibles (scène / borderless / full art / promo exotique...) :
            # pour TOUTES les cartes, seulement si la carte n'a aucune autre option.
            if lair_forced:
                pass
            elif is_fallback and (is_ugly_land_print(p) if is_land else is_ugly_print(p)):
                pool = ugly
            elif set_code in HARD_BANNED_SETS:
                pool = hard          # set banni : après tout le reste (sauf illisible / foil)
                is_fallback = True
            # Foil seul (aucune version non-foil) : TOUT dernier recours, même
            # dans un set préféré. On préfère un autre set non-foil.
            if is_foil_only(p):
                pool = foil_only
                is_fallback = True
            if is_fallback:
                n_fallback += 1
            if (set_code, p["num"]) in motif:
                why = ("foil seul" if pool is foil_only else "set banni" if pool is hard
                       else "set déconseillé" if pool is fallback and set_code in BANNED_SETS
                       else None if pool is primary else "cadre ou illustration hors critères")
                for n_ in names:
                    if why:
                        MOTIF_REJECTED.setdefault(n_, []).append((set_code, p["num"], why))
                    else:
                        MOTIF_OK.setdefault(n_, {}).setdefault(set_code, p["num"])
            add(pool, name, set_code, p["num"])
            if front:
                add(pool, front, set_code, p["num"])

    # Impressions imposées / de style : écrasent le choix par défaut du set
    for (k_, s_), n_ in STYLE_PICK.items():
        primary.setdefault(k_, {})[s_] = n_
    # Sets BANNIS : regardés quand même, mais seulement si la carte n'a aucune autre option.
    n_hard_kept = 0
    for k, prs in hard.items():
        if not primary.get(k) and not fallback.get(k):
            fallback[k] = prs
            n_hard_kept += 1
    # Impressions illisibles : seulement si la carte n'a AUCUNE autre option.
    n_ugly_kept = 0
    for k, prs in ugly.items():
        if not primary.get(k) and not fallback.get(k):
            fallback[k] = prs
            n_ugly_kept += 1
    n_foil_kept = 0
    for k, prs in foil_only.items():
        if not primary.get(k) and not fallback.get(k):
            fallback[k] = prs
            n_foil_kept += 1
    muted(f"Foils seuls : {len(foil_only)} noms concernés, "
          f"{n_foil_kept} sans aucune version non-foil (gardés en dernier recours).")
    muted(f"Sets bannis : {n_hard_kept} carte(s) qui n'existent que dans un set banni "
          f"(regardées quand même, en dernier recours).")
    muted(f"Impressions illisibles : {len(ugly)} noms avec impressions écartées "
          f"({n_ugly_kept} sans alternative, conservées en dernier recours).")
    muted(f"Vue construite : {n_prints} impressions anglaises, "
          f"{n_fallback} en pool de repli (cadre non-standard, bordure non-noire, "
          f"full art/showcase, foil seul, ou sets bannis), "
          f"{len(primary)} noms distincts en primary.\n")
    return primary, fallback


def pick_forced_basic(name):
    """Numéro de collection de l'impression de basique du set imposé
    (la plus 'normale' : cohérente, sans full art, numéro le plus bas)."""
    prints = FORCED_BASICS.get(name.lower())
    if not prints:
        return None

    def num_key(p):
        m = re.match(r"\d+", p["num"])
        return int(m.group()) if m else 10**9

    best = sorted(prints, key=lambda p: (p["foil"], not p["coherent"], not p["plain"],
                                         num_key(p)))
    return best[0]["num"]


def current_print_ok(key, set_code, num):
    """Impression du deck déjà dans le set choisi : gardée si elle est lisible selon les critères de build_index
    (une autre illustration du set, choisie exprès). Changée si elle ne l'est pas, si elle est inconnue, ou si une
    impression précise est imposée (FORCED_PRINTS, page d'aperçu)."""
    s = set_code.lower()
    fp = FORCED_PRINTS.get(key)
    if fp and fp[0] == s and fp[1] is not None:
        return fp[1] == str(num)
    p = next((p for p in _ORACLE_CACHE.get(key, {}).get("prints", ()) if p["set"] == s and p["num"] == str(num)), None)
    if p is None or is_foil_only(p) or p.get("digital"):
        return False
    if key in ROCK_NAMES and s == ROCK_PREFERRED_SET:
        return is_rock_print_ok(p)
    return s in PREFERRED_SETS or is_visually_coherent(p)


def lookup_prints(index, card_name):
    """Renvoie {set_code: collector_number} pour une carte de la decklist,
    en gérant le format 'A / B' (slash simple) utilisé dans nos fichiers
    alors que Scryfall utilise 'A // B' (double slash), et en vérifiant
    d'abord la table RENAME_MAP pour les cartes renommées."""
    candidates = [RENAME_MAP.get(card_name, card_name), card_name]
    if " / " in card_name and " // " not in card_name:
        candidates.append(card_name.replace(" / ", " // "))
        candidates.append(card_name.split(" / ")[0].strip())
    elif " // " in card_name:
        candidates.append(card_name.split(" // ")[0].strip())

    for name in candidates:
        hit = index.get(name.lower())
        if hit:
            return hit
    # Pas trouvé : le nom de la decklist est peut-être un ancien nom / un nom
    # alternatif connu de Scryfall (flavor_name, printed_name).
    for name in candidates:
        real = ALIASES.get(name.lower())
        if real:
            hit = index.get(real)
            if hit:
                return hit
    return {}


def oracle_key(card_name):
    """Clé des tables par carte (FORCED_PRINTS, LAND_NAMES...) : nom Scryfall en minuscules,
    après RENAME_MAP et les noms alternatifs (Barrow-Downs -> bojuka bog)."""
    k = RENAME_MAP.get(card_name, card_name).lower().replace(" / ", " // ")
    return ALIASES.get(k, k)


def resolve_alias(card_name):
    """Renvoie le nom Oracle actuel si card_name est un alias connu, sinon None."""
    for name in (card_name, card_name.replace(" / ", " // ")):
        real = ALIASES.get(name.lower())
        if real:
            return real.title()
    return None


def scryfall_fuzzy_name(card_name):
    """Dernier recours : demande à l'API Scryfall (1 requête, uniquement pour
    les cartes introuvables) quel est le nom officiel le plus proche."""
    try:
        url = "https://api.scryfall.com/cards/named?fuzzy=" + quote(card_name)
        with urlopen(Request(url, headers=HEADERS), timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        time.sleep(0.12)  # courtoisie envers l'API (limite ~10 req/s)
        return data.get("name")
    except Exception:
        return None


def suggest_similar_names(index_keys, card_name, n=3, cutoff=0.72):
    """Suggère des noms proches dans l'index quand une carte est introuvable
    (utile quand une carte a été renommée par Wizards/Scryfall : errata,
    changement de nom pour sensibilité, cartes Un-set, etc.)."""
    matches = difflib.get_close_matches(
        card_name.lower(), index_keys, n=n, cutoff=cutoff
    )
    return [m.title() for m in matches]


# ---------------------------------------------------------------------------
# Parsing decklist + set-cover glouton (identique aux versions précédentes)
# ---------------------------------------------------------------------------

def _strip_markers(raw):
    """Retire les marqueurs Moxfield de fin de ligne (*F* foil, *E* etched...)."""
    return re.sub(r"(?:\s+\*[A-Za-z]+\*)+\s*$", "", raw)


def merge_duplicate_lines(lines):
    """Fusionne les lignes du deck principal qui désignent la même impression (même texte après
    la quantité, set compris) : quantités additionnées, à la place de la première. Les lignes
    sans set (cartes personnalisées, introuvables), non parsées et celles du sideboard ou du
    maybeboard ne sont jamais fusionnées."""
    out, first = [], {}
    side = False
    for raw in lines:
        side = side or raw.strip().rstrip(":").lower() in ("sideboard", "maybeboard")
        m = None if side else LINE_RE.match(raw)
        if not m or not m.group("set"):
            out.append(raw)
            continue
        key = raw[m.end("qty"):].lstrip("x").strip()
        if key in first:
            i, q = first[key]
            first[key] = (i, q + int(m.group("qty")))
            out[i] = re.sub(r"^\s*\d+", str(first[key][1]), out[i], count=1)
            continue
        first[key] = (len(out), int(m.group("qty")))
        out.append(raw)
    return out


def pop_commander(lines, name):
    """(ligne du commandant, autres lignes) : le commandant est homogénéisé avec le deck mais ne va pas
    dans decklist/ (destinée au bulk edit de Moxfield). Première ligne du deck principal à son nom."""
    norm = lambda n: n.strip().lower().replace(" // ", " / ")
    for i, raw in enumerate(lines):
        if raw.strip().rstrip(":").lower() in ("sideboard", "maybeboard"):
            break
        m = LINE_RE.match(raw)
        if m and norm(m.group("name")) == norm(name):
            return raw, lines[:i] + lines[i + 1:]
    return None, lines


def parse_deck(path):
    lines = []
    with open(path, encoding="utf-8") as f:
        for raw in f:
            raw = raw.rstrip("\n")
            if not raw.strip():
                continue
            m = LINE_RE.match(raw)
            if not m:
                lines.append({"raw": raw, "parsed": False})
                continue
            lines.append({
                "raw": raw,
                "parsed": True,
                "qty": m.group("qty"),
                "name": m.group("name").strip(),
                "set": (m.group("set") or "").upper(),   # set/numéro facultatifs
                "num": m.group("num") or "",
            })
    return lines


def reuse_sets(card_sets, assigned):
    """Cartes pas encore placées qui existent dans un set déjà utilisé (impressions imposées,
    favoris) : placées dans le plus utilisé de ces sets, pour ne pas ajouter un set de plus."""
    use = Counter(assigned.values())
    out = {}
    for name, sets in card_sets.items():
        if name not in assigned:
            best = max((s for s in sets if s in use), key=lambda s: (use[s], s), default=None)
            if best:
                out[name] = best
    return out


def greedy_set_cover(card_sets):
    uncovered = {name: dict(sets) for name, sets in card_sets.items() if sets}
    chosen_order = []
    coverage = {}

    while uncovered:
        set_counts = {}
        for name, sets in uncovered.items():
            for set_code in sets:
                set_counts[set_code] = set_counts.get(set_code, 0) + 1
        if not set_counts:
            break
        best_set = max(set_counts.items(), key=lambda kv: (kv[1], kv[0]))[0]
        count = set_counts[best_set]
        chosen_order.append((best_set, count))
        for name in list(uncovered.keys()):
            if best_set in uncovered[name]:
                coverage[name] = best_set
                del uncovered[name]

    return chosen_order, coverage



# ---------------------------------------------------------------------------
# Presse-papier (multiplateforme, sans dépendance)
# ---------------------------------------------------------------------------

def copy_to_clipboard(text):
    """Copie `text` dans le presse-papier. Renvoie le nom de la méthode
    utilisée, ou None si aucune n'a fonctionné."""
    data = text.encode("utf-8")
    attempts = []
    if sys.platform.startswith("win"):
        def win_powershell():
            # Fichier temporaire UTF-8 relu par PowerShell : gère les accents.
            with tempfile.NamedTemporaryFile("wb", suffix=".txt", delete=False) as f:
                f.write(data)
                tmp = f.name
            try:
                ps = shutil.which("powershell") or shutil.which("pwsh")
                if not ps:
                    return False
                cmd = (f"Get-Content -Raw -Encoding UTF8 -LiteralPath '{tmp}' "
                       f"| Set-Clipboard")
                r = subprocess.run([ps, "-NoProfile", "-Command", cmd],
                                   capture_output=True, timeout=20)
                return r.returncode == 0
            finally:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
        attempts.append(("PowerShell Set-Clipboard", win_powershell))
    elif sys.platform == "darwin":
        def mac():
            env = dict(os.environ, LC_ALL="en_US.UTF-8")
            return subprocess.run(["pbcopy"], input=data, env=env,
                                  timeout=10).returncode == 0
        if shutil.which("pbcopy"):
            attempts.append(("pbcopy", mac))
    else:
        for tool, cmd in (("wl-copy", ["wl-copy"]),
                          ("xclip", ["xclip", "-selection", "clipboard"]),
                          ("xsel", ["xsel", "--clipboard", "--input"])):
            if shutil.which(cmd[0]):
                attempts.append((tool, lambda c=cmd: subprocess.run(
                    c, input=data, timeout=10).returncode == 0))

    def tk():
        import tkinter
        root = tkinter.Tk()
        root.withdraw()
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update()      # le contenu reste disponible après destroy() sous Windows/macOS
        root.destroy()
        return True
    attempts.append(("tkinter", tk))

    for name, fn in attempts:
        try:
            if fn():
                return name
        except Exception:
            continue
    return None

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

_ORACLE_CACHE = {}


def get_shared_index_cached():
    """Oracle déjà chargé par build_index() (évite de relire l'index)."""
    return _ORACLE_CACHE


def choose_coverage(card_allowed, card_banned, quiet=False):
    """Choix du set de chaque carte : sets préférés, sets déjà utilisés, set-cover glouton, puis repli sur
    les sets bannis. quiet : sans messages (2e calcul de --illustration, sans le motif)."""
    _info, _warn, _muted = ((lambda *a, **k: None,) * 3) if quiet else (info, warn, muted)
    # --- Étape prioritaire : toute carte disponible dans un set préféré
    #     (SOS/STA/SOA) y est assignée directement, avant même de lancer le
    #     set-cover général sur le reste. ---
    priority_coverage = {}
    for name, sets in card_allowed.items():
        k = oracle_key(name)
        order = PREFERRED_SETS
        if k in LAND_NAMES or k.split(" // ")[0] in LAND_NAMES:
            order = [LAND_FORCED_SET] + [x for x in PREFERRED_SETS
                                         if x != LAND_FORCED_SET]
        if k in LAIR_NAMES:
            order = [LAIR_FORCED_SET] + [x for x in order if x != LAIR_FORCED_SET]
        if k in ARTENCH_NAMES:
            order = list(order) + [x for x in ARTENCH_FALLBACK_SETS if x not in order]
        if k in FORCED_PRINTS:
            fs = FORCED_PRINTS[k][0]
            order = [fs] + [x for x in order if x != fs]
        if k in ROCK_NAMES or k.split(" // ")[0] in ROCK_NAMES:
            order = [s for s in ROCK_STYLE_SETS if (k, s) in STYLE_PICK] + [ROCK_PREFERRED_SET] \
                + list(PREFERRED_SETS) + [x for x in ARTENCH_FALLBACK_SETS]
            if k in FORCED_PRINTS:
                order = [FORCED_PRINTS[k][0]] + order
        for preferred in order:
            if preferred in sets:
                priority_coverage[name] = preferred
                break

    if priority_coverage:
        counts = Counter(priority_coverage.values())
        _info(f"\n{len(priority_coverage)} carte(s) assignée(s) en priorité aux "
             f"sets préférés :")
        for set_code in [ROCK_PREFERRED_SET] + PREFERRED_SETS:
            if counts.get(set_code):
                _muted(f"  {set_code.upper():<6} : {counts[set_code]} carte(s)")

    priority_coverage.update(reuse_sets(card_allowed, priority_coverage))
    remaining = {name: sets for name, sets in card_allowed.items()
                 if name not in priority_coverage}

    _info("\nCalcul de la combinaison minimale de sets pour le reste "
         "(set-cover glouton)...")
    chosen_order, coverage = greedy_set_cover(remaining)
    coverage.update(priority_coverage)  # fusionne : préférés + reste optimisé

    _info("\nSets autorisés retenus (hors préférés), par ordre de sélection :")
    for set_code, count in chosen_order:
        _muted(f"  {set_code.upper():<6} couvre {count} carte(s) restante(s) à ce stade")

    orphans_with_banned = {
        name: sets for name, sets in card_banned.items()
        if name not in coverage and sets
    }
    banned_chosen_order, banned_coverage = greedy_set_cover(orphans_with_banned)

    if banned_coverage:
        _warn(f"\n{len(banned_coverage)} carte(s) n'existent QUE dans un set banni "
             f"-> repli accepté sur :")
        for set_code, count in banned_chosen_order:
            _muted(f"  {set_code.upper():<6} (seule option pour {count} carte(s))")

    fallback_used = set(banned_coverage.keys())
    for name, set_code in banned_coverage.items():
        coverage[name] = set_code
    return {"coverage": coverage, "fallback_used": fallback_used, "priority_coverage": priority_coverage,
            "chosen_order": chosen_order, "banned_chosen_order": banned_chosen_order}


def restrict_to_motif(card_allowed, motif_ok):
    """(candidates, cartes restreintes) : une carte qui a des impressions motif retenues (MOTIF_OK) ne garde
    qu'elles ; une carte à impression forcée (FORCED_PRINTS) garde toutes les siennes."""
    out, restricted = dict(card_allowed), set()
    for name in card_allowed:
        m = lookup_prints(motif_ok, name)
        if m and oracle_key(name) not in FORCED_PRINTS:
            out[name] = dict(m)
            restricted.add(name)
    return out, restricted


def illustration_report(word, date, restricted, with_m, without_m, allowed_motif, allowed_full, card_banned,
                        motif_ok, rejected):
    """Lignes du rapport d'arbitrage de --illustration. with_m / without_m : résultats de choose_coverage
    avec et sans le motif ; rejected : MOTIF_REJECTED."""
    def pick(res, name, allowed):
        st = res["coverage"].get(name)
        if st is None:
            return "introuvable"
        return f"{st.upper()} {(card_banned if name in res['fallback_used'] else allowed)[name].get(st)}"

    def n_sets(res):
        return len(set(res["coverage"].values()))

    names = sorted(allowed_full)
    L = [f"Illustration « {word} » (recherche Scryfall art:{word} du {date})", "=" * 80,
         f"{len(restricted)} carte(s) du deck avec ce motif retenu.",
         f"Coût : {n_sets(with_m)} set(s) avec motif, {n_sets(without_m)} sans.", ""]
    if not restricted:
        L += ["Aucune carte du deck n'a d'impression acceptable avec ce motif.", ""]
    else:
        L += ["Cartes avec motif (retenue ; impression sans motif ; autres impressions avec motif) :"]
        for n in sorted(restricted):
            mine = pick(with_m, n, allowed_motif)
            others = [f"{st.upper()} {num}" for st, num in sorted(allowed_motif[n].items())
                      if f"{st.upper()} {num}" != mine]
            L.append(f"- {n} : {mine} ; sans motif : {pick(without_m, n, allowed_full)}"
                     + (f" ; autres : {', '.join(others)}" if others else ""))
        L.append("")
    gone = [(n, r) for n in names for r in lookup_prints(rejected, n) or []]
    if gone:
        L += ["Impressions avec motif écartées :"]
        L += [f"- {n} : {st.upper()} {num} ({why})" for n, (st, num, why) in gone] + [""]
    forced = [n for n in names if n not in restricted and lookup_prints(motif_ok, n)]
    if forced:
        L += ["Impressions forcées gardées (motif ignoré) :"]
        L += [f"- {n} : motif disponible en "
              + ", ".join(f"{st.upper()} {num}" for st, num in sorted(lookup_prints(motif_ok, n).items()))
              for n in forced] + [""]
    L.append("Pour revenir sur un choix : forcer l'impression voulue (page d'aperçu ou config impressions).")
    return L


REPORT_JSON_VERSION = 1


def report_data(stem, entries, changed, unchanged, not_found, priority_coverage, chosen_order, banned_chosen_order,
                covered, cards):
    """Rapport d'homogénéisation en données (sérialisable en JSON) : vues/texte.py en tire sets_choisis.txt et
    rapport.txt, le vault le lit dans rapports/<entrée>.homogeneisation.json. Sets en minuscules, comme Scryfall ;
    entries : une entrée par ligne du deck (« etat » : change, optimal, introuvable...), valeurs telles qu'affichées."""
    counts = Counter(priority_coverage.values())
    return {"deck": stem, "changes": changed, "optimales": unchanged, "introuvables": not_found,
            "sets": {"preferes": [[c, counts[c]] for c in PREFERRED_SETS if counts.get(c)],
                     "nb_preferes": len(priority_coverage),
                     "autorises": [[c, n] for c, n in chosen_order],
                     "bannis": [[c, n] for c, n in banned_chosen_order]},
            "couvertes": covered, "cartes": cards, "lignes": entries}


def homogenise(argv):
    """Homogénéise une liste ; rend le chemin de la decklist écrite (le vault est l'affaire de controleurs/deck.py)."""
    apply_config(load_config())
    args = list(argv)
    force_refresh = "--refresh" in args
    no_clipboard = "--no-clipboard" in args
    sans_rapports = "--sans-rapports" in args
    ecraser = "--ecraser" in args
    out_dir = None
    out_name = None
    commandant = None
    illustration = None
    for flag in ("--sortie", "--nom", "--commandant", "--illustration"):
        if flag in args:
            i = args.index(flag)
            if i + 1 >= len(args):
                error(f"{flag} attend une valeur.")
                sys.exit(1)
            if flag == "--sortie":
                out_dir = Path(args[i + 1])
            elif flag == "--commandant":
                commandant = args[i + 1]
            elif flag == "--illustration":
                illustration = args[i + 1]
            else:
                out_name = args[i + 1]
            del args[i:i + 2]
    args = [a for a in args if a not in ("--refresh", "--no-clipboard", "--no-vault",
                                              "--sans-rapports", "--ecraser")]

    if len(args) != 1:
        error("Usage: lanceur.py homogeneise <decklist.txt> [--refresh] "
              "[--no-clipboard] [--no-vault] [--sortie DOSSIER] [--nom FICHIER] [--commandant NOM] "
              "[--illustration MOT]")
        sys.exit(1)

    in_path = Path(args[0])
    if not in_path.exists():
        error(f"Fichier introuvable : {in_path}")
        sys.exit(1)

    muted(f"Configuration des sets ({CONFIG_FILE.name}) : favoris "
          f"{', '.join(s.upper() for s in PREFERRED_SETS) or '—'} ; déconseillés "
          f"{', '.join(sorted(s.upper() for s in BANNED_SETS)) or '—'} ; bannis "
          f"{', '.join(sorted(s.upper() for s in HARD_BANNED_SETS)) or '—'} ; "
          f"terrains {LAND_FORCED_SET.upper()}.")
    download_bulk_file(force_refresh=force_refresh)
    motif_date, motif = art_search(illustration, refresh=force_refresh) if illustration else (None, None)
    primary_index, fallback_index = build_index(motif)

    deck = parse_deck(in_path)
    total = len(deck)

    custom_names = {k for k, v in get_shared_index_cached().items() if v.get("custom")}
    to_query = [e for e in deck if e["parsed"] and e["name"].lower() not in SKIP_NAMES
                and e["name"].lower() not in custom_names]
    info(f"{total} lignes au total, {len(to_query)} cartes à traiter "
         f"(repli en dernier recours seulement : "
         f"{', '.join(sorted(s.upper() for s in BANNED_SETS))} "
         f"+ impressions au cadre non-standard).\n")

    card_allowed = {}
    card_banned = {}

    # Union des clés des deux index, pour proposer des suggestions même si
    # le nom correct se trouve uniquement dans le pool de repli.
    all_index_keys = list(primary_index.keys()) + list(fallback_index.keys())

    for entry in to_query:
        name = entry["name"]
        allowed = lookup_prints(primary_index, name)
        banned = lookup_prints(fallback_index, name)
        card_allowed[name] = allowed
        card_banned[name] = banned
        if (allowed or banned) and name.lower() not in primary_index \
                and name.lower() not in fallback_index:
            real = resolve_alias(name)
            if real:
                info(f"Renommée/alias : \"{name}\" → \"{real}\" "
                     f"(trouvée via un nom alternatif Scryfall)")
        if not allowed and not banned:
            official = scryfall_fuzzy_name(name)
            if official and official.lower() != name.lower():
                warn(f"Introuvable : \"{name}\" — Scryfall propose : "
                     f"\"{official}\" (ajoute {{\"{name}\": \"{official}\"}} "
                     f"à RENAME_MAP si c'est bien la même carte)")
                continue
            suggestions = suggest_similar_names(all_index_keys, name)
            if suggestions:
                warn(f"Introuvable : \"{name}\" — as-tu voulu dire : "
                     f"{', '.join(suggestions)} ? (carte probablement "
                     f"renommée ; ajoute-la à RENAME_MAP si oui)")
            else:
                warn(f"Introuvable dans l'index : \"{name}\" "
                     f"(vérifie l'orthographe exacte)")

    without_motif = restricted = None
    if illustration:      # le motif passe avant la réduction des sets ; calcul sans motif pour le rapport
        without_motif = choose_coverage(card_allowed, card_banned, quiet=True)
        card_allowed_full = card_allowed
        card_allowed, restricted = restrict_to_motif(card_allowed, MOTIF_OK)
        info(f"Illustration « {illustration} » : {len(restricted)} carte(s) du deck limitée(s) à leurs "
             f"impressions avec ce motif.\n")
    res = choose_coverage(card_allowed, card_banned)
    coverage, fallback_used = res["coverage"], res["fallback_used"]
    priority_coverage, chosen_order = res["priority_coverage"], res["chosen_order"]
    banned_chosen_order = res["banned_chosen_order"]

    total_covered = len(coverage)
    total_cards = len(card_allowed)
    info(f"\n{total_covered}/{total_cards} cartes couvertes au total "
         f"({len(chosen_order)} set(s) autorisé(s) + "
         f"{len(banned_chosen_order)} set(s) banni(s) en dernier recours).")

    updated_lines = []
    entries = []                       # rapport en données (report_data) : une entrée par ligne du deck
    changed = unchanged = not_found = 0
    basics_changed = 0
    basics_missing = set()

    for entry in deck:
        if not entry["parsed"]:
            updated_lines.append(entry["raw"])
            entries.append({"etat": "non_parse", "brut": entry["raw"]})
            continue
        name = entry["name"]
        if name.lower() in custom_names:      # carte personnalisée : aucune impression Scryfall
            updated_lines.append(f"{entry['qty']} {name}")
            entries.append({"etat": "personnalisee", "carte": name})
            continue
        if name.lower() in SKIP_NAMES:
            forced_num = pick_forced_basic(name)
            if forced_num is None:
                updated_lines.append(entry["raw"])
                entries.append({"etat": "basique_absent", "carte": name, "set": LAND_FORCED_SET.upper()})
                basics_missing.add(name)
            else:
                new_raw = f"{entry['qty']} {name} ({LAND_FORCED_SET.upper()}) {forced_num}"
                updated_lines.append(new_raw)
                if (entry["set"].lower(), entry["num"]) == (LAND_FORCED_SET, forced_num):
                    entries.append({"etat": "basique_deja", "carte": name, "set": LAND_FORCED_SET.upper()})
                else:
                    entries.append({"etat": "basique_change", "carte": name, "avant": [entry["set"], entry["num"]],
                                    "apres": [LAND_FORCED_SET.upper(), forced_num]})
                    basics_changed += 1
            continue

        # valeurs de cette ligne-ci (un nom peut figurer sur plusieurs lignes)
        qty, cur_set, cur_num, raw = entry["qty"], entry["set"], entry["num"], entry["raw"]

        if name not in coverage and (name.lower() in NEVER_SKIPPED or name.split(" / ")[0].lower() in NEVER_SKIPPED):
            updated_lines.append(f"{qty} {name}")       # n'existe que sous un cadre jamais utilisé : sans impression
            entries.append({"etat": "sans_cadre", "carte": name})
            not_found += 1
            continue

        if name not in coverage:
            updated_lines.append(_strip_markers(raw))
            entries.append({"etat": "introuvable", "carte": name, "avant": [cur_set, cur_num]})
            not_found += 1
            continue

        new_set = coverage[name].upper()
        new_num = (card_banned[name].get(coverage[name])
                   if name in fallback_used
                   else card_allowed[name].get(coverage[name]))
        banni = name in fallback_used

        k = oracle_key(name)
        is_land_card = k in LAND_NAMES or k.split(" // ")[0] in LAND_NAMES
        # même set, autre impression : un terrain la change toujours ; un sort seulement si la sienne n'est pas
        # lisible ([[Cartes/Owlbear]] : AFR 331 showcase de l'export Moxfield gardée au lieu d'AFR 198)
        if (new_set == cur_set and new_num and cur_num != new_num
                and (is_land_card or not current_print_ok(k, cur_set, cur_num))):
            updated_lines.append(f"{qty} {RENAME_MAP.get(name, name)} ({new_set}) {new_num}")
            entries.append({"etat": "change_meme_set", "carte": name, "avant": [cur_set, cur_num],
                            "apres": [new_set, new_num], "banni": banni})
            changed += 1
        elif new_set == cur_set:
            updated_lines.append(_strip_markers(raw))
            entries.append({"etat": "optimal", "carte": name, "set": cur_set, "banni": banni})
            unchanged += 1
        else:
            updated_lines.append(f"{qty} {RENAME_MAP.get(name, name)} ({new_set}) {new_num}")
            entries.append({"etat": "change", "carte": name, "avant": [cur_set, cur_num], "apres": [new_set, new_num],
                            "banni": banni})
            changed += 1

    # Decklist à jour (copiée dans le presse-papier) : <racine>/decklist/<même nom
    # que le fichier de départ> ; fichiers secondaires : <racine>/rapports/.
    dest = out_dir or decklist_dir()
    dest.mkdir(parents=True, exist_ok=True)
    rep_dir = reports_dir()
    report_path = rep_dir / (in_path.stem + ".rapport.txt")
    updated_path = dest / (out_name or in_path.name)
    if updated_path.resolve() == in_path.resolve() and not ecraser:     # ne jamais écraser l'entrée
        updated_path = dest / (updated_path.stem + ".homogene" + updated_path.suffix)
    sets_path = rep_dir / (in_path.stem + ".sets_choisis.txt")
    illus_path = rep_dir / (in_path.stem + ".illustration.txt")

    if not sans_rapports:
        data = report_data(in_path.stem, entries, changed, unchanged, not_found, priority_coverage, chosen_order,
                           banned_chosen_order, total_covered, total_cards)
        sets_path.write_text(vt.sets_choisis_texte(data), encoding="utf-8")
        report_path.write_text(vt.homogeneisation_texte(data), encoding="utf-8")
        report_path.with_name(in_path.stem + ".homogeneisation.json").write_text(json.dumps(
            {"version": REPORT_JSON_VERSION, "commandant": commandant, "illustration": illustration, "rapport": data},
            ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        if illustration:
            illus_path.write_text("\n".join(illustration_report(
                illustration, motif_date, restricted, res, without_motif, card_allowed, card_allowed_full,
                card_banned, MOTIF_OK, MOTIF_REJECTED)) + "\n", encoding="utf-8")

    updated_lines = merge_duplicate_lines(updated_lines)   # ex. 18 + 5 Island devenues (SOS) 268
    if commandant:                       # son impression sert à la liste Tabletop Simulator du vault
        cmd_line, updated_lines = pop_commander(updated_lines, commandant)
        m = LINE_RE.match(cmd_line or "")
        if m:                            # config/commandants.json, éditable aussi depuis la page d'aperçu
            set_commander(updated_path.stem, m.group("name").strip(), m.group("set"), m.group("num"))
    with open(updated_path, "w", encoding="utf-8") as f:
        f.write("\n".join(updated_lines) + "\n")

    print("\n" + "=" * 60)
    success(f"Terminé : {changed} changements, {unchanged} déjà optimales, "
            f"{not_found} introuvables.")
    if FORCED_BASICS or basics_missing:
        info(f"Terrains de base forcés en {LAND_FORCED_SET.upper()} : {basics_changed} ligne(s) changée(s)"
             + (f" ; sans impression {LAND_FORCED_SET.upper()} : "
                f"{', '.join(sorted(basics_missing))}" if basics_missing else ""))
    else:
        warn(f"Aucun terrain de base du set {LAND_FORCED_SET.upper()} trouvé dans "
             f"le bulk : basiques laissés inchangés (essaie --refresh).")
    if not sans_rapports:
        info(f"Sets choisis      : {lien(sets_path)}")
        info(f"Rapport détaillé  : {lien(report_path)}")
        if illustration:
            info(f"Illustration      : {lien(illus_path)}")
    info(f"Decklist à jour   : {lien(updated_path)}")

    if not no_clipboard:
        how = copy_to_clipboard("\n".join(updated_lines) + "\n")
        if how:
            success(f"Decklist à jour copiée dans le presse-papier ({len(updated_lines)} "
                    f"lignes, via {how}) : colle-la directement dans Moxfield.")
        else:
            warn("Impossible de copier dans le presse-papier (aucun outil trouvé) : "
                 f"ouvre {updated_path} et copie son contenu.")

    return updated_path
