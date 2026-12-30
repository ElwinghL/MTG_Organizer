"""Préférences de l'utilisateur dans config/ : sets_config.json (sets, impressions, jetons), choix_cartes.json (choix de
cartes), commandants.json (impression du commandant de chaque deck), decks.json (fiche de chaque deck, fiche.py),
commentaires.json (commentaires par carte, commentaires.py) et journal_choix.jsonl. Seul code qui lit ou
écrit ces fichiers ; les modèles sets_config, choix_cartes et journal_choix travaillent sur les données.

Un JSON invalide arrête les scripts : repartir des valeurs par défaut écraserait les choix à la sauvegarde suivante."""

import json
import sys
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any, TypeGuard

import choix_cartes as cc
import commentaires as cm
import fiche
import sets_config as sc
import vues.messages as vm
from controleurs.donnees import ROOT, ecrire_texte

CONFIG_FILE = ROOT / "config" / "sets_config.json"
COMMANDERS_FILE = ROOT / "config" / "commandants.json"
DECKS_FILE = ROOT / "config" / "decks.json"
JOURNAL_FILE = "journal_choix.jsonl"  # dans config/, à côté de sets_config.json

# [carte, set, numéro] de l'impression d'un commandant
type Impression = list[str]


def _read(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:  # seulement absent : une erreur de lecture rendrait des défauts, réécrits ensuite
        return {}
    except ValueError as e:  # ne jamais repartir de valeurs vides : une sauvegarde les écraserait
        sys.exit(f"{path} invalide ({e}) : corrige le fichier puis relance.")


def _write(path: Path, data: object) -> None:
    ecrire_texte(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


# ---------------------------------------------------------------------------
# sets_config.json
# ---------------------------------------------------------------------------


def load_config() -> sc.Config:
    """Réglages des sets (sets_config.normalise) ; valeurs par défaut si le fichier est absent."""
    migrate()  # choix de cartes d'avant (terrains_bannis...) : partis avant toute sauvegarde
    data = _read(CONFIG_FILE)
    try:
        return sc.normalise(data)
    except ValueError as e:
        sys.exit(f"{CONFIG_FILE} invalide ({e}) : corrige le fichier puis relance.")


def save_config(cfg: sc.Config) -> None:
    """Écrit config/sets_config.json."""
    _write(CONFIG_FILE, cfg)


# ---------------------------------------------------------------------------
# commandants.json
# ---------------------------------------------------------------------------


def _raw_commanders() -> dict[str, Any]:
    return _read(COMMANDERS_FILE)


def _double(v: object) -> TypeGuard[list[list[Any]]]:
    """Forme des partenaires : [[carte, set, numéro, image?], [carte, set, numéro, image?]]."""
    return isinstance(v, list) and len(v) == 2 and all(isinstance(e, list) for e in v)


def _entries(v: object) -> list[list[Any]]:
    """Les entrées [carte, set, numéro, image?] d'un deck, forme plate ou double."""
    return [e for e in (v if _double(v) else [v]) if isinstance(e, list) and len(e) >= 3]


def load_commanders() -> dict[str, list[Impression]]:
    """{deck : [[carte, set, numéro]]} : impression de chaque commandant (un, ou deux partenaires), gardée hors de
    decklist/ (bulk edit Moxfield). Écrit par l'homogénéisation (chaîne avec --commander) et par la page d'aperçu.
    Un 4e élément (image, voir commander_image) est ignoré ici."""
    return {str(k): [[str(x) for x in e[:3]] for e in _entries(v)] for k, v in _raw_commanders().items() if _entries(v)}


def commander_image(stem: str, name: str) -> Path | None:
    """Chemin de l'image du commandant name du deck (4e élément, relatif à la racine du projet), ou None.
    Sert aux commandants maison, qui n'ont pas d'image Scryfall."""
    norm = lambda n: str(n).strip().lower().replace(" // ", " / ")
    e = next((e for e in _entries(_raw_commanders().get(stem)) if norm(e[0]) == norm(name)), None)
    return ROOT / e[3] if e and len(e) >= 4 and e[3] else None


def set_commander(stem: str, prints: Iterable[tuple[str, str | None, str | None]]) -> None:
    """prints : [(carte, set, numéro)], un commandant (forme plate) ou deux partenaires (forme double). L'image
    (4e élément, notée à la main) reste sur sa carte, même quand on passe d'une forme à l'autre."""
    data = _raw_commanders()
    old = data.get(stem)
    olds = old if _double(old) else [old] if isinstance(old, list) else []
    norm = lambda n: str(n).strip().lower().replace(" // ", " / ")
    images = {norm(o[0]): o[3:] for o in olds if isinstance(o, list) and len(o) >= 4}
    new = [[n, (s or "").upper(), num or ""] + images.get(norm(n), []) for n, s, num in prints]
    data[stem] = new[0] if len(new) == 1 else new
    _write(COMMANDERS_FILE, data)


# ---------------------------------------------------------------------------
# decks.json (format : docstring de fiche.py)
# ---------------------------------------------------------------------------


def load_decks() -> dict[str, dict[str, Any]]:
    """{deck sans .txt : fiche} ; vide si le fichier est absent (JSON invalide : arrêt, comme les autres). Anciens
    buts landfall / gain-vie / perte-vie lus comme des styles (fiche.a_jour), réécrits ainsi au prochain
    enregistrement."""
    return {k: fiche.a_jour(f) for k, f in _read(DECKS_FILE).items()}


def save_decks(decks: dict[str, dict[str, Any]]) -> None:
    """Écrit config/decks.json (fiches des decks)."""
    _write(DECKS_FILE, decks)


def memo_decks() -> dict[str, dict[str, str]]:
    """Options mémorisées par le menu pour chaque deck (config/lanceur.json, clé memo_decks), lues pour la
    migration vers decks.json : {"<deck>.txt": {entrée : ligne d'options}}."""
    return _read(ROOT / "config" / "lanceur.json").get("memo_decks", {})


# ---------------------------------------------------------------------------
# commentaires.json (format : docstring de commentaires.py)
# ---------------------------------------------------------------------------


def commentaires_file() -> Path:
    """Chemin de config/commentaires.json."""
    return CONFIG_FILE.with_name("commentaires.json")


def load_commentaires() -> cm.Commentaires:
    """{deck : {carte : [commentaires]}} ; vide si le fichier est absent ; structure invalide : arrêt."""
    data = _read(commentaires_file())
    try:
        cm.valider(data)
    except ValueError as e:
        sys.exit(f"{commentaires_file()} invalide ({e}) : corrige le fichier puis relance.")
    return data


def commenter(deck: str, carte: str, texte: str, *, retirer: bool = False) -> cm.Commentaires:
    """Ajoute (ou retire) un commentaire, relu juste avant pour ne pas écraser une modification faite à la main ;
    rend la nouvelle structure. ValueError (commentaire vide, trop long, introuvable) : rien n'est écrit."""
    data = (cm.retirer if retirer else cm.ajouter)(load_commentaires(), deck, carte, texte)
    _write(commentaires_file(), data)
    return data


# ---------------------------------------------------------------------------
# choix_cartes.json (format : docstring de choix_cartes.py)
# ---------------------------------------------------------------------------


def choix_file() -> Path:
    """config/choix_cartes.json, à côté de sets_config.json : un test qui déplace l'un déplace l'autre."""
    return CONFIG_FILE.with_name("choix_cartes.json")


def migrate() -> None:
    """Déplace une fois les choix rangés autrefois dans sets_config.json vers choix_cartes.json. Une même clé
    dans les deux fichiers : arrêt, sans rien toucher (à trancher à la main)."""
    old = _read(CONFIG_FILE)
    moved = {k: old[k] for k in cc.KEYS if k in old}
    if not moved:
        return
    new = _read(choix_file())
    both = sorted(set(moved) & set(new))
    if both:
        sys.exit(
            f"{', '.join(both)} : à la fois dans {CONFIG_FILE} et {choix_file()} ; garde une seule "
            f"version (dans {choix_file().name}), puis relance."
        )
    _write(choix_file(), {**new, **moved})
    _write(CONFIG_FILE, {k: v for k, v in old.items() if k not in moved})
    vm.ecrire(f"Choix de cartes ({', '.join(moved)}) déplacés de {CONFIG_FILE.name} vers {choix_file().name}.")


def load_choix() -> cc.Choix:
    """{clé : valeur} pour toutes les clés de choix_cartes.KEYS (choix_cartes.normalise)."""
    migrate()
    data = _read(choix_file())
    try:
        return cc.normalise(data)
    except ValueError as e:
        sys.exit(f"{choix_file()} invalide ({e}) : corrige le fichier puis relance.")


def save_choix(c: cc.Choix) -> None:
    """Écrit config/choix_cartes.json."""
    _write(choix_file(), c)


def _modifier(change: Callable[..., bool], *args: object) -> None:
    """Lecture, modification par le modèle, écriture seulement si les choix ont changé."""
    c = load_choix()
    if change(c, *args):
        save_choix(c)


def ban_land(name: str) -> None:
    """Terrain banni de la manabase, pour tous les decks (touche b de l'écran des terrains)."""
    _modifier(cc.ajouter_partout, "terrains_bannis", name)


def ban_suggestion_all(name: str) -> None:
    """Carte bannie des suggestions de l'équilibrage, pour tous les decks (touche b)."""
    _modifier(cc.ajouter_partout, "suggestions_bannies_partout", name)


def ban_suggestion(deck: str, name: str) -> None:
    """Carte bannie des suggestions de l'équilibrage, pour ce deck seulement (touche e)."""
    _modifier(cc.ajouter_au_deck, "suggestions_bannies", deck, name)


def exclude_land(deck: str, name: str) -> None:
    """Terrain plus jamais proposé en ajout pour ce deck, sans être banni des autres (touche e)."""
    _modifier(cc.ajouter_au_deck, "terrains_exclus", deck, name)


def unlock_land(deck: str, name: str) -> None:
    """Terrain du deck verrouillé (règle de prudence) rendu remplaçable pour ce deck (touche d)."""
    _modifier(cc.ajouter_au_deck, "terrains_deverrouilles", deck, name)


def retire_land(deck: str, name: str) -> None:
    """Terrain imposé (Urborg, Gond Gate..., ou plancher d'un basique) retiré de ce deck (touche r)."""
    _modifier(cc.ajouter_au_deck, "terrains_retires", deck, name)


def mark_core(deck: str, name: str) -> None:
    """Carte du cœur de ce deck : jamais proposée au retrait par l'équilibrage (touche c)."""
    _modifier(cc.ajouter_au_deck, "coeur", deck, name)


def unmark_core(deck: str, name: str) -> None:
    """Retire une carte du cœur de ce deck (touche c de l'écran « deck complet »)."""
    _modifier(cc.retirer_du_coeur, deck, name)


def set_floor(deck: str, name: str, n: int) -> None:
    """Plancher d'un basique fixé à la main pour ce deck (touche p de l'écran des terrains)."""
    _modifier(cc.fixer_plancher, deck, name, n)


# ---------------------------------------------------------------------------
# journal_choix.jsonl (format : docstring de journal_choix.py)
# ---------------------------------------------------------------------------


def ecrire_journal(lines: Iterable[object]) -> None:
    """Ajoute des lignes au journal, jamais réécrit."""
    with (CONFIG_FILE.parent / JOURNAL_FILE).open("a", encoding="utf-8") as f:
        f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in lines)


def lire_journal() -> list[dict[str, Any]]:
    """Lignes du journal (dicts), [] s'il n'existe pas encore ; une ligne illisible arrête avec son numéro."""
    path = CONFIG_FILE.parent / JOURNAL_FILE
    if not path.exists():
        return []
    out: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as e:
                sys.exit(f"{path} ligne {i} invalide ({e}) : corrige le fichier puis relance.")
    return out
