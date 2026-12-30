"""sets_config.py — gère les sets FAVORIS, DÉCONSEILLÉS (« interdits ») et BANNIS de l'homogénéisation.

Fichier de configuration : <racine>/config/sets_config.json (créé au premier usage),
lu par homogeneise_sets.py à chaque lancement.

  favoris   : sets privilégiés (le premier de la liste gagne). Leurs impressions
              passent avant le set-cover, même si leur cadre est « spécial ».
  interdits : sets déconseillés, utilisés en tout dernier recours seulement.
  bannis    : sets évités plus encore que les « interdits » : utilisés seulement
              si une carte n'existe NULLE PART ailleurs (dernier recours absolu).
  terrains  : set imposé pour les terrains de base (et prioritaire pour les autres).
  esthetique : réglages esthétiques des impressions (bordure, cadre...), voir esthetique.py.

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

import copy
from collections.abc import Iterable
from typing import Any

import esthetique as es

# config/sets_config.json lu par normalise (clés de DEFAULTS, impressions, jetons, clés ajoutées à la main)
type Config = dict[str, Any]

# défauts d'un nouvel utilisateur (pas encore de config/sets_config.json) : aucun goût imposé
DEFAULTS = {
    "favoris": [],
    "interdits": [],  # déconseillés : dernier recours
    "bannis": [],  # dernier recours absolu
    "terrains": "",  # aucun set imposé aux terrains
    "esthetique": es.DEFAUTS,
}
# Réglages d'avant les réglages esthétiques (constantes du code jusque-là) : une config écrite avant eux
# (fichier présent, sans clé « esthetique ») se lit avec ces valeurs pour ses clés absentes, afin que ses decks ne
# changent pas ; rien n'est réécrit (la prochaine sauvegarde y écrit ces mêmes valeurs). Leurs impressions passent
# sous celles de la config, comme l'ancienne table du code. tests/impressions_reference/reglages_historiques.json
# en garde une copie figée.
HISTORIQUE = {
    "favoris": ["sta", "sos", "soa"],
    "interdits": ["tmc", "msc", "msh", "mar", "prm", "spg"],
    "bannis": [],
    "terrains": "sos",
    "lairs": "dmr",  # les Lairs (trilands à rebond) : DMR si possible
    # table de données figée (impressions de l'ancienne config), pas une exception par carte : pas de lien vers les notes de cartes
    "impressions": {
        "yavimaya, cradle of growth": ["ltc", "377"],  # alias : Fangorn Forest
        "urborg, tomb of yawgmoth": ["ltc", "375"],  # alias : The Dead Marshes
        "bojuka bog": ["ltc", "358"],  # alias : Barrow-Downs
        # cailloux à mana : même style borderless « inversé »
        "sol ring": ["sld", "1494"],
        "arcane signet": ["sld", "1919"],
        "chromatic lantern": ["sld", "2314"],
        "chromatic orrery": ["lcc", "107"],
        "fellwar stone": ["cmm", "657"],  # CMM borderless « inversé »
        "commander's sphere": ["cmm", "655"],  # même série CMM (borderless inversé)
        "thought vessel": ["sld", "2561"],  # même drop que Fellwar Stone (2557)
        "star compass": ["spg", "18"],
        "counterspell": ["sld", "1933"],
        "mind stone": ["soc", "352"],
        "swiftfoot boots": ["fdn", "355"],
        "emerald medallion": ["mh3", "345"],
        "jet medallion": ["mh3", "346"],
        "pearl medallion": ["mh3", "347"],
        "ruby medallion": ["mh3", "348"],
        "sapphire medallion": ["mh3", "349"],
    },
    "esthetique": {
        "cartes": {
            "bordure": {"accepter": ["black"], "second": ["*"], "ecarter": ["borderless"]},
            "cadre": {"accepter": ["2015"], "second": ["*"], "jamais": ["future"]},
            "effets": {"ecarter": ["showcase", "inverted", "colorshifted"]},
            "promos": {
                "ecarter": [
                    "borderless",
                    "concept",
                    "fullart",
                    "galaxyfoil",
                    "scroll",
                    "serialized",
                    "showcase",
                    "sourcematerial",
                    "storybook",
                    "textless",
                    "thick",
                ]
            },
            "full_art": {"ecarter": ["oui"]},
            "textless": {"ecarter": ["oui"]},
            "foil_seul": {"dernier": ["oui"]},
            "numerique": {"ecarter": ["oui"]},
        },
        "terrains": {
            "effets": {"ecarter": ["*"]},
            "promos": {"ecarter": ["extendedart", "surgefoil"]},
            "types_de_set": {"ecarter": ["memorabilia", "alchemy", "treasure_chest"]},
            "sets": {
                "30a": {
                    "cadre": {"accepter": ["2015"], "ecarter": ["*"]},
                    "types_de_set": {"accepter": ["memorabilia"]},
                }
            },
            "favoris_acceptent_tout": False,
        },
        "basiques": {"full_art": {"accepter": ["oui"]}, "promos": {"accepter": ["fullart"]}},
        "artefacts": {"favoris": ["*", "clb", "ltc"]},
        "cailloux": {
            "favoris": [
                {"sets": ["lcc", "mh3", "spg", "cmm"], "si": {"bordure": "borderless", "effets": "inverted"}},
                "plst",
                "*",
                "clb",
                "ltc",
            ],
            "sets": {"plst": {"cadre": {"accepter": ["*"]}}},
        },
    },
}
STATES = ("favori", "neutre", "deconseille", "banni")
_STATE_KEY = {"favori": "favoris", "deconseille": "interdits", "banni": "bannis"}
_LISTES = ("favoris", "interdits", "bannis")


def _textes(v: object, n: int | None = None) -> bool:
    """v est une liste de textes (de n éléments si n est donné)."""
    return isinstance(v, list) and all(isinstance(x, str) for x in v) and (n is None or len(v) == n)


def normalise(data: object) -> Config:
    """{"favoris", "interdits", "bannis", "terrains", "esthetique"[, "impressions", "jetons"]} depuis le JSON lu, défauts pour les
    clés absentes (HISTORIQUE pour une config d'avant les réglages esthétiques). Une valeur mal typée lève ValueError : l'ignorer la ferait effacer par la sauvegarde suivante.
    Les clés inconnues (ajoutées à la main) sont gardées telles quelles, pour la même raison."""
    if not isinstance(data, dict):
        raise ValueError("le fichier doit contenir un objet JSON {...}")
    base = HISTORIQUE if data and "esthetique" not in data else DEFAULTS
    cfg: Config = copy.deepcopy(base)
    cfg["esthetique"] = es.normalise(data.get("esthetique", base["esthetique"]))
    cfg.update({k: v for k, v in data.items() if k not in DEFAULTS and k not in ("impressions", "jetons")})
    for k in ("favoris", "interdits", "bannis"):
        if k in data:
            if not _textes(data[k]):
                raise ValueError(f'« {k} » doit être une liste de codes de set, par exemple ["sta", "sos"]')
            cfg[k] = [x.lower() for x in data[k]]
    if "terrains" in data:
        if not isinstance(data["terrains"], str):
            raise ValueError('« terrains » doit être un code de set, par exemple "sos"')
        cfg["terrains"] = data["terrains"].lower()
    if "impressions" in data:  # {carte : [set, numéro]} (apercu_prints.py)
        imp = data["impressions"]
        bad = [k for k, v in imp.items() if not _textes(v, 2)] if isinstance(imp, dict) else ["impressions"]
        if bad:
            raise ValueError(f'« impressions » : {bad[0]} doit valoir ["set", "numéro"]')
        cfg["impressions"] = {**cfg.get("impressions", {}), **{k.lower(): [v[0].lower(), v[1]] for k, v in imp.items()}}
    if "jetons" in data:  # {oracle_id du jeton : [set, numéro, nom]}
        jet = data["jetons"]
        bad = [k for k, v in jet.items() if not _textes(v, 3)] if isinstance(jet, dict) else ["jetons"]
        if bad:
            raise ValueError(f'« jetons » : {bad[0]} doit valoir ["set", "numéro", "nom"]')
        cfg["jetons"] = {k: [v[0].lower(), v[1], v[2]] for k, v in jet.items()}
    return cfg


def state_of(cfg: Config, code: str) -> str:
    """État d'un set dans la config : favori, deconseille (liste interdits), banni, sinon neutre."""
    code = code.lower()
    for st, key in _STATE_KEY.items():
        if code in cfg.get(key, []):
            return st
    return "neutre"


def set_state(cfg: Config, code: str, state: str) -> Config:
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


def set_print(cfg: Config, card_key: str, set_code: str, num: str | int) -> Config:
    """Impose une impression à une carte (nom Scryfall en minuscules), pour tous les decks."""
    cfg.setdefault("impressions", {})[card_key.lower()] = [set_code.lower(), str(num)]
    return cfg


def set_token(
    cfg: Config, key: str, set_code: str | None = None, num: str | int | None = None, name: str = ""
) -> Config:
    """Force l'impression d'un jeton (clé = oracle_id) pour tous les decks ; sans set_code : retire le
    forçage (le vault choisit alors selon les sets du deck)."""
    tokens = cfg.setdefault("jetons", {})
    if set_code:
        tokens[key] = [set_code.lower(), str(num), name]
    else:
        tokens.pop(key, None)
    return cfg


def normalise_codes(codes: Iterable[str]) -> list[str]:
    """Codes de set en minuscules, sans vide ni doublon, dans l'ordre donné."""
    out: list[str] = []
    for brut in codes:
        c = brut.strip().lower()
        if c and c not in out:
            out.append(c)
    return out


def ajouter_sets(
    cfg: Config, key: str, codes: Iterable[str], position: int | None = None
) -> tuple[Config, dict[str, list[str]]]:
    """Ajoute codes à la liste key (favoris, interdits, bannis) : en fin, ou à partir du rang position (1 = premier).
    Un code déjà présent est déplacé ; un code d'une autre liste en est retiré. Rend (cfg modifiée,
    {code: [listes dont il a été retiré]})."""
    cfg = {**cfg, **{k: list(cfg[k]) for k in _LISTES}}
    retraits: dict[str, list[str]] = {}
    for c in codes:
        retraits[c] = [k for k in _LISTES if k != key and c in cfg[k]]
        for k in retraits[c]:
            cfg[k].remove(c)
        if c in cfg[key]:
            cfg[key].remove(c)  # re-ajout = déplacement
        if position is None:
            cfg[key].append(c)
        else:
            cfg[key].insert(max(0, position - 1), c)
            position += 1
    return cfg, retraits


def retirer_sets(cfg: Config, key: str, codes: Iterable[str]) -> tuple[Config, list[str]]:
    """Retire codes de la liste key ; rend (cfg modifiée, [codes qui y étaient])."""
    cfg = {**cfg, key: list(cfg[key])}
    retires = [c for c in codes if c in cfg[key]]
    cfg[key] = [c for c in cfg[key] if c not in retires]
    return cfg, retires


def reinitialiser(cfg: Config) -> Config:
    """Seules les listes de sets et le set des terrains reviennent aux défauts : réglages esthétiques, impressions,
    jetons et clés ajoutées à la main restent."""
    return {**cfg, **{k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULTS.items() if k != "esthetique"}}
