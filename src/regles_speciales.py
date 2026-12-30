"""regles_speciales.py — cartes qui brisent les règles de construction (Rulebreaker, exemplaires multiples, deux
commandants...) ou de jeu (signalées dans le vault). Cœur sans I/O : la règle elle-même est le texte officiel
Scryfall de la carte (c["text"]) ; les tables disent seulement ce que le code en fait.
Les decks servent entre amis : une carte hors règles n'est jamais refusée, seulement signalée (avertissements)."""

import re
from collections.abc import Callable, Iterable, Sequence
from typing import Any

# carte de l'index partagé (scryfall_bulk.build_shared) ; règle d'un deck : rule_of
type Carte = dict[str, Any]
type Regle = dict[str, Any]

NUMBERS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
INF = float("inf")


def _types(c: Carte) -> str:
    """Supertypes et types de la face avant (avant « — »)."""
    return c["type"].split("//")[0].split("—")[0]


def _sub(c: Carte, word: str) -> bool:
    """Sous-type de la face avant (après « — »)."""
    parts = c["type"].split("//")[0].split("—")
    return len(parts) > 1 and bool(re.search(rf"\b{word}\b", parts[1]))


def _is(c: Carte, word: str) -> bool:
    return bool(re.search(rf"\b{word}\b", _types(c)))


def _power(c: Carte) -> int:
    """Force imprimée (face avant) en nombre, 0 si absente ou variable (« * »)."""
    m = re.match(r"-?\d+", c.get("power") or "")
    return int(m.group()) if m else 0


def _universes_beyond(c: Carte) -> bool:
    """Carte Universes Beyond : une de ses impressions porte la marque Scryfall « universesbeyond »."""
    return any("universesbeyond" in p.get("promo_types", ()) for p in c.get("prints", ()))


# Commandants qui autorisent des cartes hors de leur identité : {nom Scryfall: prédicat sur la carte}.
# None : la règle ne se lit pas dans les données Scryfall (personnage, couleur au choix) :
# rien n'est proposé hors identité, les cartes déjà au deck sont acceptées sans avertissement.
RULEBREAKERS: dict[str, Callable[[Carte], bool] | None] = {
    # [[Cartes/The Unluckiest Planeswalker]] : Rulebreaker, Auras de toute identité et tous basiques
    "The Unluckiest Planeswalker": lambda c: _sub(c, "Aura"),
    # [[Cartes/Seluma, Light of Aysen]] : Rulebreaker, Angels de toute identité et tous basiques
    "Seluma, Light of Aysen": lambda c: _sub(c, "Angel"),
    # [[Cartes/Valko Indorian]] : Rulebreaker, cartes Phyrexian (lu comme le type de créature) et tous basiques
    "Valko Indorian": lambda c: _sub(c, "Phyrexian"),
    # [[Cartes/The Everforger]] : Rulebreaker, créatures-artefacts et Equipment de toute identité, tous basiques
    "The Everforger": lambda c: (_is(c, "Artifact") and _is(c, "Creature")) or _sub(c, "Equipment"),
    # [[Cartes/Maular, the Next Evolution]] : Rulebreaker, créatures de valeur de mana 7 ou plus, tous basiques
    "Maular, the Next Evolution": lambda c: _is(c, "Creature") and c["cmc"] >= 7,
    # [[Cartes/Grizzlegom, Hurloon Hero]] : Rulebreaker, tous les terrains
    "Grizzlegom, Hurloon Hero": lambda c: _is(c, "Land"),
    # [[Cartes/Arvad of the Weatherlight]] : Rulebreaker, permanents légendaires de toute couleur
    "Arvad of the Weatherlight": lambda c: _is(c, "Legendary") and not (_is(c, "Instant") or _is(c, "Sorcery")),
    # [[Cartes/Daxiver, Izzet Electromancer]] : Rulebreaker, éphémères et rituels de toute couleur
    "Daxiver, Izzet Electromancer": lambda c: _is(c, "Instant") or _is(c, "Sorcery"),
    # [[Cartes/Valko Indorian, Researcher]] : Rulebreaker, artefacts et enchantements de toute couleur
    "Valko Indorian, Researcher": lambda c: _is(c, "Artifact") or _is(c, "Enchantment"),
    # [[Cartes/Hadran, Naya Sunseeder]] : Rulebreaker, créatures de force 4 ou plus de toute couleur
    "Hadran, Naya Sunseeder": lambda c: _is(c, "Creature") and _power(c) >= 4,
    # [[Cartes/Tolabow, Loch Rascal]] : Rulebreaker, une couleur au choix pour les éphémères et rituels
    "Tolabow, Loch Rascal": None,
    # [[Cartes/Alesha, Who Makes History]] : Rulebreaker, « trans characters » (pas dans les données)
    "Alesha, Who Makes History": None,
    # [[Cartes/The Mystery Booster]] : Rulebreaker companion, cartes Mystery Booster et playtest seulement
    "The Mystery Booster": None,
    # [[Cartes/Byode, Inverse Sun]] : cartes Universes Beyond de toute identité (sans le mot Rulebreaker)
    "Byode, Inverse Sun": _universes_beyond,
    # [[Cartes/Whtz, the Bibliophile]] : Rulebreaker, pas de taille maximale ; aucune carte hors identité
    "Whtz, the Bibliophile": lambda _c: False,
}

