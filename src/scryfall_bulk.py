#!/usr/bin/env python3
"""
scryfall_bulk.py — téléchargement et mise à jour (cache) de la base Scryfall.

Module partagé par homogeneise_sets.py et manabase.py, utilisable
aussi seul :

    lanceur.py scryfall              # télécharge si le cache est absent
    lanceur.py scryfall --refresh    # met à jour seulement si Scryfall a du neuf
    lanceur.py scryfall --force      # retélécharge sans condition
    lanceur.py scryfall --info       # affiche l'emplacement et l'âge du cache
    lanceur.py scryfall --sans-index # télécharge sans préparer l'index partagé
    lanceur.py scryfall --diagnostic # vérifie que l'API Scryfall répond (code 1 sinon)

Sans --sans-index, le script prépare AUSSI l'index partagé (lecture du fichier
compressé, une seule fois) : les autres scripts n'ont plus à l'indexer.

Deux niveaux de cache évitent tout travail inutile :
  1. le fichier bulk lui-même : `--refresh` ne retélécharge QUE si Scryfall a
     publié une version plus récente (champ updated_at, mémorisé à côté) ;
     `--force` (en ligne de commande ici) retélécharge sans condition ;
  2. l'INDEX PARTAGÉ (get_shared_index) : le bulk n'est parsé qu'une fois pour
     tous les scripts ; tant qu'il n'a pas changé, l'index est rechargé en
     une seconde. Chaque script en tire ensuite sa propre vue en mémoire.

Le cache (scryfall_default_cards.jsonl.gz, plusieurs centaines de Mo) est
stocké à côté de ce fichier : un seul exemplaire pour tous les scripts, quel
que soit le dossier d'où tu les lances. Si un ancien cache existe dans le
dossier courant et pas ici, il est réutilisé.

Depuis le 20 juillet 2026 Scryfall ne fournit plus que du JSONL compressé
(champ 'jsonl_download_uri'). Bibliothèque standard uniquement.
"""

import os
import sys
import time
import json
import gzip
import re
import pickle
import hashlib
import inspect
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen, Request

BULK_INFO_URL = "https://api.scryfall.com/bulk-data"
CACHE_NAME = "scryfall_default_cards.jsonl.gz"

# Ligne de decklist Moxfield (« 1x Sol Ring (CMM) 400 *F* *E* ») : set, numéro et marqueurs
# facultatifs. Seul lecteur de ligne du projet (manabase, homogeneise_sets, vault_obsidian).
LINE_RE = re.compile(
    r"^\s*(?P<qty>\d+)x?\s+(?P<name>.+?)"
    r"(?:\s+\((?P<set>[A-Za-z0-9]+)\)(?:\s+(?P<num>[^\s*]\S*))?)?"
    r"(?:\s+\*[A-Za-z]+\*)*\s*$")
HEADERS = {"User-Agent": "DeckTools/1.0", "Accept": "application/json"}

_USE_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")


def _c(code, s):
    return f"\033[{code}m{s}\033[0m" if _USE_COLOR else s


def creature_subtypes(type_line):
    """Types de créature d'une ligne de type (Merfolk, Time Lord), face avant ; vide hors créature / Kindred.
    Règle 205.3m : Time Lord est le seul type de créature en deux mots (la ligne de type sépare par des espaces)."""
    head, _, sub = type_line.split("//")[0].partition("—")
    if not re.search(r"Creature|Kindred|Tribal", head):
        return []
    return [w.replace("_", " ") for w in sub.replace("Time Lord", "Time_Lord").split()]


def lien(chemin):
    """Chemin cliquable (lien OSC 8 vers file://) si la sortie est un terminal, sinon le texte seul :
    rapports, presse-papier et sorties redirigées restent sans séquence d'échappement."""
    if not sys.stdout.isatty():
        return str(chemin)
    return f"\033]8;;{Path(chemin).resolve().as_uri()}\033\\{chemin}\033]8;;\033\\"


DATA_DIRNAME = "scryfall_data"      # données Scryfall
REPORTS_DIRNAME = "rapports"        # fichiers texte secondaires
CUSTOM_DIRNAME = "custom"           # cartes personnalisées (.txt), ajoutées à l'index
DECKLIST_DIRNAME = "decklist"       # listes finales (celles copiées dans le presse-papier)

