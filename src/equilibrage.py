#!/usr/bin/env python3
"""
equilibrage.py — compte les cartes d'un deck Commander par fonction et propose des retraits / ajouts.

Catégories et fourchettes (cartes hors commandant), pour 99 cartes, multipliées par taille / 99 (--taille) :
  terrains 36-40 (rapport seulement : manabase.py s'en charge), ramp 10-12, pioche 10-12,
  removal ciblé 5-8, mass removal 1-3, utilitaire au moins 4 (cartes du thème donné par les options :
  --tribal, --landfall, --gain-vie, --perte-vie, --mot-cle ; sans thème, pas de
  fourchette), cœur au moins 25 (cartes sans aucune de ces fonctions). Thème et cœur n'ont pas de maximum.
Une carte compte dans chacune de ses fonctions. Un commandant qui pioche abaisse la pioche de 1.

Ajouts : cartes légales, dans l'identité, classées par rang EDHREC (bulk Scryfall), les
polyvalentes favorisées ; valeur de mana bornée par --cout-min / --cout-max (tous les ajouts, ramp compris) ;
jamais de Game Changer ni de carte bannie pour ce deck
(touche b, « suggestions_bannies » de config/sets_config.json). Retraits : cartes à une seule fonction ; jamais le commandant, un
terrain, une carte maison ni une carte du cœur du deck (touche c, « coeur » de config/sets_config.json).

Seul, le script écrit rapports/<deck>.equilibrage.txt. Avec --interactif, deux écrans en boucle :
suggestions à cocher (↑ ↓, Espace, → Scryfall, b = bannir la suggestion pour ce deck, c = cœur du deck,
Entrée, Échap), puis tout le deck par catégorie (Espace = retirer, c = protéger / déprotéger) ; des cartes
retirées ramènent aux suggestions. Échap sort en gardant ce qui a été validé. La liste modifiée va dans
rapports/<deck>.equilibrage_propose.txt, sans toucher à decklist/ ni rien relancer. En fin de script, la
liste finale (modifiée, sinon celle analysée) est copiée dans le presse-papier, sauf --no-clipboard.
Dans la chaîne, chaine.py l'appelle après la manabase, puis relance la manabase sur la liste modifiée.

Utilisation :
    python3 src/equilibrage.py decklist/MonDeck.txt --commander "Nom" [--landfall] [--tribal Merfolk]
    .venv/bin/python src/equilibrage.py decklist/MonDeck.txt --commander "Nom" --interactif
"""
import argparse
import os
import re
from collections import Counter
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from manabase import (LANDFALL_RE, LIFEGAIN_RE, LIFELOSS_RE, find_card,  # noqa: E402
                      is_land, parse_deck)
from roles import ROLE_PATTERNS, card_roles, draw_by_others  # noqa: E402
from scryfall_bulk import lien  # noqa: E402
from sets_config import load_config  # noqa: E402

# Catégories sans fourchette (FREE) : affichées et comptées comme des fonctions (une carte qui pioche et force
# l'attaque n'est plus à fonction unique, donc plus proposée au retrait), mais ni ajout ni retrait pour les remplir ;
# une carte qui n'a qu'elles reste aussi dans le cœur (son minimum et son plancher ne bougent pas).
FREE = ("protection", "tutor", "recursion", "selection", "impulse", "jetons", "compteurs", "clones", "reduction",
        "gratuit", "anthem", "mots", "copie", "blink", "tour", "combat", "drain", "vie", "aristocrates", "mill",
        "selfmill", "exilcim", "stax", "attaque")
# thème et cœur sans maximum : beaucoup de cartes du plan du deck n'est pas un défaut
RANGES = {"terrains": (36, 40), "ramp": (10, 12), "pioche": (10, 12), "removal": (5, 8),
          "mass": (1, 3), **{k: (None, None) for k in FREE}, "utilitaire": (4, None), "coeur": (25, None)}
# Planchers quand il faut faire de la place pour des ajouts : leurs cartes, spécifiques au deck, ont un rang
# EDHREC global médiocre et partiraient en premier ; les fonctions descendent jusqu'à leur minimum
ROOM_FLOOR = {"utilitaire": 12, "coeur": 30}
LABELS = {"terrains": "Terrains", "ramp": "Ramp", "pioche": "Pioche", "removal": "Removal ciblé",
          "mass": "Mass removal", "protection": "Protection", "tutor": "Tutor", "recursion": "Recursion",
          "selection": "Sélection", "impulse": "Impulse draw", "jetons": "Jetons", "compteurs": "Compteurs +1",
          "clones": "Clones", "reduction": "Réduc. de coût", "gratuit": "Lancement grat.", "anthem": "Anthem",
          "mots": "Mots-clés donnés", "copie": "Copie de sort", "blink": "Blink", "tour": "Tour supp.",
          "combat": "Combat supp.", "drain": "Drain", "vie": "Gain de vie", "aristocrates": "Aristocrates",
          "mill": "Mill", "selfmill": "Self-mill", "exilcim": "Exil cimetière", "stax": "Stax",
          "attaque": "Attaque forcée", "utilitaire": "Utilitaire", "coeur": "Cœur du deck"}
ROLE_CAT = {"Ramp": "ramp", "Pioche": "pioche", "Suppression ciblée": "removal", "Balayage": "mass",
            "Protection": "protection", "Recherche (tutor)": "tutor", "Recursion": "recursion",
            "Impulse draw": "impulse", "Jetons de créature": "jetons", "Réduction de coût": "reduction",
            "Anthem": "anthem", "Mots-clés donnés": "mots", "Copie de sort": "copie", "Tour supplémentaire": "tour",
            "Drain": "drain", "Attaque forcée": "attaque", "Compteurs +1/+1": "compteurs", "Clones": "clones",
            "Sélection": "selection", "Lancement gratuit": "gratuit", "Blink": "blink", "Gain de vie": "vie",
            "Aristocrates": "aristocrates", "Combat supplémentaire": "combat", "Mill": "mill",
            "Self-mill": "selfmill", "Exil du cimetière": "exilcim", "Stax": "stax"}
