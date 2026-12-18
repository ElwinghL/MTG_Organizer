"""
mtgjson.py — complément MTGJSON de l'index Scryfall : ce que Scryfall ne donne pas.

  - saltiness EDHREC (edhrecSaltiness d'AtomicCards : à quel point la carte frustre la table, 0 à ~3) ;
  - decks Commander officiels où la carte apparaît (DeckList + un fichier par deck).

Le complément tient dans scryfall_data/mtgjson_complement.json (clé = nom Scryfall en minuscules). Il est
construit avec le téléchargement du bulk Scryfall ou --refresh, et reconstruit seulement si Meta.json annonce une nouvelle
version. AtomicCards (26 Mo compressé) n'est gardé que le temps de la construction. Les autres scripts ne
lisent jamais MTGJSON : ils trouvent c["salt"] et c["decks_officiels"] dans l'oracle (merge).
Source : https://mtgjson.com/api/v5/ (licence MIT).
"""
import json
import lzma
import sys
from concurrent.futures import ThreadPoolExecutor
from urllib.error import URLError
from urllib.request import Request, urlopen

import scryfall_bulk as sb

API = "https://mtgjson.com/api/v5/"
HEADERS = {"User-Agent": "MTG_Organizer/1.0"}
COMPLEMENT_FILE = sb.CACHE_FILE.with_name("mtgjson_complement.json")
DECK_TYPE = "Commander Deck"


def _get(path):
    try:
        with urlopen(Request(API + path, headers=HEADERS), timeout=60) as r:
            return r.read()
    except URLError as e:
        sys.exit(f"MTGJSON injoignable ({API + path}) : {e}")


def _get_json(path):
    raw = _get(path)
    return json.loads(lzma.decompress(raw) if path.endswith(".xz") else raw)


def build_complement(atomic, decks):
    """atomic : data d'AtomicCards {nom: [faces]} ; decks : [(entrée de DeckList, data du deck)].
    Renvoie {nom en minuscules: {"salt": float, "decks": [[nom, code, date]]}} (clés absentes si inconnues)."""
    out = {}
    for name, faces in atomic.items():
        salt = faces[0].get("edhrecSaltiness")
        if salt is not None:
            out[name.lower()] = {"salt": salt}
    for meta, deck in sorted(decks, key=lambda d: d[0]["releaseDate"]):
        names = {c["name"].lower() for part in ("commander", "mainBoard") for c in deck.get(part, ())}
        for n in names:
            out.setdefault(n, {}).setdefault("decks", []).append([meta["name"], meta["code"], meta["releaseDate"]])
    return out


def load():
    """Le complément {"version", "cartes"}, ou None s'il n'a jamais été construit."""
    if not COMPLEMENT_FILE.exists():
        return None
    with open(COMPLEMENT_FILE, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) or "version" not in data or "cartes" not in data:
        sys.exit(f"{COMPLEMENT_FILE} illisible : supprime-le et relance avec --refresh.")
    return data


def ensure(refresh=False, force=False):
    """Construit le complément s'il est absent ; avec refresh, le reconstruit si MTGJSON a une nouvelle version ;
    avec force, sans condition."""
    current = load()
    if current is not None and not refresh and not force:
        return
    version = _get_json("Meta.json")["data"]["version"]
    if current is not None and current["version"] == version and not force:
        print(sb._c("32", f"MTGJSON déjà à jour ({version})."), flush=True)
        return
    print(sb._c("36", f"MTGJSON {version} : téléchargement d'AtomicCards et des decks Commander officiels..."),
          flush=True)
    atomic = _get_json("AtomicCards.json.xz")["data"]
    metas = [d for d in _get_json("DeckList.json")["data"] if d["type"] == DECK_TYPE]
    with ThreadPoolExecutor(max_workers=8) as pool:      # 206 petits fichiers (~135 Ko)
        decks = list(pool.map(lambda m: (m, _get_json(f"decks/{m['fileName']}.json.xz")["data"]), metas))
    cartes = build_complement(atomic, decks)
    tmp = COMPLEMENT_FILE.with_suffix(".json.part")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"version": version, "cartes": cartes}, f, ensure_ascii=False)
    tmp.replace(COMPLEMENT_FILE)
    print(sb._c("32", f"Complément MTGJSON écrit : {len(cartes)} cartes, {len(decks)} decks officiels."), flush=True)


def merge(oracle):
    """Ajoute c["salt"] et c["decks_officiels"] aux cartes de l'oracle (sans effet si le complément est absent)."""
    data = load()
    if data is None:
        print(sb._c("33", "Complément MTGJSON absent : saltiness et decks officiels non affichés "
                          "(--refresh pour le construire)."), flush=True)
        return
    front = {k.split(" // ")[0]: c for k, c in oracle.items()}
    for key, extra in data["cartes"].items():
        # meld (« Bruna, the Fading Light // Brisela... »), Omen, noms doublés : MTGJSON joint des faces que
        # Scryfall n'a pas dans le nom ; la face avant désigne la carte
        c = oracle.get(key) or front.get(key.split(" // ")[0])
        if c is not None:
            if "salt" in extra:
                c["salt"] = extra["salt"]
            if "decks" in extra:
                c["decks_officiels"] = extra["decks"]
