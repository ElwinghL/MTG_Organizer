"""equilibrage.py — compte les cartes d'un deck Commander par fonction et propose des retraits / ajouts.

Catégories et fourchettes (cartes hors commandant), pour 99 cartes, multipliées par taille / 99 (--taille) :
  terrains 36-40 (rapport seulement : manabase.py s'en charge), ramp 10-12, pioche 10-12,
  removal ciblé 5-8, mass removal 1-3, utilitaire au moins 4 (cartes du thème donné par les options :
  --tribal, --mot-cle, --style ; sans thème, pas de
  fourchette), cœur au moins 25 (cartes sans aucune de ces fonctions). Thème et cœur n'ont pas de maximum.
Une carte compte dans chacune de ses fonctions. Un commandant qui pioche abaisse la pioche de 1.
Avec --style landfall, une fetch compte aussi dans l'utilitaire (deux déclencheurs pour une pose de terrain).

Ajouts : cartes légales, dans l'identité, classées par rang EDHREC (bulk Scryfall), les
polyvalentes favorisées ; valeur de mana bornée par --cout-min / --cout-max (tous les ajouts, ramp compris) ;
jamais de Game Changer ni de carte bannie pour ce deck
(touche e, « suggestions_bannies » de config/choix_cartes.json) ou pour tous les decks (touche b,
« suggestions_bannies_partout »). Retraits : cartes à une seule fonction ; jamais le commandant, un
terrain, une carte maison ni une carte du cœur du deck (touche c, « coeur » de config/choix_cartes.json).

L'entrée equilibrage (controleurs/deck.py) écrit rapports/<deck>.equilibrage.txt (et .json : données, options). Avec --interactif, deux écrans :
suggestions à cocher (↑ ↓, Espace, → Scryfall, b = bannir la suggestion pour ce deck, c = cœur du deck,
Entrée, Échap), puis tout le deck par catégorie (Espace = retirer, c = protéger / déprotéger) ; des cartes
retirées ramènent aux suggestions. Échap sort en gardant ce qui a été validé. La liste modifiée va dans
rapports/<deck>.equilibrage_propose.txt, sans toucher à decklist/ ni rien relancer. En fin d'entrée, la
liste finale (modifiée, sinon celle analysée) est copiée dans le presse-papier, sauf --no-clipboard.
Dans la chaîne, controleurs/deck.py l'appelle après la manabase, puis relance la manabase sur la liste modifiée.

Utilisation :
    lanceur.py equilibrage decklist/MonDeck.txt --commander "Nom" [--style landfall] [--tribal Merfolk]
    lanceur.py equilibrage decklist/MonDeck.txt --commander "Nom" --interactif
"""

import argparse
import re
from collections import Counter
from collections.abc import Collection, Iterable, Sequence
from collections.abc import Set as AbstractSet
from typing import Any, NamedTuple, Protocol

import historique
import regles_speciales as rs
import styles
import synergie as syn
from erreurs import EntreeInvalideError
from manabase import build_proposed_lines, fetch_spec, find_card, is_land, options_hash, parse_lines
from ordre import Ordre
from roles import ROLE_PATTERNS, card_roles, draw_by_others

type Carte = dict[str, Any]
type Oracle = dict[str, Carte]
# motif de thème : texte (re.Pattern) ou coût et ligne de type (styles.OnCard)
type Theme = re.Pattern[str] | styles.OnCard
# (quantité, carte) d'une ligne du deck
type Ligne = tuple[int, Carte]
# par catégorie : compte n, bornes min et max, plancher floor, cartes, hors bornes off
type Bilan = dict[str, dict[str, Any]]
# proposition d'ajout ou de retrait des écrans et du rapport (_proposition)
type Proposition = dict[str, Any]
# choix passés : historique.signaux
type Signaux = dict[str, tuple[int, str]]
# (bilan, ajouts, retraits, notes, entrées, total) de analyse
type Analyse = tuple[Bilan, list[Proposition], list[Proposition], list[str], list[dict[str, Any]], int]
# entrée de add_pool : (score, carte, catégories, types favorisés, balayage asymétrique)
type Candidat = tuple[float, Carte, set[str], list[str], bool]