# Cartes qui brisent une règle du JEU (pas de la construction) : signalées dans le vault, aucun effet sur les
# scripts. {nom Scryfall: règle brisée}. Les règles de construction sont lues dans le texte (rules_broken).
GAME_RULES = {
    # [[Cartes/Platinum Angel]] ; [[Cartes/Laboratory Maniac]] ; [[Cartes/Lich's Mirror]] ; [[Cartes/Rules Lawyer]] : défaite
    "Platinum Angel": "Conditions de victoire et de défaite",
    "Laboratory Maniac": "Conditions de victoire et de défaite",
    "Lich's Mirror": "Conditions de victoire et de défaite",
    "Rules Lawyer": "Actions basées sur un état",
    # [[Cartes/One with Death]] : un sort qui fait perdre la partie
    "One with Death": "Conditions de victoire et de défaite",
    # [[Cartes/Mirror Gallery]] ; [[Cartes/Brothers Yamazaki]] : règle des légendes
    "Mirror Gallery": "Règle des légendes",
    "Brothers Yamazaki": "Règle des légendes",
    # [[Cartes/Exploration]] ; [[Cartes/Fastbond]] : un terrain par tour
    "Exploration": "Un terrain par tour",
    "Fastbond": "Un terrain par tour",
    # [[Cartes/Reliquary Tower]] : taille maximale de la main
    "Reliquary Tower": "Taille maximale de la main",
    # [[Cartes/Upwelling]] ; [[Cartes/Omnath, Locus of Mana]] : la réserve de mana ne se vide plus
    "Upwelling": "Réserve de mana",
    "Omnath, Locus of Mana": "Réserve de mana",
    # [[Cartes/Eon Hub]] ; [[Cartes/Paradox Haze]] ; [[Cartes/Aeon Engine]] ; [[Cartes/Time Sidewalk]] : structure des tours
    "Eon Hub": "Structure du tour",
    "Paradox Haze": "Structure du tour",
    "Aeon Engine": "Ordre des tours",
    "Time Sidewalk": "Structure des tours",
    # [[Cartes/Teferi, Time Raveler]] : timing des sorts adverses
    "Teferi, Time Raveler": "Timing des sorts",
    # [[Cartes/Panglacial Wurm]] : lancée depuis la bibliothèque pendant une recherche
    "Panglacial Wurm": "Zones cachées",
    # [[Cartes/Shahrazad]] : sous-partie
    "Shahrazad": "Structure de la partie",
    # [[Cartes/Living Wish]] ; [[Cartes/Cunning Wish]] ; [[Cartes/Spike, Tournament Grinder]] : cartes hors de la partie
    "Living Wish": "Cartes hors de la partie",
    "Cunning Wish": "Cartes hors de la partie",
    "Spike, Tournament Grinder": "Cartes hors de la partie",
    # [[Cartes/Cheatyface]] ; [[Cartes/Richard Garfield, Ph.D.]] ; [[Cartes/R&D's Secret Lair]] : cartes Un-set
    "Cheatyface": "Incantation",
    "Richard Garfield, Ph.D.": "Identité des cartes",
    "R&D's Secret Lair": "Erratas et texte Oracle",
    # [[Cartes/Staying Power]] ; [[Cartes/Mox Lotus]] ; [[Cartes/Animate Spell]] : cartes Un-set et playtest
    "Staying Power": "Durée des effets",
    "Mox Lotus": "Mana infini",
    "Animate Spell": "Types de permanents",
    # [[Cartes/The Flavormancer]] : types selon le lore
    "The Flavormancer": "Types de cartes",
}

