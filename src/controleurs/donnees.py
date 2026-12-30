"""Contrôleur des données : seul code qui télécharge ou lit les données externes (Scryfall, Wizards, MTGJSON), tient
leurs caches dans scryfall_data/, lit les cartes maison de custom/ et connaît les dossiers decklist/ et rapports/.
Les modèles reçoivent ce qu'il charge : scryfall_bulk convertit les impressions du bulk en index, mtgjson fusionne
le complément, cartes_custom lit le texte d'une carte maison.

Entrée « Données Scryfall » (main) :

    lanceur.py scryfall              # télécharge si le cache est absent
    lanceur.py scryfall --refresh    # met à jour seulement si Scryfall a du neuf
    lanceur.py scryfall --force      # retélécharge sans condition
    lanceur.py scryfall --info       # affiche l'emplacement et l'âge du cache
    lanceur.py scryfall --sans-index # télécharge sans préparer l'index partagé
    lanceur.py scryfall --diagnostic # vérifie que l'API Scryfall répond (code 1 sinon)

Sans --sans-index, l'entrée prépare AUSSI l'index partagé (lecture du fichier compressé, une seule fois) : les
autres outils n'ont plus à l'indexer.

Deux niveaux de cache évitent tout travail inutile :
  1. le fichier bulk lui-même : `--refresh` ne retélécharge QUE si Scryfall a
     publié une version plus récente (champ updated_at, mémorisé à côté) ;
     `--force` retélécharge sans condition ;
  2. l'INDEX PARTAGÉ (get_shared_index) : le bulk n'est parsé qu'une fois pour
     tous les outils ; tant qu'il n'a pas changé (ni le code qui le convertit), l'index est rechargé en
     une seconde. Chaque outil en tire ensuite sa propre vue en mémoire.

Depuis le 20 juillet 2026 Scryfall ne fournit plus que du JSONL compressé
(champ 'jsonl_download_uri'). Bibliothèque standard uniquement.
"""

import argparse
import functools
import gzip
import http.client
import json
import lzma
import os
import pickle
import re
import sys
import time
import zlib
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Literal, cast, overload
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

import cartes_custom
import mtgjson
import scryfall_bulk as sb
import vues.messages as vm

BULK_INFO_URL = "https://api.scryfall.com/bulk-data"
CACHE_NAME = "scryfall_default_cards.jsonl.gz"
HEADERS = {"User-Agent": "DeckTools/1.0", "Accept": "application/json"}

DATA_DIRNAME = "scryfall_data"  # données Scryfall
REPORTS_DIRNAME = "rapports"  # fichiers texte secondaires
CUSTOM_DIRNAME = "custom"  # cartes personnalisées (.txt), ajoutées à l'index
DECKLIST_DIRNAME = "decklist"  # listes finales (celles copiées dans le presse-papier)

ROOT = Path(__file__).resolve().parents[2]

type Index = tuple[sb.Oracle, sb.Alias]
# (liens, impressions) des jetons : scryfall_bulk.build_tokens
type Jetons = tuple[dict[tuple[str, str], list[tuple[str, str, str]]], dict[str, dict[str, Any]]]
type Rulings = dict[str, list[dict[str, str]]]


def reports_dir() -> Path:
    """<racine>/rapports (créé au besoin)."""
    d = ROOT / REPORTS_DIRNAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def decklist_dir() -> Path:
    """<racine>/decklist (créé au besoin)."""
    d = ROOT / DECKLIST_DIRNAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def deck_files() -> list[Path]:
    """Decklists de decklist/ (les rapports sont dans rapports/)."""
    return sorted(decklist_dir().glob("*.txt"))


def find_deck(arg: str, files: Sequence[Path] | None = None) -> Path:
    """Deck d'après un chemin existant, sinon un nom exact puis un début de nom (sans casse) dans
    decklist/. ValueError si aucun ou plusieurs."""
    if Path(arg).is_file():
        return Path(arg)
    files = deck_files() if files is None else files
    a = arg.lower().removesuffix(".txt")
    found = [p for p in files if p.stem.lower() == a] or [p for p in files if p.stem.lower().startswith(a)]
    if len(found) != 1:
        raise ValueError(
            f"deck « {arg} » : " + (", ".join(p.stem for p in found) if found else "aucun") + ". Précise le nom."
        )
    return found[0]


CACHE_FILE = ROOT / DATA_DIRNAME / CACHE_NAME
META_FILE = CACHE_FILE.with_name(CACHE_FILE.name + ".meta.json")