# Catégories sans fourchette (FREE) : affichées et comptées comme des fonctions (une carte qui pioche et force
# l'attaque n'est plus à fonction unique, donc plus proposée au retrait), mais ni ajout ni retrait pour les remplir ;
# une carte qui n'a qu'elles reste aussi dans le cœur (son minimum et son plancher ne bougent pas).
FREE = (
    "protection",
    "tutor",
    "recursion",
    "selection",
    "impulse",
    "jetons",
    "compteurs",
    "clones",
    "reduction",
    "gratuit",
    "anthem",
    "mots",
    "copie",
    "blink",
    "tour",
    "combat",
    "drain",
    "vie",
    "aristocrates",
    "mill",
    "selfmill",
    "exilcim",
    "stax",
    "voltron",
    "vol",
    "doubleurs",
    "spells",
    "imblocable",
    "fling",
    "attaque",
)
# thème et cœur sans maximum : beaucoup de cartes du plan du deck n'est pas un défaut
RANGES = {
    "terrains": (36, 40),
    "ramp": (10, 12),
    "pioche": (10, 12),
    "removal": (5, 8),
    "mass": (1, 3),
    **dict.fromkeys(FREE, (None, None)),
    "utilitaire": (4, None),
    "coeur": (25, None),
}
# Brackets 4 et 5 (--bracket, décision de l'utilisateur) : fourchettes mesurées le 2026-12-22 sur 3 decks de tournoi
# (Winota snowball stax, Kraum + Tymna en deux versions, tests/decks_reference/) : minimum = plus petit compte
# observé, maximum = plus grand compte avec une marge. Avec les fourchettes de RANGES, la pioche voulue (4 chez
# Winota, déclencheurs du commandant) faisait retirer Path to Exile, et le ramp rapide de Kraum + Tymna passait en
# excédent. Balayage sans minimum (None) : aucun de ces decks n'en joue. Terrains : affichage, la manabase les compte.
# shortcut: bracket 4 = bracket 5, faute de deck de bracket 4 mesuré ; à séparer quand les decks de référence en
# auront un
RANGES_HAUT = {**RANGES, "terrains": (25, 34), "ramp": (8, 18), "pioche": (4, 12), "removal": (4, 8), "mass": (None, 3)}
BRACKETS_HAUTS = (4, 5)
# Planchers quand il faut faire de la place pour des ajouts : leurs cartes, spécifiques au deck, ont un rang
# EDHREC global médiocre et partiraient en premier ; les fonctions descendent jusqu'à leur minimum
ROOM_FLOOR = {"utilitaire": 12, "coeur": 30}
ROLE_CAT = {
    "Ramp": "ramp",
    "Pioche": "pioche",
    "Suppression ciblée": "removal",
    "Balayage": "mass",
    "Protection": "protection",
    "Recherche (tutor)": "tutor",
    "Recursion": "recursion",
    "Impulse draw": "impulse",
    "Jetons de créature": "jetons",
    "Réduction de coût": "reduction",
    "Anthem": "anthem",
    "Mots-clés donnés": "mots",
    "Copie de sort": "copie",
    "Tour supplémentaire": "tour",
    "Drain": "drain",
    "Attaque forcée": "attaque",
    "Compteurs +1/+1": "compteurs",
    "Clones": "clones",
    "Sélection": "selection",
    "Lancement gratuit": "gratuit",
    "Blink": "blink",
    "Gain de vie": "vie",
    "Aristocrates": "aristocrates",
    "Combat supplémentaire": "combat",
    "Mill": "mill",
    "Self-mill": "selfmill",
    "Exil du cimetière": "exilcim",
    "Stax": "stax",
    "Équipements et Auras": "voltron",
    "Vol de contrôle": "vol",
    "Doubleurs": "doubleurs",
    "Déclencheurs de sorts": "spells",
    "Imblocable": "imblocable",
    "Fling": "fling",
}
# Commandant qui joue des cartes hors de la main (exil, cimetière, dessus de la bibliothèque) : l'impulse draw y
# remplace la pioche et compte en Pioche
EXILE_DECK_RE = re.compile(
    r"from exile|exiled with|other than (?:your|their) hand"
    r"|(?:cast|play) [^.]*from (?:your graveyard|the top of your library)",
    re.IGNORECASE,
)
SUGGESTED = ("ramp", "pioche", "removal", "mass", "utilitaire")  # catégories où l'on propose des ajouts
# --sans-categorie (écran des catégories) : catégories à fourchette qu'un deck peut ignorer (un deck stax sans
# pioche, un deck sans balayage) ; terrains : la manabase les règle
DESACTIVABLES = (*SUGGESTED, "coeur")
ALTERNATIVES = 2  # suggestions en plus du manque, pour laisser le choix
# Balayage qui épargne son propre camp : « you don't control », « non-Dragon creatures »... (pas « nonland »
# ni « nontoken », qui touchent tout le monde)
ASYM_RE = re.compile(
    r"you don't control|your opponents control|an opponent controls"
    r"|\bnon-?(?!land\b|token\b)[\w-]+ creatures?|aren't of the chosen type",
    re.IGNORECASE,
)
ASYM_FACTOR = 2  # rang EDHREC divisé par 2 pour un balayage asymétrique (ajouts)
CARD_TYPES = ("creature", "instant", "sorcery", "artifact", "enchantment", "planeswalker", "battle")
# --type "T1>T2..." : rang EDHREC divisé par 2 × (n − position), donc 2 pour le dernier type (ou un
# seul), plus pour les premiers : l'ordre donné fixe la priorité sans écraser le classement
FAVORED_FACTOR = 2
# --type : une carte d'un type absent de la liste n'est proposée que si son rang EDHREC × 4 ≤ celui du meilleur
# candidat d'un type de la liste encore disponible (décision du 2026-12-22, mesuré sur les decks de l'utilisateur :
# Go-Shintai, enchantment, garde Sol Ring, signets et Beast Within, rapports 7 à 20, mais prend ses enchantements
# en pioche, rapport 3 ; Ayula, creature, garde Sol Ring et Arcane Signet, #1 et #3 contre #35)
HORS_LISTE = 4


def theme_patterns(opts: argparse.Namespace) -> list[Theme]:
    """Motifs des cartes « utilitaires » d'après les options de thème de la manabase."""
    pats = [re.compile(rf"\b{re.escape(t)}s?\b", re.IGNORECASE) for t in opts.tribal]
    if opts.tribal:
        pats.append(re.compile(r"of the chosen type", re.IGNORECASE))
    # --favoriser-type n'est pas un mot-clé : il ne touche qu'au classement des ajouts (pas au thème,
    # ni aux terrains de la manabase : « artifact » y remplaçait 20 Islands par des terrains-artefacts)
    pats += [re.compile(rf"\b{re.escape(m)}\b", re.IGNORECASE) for m in opts.mot_cle]
    return pats + styles.patterns(opts.style)


def is_land_card(c: Carte) -> bool:
    """Terrain, ou MDFC dont le verso est un terrain : compté avec les terrains (comme la manabase)."""
    return is_land(c) or c.get("mdfc_land", False)


def categories(c: Carte, themes: Sequence[Theme], *, impulse_draw: bool = False) -> set[str]:
    """impulse_draw : deck qui joue hors de la main (EXILE_DECK_RE), l'impulse draw compte en Pioche."""
    if is_land_card(c):
        # thème landfall (--style landfall) : une fetch déclenche deux fois le landfall pour une seule pose de terrain
        return (
            {"terrains", "utilitaire"} if styles.LANDFALL_RE in themes and fetch_spec(c) is not None else {"terrains"}
        )
    cats = {ROLE_CAT[r] for r in card_roles(c) if r in ROLE_CAT}
    if impulse_draw and "impulse" in cats:
        cats = (cats - {"impulse"}) | {"pioche"}
    if styles.theme_hit(c, themes):
        cats.add("utilitaire")
    if not cats - set(FREE):
        cats.add("coeur")
    return cats


def _counted(c: Carte, cmds: Iterable[Carte]) -> bool:
    return not c.get("custom") and all(c["name"] != m["name"] for m in cmds)


def bilan(
    deck: Iterable[Ligne],
    cmds: Sequence[Carte],
    themes: Sequence[Theme],
    size: int = 99,
    *,
    impulse_draw: bool = False,
    bracket: int | None = None,
    sans: Collection[str] = (),
) -> Bilan:
    """{catégorie: {"n", "min", "max", "floor", "cartes"}} ; deck : [(qté, carte)]. Cartes maison et
    commandants (liste, partenaires compris) hors comptes. Sans thème, utilitaire sans bornes ; thème et cœur sans maximum.
    Fourchettes et planchers (ROOM_FLOOR) calés sur 99 cartes, multipliés par size / 99 (--taille),
    jamais sous 1 ; une borne None (pas de minimum ou de maximum) reste None. bracket (--bracket, None = défaut) :
    RANGES_HAUT en bracket 4 ou 5, RANGES sinon. sans (--sans-categorie) : catégories désactivées, sans bornes ni
    plancher (« off ») ; « bornes » garde leur fourchette pour l'écran des catégories."""

    def sc(x: int | None) -> int | None:
        return None if x is None else max(1, round(x * size / 99))

    b: Bilan = {
        k: {"n": 0, "min": sc(lo), "max": sc(hi), "floor": sc(ROOM_FLOOR.get(k)), "cartes": [], "off": k in sans}
        for k, (lo, hi) in (RANGES_HAUT if bracket in BRACKETS_HAUTS else RANGES).items()
    }
    draw = sum("Pioche" in card_roles(m) for m in cmds)  # chaque commandant qui pioche : une source de plus
    b["pioche"]["min"] -= draw  # jamais None : la pioche a ses deux bornes dans RANGES et RANGES_HAUT
    b["pioche"]["max"] -= draw
    if not themes:
        b["utilitaire"]["min"] = None
    for v in b.values():
        v["bornes"] = (v["min"], v["max"])
        if v["off"]:
            v["min"] = v["max"] = v["floor"] = None
    for q, c in deck:
        if not _counted(c, cmds):
            continue
        for k in categories(c, themes, impulse_draw=impulse_draw):
            b[k]["n"] += q
            b[k]["cartes"].append(c["name"])
    return b


