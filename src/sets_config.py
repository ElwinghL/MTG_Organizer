#!/usr/bin/env python3
"""
sets_config.py — gère les sets FAVORIS, DÉCONSEILLÉS (« interdits ») et BANNIS de l'homogénéisation.

Fichier de configuration : <racine>/config/sets_config.json (créé au premier usage),
lu par homogeneise_sets.py à chaque lancement.

  favoris   : sets privilégiés (le premier de la liste gagne). Leurs impressions
              passent avant le set-cover, même si leur cadre est « spécial ».
  interdits : sets déconseillés, utilisés en tout dernier recours seulement.
  bannis    : sets évités plus encore que les « interdits » : utilisés seulement
              si une carte n'existe NULLE PART ailleurs (dernier recours absolu).
  terrains  : set imposé pour les terrains de base (et prioritaire pour les autres).

Utilisation :
    python3 sets_config.py liste
    python3 sets_config.py favori ajouter sos sta [--position 1]
    python3 sets_config.py favori retirer sta
    python3 sets_config.py interdit ajouter tmc msc
    python3 sets_config.py interdit retirer tmc
    python3 sets_config.py banni ajouter sld
    python3 sets_config.py banni retirer sld
    python3 sets_config.py terrains sos
    python3 sets_config.py reinitialiser

Un set ajouté à une liste est retiré des deux autres. Les codes sont
ceux de Scryfall (sos, sta, plst...), insensibles à la casse ; un code inconnu du
cache Scryfall est signalé (mais accepté).
"""

import json
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
ROOT = _HERE.parent if _HERE.name.lower() == "src" else _HERE
CONFIG_DIRNAME = "config"
CONFIG_FILE = ROOT / CONFIG_DIRNAME / "sets_config.json"
COMMANDERS_FILE = ROOT / CONFIG_DIRNAME / "commandants.json"
_OLD_CONFIG_FILE = ROOT / "sets_config.json"      # ancien emplacement (racine)


def _migrate_old_config():
    """Déplace l'ancien sets_config.json de la racine vers config/."""
    try:
        if _OLD_CONFIG_FILE.exists() and not CONFIG_FILE.exists():
            CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
            _OLD_CONFIG_FILE.replace(CONFIG_FILE)
    except OSError:
        pass


_migrate_old_config()

DEFAULTS = {
    "favoris": ["sta", "sos", "soa"],
    "interdits": ["tmc", "msc", "msh", "mar", "prm", "spg"],   # déconseillés : dernier recours
    "bannis": [],                                               # dernier recours absolu
    "terrains": "sos",
}
STATES = ("favori", "neutre", "deconseille", "banni")
_STATE_KEY = {"favori": "favoris", "deconseille": "interdits", "banni": "bannis"}


def load_config():
    """Renvoie {"favoris": [...], "interdits": [...], "terrains": str} (défauts si
    le fichier est absent ou illisible)."""
    cfg = {k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULTS.items()}
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        for k in ("favoris", "interdits", "bannis"):
            if isinstance(data.get(k), list):
                cfg[k] = [str(x).lower() for x in data[k]]
        if isinstance(data.get("terrains"), str):
            cfg["terrains"] = data["terrains"].lower()
        if isinstance(data.get("terrains_bannis"), list):     # noms de terrains (manabase.py)
            cfg["terrains_bannis"] = [str(x) for x in data["terrains_bannis"]]
        sb_ = data.get("suggestions_bannies")                 # {deck : [noms]} (equilibrage.py, touche b)
        if isinstance(sb_, list) and sb_:
            # ancien format, commun à tous les decks : impossible de savoir à quels decks l'appliquer
            raise ValueError("« suggestions_bannies » est maintenant par deck : {\"<deck>\": [\"Carte\", ...]} ; "
                             "range ces noms sous les decks voulus")
        if isinstance(sb_, dict):
            cfg["suggestions_bannies"] = {str(k): [str(x) for x in v] for k, v in sb_.items() if isinstance(v, list)}
        if isinstance(data.get("terrains_exclus"), dict):     # {deck : [noms]} (manabase.py, touche e)
            cfg["terrains_exclus"] = {str(k): [str(x) for x in v] for k, v in data["terrains_exclus"].items()
                                      if isinstance(v, list)}
        if isinstance(data.get("terrains_retires"), dict):    # {deck : [noms]} (manabase.py, touche r)
            cfg["terrains_retires"] = {str(k): [str(x) for x in v] for k, v in data["terrains_retires"].items()
                                       if isinstance(v, list)}
        if isinstance(data.get("coeur"), dict):               # {deck : [noms]} (equilibrage.py, touche c)
            cfg["coeur"] = {str(k): [str(x) for x in v] for k, v in data["coeur"].items() if isinstance(v, list)}
        if isinstance(data.get("impressions"), dict):         # {carte : [set, numéro]} (apercu_prints.py)
            cfg["impressions"] = {str(k).lower(): [str(v[0]).lower(), str(v[1])]
                                  for k, v in data["impressions"].items()
                                  if isinstance(v, list) and len(v) == 2}
        if isinstance(data.get("jetons"), dict):              # {oracle_id du jeton : [set, numéro, nom]}
            cfg["jetons"] = {str(k): [str(v[0]).lower(), str(v[1]), str(v[2])]
                             for k, v in data["jetons"].items() if isinstance(v, list) and len(v) == 3}
    except OSError:
        pass                       # fichier absent : valeurs par défaut
    except ValueError as e:        # ne jamais repartir des défauts : un save les écraserait
        sys.exit(f"{CONFIG_FILE} invalide ({e}) : corrige le fichier puis relance.")
    cfg.setdefault("suggestions_bannies", {})
    cfg.setdefault("coeur", {})
    cfg.setdefault("terrains_retires", {})
    cfg.setdefault("terrains_exclus", {})
    return cfg


