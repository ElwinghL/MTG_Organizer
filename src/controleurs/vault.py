"""Vault Obsidian (entrée « vault », usage : docstring de vault_obsidian.py) : lit les decklists, l'historique des
lancements, les rapports, la config et le source, récupère les rulings, et écrit les notes que vault_obsidian rend."""

import argparse
import ast
import glob
import http.client
import io
import json
import shutil
import subprocess
import sys
import tarfile
import threading
import time
import tokenize
import urllib.error
import urllib.parse
import urllib.request
import zlib
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, NamedTuple

import commentaires as cm
import doc_code as dc
import doc_projet as dp
import esthetique as es
import vault_obsidian as vo
import vues.doc_code as vdc
import vues.messages as vm
from controleurs import config, donnees
from controleurs.donnees import ROOT
from erreurs import EntreeInvalideError
from vues import notes as vn
from vues.messages import lien

type Carte = dict[str, Any]
type Find = Callable[[str], Carte | None]
# ligne de decklist : quantité, nom, set et numéro
type Ligne = tuple[int, str, str | None, str | None]
type Rulings = list[dict[str, str]]
# (liens, impressions) des jetons : donnees.get_token_index
type Jetons = tuple[Any, Any]
type Chemin = str | Path
# decks de chaque carte, ou de chaque mot-clé
type Appartenance = dict[str, set[str]]

# données de l'utilisateur lues pour trouver un commandant (attributs de module : les tests les redirigent)
VAULT_DIR = ROOT / "vault"
RAPPORTS_DIRS = (ROOT / "rapports", Path("rapports"))  # dépôt, puis dossier courant


def parse_deck(path: Chemin, *, side: bool = False) -> list[Ligne]:
    """Cartes du deck (q, nom, set, num), ou avec side=True celles après SIDEBOARD: / MAYBEBOARD: (hors du deck)."""
    return vo.deck_lines(Path(path).read_text(encoding="utf-8"), side=side)


def moxfield_links(config_dir: Chemin, set_stem: str | None = None, set_url: str | None = None) -> dict[str, str]:
    """Liens decklist -> Moxfield (config/moxfield.json, {nom du deck: URL}, écrit par l'écriture sûre : jamais coupé).
    Avec set_stem/set_url : valide l'URL, l'enregistre et renvoie la table à jour."""
    p = Path(config_dir) / "moxfield.json"
    links = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    if set_stem:
        url = set_url or ""  # set_stem sans URL : refusée comme une URL vide
        if not vo.MOXFIELD_RE.fullmatch(url):
            raise ValueError(f"lien Moxfield invalide : {url} (attendu : https://moxfield.com/decks/<id>)")
        links[set_stem] = url.rstrip("/")
        donnees.ecrire_texte(p, json.dumps(links, indent=2, ensure_ascii=False) + "\n")
    return links


def deck_commander(
    stem: str, explicit: str | None, cmd_mana: dict[str, Any] | None, oracle: dict[str, Carte], find: Find
) -> tuple[list[str], list[Carte]]:
    """([noms], [cartes]) des commandants (un, ou deux partenaires « A ; B ») : donnés, sinon la fiche du deck
    (config/decks.json), sinon --commander du dernier lancement de manabase (historique), sinon
    rapports/<deck>.manabase.json, sinon config/commandants.json.
    Un nom partiel est complété (« Arzakon ») ; [cartes] ne garde que les commandants trouvés."""
    commander: str | None = explicit or " ; ".join(config.load_decks().get(stem, {}).get("commandant", []))
    if not commander and cmd_mana:
        _, o = vo.split_cmd(cmd_mana["cmd"])
        commander = next((v for k, v in o if k == "--commander"), None)
    if not commander:
        rp = next((p for p in (d / f"{stem}.manabase.json" for d in RAPPORTS_DIRS) if p.exists()), None)
        if rp:
            commander = load_manabase_json(rp)["commandant"]
    if not commander:  # deck jamais passé par manabase avec --commander : noms notés dans config/commandants.json
        commander = " ; ".join(e[0] for e in config.load_commanders().get(stem, []))
    names: list[str] = []
    ccards: list[Carte] = []
    for name in (n.strip() for n in (commander or "").split(";") if n.strip()):
        ccard = find(name)
        complet = name
        if ccard is None:  # nom partiel (« Arzakon » -> « Arzakon, Primal Genius »)
            cl = name.lower()
            cand = sorted(
                (k for k in oracle if k.startswith((cl + ",", cl + " //", cl + " "))),
                key=len,
            )
            ccard = oracle[cand[0]] if cand else None
            if ccard:
                complet = ccard["name"]
        names.append(complet)
        ccards += [ccard] if ccard else []
    return names, ccards


