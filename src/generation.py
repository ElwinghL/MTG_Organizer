"""generation.py — deck généré à partir de zéro : un commandant, une mécanique décrite en texte libre (français ou
anglais) et quelques cartes essentielles donnent une fiche (buts : tribal, mot-cle, style) et un cœur de cartes
choisies par synergie, complété jusqu'aux places des sorts par les ajouts de l'équilibrage ; la chaîne (manabase,
équilibrage) pose ensuite les terrains. Modèle pur : le contrôleur écrit la liste et la fiche après validation du
joueur.
"""

import argparse
import re
import unicodedata
from collections.abc import Callable, Iterable, Sequence
from typing import Any

import atelier as at
import equilibrage as eq
import manabase as mb
import styles

# but d'une fiche ({"sorte", "nom"} : fiche.py) ; carte de l'index partagé (scryfall_bulk.build_shared)
type But = dict[str, str]
type Carte = dict[str, Any]

# cœur proposé par synergie : mesuré sur Ayula, Karador et Goby (2026-12-28), 20 cartes donnent déjà plus de
# cartes du thème que les listes de l'utilisateur, et c'est la taille qui en partage le plus avec elles
TAILLE_COEUR = 20


def _tribal(t: str) -> But:
    return {"sorte": "tribal", "nom": t}


def _style(s: str) -> But:
    return {"sorte": "style", "nom": s}


def _mot_cle(k: str) -> But:
    return {"sorte": "mot-cle", "nom": k}


