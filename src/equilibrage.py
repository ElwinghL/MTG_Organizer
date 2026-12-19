#!/usr/bin/env python3
"""
equilibrage.py — compte les cartes d'un deck Commander par fonction et propose des retraits / ajouts.

Catégories et fourchettes (cartes hors commandant), pour 99 cartes, multipliées par taille / 99 (--taille) :
  terrains 36-40 (rapport seulement : manabase.py s'en charge), ramp 10-12, pioche 10-12,
  removal ciblé 5-8, mass removal 1-3, utilitaire au moins 4 (cartes du thème donné par les options :
  --tribal, --landfall, --gain-vie, --perte-vie, --mot-cle ; sans thème, pas de
  fourchette), cœur au moins 25 (cartes sans aucune de ces fonctions). Thème et cœur n'ont pas de maximum.
Une carte compte dans chacune de ses fonctions. Un commandant qui pioche abaisse la pioche de 1.
Avec --landfall, une fetch compte aussi dans l'utilitaire (deux déclencheurs pour une pose de terrain).

Ajouts : cartes légales, dans l'identité, classées par rang EDHREC (bulk Scryfall), les
polyvalentes favorisées ; valeur de mana bornée par --cout-min / --cout-max (tous les ajouts, ramp compris) ;
jamais de Game Changer ni de carte bannie pour ce deck
(touche e, « suggestions_bannies » de config/choix_cartes.json) ou pour tous les decks (touche b,
« suggestions_bannies_partout »). Retraits : cartes à une seule fonction ; jamais le commandant, un
terrain, une carte maison ni une carte du cœur du deck (touche c, « coeur » de config/choix_cartes.json).

Seul, le script écrit rapports/<deck>.equilibrage.txt (et .json : données, options). Avec --interactif, deux écrans :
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
import json
import re
from collections import Counter
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from manabase import (LANDFALL_RE, LIFEGAIN_RE, LIFELOSS_RE, fetch_spec, find_card,  # noqa: E402
                      is_land, options_hash, parse_deck)
from roles import ROLE_PATTERNS, card_roles, draw_by_others  # noqa: E402
from scryfall_bulk import lien  # noqa: E402
from choix_cartes import load_choix  # noqa: E402
from journal_choix import Journal  # noqa: E402
import regles_speciales as rs  # noqa: E402
import synergie as syn  # noqa: E402
import vues.texte as vt  # noqa: E402

# Catégories sans fourchette (FREE) : affichées et comptées comme des fonctions (une carte qui pioche et force
# l'attaque n'est plus à fonction unique, donc plus proposée au retrait), mais ni ajout ni retrait pour les remplir ;
# une carte qui n'a qu'elles reste aussi dans le cœur (son minimum et son plancher ne bougent pas).
FREE = ("protection", "tutor", "recursion", "selection", "impulse", "jetons", "compteurs", "clones", "reduction",
        "gratuit", "anthem", "mots", "copie", "blink", "tour", "combat", "drain", "vie", "aristocrates", "mill",
        "selfmill", "exilcim", "stax", "voltron", "vol", "doubleurs", "spells", "imblocable", "fling", "attaque")
# thème et cœur sans maximum : beaucoup de cartes du plan du deck n'est pas un défaut
RANGES = {"terrains": (36, 40), "ramp": (10, 12), "pioche": (10, 12), "removal": (5, 8),
          "mass": (1, 3), **{k: (None, None) for k in FREE}, "utilitaire": (4, None), "coeur": (25, None)}
# Planchers quand il faut faire de la place pour des ajouts : leurs cartes, spécifiques au deck, ont un rang
# EDHREC global médiocre et partiraient en premier ; les fonctions descendent jusqu'à leur minimum
ROOM_FLOOR = {"utilitaire": 12, "coeur": 30}
ROLE_CAT = {"Ramp": "ramp", "Pioche": "pioche", "Suppression ciblée": "removal", "Balayage": "mass",
            "Protection": "protection", "Recherche (tutor)": "tutor", "Recursion": "recursion",
            "Impulse draw": "impulse", "Jetons de créature": "jetons", "Réduction de coût": "reduction",
            "Anthem": "anthem", "Mots-clés donnés": "mots", "Copie de sort": "copie", "Tour supplémentaire": "tour",
            "Drain": "drain", "Attaque forcée": "attaque", "Compteurs +1/+1": "compteurs", "Clones": "clones",
            "Sélection": "selection", "Lancement gratuit": "gratuit", "Blink": "blink", "Gain de vie": "vie",
            "Aristocrates": "aristocrates", "Combat supplémentaire": "combat", "Mill": "mill",
            "Self-mill": "selfmill", "Exil du cimetière": "exilcim", "Stax": "stax", "Équipements et Auras": "voltron",
            "Vol de contrôle": "vol", "Doubleurs": "doubleurs", "Déclencheurs de sorts": "spells",
            "Imblocable": "imblocable", "Fling": "fling"}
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
        # thème landfall (--landfall) : une fetch déclenche deux fois le landfall pour une seule pose de terrain
        return {"terrains", "utilitaire"} if LANDFALL_RE in themes and fetch_spec(c) is not None else {"terrains"}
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


def _addable(c, deck_keys, identity, banned, cmc, rule, colors):
    """Carte proposable en ajout : sort légal hors deck, ni game changer ni bannie, dans l'identité (ou hors identité
    permise par le commandant, dans les couleurs déjà jouées), dans les bornes de valeur de mana."""
    return not (not c["type"] or c.get("gc") or not c.get("legal") or is_land_card(c)
                or not (set(c["identity"]) <= identity
                        or (rs.allowed_off_identity(rule, c) and set(c["identity"]) <= colors))
                or c["name"].lower() in deck_keys or c["name"].lower() in banned
                or (cmc[0] is not None and c["cmc"] < cmc[0]) or (cmc[1] is not None and c["cmc"] > cmc[1]))


SYNERGY_SHOWN = 10


def suggest_synergy(spells, cmd, oracle, deck_keys, identity, themes, banned, cmc=(None, None), impulse_draw=False,
                    rule=None, colors=frozenset(), plan=()):
    """« Cartes qui synergisent » : les SYNERGY_SHOWN cartes hors deck les plus liées au deck (synergie.relevance, dans
    les deux sens), classées par synergie puis rang EDHREC ; une carte maison (custom/), sans rang, y a sa place.
    spells : [(quantité, carte)] du deck, terrains compris (ignorés). themes : motifs des catégories ; plan : thèmes
    déclarés hors tribal (synergie.relevance)."""
    prof = syn.profile([(c, q) for q, c in spells if not is_land_card(c)], cmd)
    pool, seen = [], set()
    for c in oracle.values():
        if id(c) in seen or not _addable(c, deck_keys, identity, banned, cmc, rule, colors):
            continue
        seen.add(id(c))
        score, why = syn.relevance(c, prof, two_way=True, themes=plan)
        if why:
            pool.append((-score, c.get("edhrec") or 10 ** 9, c["name"], c, why))
    out = []
    for _, _, _, c, why in sorted(pool)[:SYNERGY_SHOWN]:
        cats = categories(c, themes, impulse_draw) & set(SUGGESTED)
        out.append({"name": c["name"], "cats": sorted(cats), "rank": c.get("edhrec"), "syn": why, "fav": [],
                    "asym": _asym(c, cats), "star": draw_by_others(c), "salt": c.get("salt")})
    return out


def suggest_adds(b, oracle, deck_keys, identity, themes, banned, favored=(), free=0, cmc=(None, None),
                 impulse_draw=False, rule=None, colors=frozenset()):
    """[{"name", "cats", "rank"}] : pour chaque catégorie sous son minimum, le manque + 2 cartes.
    favored : types de carte (CARD_TYPES) favorisés, le premier en priorité.
    cmc : (min, max) de valeur de mana des ajouts, None = pas de borne (--cout-min / --cout-max).
    free : places libres (deck sous sa taille) ; on complète jusqu'à free + 2 propositions avec les meilleures
    cartes dont aucune fonction n'est à son maximum.
    rule (regles_speciales.rule_of du commandant) : une carte hors identité qu'il autorise est proposée si ses
    couleurs sont déjà jouées par le deck (colors) : un ajout n'apporte jamais de nouvelle couleur."""
    pool = []
    for c in oracle.values():
        if c.get("custom") or not c.get("edhrec") or not _addable(c, deck_keys, identity, banned, cmc, rule, colors):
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
                        "star": draw_by_others(c), "salt": c.get("salt")})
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
                    "star": draw_by_others(c), "salt": c.get("salt")})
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
                    "star": draw_by_others(c), "salt": c.get("salt")})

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
    deck, notes, total, homemade = [], [], 0, []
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
            homemade.append((e["qty"], c))
        else:
            deck.append((e["qty"], c))
    if cmd:
        identity = set(cmd["identity"])
    else:
        notes.append("Commandant inconnu : pioche non ajustée, identité déduite des cartes du deck.")
        identity = set().union(*(set(c["identity"]) for _, c in deck if not is_land_card(c)))
    identity &= set("WUBRG")
    cfg = load_choix()
    banned = (cfg["suggestions_bannies"].get(stem, []) if stem else []) + cfg["suggestions_bannies_partout"]
    core = cfg["coeur"].get(stem, []) if stem else []
    if core:
        notes.append("Cœur du deck (jamais proposé au retrait, config/choix_cartes.json) : " + ", ".join(core))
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
    keys |= {c["name"].lower() for _, c in homemade}
    rule, colors, ban = rs.rule_of(cmd), rs.mana_colors(cmd, [c for _, c in deck]), {n.lower() for n in banned}
    adds = suggest_adds(b, oracle, keys, identity, themes, ban, opts.favoriser_type, free, (lo, hi), impulse, rule, colors)
    syn.load_creature_types(oracle)
    syn.TRIBAL[:] = [t.strip().lower() for t in opts.tribal if t.strip()]
    # thèmes sans le tribal : la synergie a déjà son signal de type (sinon compté deux fois)
    plan = theme_patterns(argparse.Namespace(**{**vars(opts), "tribal": []}))
    synergy = suggest_synergy(deck + homemade, cmd, oracle, keys, identity, themes, ban, (lo, hi), impulse, rule, colors,
                              plan)
    # une carte n'est que dans une des deux listes : la synergie d'abord
    adds = synergy + [a for a in adds if a["name"] not in {x["name"] for x in synergy}]
    cuts = [{"name": c["name"], "cats": [], "rank": c.get("edhrec"), "salt": c.get("salt"),
             "desc": f"cherche {' / '.join(ts)} de base : moins de {MIN_SEARCHED_BASICS} au deck"}
            for c, ts in starved]
    # deck trop long (la manabase ne règle plus la taille, seulement le plafond de terrains) : le surplus en plus
    over = max(0, total - len(starved) - target)
    cuts += suggest_cuts(b, deck, cmd, themes, max(0, sum(_deficits(b).values()) - free) + over,
                         {n.lower() for n in core}, impulse)
    if total != target:
        notes.append(f"Le deck compte {total} cartes pour une cible de {target}.")
    return b, adds, cuts, notes, entries, total