def _deficits(b: Bilan) -> dict[str, int]:
    return {k: b[k]["min"] - b[k]["n"] for k in SUGGESTED if b[k]["min"] is not None and b[k]["n"] < b[k]["min"]}


def _asym(c: Carte, cats: Collection[str]) -> bool:
    """Balayage asymétrique : l'épargne est dans la phrase même du balayage (The Meathook Massacre, symétrique,
    parle des créatures adverses dans une autre phrase)."""
    return "mass" in cats and any(
        re.search(ROLE_PATTERNS["Balayage"], ph, re.IGNORECASE) and ASYM_RE.search(ph)
        for ph in re.split(r"[.\n]", c["text"])
    )


class FiltreAjouts(NamedTuple):
    """Ce qu'une carte doit respecter pour être proposée en ajout (_addable), par suggest_adds comme par
    suggest_synergy."""

    deck_keys: set[str]  # noms en minuscules des cartes déjà au deck (commandants compris)
    identity: set[str]  # identité de couleur du deck
    banned: set[str]  # noms en minuscules des suggestions bannies
    # (min, max) de valeur de mana, None = pas de borne (--cout-min / --cout-max)
    cmc: tuple[int | None, int | None] = (None, None)
    # regles_speciales.rule_of du commandant : une carte hors identité qu'il autorise est proposée si ses couleurs
    # sont déjà jouées par le deck (colors) : un ajout n'apporte jamais de nouvelle couleur
    rule: rs.Regle | None = None
    colors: AbstractSet[str] = frozenset()


def _addable(c: Carte, f: FiltreAjouts) -> bool:
    """Carte proposable en ajout (f : FiltreAjouts) : sort légal hors deck, ni game changer ni bannie, dans
    l'identité (ou hors identité permise par le commandant, dans les couleurs déjà jouées), dans les bornes de valeur
    de mana."""
    return not (
        not c["type"]
        or c.get("gc")
        or not c.get("legal")
        or is_land_card(c)
        or not (
            set(c["identity"]) <= f.identity or (rs.allowed_off_identity(f.rule, c) and set(c["identity"]) <= f.colors)
        )
        or c["name"].lower() in f.deck_keys
        or c["name"].lower() in f.banned
        or (f.cmc[0] is not None and c["cmc"] < f.cmc[0])
        or (f.cmc[1] is not None and c["cmc"] > f.cmc[1])
    )


def _proposition(c: Carte, cats: list[str], *, asym: bool, **extra: object) -> Proposition:
    """Proposition d'ajout ou de retrait pour les écrans et le rapport ; extra (syn, fav) entre le rang et asym,
    à la place qu'il a dans le rapport JSON."""
    return {
        "name": c["name"],
        "cats": cats,
        "rank": c.get("edhrec"),
        **extra,
        "asym": asym,
        "star": draw_by_others(c),
        "salt": c.get("salt"),
    }


SYNERGY_SHOWN = 10
# choix passés (historique.signaux) : une carte voulue ou refusée pour ce deck ou des decks semblables monte ou
# descend ; elle n'est jamais exclue (seules les bannies le sont), mais peut passer derrière la dernière carte
# montrée. Synergie : points ajoutés ou retirés (écart typique entre la 1re et la 10e carte : 3 à 5) ; ajouts par
# catégorie : score de rang divisé ou multiplié
HIST_WEIGHT = 3.0
HIST_FACTOR = 2.0


def tribal_types(opts: argparse.Namespace) -> list[str]:
    """Types tribaux déclarés (--tribal), en minuscules : ceux du profil de synergie."""
    return [t.strip().lower() for t in opts.tribal if t.strip()]


def suggest_synergy(
    spells: Sequence[Ligne],
    cmds: Sequence[Carte],
    oracle: Oracle,
    f: FiltreAjouts,
    themes: Sequence[Theme],
    *,
    impulse_draw: bool = False,
    plan: Sequence[Theme] = (),
    traits: dict[int, Any] | None = None,
    hist: Signaux | None = None,
    tribal: Sequence[str] = (),
) -> list[Proposition]:
    """« Cartes qui synergisent » : les SYNERGY_SHOWN cartes hors deck les plus liées au deck (synergie.relevance, dans
    les deux sens), classées par synergie puis rang EDHREC ; une carte maison (custom/), sans rang, y a sa place.
    spells : [(quantité, carte)] du deck, terrains compris (ignorés). f : FiltreAjouts. themes : motifs des catégories ; plan : thèmes
    déclarés hors tribal (synergie.relevance). traits : {id(carte) : synergie.traits}, gardé par l'appelant d'un appel
    à l'autre et complété ici, valable pour un même plan : chaque carte n'est lue qu'une fois (atelier : un appel par
    carte ajoutée)."""
    # shortcut: traits valables pour un même index chargé (un id est réutilisé après un rechargement) et un même plan ;
    # l'appelant (l'atelier, étape d) le vide quand l'un des deux change. Le nom Oracle comme clé garderait des traits
    # périmés après une mise à jour du bulk.
    traits = {} if traits is None else traits
    prof = syn.profile([(c, q) for q, c in spells if not is_land_card(c)], cmds, tribal)
    pool: list[tuple[float, int, str, Carte, Any]] = []
    seen: set[int] = set()
    for c in oracle.values():
        if id(c) in seen or not _addable(c, f):
            continue
        seen.add(id(c))
        if id(c) not in traits:
            traits[id(c)] = syn.traits(c, plan)
        score, why = syn.score(traits[id(c)], prof, two_way=True)
        if why:
            score += HIST_WEIGHT * (hist or {}).get(c["name"].lower(), (0,))[0]
            pool.append((-score, c.get("edhrec") or 10**9, c["name"], c, why))
    out: list[Proposition] = []
    for _, _, _, c, why in sorted(pool)[:SYNERGY_SHOWN]:
        cats = categories(c, themes, impulse_draw=impulse_draw) & set(SUGGESTED)
        out.append(_proposition(c, sorted(cats), asym=_asym(c, cats), syn=why, fav=[]))
    return out