def last_manabase_cmd(deck_file: Chemin, vault_dir: Chemin | None = None) -> dict[str, Any] | None:
    """Dernier lancement de la chaîne ou de la manabase sur ce deck (historique du lanceur), ou None."""
    return next(
        (
            e
            for e in reversed(load_history(deck_file, vault_dir))
            if vo.split_cmd(e["cmd"])[0] in ("chaine", "manabase")
        ),
        None,
    )


def tts_urls(identity: str | None, stem: str | None, config_dir: Chemin) -> dict[str, str]:
    """{"dos": URL, "playmat": URL} de config/tts.json : entrée du deck, sinon de son identité
    (lettres WUBRG, "C" pour incolore, None si commandant inconnu)."""
    p = Path(config_dir) / "tts.json"
    try:
        conf = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        # le deck prime sur l'identité
        return {
            **{k: v for k, v in conf.get(identity or "", {}).items() if v},
            **{k: v for k, v in conf.get(stem or "", {}).items() if v},
        }
    except (ValueError, OSError) as e:
        vm.ecrire(f"  config/tts.json illisible ({e.__class__.__name__}: {e}) : section TTS sans images.")
        return {}


def load_history(deck_file: Chemin, vault_dir: Chemin | None = None) -> list[dict[str, Any]]:
    """Lancements du lanceur concernant ce deck (vault/.historique.jsonl, et celui du vault demandé)."""
    out: list[dict[str, Any]] = []
    for p in {VAULT_DIR / ".historique.jsonl", Path(vault_dir or VAULT_DIR) / ".historique.jsonl"}:
        out += [
            e for e in donnees.lire_historique(p) if any(Path(a).name == Path(deck_file).name for a in e.get("cmd", []))
        ]
    # la mémoire de l'ancien menu (config/lanceur.json) n'est plus lue : la fiche du deck (decks.json) la remplace
    uniq = {(e["date"], tuple(e["cmd"])): e for e in out}
    return sorted(uniq.values(), key=lambda e: e["date"])


def load_report_json(path: Chemin, version: int, relance: str) -> dict[str, Any]:
    """Données d'un rapports/<deck>.*.json ; une version inconnue arrête le script (format changé :
    le vault doit être mis à jour, pas deviner)."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("version") != version:
        sys.exit(
            f"{path} : version {data.get('version')!r} inconnue (attendue : {version}). "
            f"Mettre à jour vault_obsidian.py ou {relance}."
        )
    return data


def load_manabase_json(path: Chemin) -> dict[str, Any]:
    """Données de rapports/<deck>.manabase.json (voir load_report_json)."""
    return load_report_json(path, vo.MANABASE_JSON_VERSION, "relancer la manabase")


def read_presentation(stem: str, cfg_dir: Chemin) -> str | None:
    """Texte de config/presentations/<deck>.md (notes personnelles de la présentation), ou None."""
    for d in (cfg_dir, Path("config")):
        p = Path(d) / "presentations" / f"{stem}.md"
        if p.exists():
            return p.read_text(encoding="utf-8")
    return None


def deck_prints(deck_files: Iterable[Chemin], find: Find) -> dict[str, dict[str, tuple[str, str]]]:
    """{nom Scryfall: {deck: (set, numéro)}} : impression jouée par chaque deck, sideboard compris."""
    out: dict[str, dict[str, tuple[str, str]]] = {}
    for f in deck_files:
        stem = Path(f).stem
        for _q, name, st, num in parse_deck(f) + parse_deck(f, side=True):
            c = find(name)
            if c is not None and st and num:
                out.setdefault(c["name"], {}).setdefault(stem, (st.lower(), num))
    return out


def deck_membership(
    deck_files: Iterable[Chemin], find: Find, all_kw: Iterable[str]
) -> tuple[Appartenance, Appartenance, Appartenance, Appartenance]:
    """Appartenance calculée sur TOUTES les decklists (pas seulement celles du lancement) :
    {carte: decks}, {mot-clé: cartes}, {mot-clé: decks}, {carte: decks où elle n'est qu'au
    sideboard}. Clés = noms Scryfall des cartes ; le sideboard ne compte pas pour les mots-clés."""
    card_decks: Appartenance = {}
    kw_cards: Appartenance = {}
    kw_decks: Appartenance = {}
    card_side: Appartenance = {}
    for f in deck_files:
        stem = Path(f).stem
        for _q, name, _s, _n in parse_deck(f, side=True):
            c = find(name)
            if c is not None:
                card_side.setdefault(c["name"], set()).add(stem)
        for _q, name, _s, _n in parse_deck(f):
            c = find(name)
            if c is None:
                continue
            card_decks.setdefault(c["name"], set()).add(stem)
            for k in vo.card_keywords(c, all_kw):
                kw_cards.setdefault(k, set()).add(c["name"])
                kw_decks.setdefault(k, set()).add(stem)
    for name, decks in list(card_side.items()):
        decks.difference_update(card_decks.get(name, set()))
        if not decks:
            del card_side[name]
    return card_decks, kw_cards, kw_decks, card_side


_API_LOCK = threading.Lock()  # créé à l'import : une création paresseuse pouvait en donner un par fil
_API_LAST = [0.0]
_WARNED: list[int] = []


def _api_wait() -> None:
    """Cadence globale (tous fils confondus) : une requête toutes les 0,15 s au plus."""
    with _API_LOCK:
        d = _API_LAST[0] + 0.15 - time.time()
        if d > 0:
            time.sleep(d)
        _API_LAST[0] = time.time()


def fetch_rulings(card: Carte, cache: dict[str, Rulings], bulk: Mapping[str, Rulings]) -> Rulings | None:
    """Rulings d'une carte : bulk Scryfall d'abord (instantané), sinon API carte par carte
    (cache disque, cadence limitée, reprise sur erreur 429). None = échec (on réessaiera).
    bulk : {oracle_id: [rulings]} du fichier bulk, vide s'il manque."""
    key = card["name"].lower()
    if key in cache:
        return cache[key]
    if bulk:
        if card.get("oid"):
            return bulk.get(card["oid"], [])
        if not _WARNED:
            _WARNED.append(1)
            vm.ecrire(
                "  ⚠ l'index n'a pas les identifiants Oracle : supprime scryfall_data/*.idx "
                "(ou lance « Données Scryfall ») pour le reconstruire ; rulings ignorés sans eux."
            )
        return None
    prints = card.get("prints") or []
    if card.get("custom") or not prints:
        return []
    pr = prints[0]
    url = (
        "https://api.scryfall.com/cards/"
        + urllib.parse.quote(str(pr["set"]).lower(), safe="")
        + "/"
        + urllib.parse.quote(str(pr["num"]), safe="")
        + "/rulings"
    )
    last_err: Exception | None = None
    for attempt in range(6):
        _api_wait()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "MTG_Organizer/1.0", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.load(r)["data"]
            res = [{"date": d["published_at"], "text": d["comment"]} for d in data]
            cache[key] = res
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code == 429:  # trop de requêtes : on attend puis on réessaie
                try:
                    wait = float(e.headers.get("Retry-After", ""))
                except ValueError:
                    wait = 2.0 * (attempt + 1)
                time.sleep(min(wait, 30))
                continue
            if e.code == 404:  # impression sans rulings connue
                cache[key] = []
                return []
            break
        # réseau (réponse coupée : HTTPException), réponse illisible ou format inattendu : on réessaie
        except (OSError, ValueError, KeyError, http.client.HTTPException) as e:
            last_err = e
            time.sleep(1)
        else:
            return res
    vm.ecrire(f"  rulings indisponibles pour {card['name']} ({last_err.__class__.__name__}: {last_err})")
    return None