# Commandant qui joue des cartes hors de la main (exil, cimetière, dessus de la bibliothèque) : l'impulse draw y
# remplace la pioche et compte en Pioche
EXILE_DECK_RE = re.compile(r"from exile|exiled with|other than (?:your|their) hand"
                           r"|(?:cast|play) [^.]*from (?:your graveyard|the top of your library)", re.I)
SUGGESTED = ("ramp", "pioche", "removal", "mass", "utilitaire")   # catégories où l'on propose des ajouts
ALTERNATIVES = 2           # suggestions en plus du manque, pour laisser le choix
# Balayage qui épargne son propre camp : « you don't control », « non-Dragon creatures »... (pas « nonland »
# ni « nontoken », qui touchent tout le monde)
ASYM_RE = re.compile(r"you don't control|your opponents control|an opponent controls"
                     r"|\bnon-?(?!land\b|token\b)[\w-]+ creatures?|aren't of the chosen type", re.I)
ASYM_FACTOR = 2            # rang EDHREC divisé par 2 pour un balayage asymétrique (ajouts)
CARD_TYPES = ("creature", "instant", "sorcery", "artifact", "enchantment", "planeswalker", "battle")
# --favoriser-type T1 T2... : rang EDHREC divisé par 2 × (n − position), donc 2 pour le dernier type (ou un
# seul), plus pour les premiers : l'ordre donné fixe la priorité sans écraser le classement
FAVORED_FACTOR = 2


def theme_patterns(opts):
    """Motifs des cartes « utilitaires » d'après les options de thème de la manabase."""
    pats = []
    for t in opts.tribal:
        pats.append(re.compile(rf"\b{re.escape(t)}s?\b", re.I))
    if opts.tribal:
        pats.append(re.compile(r"of the chosen type", re.I))
    if opts.landfall:
        pats += [LANDFALL_RE, re.compile(r"play (?:an|two|\w+) additional lands?", re.I),
                 re.compile(r"play lands? from your graveyard", re.I)]
    if opts.gain_vie:
        pats.append(LIFEGAIN_RE)
    if opts.perte_vie:
        pats.append(LIFELOSS_RE)
    # --favoriser-type n'est pas un mot-clé : il ne touche qu'au classement des ajouts (pas au thème,
    # ni aux terrains de la manabase : « artifact » y remplaçait 20 Islands par des terrains-artefacts)
    for m in opts.mot_cle:
        pats.append(re.compile(rf"\b{re.escape(m)}\b", re.I))
    return pats


def is_land_card(c):
    """Terrain, ou MDFC dont le verso est un terrain : compté avec les terrains (comme la manabase)."""
    return is_land(c) or c.get("mdfc_land", False)


def categories(c, themes, impulse_draw=False):
    """impulse_draw : deck qui joue hors de la main (EXILE_DECK_RE), l'impulse draw compte en Pioche."""
    if is_land_card(c):
        return {"terrains"}
    cats = {ROLE_CAT[r] for r in card_roles(c) if r in ROLE_CAT}
    if impulse_draw and "impulse" in cats:
        cats = (cats - {"impulse"}) | {"pioche"}
    if any(p.search(c["text"]) for p in themes):
        cats.add("utilitaire")
    if not cats - set(FREE):
        cats.add("coeur")
    return cats


def _counted(c, cmd):
    return not c.get("custom") and not (cmd and c["name"] == cmd["name"])


def bilan(deck, cmd, themes, size=99, impulse_draw=False):
    """{catégorie: {"n", "min", "max", "floor", "cartes"}} ; deck : [(qté, carte)]. Cartes maison et
    commandant hors comptes. Sans thème, utilitaire sans bornes ; thème et cœur sans maximum.
    Fourchettes et planchers (ROOM_FLOOR) calés sur 99 cartes, multipliés par size / 99 (--taille),
    jamais sous 1."""
    def sc(x):
        return None if x is None else max(1, round(x * size / 99))
    b = {k: {"n": 0, "min": sc(lo), "max": sc(hi), "floor": sc(ROOM_FLOOR.get(k)), "cartes": []}
         for k, (lo, hi) in RANGES.items()}
    if cmd and "Pioche" in card_roles(cmd):        # le commandant est une source de pioche de plus
        b["pioche"]["min"] -= 1
        b["pioche"]["max"] -= 1
    if not themes:
        b["utilitaire"]["min"] = None
    for q, c in deck:
        if not _counted(c, cmd):
            continue
        for k in categories(c, themes, impulse_draw):
            b[k]["n"] += q
            b[k]["cartes"].append(c["name"])
    return b


def _deficits(b):
    return {k: b[k]["min"] - b[k]["n"] for k in SUGGESTED
            if b[k]["min"] is not None and b[k]["n"] < b[k]["min"]}


def _asym(c, cats):
    """Balayage asymétrique : l'épargne est dans la phrase même du balayage (The Meathook Massacre, symétrique,
    parle des créatures adverses dans une autre phrase)."""
    return "mass" in cats and any(re.search(ROLE_PATTERNS["Balayage"], ph, re.I) and ASYM_RE.search(ph)
                                  for ph in re.split(r"[.\n]", c["text"]))


