"""scryfall_bulk.py — modèle de l'index Scryfall : lecteur de ligne de decklist (LINE_RE) et conversion des
impressions du bulk en index (oracle et alias, jetons, images). Rien n'est lu ni téléchargé ici :
controleurs/donnees.py lit le fichier, nourrit ces fonctions et met leur résultat en cache.

Index partagé, dont chaque outil tire sa propre vue en mémoire :
  oracle[nom_en_minuscules] = {champs Oracle..., "prints": [impressions]}
  alias[nom_alternatif]     = nom Oracle (noms de saveur / noms imprimés)
"""

import hashlib
import inspect
import re
from collections.abc import Iterable
from typing import Any

# carte Scryfall (impression du bulk) ou carte de l'index ; oracle et alias : l'index partagé (docstring)
type Carte = dict[str, Any]
type Oracle = dict[str, Carte]
type Alias = dict[str, str]

# Ligne de decklist Moxfield (« 1x Sol Ring (CMM) 400 *F* *E* ») : set, numéro et marqueurs
# facultatifs. Seul lecteur de ligne du projet (manabase, homogeneise_sets, vault_obsidian).
LINE_RE = re.compile(
    r"^\s*(?P<qty>\d+)x?\s+(?P<name>.+?)"
    r"(?:\s+\((?P<set>[A-Za-z0-9]+)\)(?:\s+(?P<num>[^\s*]\S*))?)?"
    r"(?:\s+\*[A-Za-z]+\*)*\s*$"
)


def creature_subtypes(type_line: str) -> list[str]:
    """Types de créature d'une ligne de type (Merfolk, Time Lord), face avant ; vide hors créature / Kindred.
    Règle 205.3m : Time Lord est le seul type de créature en deux mots (la ligne de type sépare par des espaces)."""
    head, _, sub = type_line.split("//", 1)[0].partition("—")
    if not re.search(r"Creature|Kindred|Tribal", head):
        return []
    return [w.replace("_", " ") for w in sub.replace("Time Lord", "Time_Lord").split()]


def make_signature(*parts: object) -> str:
    """Empreinte du code et des réglages qui déterminent le contenu d'un index.
    Passe des fonctions (leur code source est hashé) et des constantes
    (leur repr est hashé) : si l'un change, l'index est reconstruit."""
    h = hashlib.sha256()
    for part in parts:
        if callable(part):
            h.update(inspect.getsource(part).encode("utf-8"))
        else:
            valeur = part
            if isinstance(part, (set, frozenset)):
                valeur = sorted(part)  # repr d'un set : ordre instable d'un lancement à l'autre
            elif isinstance(part, dict):
                valeur = sorted(part.items())
            h.update(repr(valeur).encode("utf-8"))
    return h.hexdigest()


def _price(c: Carte) -> float | None:
    """Prix USD (non-foil, sinon foil) d'une impression, ou None."""
    p = c.get("prices") or {}
    for k in ("usd", "usd_foil", "usd_etched"):
        try:
            if p.get(k):
                return float(p[k])
        except (TypeError, ValueError):
            pass
    return None


SKIP_LAYOUTS = {"art_series", "token", "double_faced_token", "emblem", "vanguard", "scheme", "planar"}


def front_type(c: Carte) -> str:
    """Ligne de type de la face avant d'une carte du bulk (« A // B » : A)."""
    return (c.get("type_line") or "").split(" // ")[0]