_HERE = Path(__file__).resolve().parent
# Racine du projet : le dossier parent si les scripts sont dans un sous-dossier "src".
ROOT = _HERE.parent if _HERE.name.lower() == "src" else _HERE


def reports_dir(near=None):
    """<racine>/rapports (créé au besoin). `near` est ignoré (compatibilité)."""
    d = ROOT / REPORTS_DIRNAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def decklist_dir():
    """<racine>/decklist (créé au besoin)."""
    d = ROOT / DECKLIST_DIRNAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def deck_files():
    """Decklists de decklist/ (les rapports sont dans rapports/)."""
    return sorted(decklist_dir().glob("*.txt"))


def find_deck(arg, files=None):
    """Deck d'après un chemin existant, sinon un nom exact puis un début de nom (sans casse) dans
    decklist/. ValueError si aucun ou plusieurs."""
    if Path(arg).is_file():
        return Path(arg)
    files = deck_files() if files is None else files
    a = arg.lower().removesuffix(".txt")
    found = [p for p in files if p.stem.lower() == a] or [p for p in files if p.stem.lower().startswith(a)]
    if len(found) != 1:
        raise ValueError(f"deck « {arg} » : " + (", ".join(p.stem for p in found) if found else "aucun")
                         + ". Précise le nom.")
    return found[0]


def _default_cache_path():
    """<racine>/scryfall_data/scryfall_default_cards.jsonl.gz. Un ancien cache
    (à côté des scripts, à la racine ou dans le dossier courant) est déplacé là,
    avec ses fichiers annexes (.meta.json, index)."""
    data = ROOT / DATA_DIRNAME
    target = data / CACHE_NAME
    if not target.exists():
        for old_dir in (_HERE, ROOT, _HERE / DATA_DIRNAME, Path.cwd()):
            old = old_dir / CACHE_NAME
            if old.exists() and old_dir != data:
                data.mkdir(parents=True, exist_ok=True)
                for f in old_dir.glob(CACHE_NAME + "*"):
                    try:
                        f.replace(data / f.name)
                    except OSError:
                        pass
                break
    return target


CACHE_FILE = _default_cache_path()


META_FILE = CACHE_FILE.with_name(CACHE_FILE.name + ".meta.json")


def get_bulk_info():
    """Renvoie {'url', 'size', 'updated_at'} du fichier 'default_cards'."""
    req = Request(BULK_INFO_URL, headers=HEADERS)
    with urlopen(req, timeout=20) as resp:
        info = json.loads(resp.read().decode("utf-8"))
    for entry in info["data"]:
        if entry["type"] == "default_cards":
            url = entry.get("jsonl_download_uri") or entry.get("download_uri")
            if not url:
                raise RuntimeError(
                    "Ni 'jsonl_download_uri' ni 'download_uri' pour "
                    "default_cards. Champs : " + ", ".join(entry.keys()))
            return {"url": url,
                    "size": entry.get("size") or entry.get("compressed_size") or 0,
                    "updated_at": entry.get("updated_at")}
    raise RuntimeError("'default_cards' introuvable dans bulk-data.")