# mots français (et anglais hors des noms de l'index) -> but, ou None : pas un but ; clés lues sans casse, sans
# accents ni pluriel.
# Les noms anglais de l'index (types de créature, mots-clés, styles) sont reconnus sans figurer ici.
MOTS: dict[str, But | None] = {
    # types de créature (les plus joués en tribal)
    "ours": _tribal("Bear"),
    "elfe": _tribal("Elf"),
    "elves": _tribal("Elf"),
    "gobelin": _tribal("Goblin"),
    "zombie": _tribal("Zombie"),
    "vampire": _tribal("Vampire"),
    "dragon": _tribal("Dragon"),
    "ange": _tribal("Angel"),
    "demon": _tribal("Demon"),
    "diable": _tribal("Devil"),
    "chat": _tribal("Cat"),
    "chien": _tribal("Dog"),
    "loup": _tribal("Wolf"),
    "wolves": _tribal("Wolf"),
    "loup-garou": _tribal("Werewolf"),
    "loups-garou": _tribal("Werewolf"),
    "werewolves": _tribal("Werewolf"),
    "ondin": _tribal("Merfolk"),
    "sirene": _tribal("Merfolk"),
    "humain": _tribal("Human"),
    "soldat": _tribal("Soldier"),
    "chevalier": _tribal("Knight"),
    "guerrier": _tribal("Warrior"),
    "sorcier": _tribal("Wizard"),
    "clerc": _tribal("Cleric"),
    "voleur": _tribal("Rogue"),
    "pirate": _tribal("Pirate"),
    "ninja": _tribal("Ninja"),
    "samourai": _tribal("Samurai"),
    "moine": _tribal("Monk"),
    "chaman": _tribal("Shaman"),
    "druide": _tribal("Druid"),
    "esprit": _tribal("Spirit"),
    "elemental": _tribal("Elemental"),
    "dinosaure": _tribal("Dinosaur"),
    "hydre": _tribal("Hydra"),
    "serpent": _tribal("Snake"),
    "araignee": _tribal("Spider"),
    "insecte": _tribal("Insect"),
    "rat": _tribal("Rat"),
    "souris": _tribal("Mouse"),
    "lapin": _tribal("Rabbit"),
    "ecureuil": _tribal("Squirrel"),
    "oiseau": _tribal("Bird"),
    "faucon": _tribal("Bird"),
    "renard": _tribal("Fox"),
    "grenouille": _tribal("Frog"),
    "lezard": _tribal("Lizard"),
    "poisson": _tribal("Fish"),
    "pieuvre": _tribal("Octopus"),
    "kraken": _tribal("Kraken"),
    "geant": _tribal("Giant"),
    "nain": _tribal("Dwarf"),
    "golem": _tribal("Golem"),
    "squelette": _tribal("Skeleton"),
    "fantome": _tribal("Spirit"),
    "horreur": _tribal("Horror"),
    "eldrazi": _tribal("Eldrazi"),
    "slivoide": _tribal("Sliver"),
    "fee": _tribal("Faerie"),
    "champignon": _tribal("Fungus"),
    "saprobionte": _tribal("Saproling"),
    "arbre": _tribal("Treefolk"),
    "sylvin": _tribal("Treefolk"),
    "chevre": _tribal("Goat"),
    "assassin": _tribal("Assassin"),
    "artificier": _tribal("Artificer"),
    "sphinx": _tribal("Sphinx"),
    # styles
    "jeton": _style("tokens"),
    "blink": _style("blink"),
    "clignotement": _style("blink"),
    "exil puis retour": _style("blink"),
    "etb": _style("etb"),
    "effet d entree": _style("etb"),
    "entrer": _style("etb"),
    "entree": _style("etb"),
    "duplication d effet d entree": _style("etb"),
    "atterrissage": _style("landfall"),
    "gain de vie": _style("lifegain"),
    "gagner de la vie": _style("lifegain"),
    "perte de vie": _style("lifeloss"),
    "perdre de la vie": _style("lifeloss"),
    "sacrifice": _style("aristocrats"),
    "sacrifier": _style("aristocrats"),
    "aristocrate": _style("aristocrats"),
    "reanimation": _style("reanimator"),
    "reanimer": _style("reanimator"),
    "cimetiere": _style("graveyard-cast"),
    "meule": _style("mill"),
    "marqueur +1/+1": _style("counters"),
    "marqueurs +1/+1": _style("counters"),
    "marqueur -1/-1": _style("minus-counters"),
    "marqueurs -1/-1": _style("minus-counters"),
    "proliferation": _style("proliferate"),
    "artefact": _style("artifacts"),
    "enchantement": _style("enchantress"),
    "aura": _style("auras"),
    "equipement": _style("equipment"),
    "tour supplementaire": _style("extra-turns"),
    "combat supplementaire": _style("extra-combats"),
    "copie de sort": _style("spell-copy"),
    "copier les sorts": _style("spell-copy"),
    "defausse": _style("discard"),
    "brulure": _style("burn"),
    "drain": _style("drain"),
    "tresor": _style("treasures"),
    "nourriture": _style("food"),
    "indice": _style("clues"),
    "infection": _style("infect"),
    "poison": _style("infect"),
    "planeswalker": _style("superfriends"),
    "saga": _style("sagas"),
    "vehicule": _style("vehicles"),
    "contresort": _style("counterspells"),
    "provocation": _style("goad"),
    "face cachee": _style("face-down"),
    "grosse creature": _style("big-creatures"),
    "terrain": _style("lands"),
    "energie": _style("energy"),
    "mutation": _style("mutate"),
    "monarque": _style("monarch"),
    "devotion": _style("devotion"),
    "legendaire": _style("legends"),
    "recyclage": _style("cycling"),
    "folie": _style("madness"),
    "donjon": _style("dungeons"),
    "aventure": _style("adventures"),
    "vol": _style("flying"),
    "sort de l adversaire": _style("theft"),
    "vote": _style("votes"),
    "jet de de": _style("dice"),
    "pile ou face": _style("coin-flip"),
    "clone": _style("clones"),
    # libellés de styles qui sont aussi des mots courants : « Dés » (l'article des), « Fort » (l'adjectif)
    "des": None,
    "fort": None,
    # types de carte (--mot-cle les accepte, comme equilibrage.CARD_TYPES)
    "ephemere": _mot_cle("instant"),
    "rituel": _mot_cle("sorcery"),
    # mots-clés (capacités de combat)
    "pietinement": _mot_cle("Trample"),
    "celerite": _mot_cle("Haste"),
    "initiative": _mot_cle("First strike"),
    "double initiative": _mot_cle("Double strike"),
    "contact mortel": _mot_cle("Deathtouch"),
    "lien de vie": _mot_cle("Lifelink"),
    "vigilance": _mot_cle("Vigilance"),
    "defenseur": _mot_cle("Defender"),
    "portee": _mot_cle("Reach"),
    "menace": _mot_cle("Menace"),
    "linceul": _mot_cle("Hexproof"),
    "indestructible": _mot_cle("Indestructible"),
    "protection": _mot_cle("Protection"),
    "regard": _mot_cle("Scry"),
    "exploration": _mot_cle("Explore"),
    "enquete": _mot_cle("Investigate"),
    "convocation": _mot_cle("Convoke"),
}

_MOT_RE = re.compile(r"[a-z0-9+/-]+")


def _cle(texte: str) -> tuple[str, ...]:
    """Mots sans casse ni accents, pluriel en -s ou -x retiré (à partir de 5 lettres : « ours » reste « ours »)."""
    t = unicodedata.normalize("NFKD", texte.lower())
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return tuple(w[:-1] if len(w) >= 5 and w[-1] in "sx" else w for w in _MOT_RE.findall(t))


def _table(
    ctypes: Iterable[str], keywords: Iterable[str], types_fr: dict[str, str] | None = None
) -> dict[tuple[str, ...], But]:
    """{mots : but} : les types français de l'index d'abord, puis ses noms anglais, MOTS ensuite (il l'emporte sur
    un même mot)."""
    t: dict[tuple[str, ...], But | None] = {_cle(fr): _tribal(en) for fr, en in (types_fr or {}).items()}
    for k in keywords:
        t[_cle(k)] = _mot_cle(k)
    for c in ctypes:
        t[_cle(c)] = _tribal(c)
    for n, (label, *_r) in styles.STYLES.items():
        t[_cle(n.replace("-", " "))] = _style(n)
        t[_cle(label.split(" (")[0])] = _style(n)
    for mots, but in MOTS.items():
        t[_cle(mots)] = but
    return {k: b for k, b in t.items() if k and b is not None}