def get_bulk_info() -> dict[str, Any]:
    """Renvoie {'url', 'size', 'updated_at'} du fichier 'default_cards'."""
    req = Request(BULK_INFO_URL, headers=HEADERS)
    with urlopen(req, timeout=20) as resp:
        info = json.loads(resp.read().decode("utf-8"))
    for entry in info["data"]:
        if entry["type"] == "default_cards":
            url = entry.get("jsonl_download_uri") or entry.get("download_uri")
            if not url:
                raise RuntimeError(
                    "Ni 'jsonl_download_uri' ni 'download_uri' pour default_cards. Champs : " + ", ".join(entry.keys())
                )
            return {
                "url": url,
                "size": entry.get("size") or entry.get("compressed_size") or 0,
                "updated_at": entry.get("updated_at"),
            }
    raise RuntimeError("'default_cards' introuvable dans bulk-data.")


def _read_meta() -> dict[str, Any]:
    try:
        return json.loads(META_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):  # méta absente ou abîmée : traitée comme inconnue, le bulk est retéléchargé
        return {}


def download_bulk_file(*, force_refresh: bool = False, force: bool = False) -> None:
    """Télécharge le bulk si absent.
    - cache présent, sans option : réutilisé tel quel ;
    - force_refresh : retélécharge seulement si Scryfall a une version plus récente ;
    - force : retélécharge sans condition.
    Construit ou met à jour aussi le complément MTGJSON (ensure_complement), selon les mêmes options."""
    ensure_complement(refresh=force_refresh, force=force)
    if CACHE_FILE.exists() and not force_refresh and not force:
        age_days = (time.time() - CACHE_FILE.stat().st_mtime) / 86400
        vm.dire(
            "info",
            f"Cache Scryfall : {CACHE_FILE} "
            f"({CACHE_FILE.stat().st_size / 1e6:.0f} Mo, "
            f"vieux de {age_days:.0f} j). "
            f"--refresh pour mettre à jour.\n",
        )
        return

    vm.dire("info", "Interrogation de Scryfall (version du bulk data)...")
    meta = get_bulk_info()
    url, expected = meta["url"], meta["size"]

    if (
        CACHE_FILE.exists()
        and not force
        and meta["updated_at"]
        and _read_meta().get("updated_at") == meta["updated_at"]
    ):
        vm.dire("success", f"Déjà à jour (version Scryfall du {meta['updated_at']}). Aucun téléchargement.\n")
        return

    vm.dire("info", f"Téléchargement de {expected / 1e6:.0f} Mo ...")
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = CACHE_FILE.with_suffix(CACHE_FILE.suffix + ".part")
    start, done = time.time(), 0
    try:
        with urlopen(Request(url, headers=HEADERS), timeout=60) as resp, tmp.open("wb") as out:
            while True:
                chunk = resp.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                done += len(chunk)
                speed = done / max(time.time() - start, 0.01) / 1e6
                pct = f"{done / expected * 100:5.1f}%" if expected else ""
                vm.ecrire(f"\r  {done / 1e6:6.1f} Mo / {expected / 1e6:.0f} Mo ({pct}) — {speed:.1f} Mo/s", fin="")
            # connexion fermée trop tôt : http.client rend b"" sans erreur, resp.length compte les octets manquants
            if resp.length:
                raise OSError(
                    f"téléchargement tronqué ({resp.length} octets manquants) : cache inchangé, relance --refresh"
                )
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    tmp.replace(CACHE_FILE)  # remplacement atomique : pas de cache à moitié écrit
    META_FILE.write_text(json.dumps({"updated_at": meta["updated_at"], "size": meta["size"]}), encoding="utf-8")
    vm.dire("success", "\nTéléchargement terminé.\n")


RULINGS_FILE = CACHE_FILE.with_name("scryfall_rulings.json")
RULINGS_META = RULINGS_FILE.with_name(RULINGS_FILE.name + ".meta.json")
ART_CACHE_FILE = CACHE_FILE.with_name("illustrations.json")