def _read_meta():
    try:
        return json.loads(META_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def download_bulk_file(force_refresh=False, force=False):
    """Télécharge le bulk si absent.
    - cache présent, sans option : réutilisé tel quel ;
    - force_refresh : retélécharge seulement si Scryfall a une version plus récente ;
    - force : retélécharge sans condition.
    Construit ou met à jour aussi le complément MTGJSON (mtgjson.ensure), selon les mêmes options."""
    import mtgjson          # import local : mtgjson importe ce module
    mtgjson.ensure(refresh=force_refresh, force=force)
    if CACHE_FILE.exists() and not force_refresh and not force:
        age_days = (time.time() - CACHE_FILE.stat().st_mtime) / 86400
        print(_c("36", f"Cache Scryfall : {CACHE_FILE} "
                       f"({CACHE_FILE.stat().st_size / 1e6:.0f} Mo, "
                       f"vieux de {age_days:.0f} j). "
                       f"--refresh pour mettre à jour.\n"), flush=True)
        return

    print(_c("36", "Interrogation de Scryfall (version du bulk data)..."), flush=True)
    meta = get_bulk_info()
    url, expected = meta["url"], meta["size"]

    if (CACHE_FILE.exists() and not force and meta["updated_at"]
            and _read_meta().get("updated_at") == meta["updated_at"]):
        print(_c("32", f"Déjà à jour (version Scryfall du {meta['updated_at']}). "
                       f"Aucun téléchargement.\n"), flush=True)
        return

    print(_c("36", f"Téléchargement de {expected / 1e6:.0f} Mo ..."), flush=True)
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = CACHE_FILE.with_suffix(CACHE_FILE.suffix + ".part")
    start, done = time.time(), 0
    with urlopen(Request(url, headers=HEADERS), timeout=60) as resp, \
            open(tmp, "wb") as out:
        while True:
            chunk = resp.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)
            done += len(chunk)
            speed = done / max(time.time() - start, 0.01) / 1e6
            pct = f"{done / expected * 100:5.1f}%" if expected else ""
            print(f"\r  {done / 1e6:6.1f} Mo / {expected / 1e6:.0f} Mo "
                  f"({pct}) — {speed:.1f} Mo/s", end="", flush=True)
    tmp.replace(CACHE_FILE)  # remplacement atomique : pas de cache à moitié écrit
    META_FILE.write_text(json.dumps({"updated_at": meta["updated_at"],
                                     "size": meta["size"]}), encoding="utf-8")
    print(_c("32", "\nTéléchargement terminé.\n"), flush=True)


RULINGS_FILE = CACHE_FILE.with_name("scryfall_rulings.json")
RULINGS_META = RULINGS_FILE.with_name(RULINGS_FILE.name + ".meta.json")
ART_CACHE_FILE = CACHE_FILE.with_name("illustrations.json")