def suggest_adds(b, oracle, deck_keys, identity, themes, banned, favored=(), free=0, cmc=(None, None),
                 impulse_draw=False):
    """[{"name", "cats", "rank"}] : pour chaque catégorie sous son minimum, le manque + 2 cartes.
    favored : types de carte (CARD_TYPES) favorisés, le premier en priorité.
    cmc : (min, max) de valeur de mana des ajouts, None = pas de borne (--cout-min / --cout-max).
    free : places libres (deck sous sa taille) ; on complète jusqu'à free + 2 propositions avec les meilleures
    cartes dont aucune fonction n'est à son maximum."""
    pool = []
    for c in oracle.values():
        if (not c["type"] or c.get("custom") or c.get("gc") or not c.get("legal") or not c.get("edhrec")
                or is_land_card(c) or not set(c["identity"]) <= identity
                or c["name"].lower() in deck_keys or c["name"].lower() in banned
                or (cmc[0] is not None and c["cmc"] < cmc[0]) or (cmc[1] is not None and c["cmc"] > cmc[1])):
            continue
        cats = categories(c, themes, impulse_draw) & set(SUGGESTED)
        if cats:
            score = c["edhrec"] / (1 + 0.5 * (len(cats) - 1))
            asym = _asym(c, cats)
            if asym:
                score /= ASYM_FACTOR
            words = set(c["type"].split("—")[0].lower().split())
            fav = [t for t in favored if t in words]
            if fav:
                score /= FAVORED_FACTOR * (len(favored) - list(favored).index(fav[0]))
            pool.append((score, c, cats, fav, asym))
    pool.sort(key=lambda x: x[0])
    out, seen = [], set()
    for k, need in _deficits(b).items():
        picked = [x for x in pool if k in x[2] and x[1]["name"] not in seen][:need + ALTERNATIVES]
        for _, c, cats, fav, asym in picked:
            seen.add(c["name"])
            out.append({"name": c["name"], "cats": sorted(cats), "rank": c["edhrec"], "fav": fav, "asym": asym,
                        "star": draw_by_others(c)})
    # sans cela, un deck réduit à l'écran 2 (cartes du cœur retirées : aucune catégorie en manque) n'aurait
    # rien à ajouter et ne pourrait jamais revenir à sa taille
    room = {k: (b[k]["max"] - b[k]["n"]) if b[k]["max"] is not None else float("inf")
            for k in SUGGESTED if b[k]["min"] is not None}
    for _, c, cats, fav, asym in pool:
        if not free or len(out) >= free + ALTERNATIVES:
            break
        if c["name"] in seen or any(room.get(k, 0) <= 0 for k in cats):
            continue
        for k in cats:
            room[k] -= 1
        seen.add(c["name"])
        out.append({"name": c["name"], "cats": sorted(cats), "rank": c["edhrec"], "fav": fav, "asym": asym,
                    "star": draw_by_others(c)})
    return out


def _worst_first(c):
    r = c.get("edhrec")
    return (r is None, -(r or 0))     # rang le moins bon d'abord, cartes sans rang en dernier


def suggest_cuts(b, deck, cmd, themes, n_needed, keep=frozenset(), impulse_draw=False):
    """[{"name", "cats", "rank"}] : excédents d'abord, puis de quoi faire n_needed places sans faire
    passer une catégorie sous son minimum (plancher ROOM_FLOOR s'il y en a un), pour chacune des catégories
    de la carte. Cartes à une seule fonction d'abord (cœur en dernier), puis à plusieurs fonctions.
    keep : noms en minuscules des cartes du cœur de ce deck (touche c), jamais retirées."""
    cand = []
    for _q, c in deck:
        if not _counted(c, cmd) or is_land_card(c) or c["name"].lower() in keep:
            continue
        cats = categories(c, themes, impulse_draw)
        cand.append((cats, c))
    # une seule fonction sans fourchette (jetons...) : retirée comme une carte du cœur ; balayage asymétrique
    # après les symétriques
    cand.sort(key=lambda x: (max(1, len(x[0] - {"coeur"})), "coeur" in x[0], _asym(x[1], x[0]),
                             _worst_first(x[1])))
    left = {k: v["n"] for k, v in b.items()}
    out, used = [], set()

    def fits(cats):
        for k in cats:
            lo = b[k]["floor"] if b[k]["floor"] is not None else b[k]["min"]
            if lo is not None and left[k] - 1 < lo:
                return False
        return True

    def take(cats, c):
        used.add(c["name"])
        for k in cats:
            left[k] -= 1
        shown = sorted(cats - {"coeur"}) or ["coeur"]
        out.append({"name": c["name"], "cats": shown, "rank": c.get("edhrec"), "asym": _asym(c, cats),
                    "star": draw_by_others(c)})

    for k, v in b.items():
        if v["max"] is not None:
            for cats, c in cand:
                if k in cats and left[k] > v["max"] and c["name"] not in used and fits(cats - {k}):
                    take(cats, c)
    room = len(out) + n_needed           # places à libérer pour les ajouts, en plus des excédents
    for cats, c in cand:
        if len(out) >= room:
            break
        if c["name"] not in used and fits(cats):
            take(cats, c)
    return out


BASIC_TYPES = r"(?:Plains|Island|Swamp|Mountain|Forest)"
SEARCHED_BASICS_RE = re.compile(rf"\bbasic ({BASIC_TYPES}(?:(?:,|,? or|,? and/or)\s+{BASIC_TYPES})*)\b")
MIN_SEARCHED_BASICS = 2