def code_files() -> list[Path]:
    """Modules documentés dans Code/ (et lus pour les liens vers les cartes) : tout src/, sous-dossiers compris
    (contrôleurs, vues), et lanceur.py."""
    return sorted(p for p in (ROOT / "src").rglob("*.py") if p.name != "__init__.py") + [ROOT / "lanceur.py"]


def module_name(chemin: Chemin) -> str:
    """Nom de la note Code/ d'un fichier : chemin relatif à src/ avec des points (controleurs.vault), pour que
    controleurs/vault.py et vault_obsidian.py ne se chevauchent pas ; les modules de src/ gardent leur nom."""
    p = Path(chemin)
    if p.is_relative_to(ROOT / "src"):
        return ".".join(p.relative_to(ROOT / "src").with_suffix("").parts)
    return p.stem


def card_refs(paths: Iterable[Path]) -> dict[str, list[tuple[int, str, str]]]:
    """{module: [(ligne, note de carte, raison)]} lus dans les commentaires « # [[Cartes/<note>]] : raison » :
    chaque exception du code pour une carte est reliée à sa note, et la note à l'exception."""
    out: dict[str, list[tuple[int, str, str]]] = {}
    for p in paths:
        with p.open("rb") as f:
            for tok in tokenize.tokenize(f.readline):
                if tok.type == tokenize.COMMENT and vo.CARD_REF.search(tok.string):
                    why = vo.CARD_REF.sub("", tok.string).lstrip("#").strip(" :;,")
                    for n in vo.CARD_REF.findall(tok.string):
                        out.setdefault(module_name(p), []).append((tok.start[0], n.strip(), why))
    return out