def art_search(word: str, *, refresh: bool = False) -> tuple[str, set[tuple[str, str]]]:
    """(date, {(set, numéro)}) des impressions dont l'illustration porte l'étiquette Scryfall art:<mot>
    (Tagger : uniquement via l'API en ligne). Gardé dans illustrations.json : un mot déjà cherché ne
    repart pas en ligne, sauf refresh."""
    key = " ".join(word.lower().split())
    try:
        cache = json.loads(ART_CACHE_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        cache = {}
    except ValueError as e:  # ne jamais écraser un cache mal édité
        sys.exit(f"{ART_CACHE_FILE} invalide ({e}) : corrige ou supprime le fichier puis relance.")
    if key in cache and not refresh:
        entree = cache[key]
        return entree["date"], {(st, num) for _, st, num in entree["prints"]}
    vm.dire("info", f"Recherche Scryfall des illustrations « art:{key} »...")
    url: str | None = "https://api.scryfall.com/cards/search?" + urlencode({"q": f'art:"{key}"', "unique": "prints"})
    prints: list[list[str]] = []
    try:
        while url:
            try:
                with urlopen(Request(url, headers=HEADERS), timeout=30) as r:
                    page = json.loads(r.read().decode("utf-8"))
            except HTTPError as e:
                if e.code == 404:  # Scryfall répond 404 quand la recherche ne trouve rien
                    break
                raise
            prints += [[c["name"], c["set"], c["collector_number"]] for c in page.get("data", [])]
            url = page.get("next_page") if page.get("has_more") else None
            if url:
                time.sleep(0.1)  # limite de l'API Scryfall
    except (OSError, ValueError) as e:
        sys.exit(
            f"Recherche Scryfall art:{key} impossible ({e.__class__.__name__}: {e}) ; "
            + ("cache inchangé" if key in cache else "aucun résultat en cache")
            + " : vérifie la connexion puis relance."
        )
    cache[key] = {"date": time.strftime("%Y-%m-%d"), "prints": prints}
    ART_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    ART_CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return cache[key]["date"], {(st, num) for _, st, num in prints}


def scryfall_fuzzy_name(card_name: str) -> str | None:
    """Dernier recours : demande à l'API Scryfall (1 requête, uniquement pour
    les cartes introuvables) quel est le nom officiel le plus proche."""
    try:
        url = "https://api.scryfall.com/cards/named?fuzzy=" + quote(card_name)
        with urlopen(Request(url, headers=HEADERS), timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        time.sleep(0.12)  # courtoisie envers l'API (limite ~10 req/s)
        return data.get("name")
    # réseau (OSError couvre urllib ; réponse coupée : HTTPException) ou réponse illisible : pas de suggestion
    except (OSError, ValueError, http.client.HTTPException):
        return None


RULES_PAGE = "https://magic.wizards.com/en/rules"
COMP_RULES_FILE = CACHE_FILE.with_name("MagicCompRules.txt")
COMP_RULES_META = COMP_RULES_FILE.with_name(COMP_RULES_FILE.name + ".meta.json")


def download_comp_rules() -> str | None:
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
            vm.dire("info", "Téléchargement des règles complètes (Wizards)...")
            with urlopen(Request(url, headers=HEADERS), timeout=60) as resp:
                raw = resp.read()
            COMP_RULES_FILE.parent.mkdir(parents=True, exist_ok=True)
            COMP_RULES_FILE.write_bytes(raw)
            COMP_RULES_META.write_text(json.dumps({"url": url}), encoding="utf-8")
    except (OSError, RuntimeError) as e:  # OSError couvre les erreurs réseau d'urllib
        if not COMP_RULES_FILE.exists():
            vm.dire(
                "warn",
                f"⚠ Règles complètes indisponibles ({e.__class__.__name__}: {e}) : "
                "notes de mots-clés sans texte de règle.",
            )
            return None
        vm.dire("warn", f"⚠ Règles complètes non vérifiées ({e.__class__.__name__}: {e}) : copie en cache utilisée.")
    return COMP_RULES_FILE.read_text(encoding="utf-8-sig").replace("\r\n", "\n")


def download_rulings(*, force: bool = False) -> Rulings | None:
    """Télécharge le bulk « rulings » de Scryfall (UN seul fichier pour toutes les cartes)
    et le met en cache. Retélécharge seulement si Scryfall a une version plus récente.
    Renvoie {oracle_id: [{"date", "text"}]} ou None en cas d'échec."""
    try:
        req = Request(BULK_INFO_URL, headers=HEADERS)
        with urlopen(req, timeout=20) as resp:
            entries = json.loads(resp.read().decode("utf-8"))["data"]
        meta = next(e for e in entries if e["type"] == "rulings")
        fresh = (
            (
                RULINGS_FILE.exists()
                and not force
                and json.loads(RULINGS_META.read_text(encoding="utf-8")).get("updated_at") == meta.get("updated_at")
            )
            if RULINGS_META.exists()
            else False
        )
        if not fresh:
            vm.dire("info", "Téléchargement des rulings (fichier bulk unique)...")
            uri = meta.get("jsonl_download_uri") or meta.get("download_uri")
            if not uri:
                raise RuntimeError(
                    "pas d'URL de téléchargement pour « rulings » (champs : " + ", ".join(meta.keys()) + ")"
                )
            with urlopen(Request(uri, headers=HEADERS), timeout=120) as resp:
                raw = resp.read()
            if raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw)
            ecrire_texte(RULINGS_FILE, raw.decode("utf-8"))  # .part puis os.replace : jamais de fichier coupé
            ecrire_texte(RULINGS_META, json.dumps({"updated_at": meta.get("updated_at")}))
    # réseau (réponse coupée : HTTPException), réponse illisible, gzip tronqué (EOFError) ou corrompu (zlib.error),
    # format de l'API changé (clé ou entrée « rulings » absente) : repli sur le cache
    except (
        OSError,
        ValueError,
        EOFError,
        zlib.error,
        http.client.HTTPException,
        KeyError,
        StopIteration,
        RuntimeError,
    ) as e:
        if not RULINGS_FILE.exists():
            vm.dire(
                "warn",
                f"⚠ Bulk des rulings indisponible ({e.__class__.__name__}: {e}) : "
                f"repli sur l'API carte par carte (lent).",
            )
            return None
    try:
        out: Rulings = {}
        txt = RULINGS_FILE.read_text(encoding="utf-8").strip()
        # fichier JSON classique ([...]) ou JSON Lines (un objet par ligne)
        rows = (
            json.loads(txt)
            if txt.startswith("[")
            else [json.loads(ln.rstrip(",")) for ln in txt.splitlines() if ln.strip() and ln.strip() not in ("[", "]")]
        )
        for r in rows:
            out.setdefault(r["oracle_id"], []).append({"date": r["published_at"], "text": r["comment"]})
        for v in out.values():
            v.sort(key=lambda x: x["date"])
    except (OSError, ValueError, KeyError, TypeError) as e:  # fichier abîmé ou format inattendu
        vm.dire(
            "warn",
            f"⚠ Rulings illisibles dans {RULINGS_FILE} ({e.__class__.__name__}: {e}) : "
            f"repli sur l'API carte par carte (lent) ; supprime ce fichier pour le retélécharger.",
        )
        return None
    else:
        return out


# ---------------------------------------------------------------------------
# Cache d'index (mutualisé : chaque outil y range l'index qu'il construit)
# ---------------------------------------------------------------------------


def lire_historique(chemin: str | Path) -> list[dict[str, Any]]:
    """Lancements historisés d'un fichier .historique.jsonl (un objet JSON par ligne), lus par la chaîne et le vault.
    Fichier absent : historique vide. Ligne illisible : arrêt avec fichier et numéro, sinon on reprendrait sans
    bruit des options plus anciennes."""
    path = Path(chemin)
    if not path.exists():
        return []
    try:
        lignes = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as e:
        sys.exit(f"Historique illisible : {path} ({e}).")
    out: list[dict[str, Any]] = []
    for n, ln in enumerate(lignes, 1):
        if not ln.strip():
            continue
        why: object
        try:
            entree = json.loads(ln)
        except ValueError as err:
            entree, why = None, err
        else:
            why = "objet attendu"
        if not isinstance(entree, dict):
            sys.exit(f"{path}, ligne {n} illisible ({why}) : corrige ou supprime cette ligne, puis relance.")
        out.append(entree)
    return out


def ecrire_texte(chemin: str | Path, text: str) -> None:
    """Écrit text (UTF-8) dans path sans jamais laisser un fichier vide ou coupé (Ctrl+C, plantage, disque plein) :
    fichier temporaire dans le même dossier, écrit jusqu'au disque, puis os.replace, qui remplace d'un coup."""
    path = Path(chemin)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.part")
    try:
        with tmp.open("w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def _bulk_fingerprint() -> tuple[int, int]:
    st = CACHE_FILE.stat()
    return (st.st_mtime_ns, st.st_size)


def _index_path(name: str) -> Path:
    return CACHE_FILE.with_name(f"{CACHE_FILE.name}.{name}.idx")


def load_index(name: str, signature: str, *, lecture_seule: bool = False) -> object:
    """Renvoie l'index mis en cache, ou None s'il est absent / périmé (bulk modifié, ou code/réglages différents).
    Illisible (fichier coupé, abîmé) : message puis None, l'appelant le reconstruit ; en lecture seule, RuntimeError
    (un test sur l'index réel doit échouer, pas être ignoré comme si l'index manquait)."""
    path = _index_path(name)
    if not path.exists() or not CACHE_FILE.exists():
        return None
    try:
        with path.open("rb") as f:
            blob = pickle.load(f)
        fresh = blob.get("bulk") == _bulk_fingerprint() and blob.get("sig") == signature
        return blob["data"] if fresh else None
    except Exception as e:  # pickle lève des types variés (UnpicklingError, EOFError, ...) sur un fichier abîmé
        if lecture_seule:
            raise RuntimeError(
                f"{path} illisible ({type(e).__name__}: {e}) : relance la chaîne pour le reconstruire"
            ) from e
        vm.dire("warn", f"Cache d'index {path.name} illisible ({type(e).__name__}: {e}) : reconstruction.")
        return None


def save_index(name: str, signature: str, data: object) -> None:
    """Met l'index name en cache (pickle), avec l'empreinte du bulk et sa signature ; un échec n'est qu'un avertissement."""
    path = _index_path(name)
    tmp = path.with_suffix(path.suffix + ".part")
    try:
        with tmp.open("wb") as f:
            pickle.dump(
                {"bulk": _bulk_fingerprint(), "sig": signature, "data": data}, f, protocol=pickle.HIGHEST_PROTOCOL
            )
        tmp.replace(path)
    except (OSError, pickle.PicklingError) as e:  # le cache d'index est facultatif
        vm.dire("warn", f"(cache d'index non écrit : {e})")


def bulk_cards(path: Path | None = None) -> Iterator[sb.Carte]:
    """Impressions du bulk (dict Scryfall), une par ligne du fichier JSONL gzippé (ou d'un tableau JSON écrit
    une impression par ligne) ; les lignes illisibles sont sautées."""
    with gzip.open(path or CACHE_FILE, "rt", encoding="utf-8") as f:
        for brute in f:
            line = brute.strip().rstrip(",")
            if not line or line in ("[", "]"):
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


# ---------------------------------------------------------------------------
# Index PARTAGÉ : le fichier bulk n'est lu qu'ici, converti par scryfall_bulk
# ---------------------------------------------------------------------------


def _shared_raw() -> Index:
    vm.dire("info", f"Indexation de {CACHE_FILE} (une seule fois pour tous les scripts, 10-30 s)...")
    t0 = time.time()
    oracle, alias = sb.build_shared(bulk_cards())
    vm.dire(
        "muted",
        f"  {len(oracle)} cartes, {sum(len(i['prints']) for i in oracle.values())} impressions "
        f"({time.time() - t0:.0f} s).",
    )
    return oracle, alias


def load_custom_cards(dossier: str | Path | None = None) -> tuple[dict[str, sb.Carte], list[str]]:
    """({clé: info}, [erreurs]) des cartes maison : tous les .txt du dossier (hors _*.txt), relus à chaque
    lancement (l'index Scryfall n'a pas à être reconstruit quand on les modifie)."""
    cards: dict[str, sb.Carte] = {}
    errors: list[str] = []
    folder = Path(dossier or ROOT / CUSTOM_DIRNAME)
    if not folder.is_dir():
        return cards, errors
    for p in sorted(folder.glob("*.txt")):
        if p.name.startswith("_"):
            continue
        try:
            key, info = cartes_custom.parse_card(p.read_text(encoding="utf-8-sig"))
            cards[key] = info
        except (ValueError, OSError) as e:
            errors.append(f"{p.name} : {e}")
    return cards, errors


def shared_signature() -> str:
    """Signature de l'index partagé : le code qui le construit (un changement de ce code le rend périmé)."""
    return sb.make_signature(sb.build_shared, sb.front_type, sb.SKIP_LAYOUTS)


# index déjà chargé dans ce processus : une chaîne le demandait 5 fois (0,4 s chaque), une relance 5 fois par deck
# shortcut: copie superficielle, une entrée de carte modifiée en place toucherait le cache ; passer à une copie
# profonde si un appelant le fait un jour
_INDEX: dict[tuple[object, ...], Index] = {}


def _index_key(sig: str) -> tuple[object, ...]:
    """Tout ce dont dépend l'index rendu : bulk, code, complément MTGJSON et fichiers de custom/."""
    custom = ROOT / CUSTOM_DIRNAME
    return (
        str(CACHE_FILE),
        _bulk_fingerprint(),
        sig,
        COMPLEMENT_FILE.stat().st_mtime_ns if COMPLEMENT_FILE.exists() else None,
        tuple((p.name, p.stat().st_mtime_ns) for p in sorted(custom.glob("*.txt"))) if custom.is_dir() else (),
    )


@overload
def get_shared_index(*, force: bool = False, lecture_seule: Literal[False] = False) -> Index: ...
@overload
def get_shared_index(*, force: bool = False, lecture_seule: bool) -> Index | None: ...
def get_shared_index(*, force: bool = False, lecture_seule: bool = False) -> Index | None:
    """Renvoie (oracle, alias) + complément MTGJSON + cartes personnalisées. Reconstruit seulement si le bulk a
    changé (ou si force=True). Télécharge le bulk s'il est absent.
    lecture_seule : None plutôt que télécharger ou reconstruire (les tests sur l'index réel ne doivent jamais
    écrire dans scryfall_data/).
    Gardé en mémoire pour les appels suivants du processus ; chacun reçoit des copies des deux dicts, qu'il peut
    modifier sans toucher à celui des autres."""
    if not CACHE_FILE.exists():
        if lecture_seule:
            return None
        vm.dire("warn", "Fichier Scryfall absent : téléchargement automatique.")
        download_bulk_file()
    sig = shared_signature()
    key = _index_key(sig)
    if key in _INDEX and not force:
        oracle, alias = _INDEX[key]
        return dict(oracle), dict(alias)
    # données écrites par save_index sous la même signature
    data = None if force else cast("Index | None", load_index("shared", sig, lecture_seule=lecture_seule))
    if data is None and lecture_seule:
        return None
    if data is not None:
        vm.dire("success", "Index Scryfall rechargé depuis le cache partagé (bulk inchangé) : indexation sautée.\n")
    else:
        data = _shared_raw()
        save_index("shared", sig, data)
    complement = load_complement()
    if complement is None:
        vm.dire(
            "warn",
            "Complément MTGJSON absent : saltiness et decks officiels non affichés (--refresh pour le construire).",
        )
    else:
        if complement.get("format") != mtgjson.FORMAT:
            vm.dire("warn", "Complément MTGJSON ancien : noms français absents (--refresh pour le reconstruire).")
        mtgjson.merge(data[0], complement, data[1])
    cards, errors = load_custom_cards()
    for e in errors:
        vm.dire("warn", f"  Carte personnalisée ignorée : {e}")
    if cards:
        vm.dire(
            "info",
            f"  {len(cards)} carte(s) personnalisée(s) chargée(s) depuis "
            f"{CUSTOM_DIRNAME}/ : {', '.join(i['name'] for i in cards.values())}\n",
        )
    oracle, alias = sb.add_custom_cards(data, cards)
    _INDEX.clear()
    _INDEX[key] = (oracle, alias)
    return dict(oracle), dict(alias)


def get_token_index() -> Jetons:
    """(links, prints) des jetons, voir scryfall_bulk.build_tokens. Reconstruit seulement si le bulk a changé."""
    if not CACHE_FILE.exists():
        download_bulk_file()
    sig = sb.make_signature(sb.build_tokens, sb.TOKEN_LAYOUTS)
    data = cast("Jetons | None", load_index("tokens", sig))
    if data is None:
        vm.dire("info", "Indexation des jetons (une seule fois par fichier Scryfall)...")
        data = sb.build_tokens(bulk_cards())
        save_index("tokens", sig, data)
    return data


def get_print_index() -> dict[tuple[str, str], tuple[Any, ...]]:
    """Index de scryfall_bulk.build_prints. Reconstruit seulement si le bulk a changé."""
    if not CACHE_FILE.exists():
        download_bulk_file()
    sig = sb.make_signature(sb.build_prints, sb.SKIP_LAYOUTS)
    data = cast("dict[tuple[str, str], tuple[Any, ...]] | None", load_index("prints", sig))
    if data is None:
        vm.dire("info", "Indexation des images (une seule fois par fichier Scryfall)...")
        data = sb.build_prints(bulk_cards())
        save_index("prints", sig, data)
    return data


# ---------------------------------------------------------------------------
# Complément MTGJSON (saltiness, decks officiels) : téléchargé ici, fusionné par mtgjson.merge
# ---------------------------------------------------------------------------

MTGJSON_API = "https://mtgjson.com/api/v5/"
MTGJSON_HEADERS = {"User-Agent": "MTG_Organizer/1.0"}
COMPLEMENT_FILE = CACHE_FILE.with_name("mtgjson_complement.json")
DECK_TYPE = "Commander Deck"


def _mtgjson_get(path: str) -> bytes:
    try:
        with urlopen(Request(MTGJSON_API + path, headers=MTGJSON_HEADERS), timeout=60) as r:
            return r.read()
    except URLError as e:
        sys.exit(f"MTGJSON injoignable ({MTGJSON_API + path}) : {e}")


def _mtgjson_get_json(path: str) -> dict[str, Any]:
    raw = _mtgjson_get(path)
    return json.loads(lzma.decompress(raw) if path.endswith(".xz") else raw)


def load_complement() -> dict[str, Any] | None:
    """Le complément {"version", "cartes"}, ou None s'il n'a jamais été construit."""
    if not COMPLEMENT_FILE.exists():
        return None
    with COMPLEMENT_FILE.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) or "version" not in data or "cartes" not in data:
        sys.exit(f"{COMPLEMENT_FILE} illisible : supprime-le et relance avec --refresh.")
    return data


def ensure_complement(*, refresh: bool = False, force: bool = False) -> None:
    """Construit le complément s'il est absent ; avec refresh, le reconstruit si MTGJSON a une nouvelle version ;
    avec force, sans condition. AtomicCards (26 Mo compressé) n'est gardé que le temps de la construction."""
    current = load_complement()
    if current is not None and not refresh and not force:
        return
    version = _mtgjson_get_json("Meta.json")["data"]["version"]
    if current is not None and current["version"] == version and current.get("format") == mtgjson.FORMAT and not force:
        vm.dire("success", f"MTGJSON déjà à jour ({version}).")
        return
    vm.dire("info", f"MTGJSON {version} : téléchargement d'AtomicCards et des decks Commander officiels...")
    atomic = _mtgjson_get_json("AtomicCards.json.xz")["data"]
    metas = [d for d in _mtgjson_get_json("DeckList.json")["data"] if d["type"] == DECK_TYPE]
    with ThreadPoolExecutor(max_workers=8) as pool:  # 206 petits fichiers (~135 Ko)
        decks = list(pool.map(lambda m: (m, _mtgjson_get_json(f"decks/{m['fileName']}.json.xz")["data"]), metas))
    cartes = mtgjson.build_complement(atomic, decks)
    tmp = COMPLEMENT_FILE.with_suffix(".json.part")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump({"version": version, "format": mtgjson.FORMAT, "cartes": cartes}, f, ensure_ascii=False)
    tmp.replace(COMPLEMENT_FILE)
    vm.dire("success", f"Complément MTGJSON écrit : {len(cartes)} cartes, {len(decks)} decks officiels.")


# ---------------------------------------------------------------------------
# Diagnostic et entrée « Données Scryfall »
# ---------------------------------------------------------------------------


def diagnostic() -> bool:
    """Vérifie, sans rien télécharger, que tout ce que le projet utilise chez Scryfall répond.
    Renvoie True si tout est OK."""
    ok = True

    def check(label: str, fn: Callable[[], str | None]) -> bool:
        nonlocal ok
        t0 = time.time()
        try:
            detail = fn()
            vm.ecrire(
                vm.couleur("32", "  OK    ")
                + f"{label} ({(time.time() - t0) * 1000:.0f} ms)"
                + (f" : {detail}" if detail else "")
            )
        except Exception as e:
            ok = False
            vm.ecrire(vm.couleur("31", "  ECHEC ") + f"{label} : {e.__class__.__name__}: {e}")
            return False
        else:
            return True
        finally:
            time.sleep(0.1)  # courtoisie envers l'API (limite ~10 req/s)

    def get_json(url: str) -> dict[str, Any]:
        with urlopen(Request(url, headers=HEADERS), timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))

    def head(url: str | None) -> str:
        if not url:
            raise RuntimeError("pas d'URL de téléchargement")
        with urlopen(Request(url, headers=HEADERS, method="HEAD"), timeout=20) as r:
            return f"HTTP {r.status}, {int(r.headers.get('Content-Length') or 0) / 1e6:.0f} Mo"

    vm.dire("info", "Diagnostic Scryfall")
    bulk: dict[str, dict[str, Any]] = {}

    def bulk_list() -> str:
        for e in get_json(BULK_INFO_URL)["data"]:
            bulk[e["type"]] = e
        miss = [t for t in ("default_cards", "rulings") if t not in bulk]
        if miss:
            raise RuntimeError("entrées absentes : " + ", ".join(miss))
        return "default_cards du " + str(bulk["default_cards"].get("updated_at"))

    if check("Liste des fichiers bulk (api.scryfall.com/bulk-data)", bulk_list):
        for t in ("default_cards", "rulings"):
            uri = bulk[t].get("jsonl_download_uri") or bulk[t].get("download_uri")
            check(f"Fichier bulk « {t} » (sans le télécharger)", functools.partial(head, uri))
        local = _read_meta().get("updated_at")
        if not CACHE_FILE.exists():
            vm.ecrire(vm.couleur("33", "  INFO  ") + "pas de cache local : lance « Données Scryfall »")
        elif local != bulk["default_cards"].get("updated_at"):
            vm.ecrire(
                vm.couleur("33", "  INFO  ") + f"cache local du {local} : une version plus récente existe (--refresh)"
            )

    card: dict[str, Any] = {}

    def card_format() -> str:
        card.update(get_json("https://api.scryfall.com/cards/named?exact=Sol%20Ring"))
        miss = sb.missing_fields(card)
        if miss:
            raise RuntimeError("champs disparus : " + ", ".join(miss))
        return f"{len(sb.REQUIRED_FIELDS)} champs attendus présents"

    def card_rulings() -> str:
        url = f"https://api.scryfall.com/cards/{card['set']}/{card['collector_number']}/rulings"
        return f"{len(get_json(url)['data'])} ruling(s)"

    if check("Recherche par nom et format des cartes (cards/named)", card_format):
        check("Rulings d'une carte (repli API)", card_rulings)
    vm.ecrire(
        vm.couleur(
            "32" if ok else "31",
            "Scryfall disponible." if ok else "Scryfall indisponible ou modifié : voir les échecs ci-dessus.",
        )
    )
    return ok