def state_of(cfg, code):
    code = code.lower()
    for st, key in _STATE_KEY.items():
        if code in cfg.get(key, []):
            return st
    return "neutre"


def set_state(cfg, code, state):
    """Met un set dans l'état donné (favori / neutre / deconseille / banni) en le
    retirant des autres listes. Un favori est ajouté en fin de liste (priorité la plus basse)."""
    code = code.strip().lower()
    if state not in STATES:
        raise ValueError(f"état inconnu : {state}")
    for key in _STATE_KEY.values():
        if code in cfg.setdefault(key, []):
            cfg[key].remove(code)
    if state != "neutre":
        cfg[_STATE_KEY[state]].append(code)
    return cfg


def set_print(cfg, card_key, set_code, num):
    """Impose une impression à une carte (nom Scryfall en minuscules), pour tous les decks."""
    cfg.setdefault("impressions", {})[card_key.lower()] = [set_code.lower(), str(num)]
    return cfg


def set_token(cfg, key, set_code=None, num=None, name=""):
    """Force l'impression d'un jeton (clé = oracle_id) pour tous les decks ; sans set_code : retire le
    forçage (le vault choisit alors selon les sets du deck)."""
    tokens = cfg.setdefault("jetons", {})
    if set_code:
        tokens[key] = [set_code.lower(), str(num), name]
    else:
        tokens.pop(key, None)
    return cfg


def _raw_commanders():
    try:
        return json.loads(COMMANDERS_FILE.read_text(encoding="utf-8"))
    except OSError:
        return {}
    except ValueError as e:        # comme sets_config.json : ne jamais écraser un fichier mal édité
        sys.exit(f"{COMMANDERS_FILE} invalide ({e}) : corrige le fichier puis relance.")


def load_commanders():
    """{deck : [carte, set, numéro]} : impression du commandant, gardée hors de decklist/ (bulk edit Moxfield).
    Écrit par homogeneise_sets.py (chaîne avec --commander) et par la page d'aperçu (apercu_prints.py).
    Un 4e élément (image, voir commander_image) est ignoré ici."""
    return {str(k): [str(x) for x in v[:3]] for k, v in _raw_commanders().items()
            if isinstance(v, list) and len(v) >= 3}


def commander_image(stem):
    """Chemin de l'image du commandant (4e élément, relatif à la racine du projet), ou None.
    Sert aux commandants maison, qui n'ont pas d'image Scryfall."""
    v = _raw_commanders().get(stem)
    return ROOT / v[3] if isinstance(v, list) and len(v) >= 4 and v[3] else None


def set_commander(stem, name, set_code, num):
    """Remplace carte, set et numéro ; garde l'image (4e élément) notée à la main."""
    data = _raw_commanders()
    old = data.get(stem)
    data[stem] = [name, (set_code or "").upper(), num or ""] + (old[3:] if isinstance(old, list) else [])
    COMMANDERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    COMMANDERS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def ban_suggestion(deck, name):
    """Bannit une carte des suggestions de l'équilibrage, pour ce deck seulement (sans doublon)."""
    cfg = load_config()
    names = cfg["suggestions_bannies"].setdefault(deck, [])
    if name.lower() not in {n.lower() for n in names}:
        names.append(name)
        save_config(cfg)


def ban_land(name):
    """Terrain banni de la manabase, pour tous les decks (touche b de l'écran des terrains)."""
    cfg = load_config()
    names = cfg.setdefault("terrains_bannis", [])
    if name.lower() not in {n.lower() for n in names}:
        names.append(name)
        save_config(cfg)


def exclude_land(deck, name):
    """Terrain plus jamais proposé en ajout pour ce deck, sans être banni des autres (touche e)."""
    cfg = load_config()
    names = cfg["terrains_exclus"].setdefault(deck, [])
    if name.lower() not in {n.lower() for n in names}:
        names.append(name)
        save_config(cfg)


def retire_land(deck, name):
    """Terrain imposé (Urborg, Gond Gate..., ou plancher d'un basique) retiré de ce deck (touche r)."""
    cfg = load_config()
    names = cfg["terrains_retires"].setdefault(deck, [])
    if name.lower() not in {n.lower() for n in names}:
        names.append(name)
        save_config(cfg)