def add_pool(
    oracle: Oracle,
    f: FiltreAjouts,
    themes: Sequence[Theme],
    favored: Sequence[str],
    *,
    impulse_draw: bool,
    hist: Signaux | None,
) -> list[Candidat]:
    """Ajouts possibles classés, du meilleur au moins bon : [(score, carte, catégories, types favorisés, balayage
    asymétrique)]. Score : rang EDHREC, divisé pour une carte à plusieurs fonctions, un balayage asymétrique, un type
    favorisé (favored, le premier compte le plus) ; les choix passés (hist) le multiplient ou le divisent."""
    pool: list[Candidat] = []
    deja: set[int] = set()
    for c in oracle.values():
        # carte double face : deck.avec_faces_avant ajoute la clé de sa face avant vers la même fiche, sinon proposée deux fois
        if id(c) in deja:
            continue
        deja.add(id(c))
        if c.get("custom") or not c.get("edhrec") or not _addable(c, f):
            continue
        cats = categories(c, themes, impulse_draw=impulse_draw) & set(SUGGESTED)
        if cats:
            score = c["edhrec"] / (1 + 0.5 * (len(cats) - 1))
            asym = _asym(c, cats)
            if asym:
                score /= ASYM_FACTOR
            words = set(c["type"].split("—")[0].lower().split())
            fav = [t for t in favored if t in words]
            if fav:
                score /= FAVORED_FACTOR * (len(favored) - list(favored).index(fav[0]))
            score *= HIST_FACTOR ** -(hist or {}).get(c["name"].lower(), (0,))[0]
            pool.append((score, c, cats, fav, asym))
    pool.sort(key=lambda x: x[0])
    return pool


def suggest_adds(
    b: Bilan,
    oracle: Oracle,
    f: FiltreAjouts,
    themes: Sequence[Theme],
    favored: Sequence[str] = (),
    free: int = 0,
    *,
    impulse_draw: bool = False,
    hist: Signaux | None = None,
) -> list[Proposition]:
    """[{"name", "cats", "rank"}] : pour chaque catégorie sous son minimum, le manque + 2 cartes.
    f : FiltreAjouts (cartes proposables).
    favored : types de carte (CARD_TYPES) favorisés, le premier en priorité ; un type absent passe la barrière
    HORS_LISTE ou n'est pas proposé.
    free : places libres (deck sous sa taille) ; on complète jusqu'à free + 2 propositions avec les meilleures
    cartes dont aucune fonction n'est à son maximum."""
    pool = add_pool(oracle, f, themes, favored, impulse_draw=impulse_draw, hist=hist)
    out: list[Proposition] = []
    seen: set[str] = set()

    def admis(cands: list[Candidat]) -> list[Candidat]:
        """Candidats sans ceux d'un type hors liste qui ne valent pas HORS_LISTE fois le meilleur de la liste."""
        if not favored:
            return cands
        best = min((x[1]["edhrec"] for x in cands if x[3]), default=None)
        return [x for x in cands if x[3] or best is None or x[1]["edhrec"] * HORS_LISTE <= best]

    for k, need in _deficits(b).items():
        picked = admis([x for x in pool if k in x[2] and x[1]["name"] not in seen])[: need + ALTERNATIVES]
        for _, c, cats, fav, asym in picked:
            seen.add(c["name"])
            out.append(_proposition(c, sorted(cats), asym=asym, fav=fav))
    # sans cela, un deck réduit à l'écran 2 (cartes du cœur retirées : aucune catégorie en manque) n'aurait
    # rien à ajouter et ne pourrait jamais revenir à sa taille
    room: dict[str, float] = {
        k: (b[k]["max"] - b[k]["n"]) if b[k]["max"] is not None else float("inf")
        for k in SUGGESTED
        if b[k]["min"] is not None
    }
    for _, c, cats, fav, asym in admis([x for x in pool if x[1]["name"] not in seen]):
        if not free or len(out) >= free + ALTERNATIVES:
            break
        if c["name"] in seen or any(room.get(k, 0) <= 0 for k in cats):
            continue
        for k in cats:
            room[k] -= 1
        seen.add(c["name"])
        out.append(_proposition(c, sorted(cats), asym=asym, fav=fav))
    return out


def _worst_first(c: Carte) -> tuple[bool, int]:
    r = c.get("edhrec")
    return (r is None, -(r or 0))  # rang le moins bon d'abord, cartes sans rang en dernier


def cut_candidates(
    deck: Iterable[Ligne],
    cmds: Sequence[Carte],
    themes: Sequence[Theme],
    keep: Collection[str],
    *,
    impulse_draw: bool,
    hist: Signaux | None,
) -> list[tuple[set[str], Carte]]:
    """Retraits possibles [(catégories, carte)], le premier à retirer d'abord : cartes comptées hors terrains, hors
    cœur (keep) et hors Game Changers."""
    cand: list[tuple[set[str], Carte]] = []
    for _q, c in deck:
        # Game Changer : choix délibéré, il coûte un bracket ; son rang EDHREC, médiocre pour l'accélération des
        # decks de tournoi, le faisait partir en premier
        if not _counted(c, cmds) or is_land_card(c) or c["name"].lower() in keep or c.get("gc"):
            continue
        cats = categories(c, themes, impulse_draw=impulse_draw)
        cand.append((cats, c))
    # une seule fonction sans fourchette (jetons...) : retirée comme une carte du cœur ; balayage asymétrique
    # après les symétriques
    # choix passés : une carte refusée pour ce deck ou des decks semblables part d'abord, une carte gardée en dernier
    # carte du seul thème (utilitaire) : rangée avec le cœur. Un style qui fait entrer une carte dans le thème
    # (--style etb) la rendait plus retirable que si elle n'y était pas (Panharmonicon proposé chez Ayula)
    cand.sort(
        key=lambda x: (
            (hist or {}).get(x[1]["name"].lower(), (0,))[0],
            max(1, len(x[0] - {"coeur"})),
            "coeur" in x[0] or x[0] == {"utilitaire"},
            _asym(x[1], x[0]),
            _worst_first(x[1]),
        )
    )
    return cand