def build_shared(cards: Iterable[Carte]) -> tuple[Oracle, Alias]:
    """(oracle, alias) à partir des impressions du bulk (dict Scryfall) : cartes anglaises seulement, sans
    jetons ni cartes hors jeu (SKIP_LAYOUTS)."""
    oracle: Oracle = {}
    alias: Alias = {}
    for c in cards:
        if c.get("layout") in SKIP_LAYOUTS or c.get("lang", "en") != "en":
            continue  # jamais de carte non anglaise
        name = c.get("name", "")
        set_code = (c.get("set") or "").lower()
        if not (name and set_code):
            continue
        key = name.lower()
        info = oracle.get(key)
        # homonymes : une carte memorabilia ou funny (autre oracle_id) porte le nom d'une vraie carte. La légalité
        # vaut pour un oracle, pas pour une impression : l'entrée garde la carte légale en Commander et ses seules
        # impressions ; entre deux cartes non légales, la première lue
        if info is not None and info["oid"] and c.get("oracle_id") and c["oracle_id"] != info["oid"]:
            if info["legal"] or (c.get("legalities") or {}).get("commander") != "legal":
                continue
            info = None
        if info is None:
            faces = c.get("card_faces") or []
            text = c.get("oracle_text") or "\n".join(fc.get("oracle_text", "") for fc in faces)
            cost = c.get("mana_cost") or (faces[0].get("mana_cost", "") if faces else "")
            back_is_land = (
                c.get("layout") == "modal_dfc" and len(faces) > 1 and "Land" in (faces[1].get("type_line") or "")
            )
            info = oracle[key] = {
                "kw": list(c.get("keywords") or []),  # mots-clés officiels (liens du vault)
                "oid": c.get("oracle_id"),  # sert à relier les rulings (bulk « rulings »)
                "name": name,
                "type": front_type(c),
                "cost": cost,
                "cmc": c.get("cmc", 0) or 0,
                "power": c.get("power") or (faces[0].get("power") if faces else None),  # texte : "4", "*", "1+*"
                "text": text,
                "produced": set(c.get("produced_mana") or []),
                "identity": set(c.get("color_identity") or []),
                # hors des 99 même quand Scryfall les dit légales : Stickers et Attractions (Unfinity) vont dans des
                # piles à part ; le résultat d'une fusion (meld : Urza, Planeswalker) n'existe qu'en jeu. Règle écrite
                # ici et pas dans une fonction : la signature du cache (make_signature) relit build_shared
                "legal": (c.get("legalities") or {}).get("commander") == "legal"
                and not re.search(r"\b(?:Stickers|Attraction)\b", front_type(c))
                and not any(
                    p.get("component") == "meld_result" and p.get("name") == name for p in c.get("all_parts") or []
                ),
                "gc": bool(c.get("game_changer")),
                "edhrec": None,  # meilleur rang EDHREC des impressions (equilibrage.py)
                "mdfc_land": back_is_land,
                "prints": [],
            }
        rank = c.get("edhrec_rank")
        if rank and (info["edhrec"] is None or rank < info["edhrec"]):
            info["edhrec"] = rank
        info["prints"].append(
            {
                "set": set_code,
                "num": c.get("collector_number", ""),
                "frame": c.get("frame"),
                "border_color": c.get("border_color"),
                "full_art": bool(c.get("full_art")),
                "textless": bool(c.get("textless")),
                "frame_effects": c.get("frame_effects") or [],
                "finishes": c.get("finishes") or [],
                "promo_types": c.get("promo_types") or [],
                "digital": bool(c.get("digital")),
                "set_type": c.get("set_type") or "",
                "usd": _price(c),
            }
        )
        alts = {c.get("flavor_name"), c.get("printed_name")}
        for face in c.get("card_faces") or []:
            alts.add(face.get("flavor_name"))
            alts.add(face.get("printed_name"))
        for alt in alts:
            if alt and alt.lower() != key:
                alias.setdefault(alt.lower(), key)
    return oracle, alias


def add_custom_cards(data: tuple[Oracle, Alias], cards: dict[str, Carte]) -> tuple[Oracle, Alias]:
    """Ajoute les cartes personnalisées (lues par controleurs/donnees.py) à l'index (oracle, alias)."""
    oracle, alias = data
    changelings = [i for i in cards.values() if re.search(r"^\s*Changeling\b", i["text"], re.IGNORECASE | re.MULTILINE)]
    if changelings:  # changelin : tous les types de créature à la fois
        all_types = set()
        for ci in oracle.values():
            # carte non légale (B.F.M. : « The Biggest, Baddest... ») : pas de vrai type de créature
            if ci.get("legal", True) and "Land" not in ci.get("type", ""):
                all_types.update(creature_subtypes(ci.get("type", "")))
        for i in changelings:
            i["printed_type"] = i["type"]  # tags du vault : types écrits (Shapeshifter), pas les ~300
            head = i["type"].split("—", 1)[0].strip()
            own = [
                w for w in (i["type"].split("—", 1)[1].split() if "—" in i["type"] else []) if w.lower() != "changeling"
            ]
            i["type"] = head + " — " + " ".join(own + sorted(all_types - set(own)))
    for key, info in cards.items():
        oracle[key] = info  # une carte perso prime sur une carte Scryfall de même nom
    return oracle, alias


TOKEN_LAYOUTS = {"token", "double_faced_token", "emblem"}