def code_notes(
    paths: Sequence[Path],
    tests: Iterable[Path] = (),
    tete: Iterable[str] = (),
    *,
    depot: str | None = None,
    commit: str | None = None,
) -> dict[str, str]:
    """{module: note Projet/Code/<module>.md}, plus « Index du code », lues dans le source (doc_code) et écrites par
    vues/doc_code : une section par fonction, classe et méthode, modules importés et importateurs, tests qui
    importent le module, cartes citées. tete : lignes sous les propriétés de chaque note (avertissement daté de la
    CI) ; depot et commit : liens vers les lignes du source (entrée doc lancée par la CI), sinon ligne en texte."""
    sources = {module_name(p): p.read_text(encoding="utf-8") for p in paths}
    chemins = {module_name(p): (p.relative_to(ROOT) if p.is_relative_to(ROOT) else p).as_posix() for p in paths}
    modules = dc.analyse(sources)
    tested: dict[str, list[str]] = {}
    for t in tests:
        for m in dc.imports(ast.parse(t.read_text(encoding="utf-8"))):
            tested.setdefault(m, []).append(t.name)
    ctx = vdc.Contexte(
        modules=modules,
        chemins=chemins,
        utilisations=dc.utilisations(sources, modules),
        importateurs=dc.importateurs(modules),
        tests=tested,
        refs=card_refs(paths),
        tete=list(tete),
        depot=depot,
        commit=commit,
    )
    return {**{m: vdc.note_module(m, ctx) for m in modules}, "Index du code": vdc.index(ctx)}


# dépôt git d'où la doc est récupérée (les tests le remplacent : jamais de réseau)
DOC_DEPOT = ROOT


def recopie_doc(vault: Path) -> None:
    """Remplace <vault>/Projet/ par la branche doc que la CI publie après chaque push dans main (README, notes du
    code, couverture, qualité), sans son dossier html/. Sans réseau, ou avant la première publication, la recopie est sautée avec un
    message et la doc déjà présente reste."""
    git = ["git", "-C", str(DOC_DEPOT)]
    try:
        subprocess.run([*git, "fetch", "-q", "origin", "doc"], check=True, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError) as e:
        detail = (getattr(e, "stderr", None) or str(e)).strip()
        vm.ecrire(
            f"Documentation du projet non recopiée (git fetch origin doc : {detail}) : {dp.DOSSIER}/ gardé tel quel"
        )
        return
    archive = subprocess.run([*git, "archive", "--format=tar", "FETCH_HEAD"], check=True, capture_output=True).stdout
    d, neuf, ancien = (vault / n for n in (dp.DOSSIER, f".{dp.DOSSIER}.neuf", f".{dp.DOSSIER}.ancien"))
    for p in (neuf, ancien):  # recopie précédente interrompue
        if p.exists():
            shutil.rmtree(p)
    with tarfile.open(fileobj=io.BytesIO(archive)) as t:
        # html/ : la même doc en pages HTML (doc --html), pour un navigateur : Obsidian n'en a pas besoin
        garde = [m for m in t.getmembers() if m.name.split("/", 1)[0] != "html"]
        t.extractall(neuf, members=garde, filter="data")
    # l'ancien est mis de côté avant l'échange : si un renommage échoue, la doc précédente reste sur le disque
    if d.exists():
        d.rename(ancien)
    neuf.rename(d)
    if ancien.exists():
        shutil.rmtree(ancien)
    vm.ecrire(f"Documentation du projet recopiée dans {lien(d)}")


def _write_notes(d: Path, notes: dict[str, str]) -> None:
    d.mkdir(parents=True, exist_ok=True)
    for name, txt in notes.items():
        (d / name).write_text(txt, encoding="utf-8")


def write_keyword_notes(
    vault: Path,
    kw_cards: Mapping[str, Collection[str]],
    kw_decks: Mapping[str, Iterable[str]],
    *,
    with_cards: bool,
    cr: str | None = None,
) -> None:
    """Écrit les notes Mots-cles/ (cr : texte des Comprehensive Rules, pour la règle de chaque mot-clé)."""
    notes = vn.keyword_notes(kw_cards, kw_decks, with_cards=with_cards, cr=cr)
    _write_notes(vault / "Mots-cles", notes)
    vm.ecrire(f"{len(notes)} note(s) de mot-clé dans {lien(vault / 'Mots-cles')}")


def write_type_notes(vault: Path, card_decks: Mapping[str, Iterable[str]], find: Find, *, with_cards: bool) -> None:
    """Écrit les notes Types/ (types de carte)."""
    notes = vn.type_notes(card_decks, find, with_cards=with_cards)
    _write_notes(vault / "Types", notes)
    vm.ecrire(f"{len(notes)} note(s) de type dans {lien(vault / 'Types')}")


def write_creature_type_notes(
    vault: Path, card_decks: Mapping[str, Iterable[str]], find: Find, *, with_cards: bool
) -> None:
    """Écrit les notes Types-creatures/."""
    notes = vn.creature_type_notes(card_decks, find, with_cards=with_cards)
    _write_notes(vault / "Types-creatures", notes)
    vm.ecrire(f"{len(notes)} note(s) de type de créature dans {lien(vault / 'Types-creatures')}")