REPORT_JSON_VERSION = 1


def report_data(stem, b, adds, cuts, notes, total, target):
    """Rapport d'équilibrage en données (sérialisable en JSON) : la vue texte (vues/texte.py) le met en forme."""
    cats = []
    for k, v in b.items():
        if not v["n"] and k in FREE:
            continue                       # sans fourchette et vide : rien à dire
        cats.append({"cle": k, "n": v["n"], "min": v["min"], "max": v["max"],
                     "sans_theme": k == "utilitaire" and v["min"] is None,
                     "manque": max(0, v["min"] - v["n"]) if v["min"] is not None else 0,
                     "excedent": max(0, v["n"] - v["max"]) if v["max"] is not None else 0,
                     "cartes": sorted(v["cartes"])})
    return {"deck": stem, "cartes": total, "cible": target, "categories": cats, "ajouts": adds, "retraits": cuts,
            "notes": notes}


def write_report(path, data, cmd, opts):
    """path : rapports/<deck>.equilibrage.txt ; les données vont à côté, en .json, avec les options et leur empreinte."""
    path = Path(path)
    path.write_text("\n".join(vt.equilibrage_lignes(data)) + "\n", encoding="utf-8")
    options = {k: v for k, v in vars(opts).items() if k != "deck"}
    path.with_suffix(".json").write_text(json.dumps(
        {"version": REPORT_JSON_VERSION, "commandant": cmd["name"] if cmd is not None else None, "options": options,
         "empreinte": options_hash(options), "rapport": data}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


class EquilibrageSession:
    """Logique des deux écrans d'équilibrage, sans affichage (contrôleur terminal : controleurs/ecrans.py ; plus tard le web).
    Écran « suggestions » (retraits / ajouts proposés), puis écran « deck » (tout le deck par catégorie) ; des
    cartes retirées ou sorties du cœur à l'écran deck : bilan refait, retour aux suggestions ; aucune : fin.
    Un compte faux après validation des suggestions : l'écran revient avec de quoi combler. None (Échap) : fin,
    en gardant ce qui a été validé. ban et protect viennent des touches b et c de l'écran suggestions, set_core
    de la touche c de l'écran deck. Chaque écran validé écrit ses choix au journal (journal_choix.py).
    Usage : tant que not done, afficher screen() puis submit(coches) ou submit_deck(marquées) selon
    screen()["ecran"] ; result() = liste modifiée (rep_dir/<deck>.equilibrage_propose.txt) ou None."""

    def __init__(self, prop_path, stem, cmd, oracle, alias, opts, target, rep_dir):
        self.prop_path, self.stem, self.cmd, self.oracle, self.alias = prop_path, stem, cmd, oracle, alias
        self.opts, self.target = opts, target
        self.new = Path(rep_dir) / f"{stem}.equilibrage_propose.txt"
        self.b, self.adds, self.cuts, self.notes, self.entries, self.total = self._analyse(prop_path)
        self.ecran, self.msg, self.changed, self.done, self.freed = "suggestions", "", False, False, set()
        self.over = False                  # écran suggestions déjà revenu parce que le deck était trop long
        self.banned, self.cored, self.excluded = [], [], []   # touches b, c, e depuis le dernier écran validé (journal)
        self.journal = Journal("equilibrage", stem, cmd, opts)

    def _analyse(self, path):
        return analyse(path, self.cmd, self.oracle, self.alias, self.opts, self.target, self.stem)

    def _redo(self):
        """Bilan refait sur la liste courante (bannies, cœur changés) sans rien appliquer."""
        self.b, self.adds, self.cuts, self.notes, self.entries, self.total = self._analyse(
            self.new if self.changed else self.prop_path)

    def _apply(self, cut_names, add_names):
        from manabase import build_proposed_lines
        lines = build_proposed_lines(self.entries, self._resolve, {n.lower(): 1 for n in cut_names},
                                     {n: 1 for n in add_names})
        self.new.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.changed = True
        self.b, self.adds, self.cuts, self.notes, self.entries, self.total = self._analyse(self.new)

    def _resolve(self, n):
        c = find_card(self.oracle, self.alias, n)
        return c["name"].lower() if c else None

    def report(self):
        return report_data(self.stem, self.b, self.adds, self.cuts, self.notes, self.total, self.target)

    def _info(self, name):
        """Rang et catégories d'une carte du deck (écran deck), pour le journal."""
        c = find_card(self.oracle, self.alias, name)
        return {"rang": c.get("edhrec") if c else None,
                "categories": [k for k in self.b if k != "terrains" and name in self.b[k]["cartes"]]}

    def ban(self, name):
        from choix_cartes import ban_suggestion_all
        ban_suggestion_all(name)
        self.banned.append(name)
        return f"{name} : bannie des suggestions, pour tous les decks (config/choix_cartes.json)."

    def exclude(self, name):
        from choix_cartes import ban_suggestion
        ban_suggestion(self.stem, name)
        self.excluded.append(name)

    def protect(self, name):
        from choix_cartes import mark_core
        mark_core(self.stem, name)
        self.cored.append(name)

    def set_core(self, name, on):
        from choix_cartes import mark_core, unmark_core
        (mark_core if on else unmark_core)(self.stem, name)
        (self.freed.discard if on else self.freed.add)(name)
        if on:
            self.cored.append(name)
        elif name in self.cored:
            self.cored.remove(name)

    def _deck_rows(self):
        core = {c.lower() for c in load_choix()["coeur"].get(self.stem, [])}
        b = self.b
        protected = {n for k in b if k != "terrains" for n in b[k]["cartes"] if n.lower() in core}

        def shown(k):
            # protégées avec c : listées aussi sous « Cœur du deck », en plus de leurs fonctions
            return set(b[k]["cartes"]) | (protected if k == "coeur" else set())

        def row(k, n):
            c = find_card(self.oracle, self.alias, n)
            return (k, {"name": n, "cats": [kk for kk in b if kk != "terrains" and n in b[kk]["cartes"]],
                        "rank": c.get("edhrec") if c else None, "star": bool(c) and draw_by_others(c)})
        return [row(k, n) for k in b if k != "terrains" for n in sorted(shown(k))]

    def curve(self):
        """Courbe de l'écran : {"deck": MV des sorts de la liste courante (ni terrains ni commandant),
        "mv": {nom : MV} des sorts du deck et des cartes proposées}, pour recalculer la courbe selon les coches."""
        deck, mv = [], {}
        for e in parse_deck(self.new if self.changed else self.prop_path):
            c = find_card(self.oracle, self.alias, e["name"]) if e["name"] else None
            if c and not is_land(c) and c is not self.cmd:
                deck += [c["cmc"]] * e["qty"]
                mv[e["name"]] = mv[c["name"]] = c["cmc"]     # lignes de l'écran deck : nom Scryfall
        for p in self.adds + self.cuts:
            mv[p["name"]] = find_card(self.oracle, self.alias, p["name"])["cmc"]
        return {"deck": deck, "mv": mv}

    def screen(self):
        if self.ecran == "suggestions":
            return {"ecran": "suggestions", "b": self.b, "adds": self.adds, "cuts": self.cuts, "total": self.total,
                    "target": self.target, "msg": self.msg}
        return {"ecran": "deck", "rows": self._deck_rows(), "core": load_choix()["coeur"].get(self.stem, []),
                "total": self.total, "target": self.target}

    def submit(self, picked):
        """picked : (noms retirés, noms ajoutés) cochés à l'écran suggestions, None = Échap."""
        self.msg = ""
        lignes = []
        for sens, props, coches in (("ajout", self.adds, picked[1] if picked else ()),
                                    ("retrait", self.cuts, picked[0] if picked else ())):
            for p in props:
                n = p["name"]
                # Échap : rien n'est appliqué, seules les touches b et c (déjà écrites) comptent
                action = ("bannie" if n in self.banned else "exclue" if n in self.excluded
                          else "coeur" if n in self.cored else "cochee" if n in coches
                          else "ignoree" if picked is not None else None)
                if action:
                    lignes.append({"carte": n, "sens": sens, "action": action, "rang": p["rank"],
                                   "categories": p["cats"]})
        self.journal.choix("suggestions", lignes)
        self.banned, self.cored, self.excluded = [], [], []
        if picked is None:
            self.done = True
            return
        if picked[0] or picked[1]:
            self._apply(*picked)
        elif self.total != self.target:    # rien de coché mais des bannies ou du cœur : bilan refait quand même
            self._redo()
        # trop long une deuxième fois de suite : le tri se fait sur le deck complet, pas sur de nouvelles propositions
        if self.total != self.target and (self.adds or self.cuts) and not (self.over and self.total > self.target):
            # compte faux après validation : l'écran revient avec de quoi combler, bannies exclues par analyse
            self.over = self.total > self.target
            self.msg = f"Le deck a {self.total} cartes au lieu de {self.target} : nouvelles propositions pour combler."
            return
        self.over = False
        self.freed.clear()
        self.ecran = "deck"

    def submit_deck(self, marked):
        """marked : noms marqués pour retrait à l'écran deck, None = Échap."""
        self.journal.choix("deck", [{"carte": n, "sens": "retrait", "action": a, **self._info(n)}
                                    for a, names in (("retiree", marked or []), ("coeur", self.cored),
                                                     ("decoeur", sorted(self.freed))) for n in names])
        self.cored = []
        if marked is None or not (marked or self.freed):    # Échap, ou rien de retiré ni sorti du cœur : fin
            self.done = True
            return
        if marked:
            self._apply(marked, [])
        else:                              # cartes sorties du cœur : le bilan refait peut les proposer au retrait
            self._redo()
        self.ecran = "suggestions"

    def result(self):
        return self.new if self.changed else None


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
    # seul, rien n'est relancé : la liste cochée reste dans rapports/, decklist/ seulement si elle est validée
    from controleurs import ecrans   # shortcut: main (ligne de commande) passe dans controleurs/ à l'étape 4
    new = ecrans.equilibrage(deck_path, deck_path.stem, cmd, oracle, alias, a, a.taille, a.interactif, rep_dir)
    print((rep_dir / f"{deck_path.stem}.equilibrage.txt").read_text(encoding="utf-8"))
    if new:
        print(f"Liste modifiée : {lien(new)} (decklist/ inchangé)")
        # homogénéisation validée : elle écrit decklist/ et copie elle-même la liste finale
        if a.interactif and ecrans.valider(new, deck_path.name, cmd, a.no_clipboard):
            return 0
    if not a.no_clipboard:                 # liste finale : la modifiée, sinon celle analysée
        from homogeneise_sets import copy_to_clipboard
        how = copy_to_clipboard((new or deck_path).read_text(encoding="utf-8"))
        print(f"Liste copiée dans le presse-papier ({how})." if how
              else "Presse-papier indisponible : liste non copiée.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