def suggest_cuts(
    b: Bilan,
    deck: Iterable[Ligne],
    cmds: Sequence[Carte],
    themes: Sequence[Theme],
    n_needed: int,
    keep: Collection[str] = frozenset(),
    *,
    impulse_draw: bool = False,
    hist: Signaux | None = None,
) -> list[Proposition]:
    """[{"name", "cats", "rank"}] : excédents d'abord, puis de quoi faire n_needed places sans faire
    passer une catégorie sous son minimum (plancher ROOM_FLOOR s'il y en a un), pour chacune des catégories
    de la carte. Cartes à une seule fonction d'abord (cœur en dernier), puis à plusieurs fonctions.
    keep : noms en minuscules des cartes du cœur de ce deck (touche c), jamais retirées. Game Changers du deck
    jamais retirés."""
    cand = cut_candidates(deck, cmds, themes, keep, impulse_draw=impulse_draw, hist=hist)
    left = {k: v["n"] for k, v in b.items()}
    out: list[Proposition] = []
    used: set[str] = set()

    def fits(cats: Iterable[str]) -> bool:
        for k in cats:
            lo = b[k]["floor"] if b[k]["floor"] is not None else b[k]["min"]
            if lo is not None and left[k] - 1 < lo:
                return False
        return True

    def take(cats: set[str], c: Carte) -> None:
        used.add(c["name"])
        for k in cats:
            left[k] -= 1
        out.append(_proposition(c, sorted(cats - {"coeur"}) or ["coeur"], asym=_asym(c, cats)))

    for k, v in b.items():
        if v["max"] is not None:
            for cats, c in cand:
                if k in cats and left[k] > v["max"] and c["name"] not in used and fits(cats - {k}):
                    take(cats, c)
    room = len(out) + n_needed  # places à libérer pour les ajouts, en plus des excédents
    for cats, c in cand:
        if len(out) >= room:
            break
        if c["name"] not in used and fits(cats):
            take(cats, c)
    return out


BASIC_TYPES = r"(?:Plains|Island|Swamp|Mountain|Forest)"
SEARCHED_BASICS_RE = re.compile(rf"\bbasic ({BASIC_TYPES}(?:(?:,|,? or|,? and/or)\s+{BASIC_TYPES})*)\b")
MIN_SEARCHED_BASICS = 2


def starved_searchers(deck: Sequence[Ligne]) -> list[tuple[Carte, list[str]]]:
    """[(carte, [types])] : sorts qui cherchent un basique nommé (« basic Plains », « basic Forest or
    Plains ») alors que le deck en a moins de MIN_SEARCHED_BASICS de chacun des types nommés : presque
    morts en main (« basic land » : tout basique convient, jamais concerné)."""
    have: Counter[str] = Counter()
    for q, c in deck:
        if "Basic" in c["type"] and is_land_card(c):
            for t in re.findall(BASIC_TYPES, c["type"].split("—")[-1]):
                have[t] += q
    out: list[tuple[Carte, list[str]]] = []
    for _q, c in deck:
        if is_land_card(c):
            continue
        types = {t for m in SEARCHED_BASICS_RE.findall(c["text"]) for t in re.findall(BASIC_TYPES, m)}
        if types and all(have[t] < MIN_SEARCHED_BASICS for t in types):
            out.append((c, sorted(types)))
    return out


def read_deck(
    entries: Iterable[dict[str, Any]], cmds: Sequence[Carte], oracle: Oracle, alias: dict[str, str], notes: list[str]
) -> tuple[list[Ligne], list[Ligne], int]:
    """(deck, cartes maison, total) des lignes lues : [(qté, carte)] comptées, cartes maison (hors comptes, jamais
    retirées) à part, commandants écrits dans la liste hors des 99 ; une note par introuvable et par carte maison."""
    deck: list[Ligne] = []
    homemade: list[Ligne] = []
    total = 0
    for e in entries:
        if e["name"] is None:
            continue
        c = find_card(oracle, alias, e["name"])
        if c is not None and any(c["name"] == m["name"] for m in cmds):
            continue  # ligne d'un commandant ajoutée par la manabase : hors des 99
        total += e["qty"]
        if c is None:
            notes.append(f"Introuvable dans l'index (ignorée) : {e['name']}")
        elif c.get("custom"):
            notes.append(f"Carte maison (hors comptes, jamais retirée) : {e['name']}")
            homemade.append((e["qty"], c))
        else:
            deck.append((e["qty"], c))
    return deck, homemade, total


def deck_identity(cmds: Sequence[Carte], deck: Iterable[Ligne], notes: list[str]) -> set[str]:
    """Identité de couleur du deck : celle des commandants, ou celle des sorts du deck s'ils sont inconnus (noté)."""
    if cmds:
        identity = rs.identity(cmds)
    else:
        notes.append("Commandant inconnu : pioche non ajustée, identité déduite des cartes du deck.")
        identity = set().union(*(set(c["identity"]) for _, c in deck if not is_land_card(c)))
    return identity & set("WUBRG")


def deck_choices(
    prefs: dict[str, Any], stem: str | None, oracle: Oracle, alias: dict[str, str], notes: list[str]
) -> tuple[list[str], list[str]]:
    """(suggestions bannies, cœur) du deck stem dans les choix de cartes (config/choix_cartes.json), avec une note
    pour le cœur et pour chaque bannie qui ne correspond à aucune carte."""
    banned = (prefs["suggestions_bannies"].get(stem, []) if stem else []) + prefs["suggestions_bannies_partout"]
    core = prefs["coeur"].get(stem, []) if stem else []
    if core:
        notes.append("Cœur du deck (jamais proposé au retrait, config/choix_cartes.json) : " + ", ".join(core))
    notes.extend(
        f"suggestions_bannies : « {n} » ne correspond à aucune carte (faute de frappe ?)"
        for n in banned
        if find_card(oracle, alias, n) is None
    )
    return banned, core