def scryfall_parser() -> argparse.ArgumentParser:
    """Options de l'entrée « scryfall » (leur aide est aussi celle du menu du lanceur)."""
    ap = argparse.ArgumentParser(
        prog="lanceur.py scryfall",
        description="Télécharge / met à jour le fichier Scryfall puis prépare l'index partagé.",
    )
    ap.add_argument("--info", action="store_true", help="Affiche l'emplacement et l'âge du cache")
    ap.add_argument(
        "--diagnostic",
        action="store_true",
        help="Vérifie que l'API Scryfall répond et que son format n'a pas changé (rien n'est téléchargé)",
    )
    ap.add_argument(
        "--refresh",
        action="store_true",
        help="Retélécharge seulement si Scryfall ou MTGJSON a une version plus récente",
    )
    ap.add_argument("--force", action="store_true", help="Retélécharge sans condition")
    ap.add_argument("--sans-index", action="store_true", help="Ne prépare pas l'index partagé (téléchargement seul)")
    return ap


def main(argv: list[str] | None) -> None:
    """Entrée « Données Scryfall » du lanceur : téléchargement (--refresh, --force), --info, --diagnostic."""
    a = scryfall_parser().parse_args(argv)
    if a.diagnostic:
        sys.exit(0 if diagnostic() else 1)
    if a.info:
        if CACHE_FILE.exists():
            age = (time.time() - CACHE_FILE.stat().st_mtime) / 86400
            vm.ecrire(f"{CACHE_FILE} — {CACHE_FILE.stat().st_size / 1e6:.0f} Mo, vieux de {age:.0f} jour(s)")
            m = _read_meta()
            if m:
                vm.ecrire(f"Version Scryfall : {m.get('updated_at')}")
            for idx in sorted(CACHE_FILE.parent.glob(CACHE_FILE.name + ".*.idx")):
                vm.ecrire(f"Index en cache : {idx.name} ({idx.stat().st_size / 1e6:.0f} Mo)")
        else:
            vm.ecrire(f"Pas de cache (sera créé ici : {CACHE_FILE})")
    else:
        download_bulk_file(force_refresh=a.refresh, force=a.force)
        if not a.sans_index:
            # Prépare tout de suite l'index partagé : les autres outils
            # (manabase, homogénéisation, aperçu, lanceur) démarrent
            # ensuite instantanément, sans indexation au premier lancement.
            t0 = time.time()
            oracle, _alias = get_shared_index()
            n = sum(len(v["prints"]) for v in oracle.values())
            vm.dire(
                "success",
                f"Index prêt : {len(oracle)} cartes, {n} impressions "
                f"({time.time() - t0:.0f} s). Les autres scripts sont prêts.",
            )