def starved_searchers(deck):
    """[(carte, [types])] : sorts qui cherchent un basique nommé (« basic Plains », « basic Forest or
    Plains ») alors que le deck en a moins de MIN_SEARCHED_BASICS de chacun des types nommés : presque
    morts en main (« basic land » : tout basique convient, jamais concerné)."""
    have = Counter()
    for q, c in deck:
        if "Basic" in c["type"] and is_land_card(c):
            for t in re.findall(BASIC_TYPES, c["type"].split("—")[-1]):
                have[t] += q
    out = []
    for _q, c in deck:
        if is_land_card(c):
            continue
        types = {t for m in SEARCHED_BASICS_RE.findall(c["text"]) for t in re.findall(BASIC_TYPES, m)}
        if types and all(have[t] < MIN_SEARCHED_BASICS for t in types):
            out.append((c, sorted(types)))
    return out


def analyse(list_path, cmd, oracle, alias, opts, target, stem=None):
    """Tout le calcul, sans écran : (bilan, ajouts, retraits, notes, entrées, total)."""
    lo, hi = opts.cout_min, opts.cout_max
    if lo is not None and hi is not None and lo > hi:
        sys.exit(f"--cout-min {lo} plus grand que --cout-max {hi} : aucun ajout possible.")
    entries = parse_deck(list_path)
    deck, notes, total = [], [], 0
    if lo is not None or hi is not None:
        notes.append("Ajouts limités à une valeur de mana " + " et ".join(
            x for x in (f"≥ {lo}" if lo is not None else "", f"≤ {hi}" if hi is not None else "") if x)
            + " (--cout-min / --cout-max, ramp compris).")
    for e in entries:
        if e["name"] is None:
            continue
        c = find_card(oracle, alias, e["name"])
        if cmd and c is not None and c["name"] == cmd["name"]:
            continue                   # ligne du commandant ajoutée par la manabase : hors des 99
        total += e["qty"]
        if c is None:
            notes.append(f"Introuvable dans l'index (ignorée) : {e['name']}")
        elif c.get("custom"):
            notes.append(f"Carte maison (hors comptes, jamais retirée) : {e['name']}")
        else:
            deck.append((e["qty"], c))
    if cmd:
        identity = set(cmd["identity"])
    else:
        notes.append("Commandant inconnu : pioche non ajustée, identité déduite des cartes du deck.")
        identity = set().union(*(set(c["identity"]) for _, c in deck if not is_land_card(c)))
    identity &= set("WUBRG")
    cfg = load_config()
    banned = cfg["suggestions_bannies"].get(stem, []) if stem else []
    core = cfg["coeur"].get(stem, []) if stem else []
    if core:
        notes.append("Cœur du deck (jamais proposé au retrait, config/sets_config.json) : " + ", ".join(core))
    for n in banned:
        if find_card(oracle, alias, n) is None:
            notes.append(f"suggestions_bannies : « {n} » ne correspond à aucune carte (faute de frappe ?)")
    themes = theme_patterns(opts)
    starved = [(c, ts) for c, ts in starved_searchers(deck)
               if c["name"].lower() not in {n.lower() for n in core}]          # cœur : jamais retiré
    gone = {c["name"] for c, _ in starved}
    deck = [(q, c) for q, c in deck if c["name"] not in gone]       # hors bilan : leur place sert aux ajouts
    impulse = bool(cmd and EXILE_DECK_RE.search(cmd["text"]))
    if impulse:
        notes.append("Impulse draw compté en Pioche : le commandant joue des cartes hors de la main.")
    b = bilan(deck, cmd, themes, target, impulse)
    keys = {c["name"].lower() for _, c in deck} | ({cmd["name"].lower()} if cmd else set())
    # places libres (celles des sorts retirés d'office comprises) : servent avant tout retrait « pour faire de la place »
    free = max(0, target - total + len(starved))
    adds = suggest_adds(b, oracle, keys, identity, themes, {n.lower() for n in banned}, opts.favoriser_type, free,
                        (lo, hi), impulse)
    cuts = [{"name": c["name"], "cats": [], "rank": c.get("edhrec"),
             "desc": f"cherche {' / '.join(ts)} de base : moins de {MIN_SEARCHED_BASICS} au deck"}
            for c, ts in starved]
    # deck trop long (la manabase ne règle plus la taille, seulement le plafond de terrains) : le surplus en plus
    over = max(0, total - len(starved) - target)
    cuts += suggest_cuts(b, deck, cmd, themes, max(0, sum(_deficits(b).values()) - free) + over,
                         {n.lower() for n in core}, impulse)
    if total != target:
        notes.append(f"Le deck compte {total} cartes pour une cible de {target}.")
    return b, adds, cuts, notes, entries, total


def _roles(p):
    """Toutes les catégories de la carte, puis ses types favorisés (--favoriser-type) ; « desc » si
    donné (écran des terrains de manabase.py : description du terrain)."""
    if "desc" in p:
        return p["desc"]
    # « Pioche* » : ce n'est pas forcément soi qui pioche (cas listés dans la docstring de roles.py)
    labels = [LABELS[k] + (" asymétrique" if k == "mass" and p.get("asym") else "")
              + ("*" if k == "pioche" and p.get("star") else "") for k in p["cats"]]
    return ", ".join(labels) + (" · " + ", ".join(p["fav"]) if p.get("fav") else "")


def _fit(text, width):
    return text if len(text) <= width else text[:max(0, width - 1)] + "…"


def _label(p):
    """Nom affiché : précédé de la quantité quand elle est donnée (terrains : « 3 Island »)."""
    return (f"{p['qty']} " if p.get("qty") else "") + p["name"]