def analyse(
    entries: list[dict[str, Any]],
    cmds: Sequence[Carte],
    oracle: Oracle,
    alias: dict[str, str],
    opts: argparse.Namespace,
    target: int,
    prefs: dict[str, Any],
    stem: str | None = None,
    hist: Signaux | None = None,
) -> Analyse:
    """Tout le calcul, sans écran ni fichier : (bilan, ajouts, retraits, notes, entrées, total). cmds : commandants
    (liste de cartes, vide si inconnus).
    entries : lignes de la liste lues (manabase.parse_lines) ; prefs : choix de cartes (controleurs/config.load_choix) ;
    hist : choix passés (historique.signaux), qui ordonnent les suggestions et donnent leur raison (clé « hist »)."""
    lo, hi = opts.cout_min, opts.cout_max
    if lo is not None and hi is not None and lo > hi:
        raise EntreeInvalideError(f"--cout-min {lo} plus grand que --cout-max {hi} : aucun ajout possible.")
    notes: list[str] = []
    if lo is not None or hi is not None:
        notes.append(
            "Ajouts limités à une valeur de mana "
            + " et ".join(x for x in (f"≥ {lo}" if lo is not None else "", f"≤ {hi}" if hi is not None else "") if x)
            + " (--cout-min / --cout-max, ramp compris)."
        )
    deck, homemade, total = read_deck(entries, cmds, oracle, alias, notes)
    identity = deck_identity(cmds, deck, notes)
    banned, core = deck_choices(prefs, stem, oracle, alias, notes)
    themes = theme_patterns(opts)
    # cœur : jamais retiré
    starved = [(c, ts) for c, ts in starved_searchers(deck) if c["name"].lower() not in {n.lower() for n in core}]
    gone = {c["name"] for c, _ in starved}
    deck = [(q, c) for q, c in deck if c["name"] not in gone]  # hors bilan : leur place sert aux ajouts
    impulse = any(EXILE_DECK_RE.search(m["text"]) for m in cmds)
    if impulse:
        notes.append("Impulse draw compté en Pioche : le commandant joue des cartes hors de la main.")
    b = bilan(deck, cmds, themes, target, impulse_draw=impulse, bracket=opts.bracket, sans=opts.sans_categorie)
    keys = {c["name"].lower() for _, c in deck} | {m["name"].lower() for m in cmds}
    # places libres (celles des sorts retirés d'office comprises) : servent avant tout retrait « pour faire de la place »
    free = max(0, target - total + len(starved))
    keys |= {c["name"].lower() for _, c in homemade}
    f = FiltreAjouts(
        keys,
        identity,
        {n.lower() for n in banned},
        (lo, hi),
        rs.deck_rule(cmds),
        rs.mana_colors(cmds, [c for _, c in deck]),
    )
    adds = suggest_adds(b, oracle, f, themes, opts.favoriser_type, free, impulse_draw=impulse, hist=hist)
    syn.load_creature_types(oracle)
    # thèmes sans le tribal : la synergie a déjà son signal de type (sinon compté deux fois)
    plan = theme_patterns(argparse.Namespace(**{**vars(opts), "tribal": []}))
    synergy = suggest_synergy(
        deck + homemade, cmds, oracle, f, themes, impulse_draw=impulse, plan=plan, hist=hist, tribal=tribal_types(opts)
    )
    # une carte n'est que dans une des deux listes : la synergie d'abord
    adds = synergy + [a for a in adds if a["name"] not in {x["name"] for x in synergy}]
    cuts: list[Proposition] = [
        {
            "name": c["name"],
            "cats": [],
            "rank": c.get("edhrec"),
            "salt": c.get("salt"),
            "desc": f"cherche {' / '.join(ts)} de base : moins de {MIN_SEARCHED_BASICS} au deck",
        }
        for c, ts in starved
    ]
    # deck trop long (la manabase ne règle plus la taille, seulement le plafond de terrains) : le surplus en plus
    over = max(0, total - len(starved) - target)
    cuts += suggest_cuts(
        b,
        deck,
        cmds,
        themes,
        max(0, sum(_deficits(b).values()) - free) + over,
        {n.lower() for n in core},
        impulse_draw=impulse,
        hist=hist,
    )
    for p in adds + cuts:
        if h := (hist or {}).get(p["name"].lower()):
            p["hist"] = h[1]
    if total != target:
        notes.append(f"Le deck compte {total} cartes pour une cible de {target}.")
    return b, adds, cuts, notes, entries, total


REPORT_JSON_VERSION = 1


def report_data(
    stem: str,
    b: Bilan,
    adds: list[Proposition],
    cuts: list[Proposition],
    notes: list[str],
    total: int,
    target: int,
) -> dict[str, Any]:
    """Rapport d'équilibrage en données (sérialisable en JSON) : la vue texte (vues/texte.py) le met en forme."""
    cats: list[dict[str, Any]] = []
    for k, v in b.items():
        if not v["n"] and k in FREE:
            continue  # sans fourchette et vide : rien à dire
        cats.append(
            {
                "cle": k,
                "n": v["n"],
                "min": v["min"],
                "max": v["max"],
                "sans_theme": k == "utilitaire" and v["min"] is None,
                "desactivee": v["off"],
                "manque": max(0, v["min"] - v["n"]) if v["min"] is not None else 0,
                "excedent": max(0, v["n"] - v["max"]) if v["max"] is not None else 0,
                "cartes": sorted(v["cartes"]),
            }
        )
    return {
        "deck": stem,
        "cartes": total,
        "cible": target,
        "categories": cats,
        "ajouts": adds,
        "retraits": cuts,
        "notes": notes,
    }


def report_json(data: dict[str, Any], cmds: Sequence[Carte], opts: argparse.Namespace) -> dict[str, Any]:
    """Contenu de rapports/<deck>.equilibrage.json (écrit par controleurs/deck.py) : données, options, empreinte."""
    options = {k: v for k, v in vars(opts).items() if k != "deck"}
    return {
        "version": REPORT_JSON_VERSION,
        "commandant": " ; ".join(m["name"] for m in cmds) or None,
        "options": options,
        "empreinte": options_hash(options),
        "rapport": data,
    }


class Store(Protocol):
    """Ce que l'équilibrage lit et écrit hors de lui (controleurs/deck.EqStore) : choix de cartes, journal, fiche."""

    def prefs(self) -> dict[str, Any]:
        """Choix de cartes (config/choix_cartes.json)."""

    def historique(self) -> list[dict[str, Any]]:
        """Journal des choix passés."""

    def memoriser_categories(self, stem: str, sans: list[str]) -> str | None:
        """Garde les catégories écartées du deck ; message d'erreur ou None."""

    def ban_suggestion_all(self, name: str) -> None:
        """Bannit la suggestion pour tous les decks."""

    def ban_suggestion(self, deck: str, name: str) -> None:
        """Bannit la suggestion pour ce deck."""

    def mark_core(self, deck: str, name: str) -> None:
        """Met la carte dans le cœur du deck."""

    def unmark_core(self, deck: str, name: str) -> None:
        """Sort la carte du cœur du deck."""

    def journal(self, ecran: str, lignes: list[dict[str, Any]]) -> None:
        """Écrit les choix d'un écran validé dans le journal."""