def mots_du_texte(
    texte: str, ctypes: Iterable[str], keywords: Iterable[str], types_fr: dict[str, str] | None = None
) -> list[But]:
    """Buts proposés pour la mécanique décrite (dans l'ordre du texte, sans doublon) : expressions les plus longues
    d'abord ; un mot inconnu est ignoré, le joueur ajoute ce qui manque. ctypes : types de créature de l'index ;
    keywords : mots-clés officiels (champ « kw » de l'oracle) ; types_fr : {type français : anglais}
    (mtgjson.types_fr)."""
    table = _table(ctypes, keywords, types_fr)
    long_max = max(map(len, table))
    mots, i = _cle(texte), 0
    out: list[But] = []
    while i < len(mots):
        for n in range(min(long_max, len(mots) - i), 0, -1):
            but = table.get(mots[i : i + n])
            if but is not None:
                if but not in out:
                    out.append(but)
                i += n
                break
        else:
            i += 1
    return out


def cartes_essentielles(noms: Iterable[str], find: Callable[[str], Carte | None], identity: set[str]) -> list[Carte]:
    """Cartes de l'index pour les noms donnés, sans doublon ; ValueError (raison) pour un nom introuvable, une carte
    non légale en Commander ou hors de l'identité du commandant."""
    out: list[Carte] = []
    for nom in noms:
        c = find(nom)
        if c is None:
            raise ValueError(f"carte introuvable dans l'index : {nom}")
        if not c.get("legal"):
            raise ValueError(f"{c['name']} n'est pas légale en Commander")
        if not set(c["identity"]) <= identity:
            raise ValueError(f"{c['name']} est hors de l'identité du commandant")
        if c not in out:
            out.append(c)
    return out


def coeur(
    ctx: object,
    essentielles: Iterable[Carte],
    n: int,
    find: Callable[[str], Carte | None],
    synergie: Callable[[Any, list[tuple[int, Carte | None]]], list[Carte]] = at.synergie,
) -> list[Carte]:
    """Les n cartes proposées en plus des essentielles : la meilleure suggestion par synergie (atelier.synergie,
    sans terrain) rejoint la liste, puis la synergie est recalculée, comme l'ajout de cartes de l'atelier. Moins de
    n cartes si la synergie n'en propose plus."""
    cartes: list[tuple[int, Carte | None]] = [(1, c) for c in essentielles]
    out: list[Carte] = []
    while len(out) < n:
        sugg = synergie(ctx, cartes)
        if not sugg:
            break
        c = find(sugg[0]["name"])
        if c is None:  # suggestion tirée de l'index : absente, c'est une erreur du code, pas du deck
            raise RuntimeError(f"suggestion absente de l'index : {sugg[0]['name']}")
        cartes.append((1, c))
        out.append(c)
    return out


def complement(
    cartes: Sequence[Carte],
    cmds: Sequence[Carte],
    oracle: dict[str, Carte],
    alias: dict[str, str],
    opts: argparse.Namespace,
    prefs: dict[str, Any],
    stem: str,
    taille: int = 99,
) -> list[Carte]:
    """Sorts qui complètent cartes (essentielles et cœur) jusqu'à taille moins les terrains conseillés : les ajouts
    de l'équilibrage (synergie, puis catégories à combler), sans dépasser le maximum d'une catégorie (bilan de
    l'équilibrage) ; moins de places remplies si les ajouts ne suffisent pas. Sans complément, la manabase
    comblerait la liste courte avec des terrains (79 pour Karador : la synergie landfall lève son plafond).
    opts : options de l'équilibrage."""
    entries = mb.parse_lines("\n".join(lignes(cartes)))
    places = taille - mb.list_needs(entries, cmds, oracle, alias, taille)["terrains"] - len(cartes)
    b, ajouts, *_ = eq.analyse(entries, cmds, oracle, alias, opts, taille, prefs, stem)
    # un ajout qui ferait passer une catégorie au-dessus de son maximum est sauté : pris dans l'ordre (synergie
    # d'abord), les ajouts donnaient 15 à 18 cartes de ramp et de pioche pour 10 à 12
    reste = {k: v["max"] - v["n"] for k, v in b.items() if v["max"] is not None}
    out: list[Carte] = []
    for a in ajouts:
        if len(out) >= places:
            break
        if any(reste.get(k, 1) <= 0 for k in a["cats"]):
            continue
        for k in a["cats"]:
            if k in reste:
                reste[k] -= 1
        c = mb.find_card(oracle, alias, a["name"])
        if c is None:  # ajout tiré de l'index : absent, c'est une erreur du code, pas du deck
            raise RuntimeError(f"ajout absent de l'index : {a['name']}")
        out.append(c)
    return out


def lignes(cartes: Iterable[Carte]) -> list[str]:
    """Lignes de la liste du deck (une carte par ligne, au format de l'ajout de cartes de l'atelier)."""
    out: list[str] = []
    for c in cartes:
        out = at.changer_quantite(out, c["name"], 1)
    return out