COPIES_RE = re.compile(
    r"\b(?:A|Your) deck (?:can|may) (?:have|contain) (any number|up to (\w+)) "
    r"(?:of )?(?:cards named|this card)",
    re.IGNORECASE,
)
TWO_COMMANDERS_RE = re.compile(
    r"^(?:Partner\b|Legendary partner|Choose a Background|Doctor's companion|"
    r"Friends forever|Precious\b)",
    re.MULTILINE,
)
COMPANION_RE = re.compile(r"^Companion —", re.MULTILINE)
BASICS_RE = re.compile(r"any basic land cards|your deck can have any basic land", re.IGNORECASE)
ANY_LAND_RE = re.compile(r"can have any land cards", re.IGNORECASE)


def rule_of(cmd: Carte | None) -> Regle | None:
    """Ce qu'autorise le commandant hors de son identité : {"autorise": prédicat, None si illisible, ou absent,
    "basiques": tous basiques, "terrains": tous terrains}. Commandant ordinaire : None."""
    if cmd is None:
        return None
    if cmd["name"] in RULEBREAKERS:
        allow = RULEBREAKERS[cmd["name"]]
    elif "Rulebreaker" in cmd["text"]:  # carte parue après la table : règle illisible, deck accepté tel quel
        allow = None
    else:
        return None
    return {
        "autorise": allow,
        "basiques": bool(BASICS_RE.search(cmd["text"])),
        "terrains": bool(ANY_LAND_RE.search(cmd["text"])),
    }


def deck_rule(cmds: Iterable[Carte]) -> Regle | None:
    """Règle du deck (rule_of) d'après ses commandants : celle du premier qui en a une ; None sinon."""
    return next((r for r in map(rule_of, cmds) if r), None)


def identity(cmds: Iterable[Carte]) -> set[str]:
    """Identité couleur des commandants : union (partenaires)."""
    return set().union(*(c["identity"] for c in cmds)) & set("WUBRG")


PARTNER_RE = re.compile(r"^Partner(?:—(?P<groupe>[^(\n]+?))?(?: \(|$)", re.MULTILINE)
PARTNER_WITH_RE = re.compile(r"^Partner with (?P<nom>[^(\n]+?)(?: \(|$)", re.MULTILINE)


def pair_problem(a: Carte, b: Carte) -> str | None:
    """Pourquoi a et b ne peuvent pas commander ensemble (texte), ou None : Partner (ou Partner—groupe identique),
    Partner with l'autre, Friends forever, Choose a Background avec un Background, Doctor's companion avec un
    Doctor."""

    def has(c: Carte, s: str) -> re.Match[str] | None:
        return re.search(rf"^{s}\b", c["text"], re.MULTILINE)

    pa, pb = PARTNER_RE.search(a["text"]), PARTNER_RE.search(b["text"])
    if pa and pb and pa["groupe"] == pb["groupe"]:
        return None
    wa, wb = PARTNER_WITH_RE.search(a["text"]), PARTNER_WITH_RE.search(b["text"])
    if wa and wb and wa["nom"] == b["name"] and wb["nom"] == a["name"]:
        return None
    if has(a, "Friends forever") and has(b, "Friends forever"):
        return None
    for x, y in ((a, b), (b, a)):
        if has(x, "Choose a Background") and _sub(y, "Background"):
            return None
        if has(x, "Doctor's companion") and _sub(y, "Doctor"):
            return None
    return f"{a['name']} et {b['name']} ne peuvent pas commander ensemble (ni Partner, ni Background, ni Doctor)"


def allows_second(c: Carte) -> bool:
    """Le commandant c peut-il en avoir un second (mêmes mots-clés que pair_problem) ? Sert à l'autocomplétion
    du lanceur, qui ne propose « ; » qu'après un tel commandant (décision de l'utilisateur)."""
    return bool(
        PARTNER_RE.search(c["text"])
        or PARTNER_WITH_RE.search(c["text"])
        or re.search(r"^(?:Friends forever|Choose a Background|Doctor's companion)\b", c["text"], re.MULTILINE)
        or _sub(c, "Doctor")
    )