class EquilibrageSession:
    """Logique des deux écrans d'équilibrage, sans affichage (contrôleur terminal : controleurs/ecrans.py ; plus tard le web).
    Écran « suggestions » (retraits / ajouts proposés), puis écran « deck » (tout le deck par catégorie) ; des
    cartes retirées ou sorties du cœur à l'écran deck : bilan refait, retour aux suggestions ; aucune : fin.
    Un compte faux après validation des suggestions : l'écran revient avec de quoi combler. None (Échap) : fin,
    en gardant ce qui a été validé. ban et protect viennent des touches b et c de l'écran suggestions, set_core
    de la touche c de l'écran deck. Chaque écran validé écrit ses choix au journal. Rien n'est écrit ici : choix de
    cartes et journal passent par store (controleurs/deck.py, EqStore), la liste de travail reste en mémoire.
    Usage : tant que not done, afficher screen() puis submit(coches) ou submit_deck(marquées) selon
    screen()["ecran"] ; result() = lignes de la liste modifiée, ou None."""

    def __init__(
        self,
        lines: Iterable[str],
        stem: str,
        cmds: list[Carte],
        oracle: Oracle,
        alias: dict[str, str],
        opts: argparse.Namespace,
        target: int,
        store: Store,
    ) -> None:
        """lines : liste du deck ; stem : nom du deck ; cmds : cartes des commandants ; opts : options de l'équilibrage ; target : nombre de cartes visé."""
        self.stem, self.cmds, self.oracle, self.alias = stem, cmds, oracle, alias
        self.opts, self.target, self.store = opts, target, store
        self.work = list(lines)  # liste analysée, puis modifiée par chaque écran validé
        self.b, self.adds, self.cuts, self.notes, self.entries, self.total = self._analyse()
        self.ecran, self.msg, self.changed, self.done = "suggestions", "", False, False
        self.freed: set[str] = set()
        self.over = False  # écran suggestions déjà revenu parce que le deck était trop long
        # touches b, c, e depuis le dernier écran validé (journal)
        self.banned: list[str] = []
        self.cored: list[str] = []
        self.excluded: list[str] = []

    def _analyse(self) -> Analyse:
        return analyse(
            parse_lines("\n".join(self.work)),
            self.cmds,
            self.oracle,
            self.alias,
            self.opts,
            self.target,
            self.store.prefs(),
            self.stem,
            historique.signaux(self.store.historique(), self.stem, self.opts),
        )

    def _redo(self) -> None:
        """Bilan refait sur la liste courante (bannies, cœur changés) sans rien appliquer."""
        self.b, self.adds, self.cuts, self.notes, self.entries, self.total = self._analyse()

    def _apply(self, cut_names: Iterable[str], add_names: Iterable[str]) -> None:
        self.work = build_proposed_lines(
            self.entries, self._resolve, {n.lower(): 1 for n in cut_names}, dict.fromkeys(add_names, 1)
        )
        self.changed = True
        self._redo()

    def _resolve(self, n: str) -> str | None:
        c = find_card(self.oracle, self.alias, n)
        return c["name"].lower() if c else None

    def categories(self) -> list[dict[str, Any]]:
        """Lignes de l'écran des catégories : [{"cle", "n", "min", "max", "actif"}], fourchette d'origine même
        pour une catégorie désactivée."""
        return [
            {"cle": k, "n": self.b[k]["n"], "min": lo, "max": hi, "actif": not self.b[k]["off"]}
            for k in DESACTIVABLES
            for lo, hi in [self.b[k]["bornes"]]
        ]

    def set_categories(self, choisies: Iterable[str]) -> str | None:
        """Catégories désactivées choisies à l'écran : bilan refait, choix mémorisé (fiche du deck) ; rend le
        message du store (None : rien à signaler)."""
        sans = sorted(choisies)
        if sans == sorted(self.opts.sans_categorie):
            return None
        self.opts.sans_categorie = sans
        self._redo()
        return self.store.memoriser_categories(self.stem, sans)

    def report(self) -> dict[str, Any]:
        """Données du rapport d'équilibrage, d'après le dernier bilan."""
        return report_data(self.stem, self.b, self.adds, self.cuts, self.notes, self.total, self.target)

    def _info(self, name: str) -> dict[str, Any]:
        """Rang et catégories d'une carte du deck (écran deck), pour le journal."""
        c = find_card(self.oracle, self.alias, name)
        return {
            "rang": c.get("edhrec") if c else None,
            "categories": [k for k in self.b if k != "terrains" and name in self.b[k]["cartes"]],
        }

    def ban(self, name: str) -> str:
        """Bannit name des suggestions de tous les decks (touche b) ; renvoie le message à afficher."""
        self.store.ban_suggestion_all(name)
        self.banned.append(name)
        return f"{name} : bannie des suggestions, pour tous les decks (config/choix_cartes.json)."

    def exclude(self, name: str) -> None:
        """Bannit name des suggestions de ce deck seulement (touche e)."""
        self.store.ban_suggestion(self.stem, name)
        self.excluded.append(name)

    def protect(self, name: str) -> None:
        """Met name dans le cœur du deck (touche c de l'écran suggestions) : il n'est plus proposé au retrait."""
        self.store.mark_core(self.stem, name)
        self.cored.append(name)

    def set_core(self, name: str, *, on: bool) -> None:
        """Met name dans le cœur du deck (on) ou l'en sort (touche c de l'écran deck)."""
        (self.store.mark_core if on else self.store.unmark_core)(self.stem, name)
        (self.freed.discard if on else self.freed.add)(name)
        if on:
            self.cored.append(name)
        elif name in self.cored:
            self.cored.remove(name)

    def _deck_rows(self) -> list[tuple[str, dict[str, Any]]]:
        core = {c.lower() for c in self.store.prefs()["coeur"].get(self.stem, [])}
        b = self.b
        protected = {n for k in b if k != "terrains" for n in b[k]["cartes"] if n.lower() in core}

        def shown(k: str) -> set[str]:
            # protégées avec c : listées aussi sous « Cœur du deck », en plus de leurs fonctions
            return set(b[k]["cartes"]) | (protected if k == "coeur" else set())

        def row(k: str, n: str) -> tuple[str, dict[str, Any]]:
            c = find_card(self.oracle, self.alias, n)
            return (
                k,
                {
                    "name": n,
                    "cats": [kk for kk in b if kk != "terrains" and n in b[kk]["cartes"]],
                    "rank": c.get("edhrec") if c else None,
                    "star": c is not None and draw_by_others(c),
                },
            )

        return [row(k, n) for k in b if k != "terrains" for n in sorted(shown(k))]

    def curve(self) -> dict[str, Any]:
        """Courbe de l'écran : {"deck": MV des sorts de la liste courante (ni terrains ni commandant),
        "mv": {nom : MV} des sorts du deck et des cartes proposées}, pour recalculer la courbe selon les coches."""
        deck: list[float] = []
        mv: dict[str, float] = {}
        for e in parse_lines("\n".join(self.work)):
            c = find_card(self.oracle, self.alias, e["name"]) if e["name"] else None
            if c and not is_land(c) and all(c is not m for m in self.cmds):
                deck += [c["cmc"]] * e["qty"]
                mv[e["name"]] = mv[c["name"]] = c["cmc"]  # lignes de l'écran deck : nom Scryfall
        for p in self.adds + self.cuts:
            pc = find_card(self.oracle, self.alias, p["name"])
            if pc is None:
                raise RuntimeError(f"Carte proposée absente de l'index : {p['name']}")
            mv[p["name"]] = pc["cmc"]
        return {"deck": deck, "mv": mv}

    def screen(self) -> dict[str, Any]:
        """Données de l'écran courant : propositions de l'écran suggestions, ou lignes de l'écran deck par catégorie."""
        if self.ecran == "suggestions":
            return {
                "ecran": "suggestions",
                "b": self.b,
                "adds": self.adds,
                "cuts": self.cuts,
                "total": self.total,
                "target": self.target,
                "msg": self.msg,
            }
        return {
            "ecran": "deck",
            "rows": self._deck_rows(),
            "core": self.store.prefs()["coeur"].get(self.stem, []),
            "total": self.total,
            "target": self.target,
        }

    def submit(self, picked: tuple[list[str], list[str]] | None) -> None:
        """picked : (noms retirés, noms ajoutés) cochés à l'écran suggestions, None = Échap."""
        self.msg = ""
        lignes: list[dict[str, Any]] = []
        for sens, props, coches in (
            ("ajout", self.adds, picked[1] if picked else ()),
            ("retrait", self.cuts, picked[0] if picked else ()),
        ):
            for p in props:
                n = p["name"]
                # Échap : rien n'est appliqué, seules les touches b et c (déjà écrites) comptent
                action = (
                    "bannie"
                    if n in self.banned
                    else "exclue"
                    if n in self.excluded
                    else "coeur"
                    if n in self.cored
                    else "cochee"
                    if n in coches
                    else "ignoree"
                    if picked is not None
                    else None
                )
                if action:
                    lignes.append(
                        {"carte": n, "sens": sens, "action": action, "rang": p["rank"], "categories": p["cats"]}
                    )
        self.store.journal("suggestions", lignes)
        self.banned, self.cored, self.excluded = [], [], []
        if picked is None:
            self.done = True
            return
        if picked[0] or picked[1]:
            self._apply(*picked)
        elif self.total != self.target:  # rien de coché mais des bannies ou du cœur : bilan refait quand même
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

    def submit_deck(self, marked: list[str] | None) -> None:
        """marked : noms marqués pour retrait à l'écran deck, None = Échap."""
        self.store.journal(
            "deck",
            [
                {"carte": n, "sens": "retrait", "action": a, **self._info(n)}
                for a, names in (("retiree", marked or []), ("coeur", self.cored), ("decoeur", sorted(self.freed)))
                for n in names
            ],
        )
        self.cored = []
        if marked is None or not (marked or self.freed):  # Échap, ou rien de retiré ni sorti du cœur : fin
            self.done = True
            return
        if marked:
            self._apply(marked, [])
        else:  # cartes sorties du cœur : le bilan refait peut les proposer au retrait
            self._redo()
        self.ecran = "suggestions"

    def result(self) -> list[str] | None:
        """Lignes de la liste modifiée, ou None si aucun écran validé n'a rien changé."""
        return self.work if self.changed else None