def art_search(word, refresh=False):
    """(date, {(set, numéro)}) des impressions dont l'illustration porte l'étiquette Scryfall art:<mot>
    (Tagger : uniquement via l'API en ligne). Gardé dans illustrations.json : un mot déjà cherché ne
    repart pas en ligne, sauf refresh."""
    key = " ".join(word.lower().split())
    try:
        cache = json.loads(ART_CACHE_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        cache = {}
    except ValueError as e:         # ne jamais écraser un cache mal édité
        sys.exit(f"{ART_CACHE_FILE} invalide ({e}) : corrige ou supprime le fichier puis relance.")
    if key in cache and not refresh:
        e = cache[key]
        return e["date"], {(st, num) for _, st, num in e["prints"]}
    print(_c("36", f"Recherche Scryfall des illustrations « art:{key} »..."), flush=True)
    url = "https://api.scryfall.com/cards/search?" + urlencode({"q": f'art:"{key}"', "unique": "prints"})
    prints = []
    try:
        while url:
            try:
                with urlopen(Request(url, headers=HEADERS), timeout=30) as r:
                    page = json.loads(r.read().decode("utf-8"))
            except HTTPError as e:
                if e.code == 404:   # Scryfall répond 404 quand la recherche ne trouve rien
                    break
                raise
            prints += [[c["name"], c["set"], c["collector_number"]] for c in page.get("data", [])]
            url = page.get("next_page") if page.get("has_more") else None
            if url:
                time.sleep(0.1)     # limite de l'API Scryfall
    except (OSError, ValueError) as e:
        sys.exit(f"Recherche Scryfall art:{key} impossible ({e.__class__.__name__}: {e}) ; "
                 + ("cache inchangé" if key in cache else "aucun résultat en cache")
                 + " : vérifie la connexion puis relance.")
    cache[key] = {"date": time.strftime("%Y-%m-%d"), "prints": prints}
    ART_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    ART_CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return cache[key]["date"], {(st, num) for _, st, num in prints}


RULES_PAGE = "https://magic.wizards.com/en/rules"
COMP_RULES_FILE = CACHE_FILE.with_name("MagicCompRules.txt")
COMP_RULES_META = COMP_RULES_FILE.with_name(COMP_RULES_FILE.name + ".meta.json")


def download_comp_rules():
    """Texte des Comprehensive Rules (fichier TXT de Wizards), en cache dans scryfall_data/.
    Retéléchargé quand la page des règles publie un nouveau fichier (le nom porte la date).
    Sans réseau : le cache, avec un avertissement ; sans cache non plus : None."""
    try:
        with urlopen(Request(RULES_PAGE, headers=HEADERS), timeout=20) as resp:
            page = resp.read().decode("utf-8", "replace")
        m = re.search(r'https://media\.wizards\.com/[^"<>]+?\.txt', page)
        if not m:
            raise RuntimeError(f"lien du fichier TXT introuvable sur {RULES_PAGE} (page modifiée ?)")
        url = m.group(0).replace(" ", "%20")
        meta = json.loads(COMP_RULES_META.read_text(encoding="utf-8")) if COMP_RULES_META.exists() else {}
        if not COMP_RULES_FILE.exists() or meta.get("url") != url:
            print(_c("36", "Téléchargement des règles complètes (Wizards)..."), flush=True)
            with urlopen(Request(url, headers=HEADERS), timeout=60) as resp:
                raw = resp.read()
            COMP_RULES_FILE.parent.mkdir(parents=True, exist_ok=True)
            COMP_RULES_FILE.write_bytes(raw)
            COMP_RULES_META.write_text(json.dumps({"url": url}), encoding="utf-8")
    except (OSError, RuntimeError) as e:          # OSError couvre les erreurs réseau d'urllib
        if not COMP_RULES_FILE.exists():
            print(_c("33", f"⚠ Règles complètes indisponibles ({e.__class__.__name__}: {e}) : "
                           "notes de mots-clés sans texte de règle."), flush=True)
            return None
        print(_c("33", f"⚠ Règles complètes non vérifiées ({e.__class__.__name__}: {e}) : copie en cache utilisée."),
              flush=True)
    return COMP_RULES_FILE.read_text(encoding="utf-8-sig").replace("\r\n", "\n")


def download_rulings(force=False):
    """Télécharge le bulk « rulings » de Scryfall (UN seul fichier pour toutes les cartes)
    et le met en cache. Retélécharge seulement si Scryfall a une version plus récente.
    Renvoie {oracle_id: [{"date", "text"}]} ou None en cas d'échec."""
    try:
        req = Request(BULK_INFO_URL, headers=HEADERS)
        with urlopen(req, timeout=20) as resp:
            entries = json.loads(resp.read().decode("utf-8"))["data"]
        meta = next(e for e in entries if e["type"] == "rulings")
        fresh = (RULINGS_FILE.exists() and not force and
                 json.loads(RULINGS_META.read_text(encoding="utf-8")).get("updated_at")
                 == meta.get("updated_at")) if RULINGS_META.exists() else False
        if not fresh:
            print(_c("36", "Téléchargement des rulings (fichier bulk unique)..."), flush=True)
            uri = meta.get("jsonl_download_uri") or meta.get("download_uri")
            if not uri:
                raise RuntimeError("pas d'URL de téléchargement pour « rulings » (champs : "
                                   + ", ".join(meta.keys()) + ")")
            with urlopen(Request(uri, headers=HEADERS), timeout=120) as resp:
                raw = resp.read()
            if raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw)
            RULINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
            RULINGS_FILE.write_bytes(raw)
            RULINGS_META.write_text(json.dumps({"updated_at": meta.get("updated_at")}), encoding="utf-8")
    except Exception as e:
        if not RULINGS_FILE.exists():
            print(_c("33", f"⚠ Bulk des rulings indisponible ({e.__class__.__name__}: {e}) : "
                           f"repli sur l'API carte par carte (lent)."), flush=True)
            return None
    try:
        out = {}
        txt = RULINGS_FILE.read_text(encoding="utf-8").strip()
        # fichier JSON classique ([...]) ou JSON Lines (un objet par ligne)
        rows = json.loads(txt) if txt.startswith("[") else [
            json.loads(ln.rstrip(",")) for ln in txt.splitlines()
            if ln.strip() and ln.strip() not in ("[", "]")]
        for r in rows:
            out.setdefault(r["oracle_id"], []).append(
                {"date": r["published_at"], "text": r["comment"]})
        for v in out.values():
            v.sort(key=lambda x: x["date"])
        return out
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Cache d'index (mutualisé : chaque script y range l'index qu'il construit)
# ---------------------------------------------------------------------------