def _update_obsidian_json(path: Path, change: Callable[[dict[str, Any]], dict[str, Any]], what: str) -> None:
    """Relit un réglage Obsidian (.obsidian/*.json), le modifie (change : dict -> dict) et le réécrit ; illisible :
    message, fichier laissé tel quel (réglage de l'utilisateur)."""
    try:
        cfg = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except ValueError:
        vm.ecrire(f"{path} illisible : {what}.")
        return
    donnees.ecrire_texte(path, json.dumps(change(cfg), indent=2, ensure_ascii=False) + "\n")


def write_graph_colors(vault: Path) -> None:
    """Règle les groupes de couleur du graphe Obsidian (voir vault_obsidian.graph_colors)."""
    _update_obsidian_json(vault / ".obsidian" / "graph.json", vo.graph_colors, "couleurs du graphe non écrites")


def write_graph_startup(vault: Path) -> None:
    """Fait ouvrir le vault sur la vue graphique (voir vault_obsidian.graph_startup)."""
    _update_obsidian_json(
        vault / ".obsidian" / "workspace.json", vo.graph_startup, "ouverture sur le graphe non réglée"
    )


def parser() -> argparse.ArgumentParser:
    """Options de l'entrée « vault » (leur aide est aussi celle du menu du lanceur)."""
    ap = argparse.ArgumentParser(
        prog="lanceur.py vault", description=vo.__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("decks", nargs="*", help="decklists, dossiers ou motifs (decklist/*.txt)")
    ap.add_argument(
        "--reset",
        action="store_true",
        help="Efface tout le vault généré (Decks, Cartes, Mots-cles, Types, Types-creatures) et le "
        "reconstruit de zéro depuis decklist/ (confirmation demandée)",
    )
    ap.add_argument("--oui", action="store_true", help="Avec --reset : sans confirmation")
    ap.add_argument(
        "--reset-historique", action="store_true", help="Avec --reset : efface aussi l'historique des options"
    )
    ap.add_argument(
        "--scan",
        nargs="?",
        const="",
        metavar="DOSSIER",
        help="Traite TOUS les .txt de decklist/ (ou DOSSIER) sans rien refaire; le champ deck accepte aussi "
        "decklist/*.txt",
    )
    ap.add_argument("--cartes", action="store_true", help="Une note par carte (graphe Obsidian, decks qui l'utilisent)")
    ap.add_argument(
        "--rulings",
        action="store_true",
        help="Télécharge les rulings Scryfall dans les notes de cartes (avec --cartes)",
    )
    ap.add_argument("--commander", metavar="NOM", help="Commandant (sinon déduit de l'historique)")
    ap.add_argument(
        "--moxfield",
        metavar="URL",
        help="Associe ce deck à son lien Moxfield (config/moxfield.json), affiché dans la note et proposé "
        "à l'importeur TTS",
    )
    ap.add_argument(
        "--vault", default=str(ROOT / "vault"), metavar="DOSSIER", help="Dossier du vault (défaut : vault/)"
    )
    return ap


class _Lancement(NamedTuple):
    """Ce que chaque note de deck et de carte d'un lancement du vault partage."""

    args: argparse.Namespace
    vault: Path
    oracle: dict[str, Carte]
    find: Find
    lien_carte: Find | None  # card_link : find avec --cartes (les notes de carte existent), sinon None
    all_kw: list[str]
    tokens: Jetons
    moxfield: dict[str, str]
    cfg_sets: dict[str, Any]
    commander_prints: dict[str, Any]
    commentaires: cm.Commentaires
    used: dict[str, list[str]]  # nom de carte -> [decks]
    commanders: Appartenance  # nom Scryfall du commandant -> decks (hors decklist)


def _reset_prevu(args: argparse.Namespace) -> list[Path]:
    """--reset : annonce ce qui sera supprimé et demande confirmation (arrêt si refus). Renvoie les chemins à
    supprimer ; ils ne le sont qu'une fois decks et index chargés."""
    vroot = Path(args.vault)
    gen = [
        vroot / "Decks",
        vroot / "Cartes",
        vroot / "Mots-cles",
        vroot / "Types",
        vroot / "Types-creatures",
    ]
    if args.reset_historique:
        gen.append(vroot / ".historique.jsonl")
    present = [p for p in gen if p.exists()]
    vm.ecrire("RESET du vault : seront supprimés (puis régénérés) :")
    for p in present:
        vm.ecrire(f"  - {p}")
    vm.ecrire(
        "Jamais touchés : tes autres dossiers/notes (ex. Notes/), .obsidian/"
        + ("" if args.reset_historique else ", l'historique des options (.historique.jsonl)")
        + "."
    )
    if present and not args.oui:
        try:
            rep = input("Confirmer (o/N) ? ").strip().lower()
        except EOFError:
            rep = ""
        if rep not in ("o", "oui", "y", "yes"):
            vm.ecrire("Annulé.")
            sys.exit(0)
    args.cartes = args.rulings = True  # reconstruction complète : rulings recopiés comme dans la chaîne
    if not args.decks and args.scan is None:
        args.scan = ""
    return present


def _expand(items: Iterable[str]) -> list[str]:
    """Fichier, dossier (tous ses .txt) ou motif (decklist/*.txt), sans doublon."""
    out: list[str] = []
    for it in items:
        p = Path(it)
        if p.is_dir():
            out += sorted(str(x) for x in p.glob("*.txt"))
        elif any(ch in it for ch in "*?["):
            out += sorted(glob.glob(it))
        else:
            out.append(it)
    return list(dict.fromkeys(out))


def _decks_a_traiter(args: argparse.Namespace, ap: argparse.ArgumentParser) -> None:
    """Decks donnés et --scan ; on ne garde que les vraies decklists (au moins 3 lignes « quantité nom »)."""
    decks = _expand(args.decks)
    if args.scan is not None:
        folders = (
            [Path(args.scan)] if args.scan else [p for p in (Path("decklist"), ROOT / "decklist") if p.is_dir()][:1]
        )
        for f in folders:
            decks += sorted(str(p) for p in f.glob("*.txt"))
        decks = list(dict.fromkeys(str(Path(d)) for d in decks))
    skipped = [d for d in decks if vo.is_report(d)]
    args.decks = [d for d in decks if not vo.is_report(d) and Path(d).is_file() and len(parse_deck(d)) >= 3]
    if skipped:
        vm.ecrire(f"{len(skipped)} rapport(s) ignoré(s) comme decks (leur synthèse est dans la note du deck)")
    if args.scan is not None or len(decks) > 1:
        vm.ecrire(f"{len(args.decks)} decklist(s) à traiter")
    if not args.decks:
        ap.error("indique au moins un deck, ou utilise --scan")
    if args.moxfield:
        if len(args.decks) != 1:
            ap.error("--moxfield s'utilise avec un seul deck")
        try:
            moxfield_links(ROOT / "config", Path(args.decks[0]).stem, args.moxfield)
        except ValueError as e:
            ap.error(str(e))
        vm.ecrire(f"Lien Moxfield enregistré pour {Path(args.decks[0]).stem}")


def _index_a_jour(decks: Sequence[str]) -> tuple[dict[str, Carte], Find, Jetons]:
    """(oracle, find, jetons) ; un index ancien est reconstruit, et des cartes introuvables font chercher une
    version plus récente du bulk Scryfall (nouveau set) avant de relancer la détection."""
    oracle, alias = donnees.get_shared_index()  # télécharge le bulk s'il manque
    tokens = donnees.get_token_index()
    real = [c for c in oracle.values() if not c.get("custom")]
    if real and not all("oid" in c and "kw" in c for c in real[:200]):
        vm.ecrire("Index Scryfall ancien (sans identifiants Oracle / mots-clés) : reconstruction forcée.")
        oracle, alias = donnees.get_shared_index(force=True)

    def find(n: str) -> Carte | None:
        return vo.lookup(oracle, alias, n)

    def unknown_cards() -> list[str]:
        return sorted(
            {n for d in decks for s in (False, True) for _q, n, _s, _nm in parse_deck(d, side=s) if find(n) is None}
        )

    miss = unknown_cards()
    if miss:
        vm.ecrire(
            f"{len(miss)} carte(s) introuvable(s) dans l'index : recherche d'une version plus récente de Scryfall..."
        )
        try:
            donnees.download_bulk_file(force_refresh=True)
            oracle, alias = donnees.get_shared_index()
        # réseau (réponse coupée : HTTPException), téléchargement tronqué, bulk relu tronqué (EOFError) ou corrompu
        # (zlib.error) : on garde l'index actuel
        except (OSError, ValueError, EOFError, zlib.error, http.client.HTTPException) as e:
            vm.ecrire(f"  mise à jour impossible ({e.__class__.__name__}: {e}).")
        still = unknown_cards()
        vm.ecrire(f"  {len(miss) - len(still)} carte(s) retrouvée(s) ; {len(still)} toujours introuvable(s).")
    return oracle, find, tokens


def _find_rep(stem: str, *suffixes: str) -> Path | None:
    """Premier rapport du deck trouvé, dans l'ordre des suffixes, dans rapports/ du dépôt puis du dossier courant."""
    for d in (ROOT / "rapports", Path("rapports")):
        for sf in suffixes:
            p = d / f"{stem}.{sf}"
            if p.exists():
                return p
    return None


def _note_rapport(vault: Path, stem: str) -> str | None:
    """Note Decks/Rapports/<deck> - rapport.md, s'il y a un rapport ; renvoie son nom, ou None."""
    rap = _find_rep(stem, "manabase.json")
    old_txt = _find_rep(stem, "manabase.txt")
    hom = _find_rep(stem, "manabase_proposee.homogeneisation.json", "homogeneisation.json")
    sets_p = _find_rep(stem, "manabase_proposee.sets_choisis.txt", "sets_choisis.txt")
    if not (rap or old_txt or hom or sets_p):
        return None
    rn = f"{stem} - rapport"
    body = vn.report_note(
        stem,
        load_manabase_json(rap) if rap else None,
        load_report_json(hom, vo.HOMOGENEISATION_JSON_VERSION, "relancer l'homogénéisation") if hom else None,
        old_manabase=bool(old_txt),
        old_sets=bool(sets_p),
    )
    (vault / "Decks" / "Rapports").mkdir(exist_ok=True)
    (vault / "Decks" / "Rapports" / f"{rn}.md").write_text(body, encoding="utf-8")
    for old in (vault / "Decks" / f"{rn}.md", vault / "Decks" / f"{stem} - rapport manabase.md"):
        old.unlink(missing_ok=True)  # anciens emplacements (avant le sous-dossier)
    return rn


def _note_deck(lc: _Lancement, deck_file: str) -> None:
    """Écrit la note Decks/<deck>.md (et celle de son rapport) ; note dans lc.used et lc.commanders les cartes
    du deck, pour les notes de carte."""
    args, find, used, vault = lc.args, lc.find, lc.used, lc.vault
    stem = Path(deck_file).stem
    cards = parse_deck(deck_file)
    hist = load_history(deck_file, args.vault)
    cmd_mana = last_manabase_cmd(deck_file, args.vault)
    names, ccards = deck_commander(stem, args.commander, cmd_mana, lc.oracle, find)
    for ccard in ccards:  # le commandant n'est plus dans decklist/ : sans ça, pas de note de carte pour lui
        used.setdefault(ccard["name"], []).append(stem)
        lc.commanders.setdefault(ccard["name"], set()).add(stem)
    side = parse_deck(deck_file, side=True)
    groups, total, missing = vo.group_cards(cards, find, names)
    for _q, name, _s, _n in cards:
        used.setdefault(name, []).append(stem)
    identity = vo.deck_identity(ccards, [c for g in groups.values() for _, _, c, _, _ in g])
    deck_kw = vo.deck_keywords(groups, lc.all_kw)
    rn = _note_rapport(vault, stem)
    tts = vn.tts_block(
        identity if ccards else None,
        names,
        cards,
        find,
        tts_urls(identity if ccards else None, stem, ROOT / "config"),
        lc.moxfield.get(stem),
        stem,
        side,
        vo.deck_tokens(
            cards + side + [(1, n, None, None) for n in names],
            find,
            *lc.tokens,
            forced=lc.cfg_sets.get("jetons"),
            regles=es.Regles(lc.cfg_sets["esthetique"]),
        ),
        lc.commander_prints,
    )
    noms = names + [(find(n) or {"name": n})["name"] for _q, n, _s, _n in cards + side]
    sortis = {c: cm.de_la_carte(lc.commentaires, stem, c) for c in cm.hors_du_deck(lc.commentaires, stem, noms)}
    for c in sortis:  # carte commentée sortie de tous les decks : sa note garde ses commentaires
        used.setdefault(c, [])
    L = vn.deck_note(
        stem,
        names,
        ccards,
        identity,
        groups,
        total,
        missing,
        side,
        find,
        deck_kw,
        hist,
        lc.moxfield.get(stem),
        read_presentation(stem, ROOT / "config"),
        rn,
        tts,
        sortis,
        lien_carte=lc.lien_carte,
    )
    for _q, name, _s, _n in sorted(side, key=lambda x: x[1].lower()):
        used.setdefault(name, []).append(stem)
    (vault / "Decks" / f"{vo.safe(stem)}.md").write_text("\n".join(L), encoding="utf-8")
    vm.ecrire(f"Note du deck : {lien(vault / 'Decks' / (vo.safe(stem) + '.md'))}")


def _rulings_bulk(lc: _Lancement, rcache: dict[str, Rulings]) -> dict[str, Rulings]:
    """Rulings du fichier bulk ({oracle_id: [rulings]}) ; sans lui, repli : API carte par carte en parallèle
    (3 fils, cadence limitée) pour remplir rcache."""
    bulk = donnees.download_rulings() or {}
    if bulk:
        vm.ecrire(f"  {len(bulk)} cartes avec rulings (bulk) : aucune requête par carte.")
        return bulk
    find = lc.find
    todo = [c for n in lc.used if (c := find(n)) and not c.get("custom") and c["name"].lower() not in rcache]
    vm.ecrire(f"  Repli API : {len(todo)} carte(s) à interroger (3 en parallèle, cadence limitée)...")
    with ThreadPoolExecutor(max_workers=3) as ex:
        list(ex.map(lambda cc: fetch_rulings(cc, rcache, bulk), todo))
    return bulk


def _notes_cartes(
    lc: _Lancement, every_deck: list[str], card_decks: Appartenance, card_side: Appartenance, rcache: dict[str, Rulings]
) -> None:
    """Notes Cartes/<carte>.md : cartes des decks, commandants hors decklist et cartes citées dans le code."""
    args, find, used, vault = lc.args, lc.find, lc.used, lc.vault
    (vault / "Cartes").mkdir(exist_ok=True)
    prints_of, pindex = deck_prints(every_deck, find), donnees.get_print_index()
    in_code = vo.refs_by_card(card_refs(code_files()))
    try:
        cites = vo.resolve_card_refs(in_code, find)
    except EntreeInvalideError as e:  # lien du code vers une note inexistante : arrêt avec le message, sans trace
        sys.exit(str(e))
    for n in cites.values():  # carte citée dans le code : sa note, même sans deck
        used.setdefault(n, [])
    for n, ds in lc.commanders.items():  # commandant hors decklist : impression de config/commandants.json
        for d in ds:
            _q, _n, st, num = vo.commander_entry(d, n, lc.commander_prints)
            if st and num:
                prints_of.setdefault(n, {})[d] = (st.lower(), num)
    bulk = _rulings_bulk(lc, rcache) if args.rulings else {}
    written: set[str] = set()
    for name in used:
        c = find(name)
        if c is None or c["name"] in written:
            continue
        written.add(c["name"])
        rulings = fetch_rulings(c, rcache, bulk) if args.rulings and not c.get("custom") else None
        txt = vn.card_note(
            c,
            card_decks.get(c["name"], set()),
            card_side.get(c["name"], ()),
            lc.all_kw,
            prints_of.get(c["name"], {}),
            pindex,
            rulings,
            in_code.get(vo.safe(c["name"])),
            cm.par_deck(lc.commentaires, c["name"]),
        )
        (vault / "Cartes" / f"{vo.safe(c['name'])}.md").write_text(txt, encoding="utf-8")
    vm.ecrire(f"{len(written)} note(s) de carte dans {lien(vault / 'Cartes')}")


def main(argv: list[str] | None = None) -> None:
    """Entrée vault : écrit dans --vault les notes des decks, des cartes et de leurs mots-clés et types."""
    ap = parser()
    args = ap.parse_args(argv)
    present = _reset_prevu(args) if args.reset else []
    _decks_a_traiter(args, ap)
    moxfield = moxfield_links(ROOT / "config")
    oracle, find, tokens = _index_a_jour(args.decks)

    # lu avant le reset : un cache illisible arrête le vault avant toute suppression
    rcache_p = ROOT / "scryfall_data" / "rulings_cache.json"
    rcache = json.loads(rcache_p.read_text(encoding="utf-8")) if rcache_p.exists() else {}
    # le reset attend jusqu'ici : un --scan sans deck, un index illisible ou un téléchargement en échec laissaient le vault vide
    for p in present:
        shutil.rmtree(p) if p.is_dir() else p.unlink()
    vault = Path(args.vault)
    (vault / "Decks").mkdir(parents=True, exist_ok=True)
    lc = _Lancement(
        args=args,
        vault=vault,
        oracle=oracle,
        find=find,
        lien_carte=find if args.cartes else None,  # liens vers les notes de carte : seulement si elles existent
        all_kw=sorted({k for c in oracle.values() for k in c.get("kw", [])}, key=lambda k: -len(k)),
        tokens=tokens,
        moxfield=moxfield,
        commander_prints=config.load_commanders(),
        cfg_sets=config.load_config(),  # jetons forcés et réglages esthétiques (choix des jetons)
        commentaires=config.load_commentaires(),
        used={},
        commanders={},
    )
    for deck_file in args.decks:
        _note_deck(lc, deck_file)

    dl = ROOT / "decklist"
    every_deck = list(
        dict.fromkeys(
            args.decks + [str(p) for p in sorted(dl.glob("*.txt")) if not vo.is_report(p) and len(parse_deck(p)) >= 3]
        )
    )
    card_decks, kw_cards, kw_decks, card_side = deck_membership(every_deck, find, lc.all_kw)
    for n, ds in lc.commanders.items():
        card_decks.setdefault(n, set()).update(ds)
        for k in vo.card_keywords(find(n), lc.all_kw):
            kw_cards.setdefault(k, set()).add(n)
            kw_decks.setdefault(k, set()).update(ds)
    write_keyword_notes(vault, kw_cards, kw_decks, with_cards=args.cartes, cr=donnees.download_comp_rules())
    write_type_notes(vault, card_decks, find, with_cards=args.cartes)
    write_creature_type_notes(vault, card_decks, find, with_cards=args.cartes)
    if args.cartes:
        _notes_cartes(lc, every_deck, card_decks, card_side, rcache)
        if args.rulings:
            donnees.ecrire_texte(rcache_p, json.dumps(rcache, ensure_ascii=False))
    if (vault / "Code").is_dir():  # notes du code générées en local avant Projet/ : remplacées par Projet/Code/
        shutil.rmtree(vault / "Code")
    recopie_doc(vault)
    write_graph_colors(vault)
    write_graph_startup(vault)
