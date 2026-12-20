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
    lanceur.py sets liste
    lanceur.py sets favori ajouter sos sta [--position 1]
    lanceur.py sets favori retirer sta
    lanceur.py sets interdit ajouter tmc msc
    lanceur.py sets interdit retirer tmc
    lanceur.py sets banni ajouter sld
    lanceur.py sets banni retirer sld
    lanceur.py sets terrains sos
    lanceur.py sets reinitialiser

Les choix de cartes (terrains bannis, cœur, exclus...) sont dans config/choix_cartes.json (choix_cartes.py).

Un set ajouté à une liste est retiré des deux autres. Les codes sont
ceux de Scryfall (sos, sta, plst...), insensibles à la casse ; un code inconnu du
cache Scryfall est signalé (mais accepté).
"""

import sys

DEFAULTS = {
    "favoris": ["sta", "sos", "soa"],
    "interdits": ["tmc", "msc", "msh", "mar", "prm", "spg"],   # déconseillés : dernier recours
    "bannis": [],                                               # dernier recours absolu
    "terrains": "sos",
}
STATES = ("favori", "neutre", "deconseille", "banni")
_STATE_KEY = {"favori": "favoris", "deconseille": "interdits", "banni": "bannis"}


def _textes(v, n=None):
    """v est une liste de textes (de n éléments si n est donné)."""
    return isinstance(v, list) and all(isinstance(x, str) for x in v) and (n is None or len(v) == n)


def normalise(data):
    """{"favoris", "interdits", "bannis", "terrains"[, "impressions", "jetons"]} depuis le JSON lu, défauts pour les
    clés absentes. Une valeur mal typée lève ValueError : l'ignorer la ferait effacer par la sauvegarde suivante.
    Les clés inconnues (ajoutées à la main) sont gardées telles quelles, pour la même raison."""
    if not isinstance(data, dict):
        raise ValueError("le fichier doit contenir un objet JSON {...}")
    cfg = {k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULTS.items()}
    cfg.update({k: v for k, v in data.items() if k not in DEFAULTS and k not in ("impressions", "jetons")})
    for k in ("favoris", "interdits", "bannis"):
        if k in data:
            if not _textes(data[k]):
                raise ValueError(f"« {k} » doit être une liste de codes de set, par exemple [\"sta\", \"sos\"]")
            cfg[k] = [x.lower() for x in data[k]]
    if "terrains" in data:
        if not isinstance(data["terrains"], str):
            raise ValueError("« terrains » doit être un code de set, par exemple \"sos\"")
        cfg["terrains"] = data["terrains"].lower()
    if "impressions" in data:                             # {carte : [set, numéro]} (apercu_prints.py)
        imp = data["impressions"]
        bad = [k for k, v in imp.items() if not _textes(v, 2)] if isinstance(imp, dict) else ["impressions"]
        if bad:
            raise ValueError(f"« impressions » : {bad[0]} doit valoir [\"set\", \"numéro\"]")
        cfg["impressions"] = {k.lower(): [v[0].lower(), v[1]] for k, v in imp.items()}
    if "jetons" in data:                                  # {oracle_id du jeton : [set, numéro, nom]}
        jet = data["jetons"]
        bad = [k for k, v in jet.items() if not _textes(v, 3)] if isinstance(jet, dict) else ["jetons"]
        if bad:
            raise ValueError(f"« jetons » : {bad[0]} doit valoir [\"set\", \"numéro\", \"nom\"]")
        cfg["jetons"] = {k: [v[0].lower(), v[1], v[2]] for k, v in jet.items()}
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


def known_set_codes():
    """Codes de set présents dans le cache Scryfall (vide si pas de cache)."""
    try:
        import contextlib
        import io
        from controleurs.donnees import CACHE_FILE, get_shared_index
        if not CACHE_FILE.exists():
            return set()
        with contextlib.redirect_stdout(io.StringIO()):
            oracle, _ = get_shared_index()
        return {p["set"] for ci in oracle.values() for p in ci["prints"]}
    except Exception:
        return set()


def show(cfg):
    from controleurs.config import CONFIG_FILE     # éditeur des sets : sans main() à l'étape c7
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
    from controleurs.config import load_config, save_config     # éditeur des sets : sans main() à l'étape c7
    cfg = load_config()
    cmd = a[0].lower()

    if cmd in ("liste", "list"):
        show(cfg)
        return 0

    if cmd in ("reinitialiser", "reset"):
        # seules les listes de sets reviennent aux défauts : impressions, jetons et clés ajoutées à la main restent
        save_config({**cfg, **{k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULTS.items()}})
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