def make_signature(*parts):
    """Empreinte du code et des réglages qui déterminent le contenu d'un index.
    Passe des fonctions (leur code source est hashé) et des constantes
    (leur repr est hashé) : si l'un change, l'index est reconstruit."""
    h = hashlib.sha256()
    for part in parts:
        if callable(part):
            h.update(inspect.getsource(part).encode("utf-8"))
        else:
            if isinstance(part, (set, frozenset)):
                part = sorted(part)      # repr d'un set : ordre instable d'un lancement à l'autre
            elif isinstance(part, dict):
                part = sorted(part.items())
            h.update(repr(part).encode("utf-8"))
    return h.hexdigest()


def _price(c):
    """Prix USD (non-foil, sinon foil) d'une impression, ou None."""
    p = c.get("prices") or {}
    for k in ("usd", "usd_foil", "usd_etched"):
        try:
            if p.get(k):
                return float(p[k])
        except (TypeError, ValueError):
            pass
    return None


def _bulk_fingerprint():
    st = CACHE_FILE.stat()
    return (st.st_mtime_ns, st.st_size)


def _index_path(name):
    return CACHE_FILE.with_name(f"{CACHE_FILE.name}.{name}.idx")


def load_index(name, signature):
    """Renvoie l'index mis en cache, ou None s'il est absent / périmé
    (bulk modifié, ou code/réglages différents)."""
    path = _index_path(name)
    if not path.exists() or not CACHE_FILE.exists():
        return None
    try:
        with open(path, "rb") as f:
            blob = pickle.load(f)
        if blob.get("bulk") == _bulk_fingerprint() and blob.get("sig") == signature:
            return blob["data"]
    except Exception:
        pass
    return None


def save_index(name, signature, data):
    path = _index_path(name)
    tmp = path.with_suffix(path.suffix + ".part")
    try:
        with open(tmp, "wb") as f:
            pickle.dump({"bulk": _bulk_fingerprint(), "sig": signature, "data": data},
                        f, protocol=pickle.HIGHEST_PROTOCOL)
        tmp.replace(path)
    except Exception as e:  # le cache d'index est facultatif
        print(_c("33", f"(cache d'index non écrit : {e})"), flush=True)



# ---------------------------------------------------------------------------
# Index PARTAGÉ : le fichier bulk n'est parsé qu'une fois pour tous les scripts
# ---------------------------------------------------------------------------
# Les gros fichiers JSON ne sont lus qu'ici. Chaque script en tire sa propre
# vue (en mémoire, instantané) à partir de cet index :
#   oracle[nom_en_minuscules] = {champs Oracle..., "prints": [impressions]}
#   alias[nom_alternatif]     = nom Oracle (noms de saveur / noms imprimés)
SKIP_LAYOUTS = {"art_series", "token", "double_faced_token", "emblem",
                "vanguard", "scheme", "planar"}


def _front_type(c):
    return (c.get("type_line") or "").split(" // ")[0]