def parser() -> argparse.ArgumentParser:
    """Options de l'équilibrage lancé seul (lues par controleurs/deck.py)."""
    ap = argparse.ArgumentParser(
        prog="lanceur.py equilibrage", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("deck", help="decklist (chemin, ou nom d'un deck de decklist/)")
    ap.add_argument(
        "--commander",
        metavar="NOM",
        help="Commandant : identité de couleur, pioche du commandant (sinon déduite des cartes)",
    )
    ap.add_argument(
        "--tribal",
        action="append",
        default=[],
        metavar="TYPE",
        help="Thème : cartes qui renforcent ce type de créature (Utilitaire)",
    )
    ap.add_argument(
        "--mot-cle",
        action=Ordre,
        metavar='"M1>M2"',
        help="Thème : cartes dont le texte cite ces mots (ordre sans effet ici, lu par la manabase)",
    )
    ap.add_argument(
        "--style",
        action="append",
        default=[],
        choices=list(styles.STYLES),
        metavar="NOM",
        help="Thème : style de jeu (aristocrats, voltron, tokens, landfall, lifegain, lifeloss... liste dans "
        "src/styles.py ; cumulable)",
    )
    styles.alias_styles(ap)
    ap.add_argument(
        "--type",
        dest="favoriser_type",
        action=Ordre,
        valeurs=CARD_TYPES,
        metavar='"T1>T2"',
        help="Types préférés dans les ajouts, le 1er d'abord (creature, instant, sorcery, artifact, enchantment, "
        "planeswalker, battle) ; un type absent n'est proposé que s'il vaut beaucoup mieux (rang EDHREC 4 fois "
        "meilleur) ; ce n'est pas un --mot-cle : sans effet sur le thème",
    )
    # ancien nom (historique, options mémorisées par l'ancien menu) : même liste
    ap.add_argument("--favoriser-type", dest="favoriser_type", action=Ordre, valeurs=CARD_TYPES, help=argparse.SUPPRESS)
    ap.add_argument(
        "--cout-min", type=int, metavar="N", help="Valeur de mana minimale des ajouts proposés (tous, ramp compris)"
    )
    ap.add_argument("--cout-max", type=int, metavar="N", help="Valeur de mana maximale des ajouts proposés")
    ap.add_argument(
        "--bracket",
        type=int,
        choices=range(1, 6),
        metavar="N",
        help="Bracket du deck (1 à 5) : fourchettes des fonctions plus larges en 4 et 5 ; sans lui, celles des "
        "brackets 2-3",
    )
    ap.add_argument(
        "--sans-categorie",
        action="append",
        default=[],
        choices=DESACTIVABLES,
        metavar="CAT",
        help="Catégorie ignorée : ni ajout pour un manque, ni retrait pour un excédent (cumulable ; réglée par "
        "l'écran des catégories, mémorisée dans la fiche du deck)",
    )
    ap.add_argument("--taille", type=int, default=99, metavar="N", help="Taille du deck sans commandant (défaut 99)")
    ap.add_argument("--no-clipboard", action="store_true", help="Ne copie pas la liste finale dans le presse-papier")
    ap.add_argument(
        "--interactif",
        action="store_true",
        help="Retraits / ajouts à cocher ; la liste modifiée va dans rapports/<deck>.equilibrage_propose.txt "
        "(decklist/ seulement si tu valides à la fin)",
    )
    return ap