def allowed_off_identity(rule: Regle | None, c: Carte) -> bool:
    """Carte hors identité qu'on peut PROPOSER (équilibrage, utilitaires de mana) : le prédicat la reconnaît."""
    return bool(rule and rule["autorise"] and rule["autorise"](c))


def is_land(c: Carte) -> bool:
    """Vrai si la carte est un terrain (ligne de type de la face avant)."""
    return _is(c, "Land")


def mana_colors(cmds: Iterable[Carte], cards: Iterable[Carte]) -> set[str]:
    """Couleurs que la manabase sert : commandants + cartes non-terrains du deck. Une carte hors identité
    présente est supposée voulue (Rulebreaker, ou zozoterie entre amis, signalée par warnings)."""
    cols = identity(cmds)
    for c in cards:
        if not is_land(c):
            cols |= set(c["identity"])
    return cols & set("WUBRG")


def land_identity(cmds: Sequence[Carte]) -> set[str]:
    """Identité des terrains non basiques et des cailloux proposés : celle des commandants, toutes les couleurs
    si un Rulebreaker autorise tous les terrains (Grizzlegom)."""
    rule = deck_rule(cmds)
    return set("WUBRG") if rule and rule["terrains"] else identity(cmds)


def max_copies(c: Carte, cmds: Iterable[Carte] = ()) -> float:
    """Exemplaires permis dans un deck Commander : 1, sauf basiques et cartes qui le disent."""
    if "Basic" in _types(c):
        return INF
    # [[Cartes/Mister Cheddar, Cheese Sliver]] : en commandant, autant de chaque Sliver qu'on veut
    if any(m["name"] == "Mister Cheddar, Cheese Sliver" for m in cmds) and _sub(c, "Sliver"):
        return INF
    m = COPIES_RE.search(c["text"])
    if m:
        return INF if m.group(1).lower() == "any number" else NUMBERS.get(m.group(2).lower(), INF)
    # [[Cartes/Mothers Yamazaki]] : deux exemplaires, commandants tous les deux
    if re.search(r"can include two of this card", c["text"]):
        return 2
    return 1


def rules_broken(c: Carte) -> list[str]:
    """Règles que la carte brise, d'après le texte officiel et GAME_RULES (vault) : [libellé]."""
    out: list[str] = []
    if c["name"] in RULEBREAKERS:
        out.append(
            "Construction : taille du deck"
            if "deck size" in c["text"]
            else "Construction : cartes hors de l'identité du commandant"
        )
    if max_copies(c) > 1 and "Basic" not in _types(c):
        out.append("Construction : plusieurs exemplaires")
    if TWO_COMMANDERS_RE.search(c["text"]):
        out.append("Construction : deux commandants")
    if COMPANION_RE.search(c["text"]):
        out.append("Construction : compagnon")
    if re.search(r"can be your commander", c["text"]):
        out.append("Construction : commandant hors créature légendaire")
    if c["name"] in GAME_RULES:
        out.append("Jeu : " + GAME_RULES[c["name"]])
    return out


def warnings(cmds: Sequence[Carte], entries: Sequence[tuple[int, Carte]]) -> list[tuple[str, str]]:
    """[(carte, raison)] pour un deck [(quantité, carte)] et ses commandants (liste, vide si inconnus) : non légale
    en Commander, hors identité sans règle qui l'autorise, trop d'exemplaires. Avertissement seulement."""
    rule = deck_rule(cmds)
    ident = identity(cmds) if cmds else None
    qty: dict[str, int] = {}
    for q, c in entries:
        qty[c["name"]] = qty.get(c["name"], 0) + q
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    for _q, c in entries:
        if c["name"] in seen or c.get("custom"):
            continue
        seen.add(c["name"])
        if not c.get("legal", True):
            out.append((c["name"], "non légale en Commander"))
        if qty[c["name"]] > max_copies(c, cmds):
            out.append((c["name"], f"{qty[c['name']]} exemplaires"))
        if ident is None or set(c["identity"]) <= ident:
            continue
        if is_land(c):
            ok = rule and (rule["terrains"] or (rule["basiques"] and "Basic" in _types(c)))
        else:
            ok = rule and (rule["autorise"] is None or rule["autorise"](c))
        if not ok:
            out.append((c["name"], "hors de l'identité du commandant"))
    return out