# champs d'apparence d'une impression de jeton (esthetique.CRITERES)
LOOK = (
    "frame",
    "border_color",
    "full_art",
    "textless",
    "frame_effects",
    "finishes",
    "promo_types",
    "digital",
    "set_type",
)


def build_tokens(
    cards: Iterable[Carte],
) -> tuple[dict[tuple[str, str], list[tuple[str, str, str]]], dict[str, dict[str, Any]]]:
    """Jetons et emblèmes, à part de l'index partagé (qui les exclut) :
    links[(set, num) d'une carte] = [(jeton, set, num) de l'impression liée par Scryfall (all_parts)]
    (un lien all_parts compte s'il mène à une carte de TOKEN_LAYOUTS, quel que soit son « component »)
    prints[jeton] = {"name": nom, "prints": [(set, num)], "img": {(set, num): petite image},
                     "look": {(set, num): {champs d'apparence (LOOK)}}},
    jeton = oracle_id (ou nom, à défaut)."""
    raw_links: dict[tuple[str, str], list[str]] = {}
    by_id: dict[str | None, tuple[str, str, str]] = {}
    prints: dict[str, dict[str, Any]] = {}
    for c in cards:
        if c.get("lang", "en") != "en" or c.get("digital"):
            continue
        where = ((c.get("set") or "").lower(), c.get("collector_number", ""))
        if c.get("layout") in TOKEN_LAYOUTS:
            key = c.get("oracle_id") or c.get("name", "")
            by_id[c.get("id")] = (key,) + where
            tok = prints.setdefault(key, {"name": c.get("name", ""), "prints": [], "img": {}, "look": {}})
            tok["prints"].append(where)
            # apparence, pour les réglages esthétiques (esthetique.py) : mêmes champs que build_shared
            tok["look"][where] = {"set": where[0], **{k: c.get(k) for k in LOOK}}
            iu = c.get("image_uris") or ((c.get("card_faces") or [{}])[0].get("image_uris")) or {}
            tok["img"][where] = iu.get("small", "")
        else:
            # lien vers un jeton, quel que soit son libellé (The Ring est un « combo_piece »)
            ids = [p["id"] for p in c.get("all_parts") or [] if p.get("id") != c.get("id")]
            if ids:
                raw_links[where] = ids
    links = {}
    for where, ids in raw_links.items():
        found = [by_id[i] for i in ids if i in by_id]
        if found:
            links[where] = found
    return links, prints


def build_prints(cards: Iterable[Carte]) -> dict[tuple[str, str], tuple[Any, ...]]:
    """{(set, numéro): (nom du set, date de sortie, URL de la petite image, [[illustration_id, URL art_crop]])}.
    La grande image a la même URL avec /normal/ au lieu de /small/. Les illustrations sont données face par
    face (carte à deux faces : deux illustrations) ; le vault n'affiche qu'une fois une même illustration."""
    out = {}
    for c in cards:
        if c.get("layout") in SKIP_LAYOUTS or c.get("lang", "en") != "en":
            continue
        iu = c.get("image_uris") or ((c.get("card_faces") or [{}])[0].get("image_uris")) or {}
        faces = [c] if c.get("image_uris") else (c.get("card_faces") or [])
        arts = [
            [f.get("illustration_id", ""), f["image_uris"]["art_crop"]]
            for f in faces
            if (f.get("image_uris") or {}).get("art_crop")
        ]
        out[((c.get("set") or "").lower(), c.get("collector_number", ""))] = (
            c.get("set_name", ""),
            c.get("released_at", ""),
            iu.get("small", ""),
            arts,
        )
    return out


# Champs d'une carte Scryfall lus par _build_shared_raw (toujours présents sur une carte simple)
REQUIRED_FIELDS = (
    "name",
    "set",
    "collector_number",
    "lang",
    "layout",
    "type_line",
    "oracle_id",
    "cmc",
    "color_identity",
    "legalities",
    "frame",
    "border_color",
    "finishes",
    "prices",
    "set_type",
    "digital",
    "keywords",
    "game_changer",
)


def missing_fields(card: Carte) -> list[str]:
    """Champs de REQUIRED_FIELDS absents de la carte (format Scryfall modifié ?)."""
    return [f for f in REQUIRED_FIELDS if f not in card] + (
        [] if "commander" in (card.get("legalities") or {}) else ["legalities.commander"]
    )