def _row_line(p, checked, cols, name_max, roles_max=40):
    """Ligne de l'écran à cocher, à la largeur du terminal (cols) : le nom prend au plus la moitié de la
    place utile, les fonctions le reste, le rang EDHREC est calé à droite ; un texte trop long est coupé."""
    rank = f"#{p['rank']}" if p["rank"] else ""
    avail = cols - 15                            # « [x] », espaces et rang (7 colonnes)
    name_w = min(name_max, max(10, avail // 2))
    roles_w = min(roles_max, max(5, avail - name_w))
    return (f"  [{'x' if checked else ' '}] {_fit(_label(p), name_w):<{name_w}} "
            f"{_fit(_roles(p), roles_w):<{roles_w}} {rank:>7}\n")


def _fmt(p):
    return f"  {p['name']:<36} {_roles(p):<28} {'#' + str(p['rank']) if p['rank'] else 'sans rang'}"


def write_report(path, stem, b, adds, cuts, notes, total, target):
    L = [f"Équilibrage — {stem}", f"Cartes : {total} (cible {target})", "", "Catégories", "----------"]
    shown = {k: v for k, v in b.items() if v["n"] or k not in FREE}     # sans fourchette et vide : rien à dire
    for k, v in shown.items():
        rng = (f"{v['min']}-{v['max']}" if v["max"] is not None else f"≥ {v['min']}") if v["min"] is not None \
            else "sans fourchette" + (" (aucune option de thème)" if k == "utilitaire" else "")
        flag = ""
        if v["min"] is not None and v["n"] < v["min"]:
            flag = "  ⚠ manque " + str(v["min"] - v["n"])
        elif v["max"] is not None and v["n"] > v["max"]:
            flag = "  ⚠ excédent " + str(v["n"] - v["max"])
        L.append(f"  {LABELS[k]:<16} {v['n']:>3}   ({rng}){flag}")
    L += ["", "Ajouts proposés (rang EDHREC)", "-----------------------------"]
    L += [_fmt(p) for p in adds] or ["  aucun"]
    L += ["", "Retraits proposés", "-----------------"]
    L += [_fmt(p) for p in cuts] or ["  aucun"]
    if notes:
        L += ["", "Remarques", "---------"] + [f"  {n}" for n in notes]
    for k, v in shown.items():
        L += ["", f"{LABELS[k]} ({v['n']})", "-" * 20] + [f"  {n}" for n in sorted(v["cartes"])]
    Path(path).write_text("\n".join(L) + "\n", encoding="utf-8")


def total_after(total, cuts_sel, adds_sel):
    return total - len(cuts_sel) + len(adds_sel)


def _state_line(b):
    parts = []
    for k, v in b.items():
        if v["min"] is None:
            continue
        rng = f"{v['min']}-{v['max']}" if v["max"] is not None else f"≥{v['min']}"
        bad = v["n"] < v["min"] or (v["max"] is not None and v["n"] > v["max"])
        parts.append(f"{LABELS[k]} {v['n']}/{rng}{' ⚠' if bad else ''}")
    return "  ".join(parts)


def _give_focus_back(win, active, activate, wait=0.1, tries=50):
    """Attend (5 s au plus) que le navigateur prenne le focus, puis le rend à la fenêtre win."""
    for _ in range(tries):
        if active() != win:
            break
        time.sleep(wait)
    activate(win)


def open_keep_focus(url):
    """Ouvre url dans le navigateur sans quitter le terminal : sous X11 avec xdotool, la fenêtre active
    reprend le focus que le navigateur lui vole. Ailleurs (Wayland, pas de xdotool) le navigateur le garde."""
    def xdo(*a):
        return subprocess.run(["xdotool", *a], capture_output=True, text=True).stdout.strip()
    win = xdo("getactivewindow") if shutil.which("xdotool") and os.environ.get("DISPLAY") else ""
    if shutil.which("xdg-open"):
        # sorties du navigateur jetées : elles s'imprimeraient par-dessus l'écran plein terminal
        subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
    else:
        webbrowser.open(url)
    if win:
        threading.Thread(target=_give_focus_back, daemon=True,
                         args=(win, lambda: xdo("getactivewindow"), lambda w: xdo("windowactivate", w))).start()


def _pt():
    """Classes prompt_toolkit des écrans ; absent (hors venv du lanceur) : arrêt avec la marche à suivre."""
    try:
        from prompt_toolkit import Application
        from prompt_toolkit.application import get_app
        from prompt_toolkit.key_binding import KeyBindings
        from prompt_toolkit.layout import HSplit, Layout, Window
        from prompt_toolkit.layout.controls import FormattedTextControl
    except ImportError:
        sys.exit("L'écran d'équilibrage a besoin de prompt_toolkit (installé dans le venv du lanceur) : "
                 "lance depuis le lanceur, ou ajoute --sans-equilibrage.")
    return Application, get_app, KeyBindings, Layout, Window, FormattedTextControl, HSplit


def _run(text, footer, kb, pt_input, pt_output):
    """text : liste qui défile ; footer : rappel des touches et message, toujours visibles en bas."""
    Application, _g, _k, Layout, Window, FormattedTextControl, HSplit = _pt()
    # wrap_lines : la ligne d'état (comptes par catégorie) revient à la ligne sur un terminal étroit
    # show_cursor=False : le curseur, placé sur la ligne choisie par [SetCursorPosition], ne sert qu'à faire défiler
    body = Window(FormattedTextControl(text, show_cursor=False), wrap_lines=True)
    foot = Window(FormattedTextControl(footer), wrap_lines=True, dont_extend_height=True)
    Application(layout=Layout(HSplit([body, foot])), key_bindings=kb,
                full_screen=True, input=pt_input, output=pt_output).run()


def choose(b, adds, cuts, total, target, on_ban, pt_input=None, pt_output=None, open_url=None, on_core=None,
           msg="", title="Équilibrage", state=None, imposed=(), on_retire=None, preselect=False, on_exclude=None,
           option=None):
    """Écran 1, liste à cocher : (noms retirés, noms ajoutés) ; None si Échap (sortie de la boucle).
    Aucune proposition : pas d'écran, ([], []).
    ↑ ↓ naviguer, Espace cocher, → ouvrir la carte sur Scryfall (open_url, défaut : open_keep_focus),
    b bannir (on_ban(nom), ligne retirée), c carte du cœur du deck (retraits seulement : on_core(nom),
    ligne retirée ; touche absente sans on_core), Entrée valider (même si le compte est faux : l'appelant
    refait alors des propositions), Échap ou Ctrl+C : sortie, rien de cet écran n'est appliqué.
    msg : message affiché à l'ouverture.
    Écran des terrains (manabase.py) : title, state (ligne d'état à la place du bilan b), lignes avec
    « qty » et « desc », preselect (tout coché au départ), imposed (section « Imposés », non cochable)
    et r (on_retire(nom) : imposé retiré de ce deck, ligne retirée ; touche absente sans on_retire), e
    (on_exclude(nom) : ajout plus jamais proposé pour ce deck, ligne retirée ; touche absente sans on_exclude).
    option : {"name", "checked"}, case en tête de l'écran (Espace la coche), relue par l'appelant après coup
    (terrains : accepter plus de terrains que le plafond conseillé)."""
    if not adds and not cuts and not imposed and not option:
        return [], []
    _a, get_app, KeyBindings, *_ = _pt()
    from vault_obsidian import scry_url
    open_url = open_url or open_keep_focus
    rows = ([["option", {"name": option["name"], "desc": "", "rank": None}]] if option else []) \
        + [["cut", p] for p in cuts] + [["add", p] for p in adds] + [["imposed", p] for p in imposed]
    checked = {p["name"] for k, p in rows if k in ("cut", "add")} if preselect else set()
    st = {"i": 0, "msg": msg, "result": None}
    qty = {p["name"]: p.get("qty") or 1 for _, p in rows}

    def selection():
        return ([p["name"] for k, p in rows if k == "cut" and p["name"] in checked],
                [p["name"] for k, p in rows if k == "add" and p["name"] in checked])

    def text():
        cs, ad = selection()
        cols = get_app().output.get_size().columns          # relu à chaque affichage : suit le redimensionnement
        name_max = max((len(_label(p)) for _, p in rows), default=10)
        roles_max = max((len(_roles(p)) for _, p in rows), default=5)
        n = total_after(total, [x for x in cs for _ in range(qty[x])], [x for x in ad for _ in range(qty[x])])
        out = [("bold", f"{title} : {n} / {target}\n"), ("", (_state_line(b) if state is None else state) + "\n")]
        section = None
        for i, (k, p) in enumerate(rows):
            if k != section:
                section = k
                out.append(("bold", {"option": "\nOption\n", "cut": "\nRetirer\n", "add": "\nAjouter\n",
                                     "imposed": "\nImposés (r : retirer de ce deck)\n"}[k]))
            on = option["checked"] if k == "option" else (k == "imposed" or p["name"] in checked)   # imposé : gardé
            line = _row_line(p, on, cols, name_max, roles_max)
            if i == st["i"]:
                out.append(("[SetCursorPosition]", ""))     # la fenêtre défile pour garder la ligne visible
            out.append(("reverse" if i == st["i"] else "", line))
        return out

    def footer():
        out = [("", "↑↓ naviguer  Espace cocher  → Scryfall  b bannir" + ("  c cœur du deck" if on_core else "")
                    + ("  e exclure de ce deck" if on_exclude else "")
                    + ("  r retirer (imposé)" if on_retire else "") + "  Entrée valider  Échap sortir")]
        if st["msg"]:
            out.append(("fg:ansired", "\n" + st["msg"]))
        return out

    kb = KeyBindings()

    @kb.add("up")
    def _(e):
        st["i"] = max(0, st["i"] - 1)

    @kb.add("down")
    def _(e):
        st["i"] = min(len(rows) - 1, st["i"] + 1)

    @kb.add("space")
    def _(e):
        if rows and rows[st["i"]][0] == "imposed":
            st["msg"] = "Terrain imposé : r pour le retirer de ce deck."
        elif rows and rows[st["i"]][0] == "option":
            option["checked"] = not option["checked"]
            st["msg"] = ""
        elif rows:
            checked.symmetric_difference_update({rows[st["i"]][1]["name"]})
            st["msg"] = ""

    @kb.add("right")
    def _(e):
        if rows and rows[st["i"]][0] != "option":
            open_url(scry_url({"name": rows[st["i"]][1]["name"]}))

    @kb.add("b")
    def _(e):
        if not rows or rows[st["i"]][0] == "option":
            return
        name = rows.pop(st["i"])[1]["name"]
        checked.discard(name)
        said = on_ban(name)                # message propre à l'appelant (terrains : banni pour tous les decks)
        st["i"] = min(st["i"], max(0, len(rows) - 1))
        st["msg"] = said or f"{name} : bannie des suggestions de ce deck (config/sets_config.json)."

    if on_core:
        @kb.add("c")
        def _(e):
            if not rows:
                return
            kind, p = rows[st["i"]]
            if kind != "cut":
                st["msg"] = "c : seulement pour une carte du deck (section Retirer)."
                return
            rows.pop(st["i"])
            checked.discard(p["name"])
            on_core(p["name"])
            st["i"] = min(st["i"], max(0, len(rows) - 1))
            st["msg"] = f"{p['name']} : cœur du deck, plus jamais proposée au retrait (config/sets_config.json)."

    if on_exclude:
        @kb.add("e")
        def _(e):
            if not rows:
                return
            kind, p = rows[st["i"]]
            if kind != "add":
                st["msg"] = "e : seulement pour un ajout proposé (section Ajouter)."
                return
            rows.pop(st["i"])
            checked.discard(p["name"])
            on_exclude(p["name"])
            st["i"] = min(st["i"], max(0, len(rows) - 1))
            st["msg"] = f"{p['name']} : plus jamais proposé pour ce deck (config/sets_config.json)."

    if on_retire:
        @kb.add("r")
        def _(e):
            if not rows:
                return
            kind, p = rows[st["i"]]
            if kind != "imposed":
                st["msg"] = "r : seulement pour un terrain imposé (section Imposés)."
                return
            rows.pop(st["i"])
            on_retire(p["name"])
            st["i"] = min(st["i"], max(0, len(rows) - 1))
            st["msg"] = f"{p['name']} : retiré de ce deck, plus jamais imposé (config/sets_config.json)."

    @kb.add("enter")
    def _(e):
        st["result"] = selection()     # compte faux : in_chain applique et repropose de quoi combler
        e.app.exit()

    @kb.add("escape")
    @kb.add("c-c")
    def _(e):
        e.app.exit()

    _run(text, footer, kb, pt_input, pt_output)
    return st["result"]


def choose_deck(rows, core, on_core, pt_input=None, pt_output=None, open_url=None):
    """Écran 2, tout le deck par catégorie : noms marqués pour retrait (Entrée) ; None si Échap.
    rows : [(catégorie, {"name", "cats", "rank"})], une ligne par catégorie où la carte compte ; la marquer
    la marque partout. core : noms du cœur protégé (touche c de l'écran 1). Touches : ↑ ↓, Espace marquer
    (carte du cœur : la sort seulement du cœur, sans la retirer du deck), c protéger / déprotéger
    (on_core(nom, protégée), écrit aussitôt), → Scryfall, Entrée, Échap."""
    if not rows:
        return []
    _a, get_app, KeyBindings, *_ = _pt()
    from vault_obsidian import scry_url
    open_url = open_url or open_keep_focus
    core = {n.lower() for n in core}
    marked, st = set(), {"i": 0, "msg": "", "result": None}

    def shown(p):
        return dict(p, name=p["name"] + (" (cœur)" if p["name"].lower() in core else ""))

    def text():
        cols = get_app().output.get_size().columns
        name_max = max(len(shown(p)["name"]) for _, p in rows)
        roles_max = max(len(_roles(p)) for _, p in rows)
        names = {p["name"] for _, p in rows}
        out = [("bold", f"Deck complet : {len(names)} cartes (hors terrains), {len(marked)} à retirer\n")]
        section = None
        for i, (k, p) in enumerate(rows):
            if k != section:
                section = k
                out.append(("bold", f"\n{LABELS[k]}\n"))
            if i == st["i"]:
                out.append(("[SetCursorPosition]", ""))     # défilement, comme dans choose
            out.append(("reverse" if i == st["i"] else "", _row_line(shown(p), p["name"] in marked, cols,
                                                                     name_max, roles_max)))
        return out

    def footer():
        out = [("", "↑↓ naviguer  Espace retirer  c cœur oui/non  → Scryfall  "
                    "Entrée suivant (suggestions si des cartes sont retirées, sinon fin)  "
                    "Échap sortir en gardant les choix validés")]
        if st["msg"]:
            out.append(("fg:ansired", "\n" + st["msg"]))
        return out

    kb = KeyBindings()

    @kb.add("up")
    def _(e):
        st["i"] = max(0, st["i"] - 1)

    @kb.add("down")
    def _(e):
        st["i"] = min(len(rows) - 1, st["i"] + 1)

    def toggle_core(name):
        on = name.lower() not in core
        on_core(name, on)
        core.symmetric_difference_update({name.lower()})
        st["msg"] = f"{name} : " + ("cœur du deck, plus jamais proposée au retrait." if on
                                    else "n'est plus protégée (cœur du deck).")

    @kb.add("space")
    def _(e):
        name = rows[st["i"]][1]["name"]
        if name.lower() in core:
            # retirer une carte du cœur la rend seulement proposable au retrait : le bilan suivant décide
            toggle_core(name)
        else:
            marked.symmetric_difference_update({name})

    @kb.add("right")
    def _(e):
        open_url(scry_url({"name": rows[st["i"]][1]["name"]}))

    @kb.add("c")
    def _(e):
        toggle_core(rows[st["i"]][1]["name"])

    @kb.add("enter")
    def _(e):
        st["result"] = list(dict.fromkeys(p["name"] for _, p in rows if p["name"] in marked))
        e.app.exit()

    @kb.add("escape")
    @kb.add("c-c")
    def _(e):
        e.app.exit()

    _run(text, footer, kb, pt_input, pt_output)
    return st["result"]


def in_chain(prop_path, stem, cmd, oracle, alias, opts, target, interactive, rep_dir):
    """Étape d'équilibrage : rapport, puis, si interactive, la boucle des deux écrans. Écran 1 (suggestions),
    puis écran 2 (tout le deck) ; des cartes retirées ou sorties du cœur à l'écran 2 : bilan refait, retour à
    l'écran 1 ; aucune : fin. Échap sort de la boucle en gardant ce qui a été validé. Renvoie la liste modifiée
    (rep_dir/<deck>.equilibrage_propose.txt) s'il y a eu des changements, sinon None. Ne relance rien : la
    relance de la manabase est l'affaire de l'appelant (chaîne)."""
    from manabase import build_proposed_lines
    from sets_config import ban_suggestion, mark_core, unmark_core
    b, adds, cuts, notes, entries, total = analyse(prop_path, cmd, oracle, alias, opts, target, stem)
    report = Path(rep_dir) / f"{stem}.equilibrage.txt"
    write_report(report, stem, b, adds, cuts, notes, total, target)
    print(f"Rapport d'équilibrage : {lien(report)}")
    if not interactive:
        return None
    new = Path(rep_dir) / f"{stem}.equilibrage_propose.txt"

    def resolve(n):
        c = find_card(oracle, alias, n)
        return c["name"].lower() if c else None

    def apply(entries, cut_names, add_names):
        lines = build_proposed_lines(entries, resolve, {n.lower(): 1 for n in cut_names}, {n: 1 for n in add_names})
        new.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return analyse(new, cmd, oracle, alias, opts, target, stem)

    def rank(n):
        c = find_card(oracle, alias, n)
        return c.get("edhrec") if c else None

    def star(n):
        c = find_card(oracle, alias, n)
        return bool(c) and draw_by_others(c)

    changed, freed = False, set()

    def set_core(n, on):
        (mark_core if on else unmark_core)(stem, n)
        (freed.discard if on else freed.add)(n)

    msg = ""
    while True:
        picked = choose(b, adds, cuts, total, target, lambda n: ban_suggestion(stem, n),
                        on_core=lambda n: mark_core(stem, n), msg=msg)
        msg = ""
        if picked is None:
            break
        if picked[0] or picked[1]:
            b, adds, cuts, notes, entries, total = apply(entries, *picked)
            changed = True
        elif total != target:              # rien de coché mais des bannies ou du cœur : bilan refait quand même
            b, adds, cuts, notes, entries, total = analyse(new if changed else prop_path, cmd, oracle, alias,
                                                           opts, target, stem)
        if total != target and (adds or cuts):
            # compte faux après validation : l'écran revient avec de quoi combler, bannies exclues par analyse
            msg = f"Le deck a {total} cartes au lieu de {target} : nouvelles propositions pour combler."
            continue
        core = load_config()["coeur"].get(stem, [])
        protected = {n for k in b if k != "terrains" for n in b[k]["cartes"]
                     if n.lower() in {c.lower() for c in core}}

        def shown(k):
            # protégées avec c : listées aussi sous « Cœur du deck », en plus de leurs fonctions
            return set(b[k]["cartes"]) | (protected if k == "coeur" else set())

        rows = [(k, {"name": n, "cats": [kk for kk in b if kk != "terrains" and n in b[kk]["cartes"]],
                     "rank": rank(n), "star": star(n)})
                for k in b if k != "terrains" for n in sorted(shown(k))]
        freed.clear()
        marked = choose_deck(rows, core, set_core)
        if marked is None or not (marked or freed):    # Échap, ou rien de retiré ni sorti du cœur : fin
            break
        if marked:
            b, adds, cuts, notes, entries, total = apply(entries, marked, [])
            changed = True
        else:                              # cartes sorties du cœur : le bilan refait peut les proposer au retrait
            b, adds, cuts, notes, entries, total = analyse(new if changed else prop_path, cmd, oracle, alias,
                                                           opts, target, stem)
    if not changed:
        return None
    print(f"Équilibrage : liste modifiée ({total} cartes pour {target}) -> {lien(new)}")
    return new


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck", help="decklist (chemin, ou nom d'un deck de decklist/)")
    ap.add_argument("--commander", help="commandant (identité, pioche du commandant)")
    ap.add_argument("--tribal", action="append", default=[], metavar="TYPE")
    ap.add_argument("--landfall", action="store_true")
    ap.add_argument("--gain-vie", action="store_true")
    ap.add_argument("--perte-vie", action="store_true")
    ap.add_argument("--mot-cle", action="append", default=[], metavar="MOT")
    ap.add_argument("--favoriser-type", action="append", default=[], choices=CARD_TYPES,
                    help="type de carte favorisé dans les ajouts (cumulable)")
    ap.add_argument("--cout-min", type=int, metavar="N", help="valeur de mana minimale des ajouts proposés")
    ap.add_argument("--cout-max", type=int, metavar="N", help="valeur de mana maximale des ajouts proposés")
    ap.add_argument("--taille", type=int, default=99, help="taille du deck sans commandant (défaut 99)")
    ap.add_argument("--no-clipboard", action="store_true", help="ne copie pas la liste finale dans le presse-papier")
    ap.add_argument("--interactif", action="store_true",
                    help="retraits / ajouts à cocher ; la liste modifiée va dans rapports/<deck>.equilibrage_propose.txt")
    a = ap.parse_args(argv)
    import scryfall_bulk as sb
    try:
        deck_path = Path(a.deck) if Path(a.deck).exists() else sb.find_deck(a.deck)
    except ValueError as e:
        sys.exit(str(e))
    oracle, alias = sb.get_shared_index()
    cmd = None
    if a.commander:
        cmd = find_card(oracle, alias, a.commander)
        if cmd is None:
            sys.exit(f"Commandant introuvable : {a.commander}")
    rep_dir = sb.reports_dir()
    # seul, rien n'est relancé : la decklist n'est pas modifiée, la liste cochée reste dans rapports/
    new = in_chain(deck_path, deck_path.stem, cmd, oracle, alias, a, a.taille, a.interactif, rep_dir)
    print((rep_dir / f"{deck_path.stem}.equilibrage.txt").read_text(encoding="utf-8"))
    if new:
        print(f"Liste modifiée : {lien(new)} (decklist/ inchangé)")
    if not a.no_clipboard:                 # liste finale : la modifiée, sinon celle analysée
        from homogeneise_sets import copy_to_clipboard
        how = copy_to_clipboard((new or deck_path).read_text(encoding="utf-8"))
        print(f"Liste copiée dans le presse-papier ({how})." if how
              else "Presse-papier indisponible : liste non copiée.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