def mark_core(deck, name):
    """Carte du cœur de ce deck : jamais proposée au retrait par l'équilibrage (sans doublon)."""
    cfg = load_config()
    names = cfg["coeur"].setdefault(deck, [])
    if name.lower() not in {n.lower() for n in names}:
        names.append(name)
        save_config(cfg)


def unmark_core(deck, name):
    """Retire une carte du cœur de ce deck (touche c de l'écran « deck complet »)."""
    cfg = load_config()
    names = cfg["coeur"].get(deck, [])
    keep = [n for n in names if n.lower() != name.lower()]
    if keep != names:
        cfg["coeur"][deck] = keep
        save_config(cfg)


def save_config(cfg):
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")


def known_set_codes():
    """Codes de set présents dans le cache Scryfall (vide si pas de cache)."""
    try:
        import contextlib
        import io
        sys.path.insert(0, str(_HERE))
        from scryfall_bulk import CACHE_FILE, get_shared_index
        if not CACHE_FILE.exists():
            return set()
        with contextlib.redirect_stdout(io.StringIO()):
            oracle, _ = get_shared_index()
        return {p["set"] for ci in oracle.values() for p in ci["prints"]}
    except Exception:
        return set()


def show(cfg):
    print(f"Fichier : {CONFIG_FILE}{'' if CONFIG_FILE.exists() else '  (pas encore créé : valeurs par défaut)'}")
    print("Favoris (priorité décroissante) : " + (", ".join(s.upper() for s in cfg["favoris"]) or "—"))
    print("Interdits (dernier recours)     : " + (", ".join(s.upper() for s in cfg["interdits"]) or "—"))
    print("Bannis (dernier recours absolu)  : " + (", ".join(s.upper() for s in cfg["bannis"]) or "—"))
    print(f"Set des terrains de base        : {cfg['terrains'].upper()}")


def _norm(codes):
    out = []
    for c in codes:
        c = c.strip().lower()
        if c and c not in out:
            out.append(c)
    return out


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    if not a or a[0] in ("-h", "--help", "aide"):
        print(__doc__)
        return 0
    cfg = load_config()
    cmd = a[0].lower()

    if cmd in ("liste", "list"):
        show(cfg)
        return 0

    if cmd in ("reinitialiser", "reset"):
        save_config({**{k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULTS.items()},
                     "terrains_bannis": cfg.get("terrains_bannis", []),   # terrains bannis et impressions
                     "impressions": cfg.get("impressions", {}),           # choisies : conservés
                     "jetons": cfg.get("jetons", {}),
                     "suggestions_bannies": cfg["suggestions_bannies"],
                     "coeur": cfg["coeur"],
                     "terrains_retires": cfg["terrains_retires"],
                     "terrains_exclus": cfg["terrains_exclus"]})
        print("Configuration réinitialisée.")
        show(load_config())
        return 0

    if cmd in ("terrains", "terrain"):
        if len(a) != 2:
            print("Usage : sets_config.py terrains CODE")
            return 1
        cfg["terrains"] = a[1].strip().lower()
        save_config(cfg)
        print(f"Set des terrains de base : {cfg['terrains'].upper()}")
        return 0

    if cmd in ("favori", "favoris", "interdit", "interdits", "banni", "bannis"):
        key = ("favoris" if cmd.startswith("favori")
               else "bannis" if cmd.startswith("banni") else "interdits")
        others = [k for k in ("favoris", "interdits", "bannis") if k != key]
        if len(a) < 3 or a[1].lower() not in ("ajouter", "retirer", "add", "remove"):
            print(f"Usage : sets_config.py {cmd} ajouter|retirer CODE [CODE...]")
            return 1
        action = "ajouter" if a[1].lower() in ("ajouter", "add") else "retirer"
        rest = a[2:]
        position = None
        if "--position" in rest:
            i = rest.index("--position")
            try:
                position = int(rest[i + 1])
            except (IndexError, ValueError):
                print("--position attend un nombre (1 = premier).")
                return 1
            del rest[i:i + 2]
        codes = _norm(rest)
        if not codes:
            print("Aucun code de set donné.")
            return 1
        if action == "ajouter":
            known = known_set_codes()
            for c in codes:
                if known and c not in known:
                    print(f"⚠ « {c} » n'existe pas dans le cache Scryfall (ajouté quand même).")
                for other in others:
                    if c in cfg[other]:
                        cfg[other].remove(c)
                        print(f"  {c.upper()} retiré de la liste « {other} ».")
                if c in cfg[key]:
                    cfg[key].remove(c)         # re-ajout = déplacement
                if position is None:
                    cfg[key].append(c)
                else:
                    cfg[key].insert(max(0, position - 1), c)
                    position += 1
                print(f"  {c.upper()} ajouté aux {key}.")
        else:
            for c in codes:
                if c in cfg[key]:
                    cfg[key].remove(c)
                    print(f"  {c.upper()} retiré des {key}.")
                else:
                    print(f"  {c.upper()} n'était pas dans les {key}.")
        save_config(cfg)
        print()
        show(cfg)
        return 0

    print(f"Commande inconnue : {cmd}\n")
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