def _build_shared_raw():
    print(_c("36", f"Indexation de {CACHE_FILE} (une seule fois pour tous les "
                   f"scripts, 10-30 s)..."), flush=True)
    t0 = time.time()
    oracle, alias = {}, {}
    n_prints = 0
    with gzip.open(CACHE_FILE, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip().rstrip(",")
            if not line or line in ("[", "]"):
                continue
            try:
                c = json.loads(line)
            except json.JSONDecodeError:
                continue
            if c.get("layout") in SKIP_LAYOUTS or c.get("lang", "en") != "en":
                continue   # jamais de carte non anglaise
            name = c.get("name", "")
            set_code = (c.get("set") or "").lower()
            if not (name and set_code):
                continue
            key = name.lower()
            info = oracle.get(key)
            if info is None:
                faces = c.get("card_faces") or []
                text = c.get("oracle_text") or "\n".join(
                    fc.get("oracle_text", "") for fc in faces)
                cost = c.get("mana_cost") or (faces[0].get("mana_cost", "") if faces else "")
                back_is_land = (c.get("layout") == "modal_dfc" and len(faces) > 1
                                and "Land" in (faces[1].get("type_line") or ""))
                info = oracle[key] = {
                    "kw": list(c.get("keywords") or []),   # mots-clés officiels (liens du vault)
                    "oid": c.get("oracle_id"),       # sert à relier les rulings (bulk « rulings »)
                    "name": name,
                    "type": _front_type(c),
                    "cost": cost,
                    "cmc": c.get("cmc", 0) or 0,
                    "power": c.get("power") or (faces[0].get("power") if faces else None),   # texte : "4", "*", "1+*"
                    "text": text,
                    "produced": set(c.get("produced_mana") or []),
                    "identity": set(c.get("color_identity") or []),
                    "legal": (c.get("legalities") or {}).get("commander") == "legal",
                    "gc": bool(c.get("game_changer")),
                    "edhrec": None,                  # meilleur rang EDHREC des impressions (equilibrage.py)
                    "mdfc_land": back_is_land,
                    "prints": [],
                }
            rank = c.get("edhrec_rank")
            if rank and (info["edhrec"] is None or rank < info["edhrec"]):
                info["edhrec"] = rank
            info["prints"].append({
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
            })
            n_prints += 1
            alts = {c.get("flavor_name"), c.get("printed_name")}
            for face in c.get("card_faces") or []:
                alts.add(face.get("flavor_name"))
                alts.add(face.get("printed_name"))
            for alt in alts:
                if alt and alt.lower() != key:
                    alias.setdefault(alt.lower(), key)
    print(_c("90", f"  {len(oracle)} cartes, {n_prints} impressions "
                   f"({time.time() - t0:.0f} s)."), flush=True)
    return oracle, alias


def _add_custom_cards(data):
    """Ajoute les cartes personnalisées du dossier custom/ (relues à chaque lancement :
    pas besoin de reconstruire l'index Scryfall quand on les modifie)."""
    oracle, alias = data
    try:
        from cartes_custom import load_custom_cards
    except ImportError:
        return data
    cards, errors = load_custom_cards(ROOT / CUSTOM_DIRNAME)
    changelings = [i for i in cards.values()
                   if re.search(r"^\s*Changeling\b", i["text"], re.I | re.M)]
    if changelings:                 # changelin : tous les types de créature à la fois
        all_types = set()
        for ci in oracle.values():
            # carte non légale (B.F.M. : « The Biggest, Baddest... ») : pas de vrai type de créature
            if ci.get("legal", True) and "Land" not in ci.get("type", ""):
                all_types.update(creature_subtypes(ci.get("type", "")))
        for i in changelings:
            i["printed_type"] = i["type"]   # tags du vault : types écrits (Shapeshifter), pas les ~300
            head = i["type"].split("—", 1)[0].strip()
            own = [w for w in (i["type"].split("—", 1)[1].split() if "—" in i["type"] else [])
                   if w.lower() != "changeling"]
            i["type"] = head + " — " + " ".join(own + sorted(all_types - set(own)))
    for key, info in cards.items():
        oracle[key] = info          # une carte perso prime sur une carte Scryfall de même nom
    for e in errors:
        print(_c("33", f"  Carte personnalisée ignorée : {e}"), flush=True)
    if cards:
        print(_c("36", f"  {len(cards)} carte(s) personnalisée(s) chargée(s) depuis "
                       f"{CUSTOM_DIRNAME}/ : {', '.join(i['name'] for i in cards.values())}\n"),
              flush=True)
    return oracle, alias


def get_shared_index(force=False):
    """Renvoie (oracle, alias) + cartes personnalisées. Reconstruit seulement si le bulk a changé
    (ou si force=True). Télécharge le bulk s'il est absent."""
    if not CACHE_FILE.exists():
        print(_c("33", "Fichier Scryfall absent : téléchargement automatique."), flush=True)
        download_bulk_file()
    sig = make_signature(_build_shared_raw, _front_type, SKIP_LAYOUTS)
    data = None if force else load_index("shared", sig)
    if data is not None:
        print(_c("32", "Index Scryfall rechargé depuis le cache partagé "
                       "(bulk inchangé) : indexation sautée.\n"), flush=True)
    else:
        data = _build_shared_raw()
        save_index("shared", sig, data)
    import mtgjson
    mtgjson.merge(data[0])
    return _add_custom_cards(data)


TOKEN_LAYOUTS = {"token", "double_faced_token", "emblem"}


def _build_token_raw():
    """Jetons et emblèmes, à part de l'index partagé (qui les exclut) :
    links[(set, num) d'une carte] = [(jeton, set, num) de l'impression liée par Scryfall (all_parts)]
    (un lien all_parts compte s'il mène à une carte de TOKEN_LAYOUTS, quel que soit son « component »)
    prints[jeton] = {"name": nom, "prints": [(set, num)], "img": {(set, num): petite image}},
    jeton = oracle_id (ou nom, à défaut)."""
    print(_c("36", "Indexation des jetons (une seule fois par fichier Scryfall)..."), flush=True)
    raw_links, by_id, prints = {}, {}, {}
    with gzip.open(CACHE_FILE, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip().rstrip(",")
            if not line or line in ("[", "]"):
                continue
            try:
                c = json.loads(line)
            except json.JSONDecodeError:
                continue
            if c.get("lang", "en") != "en" or c.get("digital"):
                continue
            where = ((c.get("set") or "").lower(), c.get("collector_number", ""))
            if c.get("layout") in TOKEN_LAYOUTS:
                key = c.get("oracle_id") or c.get("name", "")
                by_id[c.get("id")] = (key,) + where
                tok = prints.setdefault(key, {"name": c.get("name", ""), "prints": [], "img": {}})
                tok["prints"].append(where)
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


def get_token_index():
    """(links, prints) des jetons, voir _build_token_raw. Reconstruit seulement si le bulk a changé."""
    if not CACHE_FILE.exists():
        download_bulk_file()
    sig = make_signature(_build_token_raw, TOKEN_LAYOUTS)
    data = load_index("tokens", sig)
    if data is None:
        data = _build_token_raw()
        save_index("tokens", sig, data)
    return data


def _build_print_raw():
    """{(set, numéro): (nom du set, date de sortie, URL de la petite image, [[illustration_id, URL art_crop]])}.
    La grande image a la même URL avec /normal/ au lieu de /small/. Les illustrations sont données face par
    face (carte à deux faces : deux illustrations) ; le vault n'affiche qu'une fois une même illustration."""
    print(_c("36", "Indexation des images (une seule fois par fichier Scryfall)..."), flush=True)
    out = {}
    with gzip.open(CACHE_FILE, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip().rstrip(",")
            if not line or line in ("[", "]"):
                continue
            try:
                c = json.loads(line)
            except json.JSONDecodeError:
                continue
            if c.get("layout") in SKIP_LAYOUTS or c.get("lang", "en") != "en":
                continue
            iu = c.get("image_uris") or ((c.get("card_faces") or [{}])[0].get("image_uris")) or {}
            faces = [c] if c.get("image_uris") else (c.get("card_faces") or [])
            arts = [[f.get("illustration_id", ""), f["image_uris"]["art_crop"]]
                    for f in faces if (f.get("image_uris") or {}).get("art_crop")]
            out[((c.get("set") or "").lower(), c.get("collector_number", ""))] = (
                c.get("set_name", ""), c.get("released_at", ""), iu.get("small", ""), arts)
    return out


def get_print_index():
    """Index de _build_print_raw. Reconstruit seulement si le bulk a changé."""
    if not CACHE_FILE.exists():
        download_bulk_file()
    sig = make_signature(_build_print_raw, SKIP_LAYOUTS)
    data = load_index("prints", sig)
    if data is None:
        data = _build_print_raw()
        save_index("prints", sig, data)
    return data


# Champs d'une carte Scryfall lus par _build_shared_raw (toujours présents sur une carte simple)
REQUIRED_FIELDS = ("name", "set", "collector_number", "lang", "layout", "type_line", "oracle_id",
                   "cmc", "color_identity", "legalities", "frame", "border_color", "finishes",
                   "prices", "set_type", "digital", "keywords", "game_changer")


def missing_fields(card):
    """Champs de REQUIRED_FIELDS absents de la carte (format Scryfall modifié ?)."""
    return [f for f in REQUIRED_FIELDS if f not in card] + (
        [] if "commander" in (card.get("legalities") or {}) else ["legalities.commander"])


def diagnostic():
    """Vérifie, sans rien télécharger, que tout ce que le projet utilise chez Scryfall répond.
    Renvoie True si tout est OK."""
    ok = True

    def check(label, fn):
        nonlocal ok
        t0 = time.time()
        try:
            detail = fn()
            print(_c("32", "  OK    ") + f"{label} ({(time.time() - t0) * 1000:.0f} ms)"
                  + (f" : {detail}" if detail else ""), flush=True)
            return True
        except Exception as e:
            ok = False
            print(_c("31", "  ECHEC ") + f"{label} : {e.__class__.__name__}: {e}", flush=True)
            return False
        finally:
            time.sleep(0.1)  # courtoisie envers l'API (limite ~10 req/s)

    def get_json(url):
        with urlopen(Request(url, headers=HEADERS), timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))

    def head(url):
        if not url:
            raise RuntimeError("pas d'URL de téléchargement")
        with urlopen(Request(url, headers=HEADERS, method="HEAD"), timeout=20) as r:
            return f"HTTP {r.status}, {int(r.headers.get('Content-Length') or 0) / 1e6:.0f} Mo"

    print(_c("36", "Diagnostic Scryfall"), flush=True)
    bulk = {}

    def bulk_list():
        for e in get_json(BULK_INFO_URL)["data"]:
            bulk[e["type"]] = e
        miss = [t for t in ("default_cards", "rulings") if t not in bulk]
        if miss:
            raise RuntimeError("entrées absentes : " + ", ".join(miss))
        return "default_cards du " + str(bulk["default_cards"].get("updated_at"))

    if check("Liste des fichiers bulk (api.scryfall.com/bulk-data)", bulk_list):
        for t in ("default_cards", "rulings"):
            uri = bulk[t].get("jsonl_download_uri") or bulk[t].get("download_uri")
            check(f"Fichier bulk « {t} » (sans le télécharger)", lambda: head(uri))
        local = _read_meta().get("updated_at")
        if not CACHE_FILE.exists():
            print(_c("33", "  INFO  ") + "pas de cache local : lance « Données Scryfall »")
        elif local != bulk["default_cards"].get("updated_at"):
            print(_c("33", "  INFO  ") + f"cache local du {local} : une version plus récente "
                  "existe (--refresh)")

    card = {}

    def card_format():
        card.update(get_json("https://api.scryfall.com/cards/named?exact=Sol%20Ring"))
        miss = missing_fields(card)
        if miss:
            raise RuntimeError("champs disparus : " + ", ".join(miss))
        return f"{len(REQUIRED_FIELDS)} champs attendus présents"

    if check("Recherche par nom et format des cartes (cards/named)", card_format):
        check("Rulings d'une carte (repli API)", lambda: "%d ruling(s)" % len(get_json(
            f"https://api.scryfall.com/cards/{card['set']}/{card['collector_number']}/rulings")["data"]))
    print(_c("32" if ok else "31", "Scryfall disponible." if ok else
             "Scryfall indisponible ou modifié : voir les échecs ci-dessus."), flush=True)
    return ok


def main(argv):
    """Entrée « Données Scryfall » du lanceur : téléchargement (--refresh, --force), --info, --diagnostic."""
    if "--diagnostic" in argv:
        sys.exit(0 if diagnostic() else 1)
    if "--info" in argv:
        if CACHE_FILE.exists():
            age = (time.time() - CACHE_FILE.stat().st_mtime) / 86400
            print(f"{CACHE_FILE} — {CACHE_FILE.stat().st_size / 1e6:.0f} Mo, "
                  f"vieux de {age:.0f} jour(s)")
            m = _read_meta()
            if m:
                print(f"Version Scryfall : {m.get('updated_at')}")
            for idx in sorted(CACHE_FILE.parent.glob(CACHE_FILE.name + ".*.idx")):
                print(f"Index en cache : {idx.name} ({idx.stat().st_size / 1e6:.0f} Mo)")
        else:
            print(f"Pas de cache (sera créé ici : {CACHE_FILE})")
    else:
        download_bulk_file(force_refresh="--refresh" in argv,
                           force="--force" in argv)
        if "--sans-index" not in argv:
            # Prépare tout de suite l'index partagé : les autres scripts
            # (manabase, homogeneise_sets, apercu_prints, lanceur) démarrent
            # ensuite instantanément, sans indexation au premier lancement.
            t0 = time.time()
            oracle, alias = get_shared_index()
            n = sum(len(v["prints"]) for v in oracle.values())
            print(_c("32", f"Index prêt : {len(oracle)} cartes, {n} impressions "
                           f"({time.time() - t0:.0f} s). Les autres scripts sont prêts."))
