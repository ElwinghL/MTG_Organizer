"""manabase.py — optimise la mana base d'un deck Commander, et rien d'autre.

Données Scryfall (scryfall_bulk.py, téléchargées dans scryfall_data/) -> analyse + optimisation
-> rapports/<deck>.manabase.txt et rapports/<deck>.manabase_proposee.txt. Équilibrage,
homogénéisation des impressions et vault : entrée chaine (controleurs/deck.py), qui enchaîne
toutes les étapes.

Utilisation :
    lanceur.py manabase deck.txt
    lanceur.py manabase deck.txt --commander "Atraxa, Praetors' Voice" --gate --style landfall

Familles de terrains qui ne marchent qu'avec leurs semblables (cumulables) :
    --gate  --cave  --lair  --desert  --planet  --town
  Sans option, ces terrains ne sont jamais proposés. Avec l'option (ou si le
  deck les favorise déjà : cartes qui les citent / terrains déjà présents),
  l'algo en MAXIMISE le nombre (bonus d'optimisation), y compris les terrains
  mono-couleur de la famille, et lève les restrictions qui les bloquaient.

Synergies détectées automatiquement dans le texte du deck (désactivables avec
--no-auto, forçables avec --style, anciennes options --landfall, --perte-vie, --gain-vie encore lues) :
    --style landfall   beaucoup de landfall            -> fetchlands, karoos favorisés
    --style lifeloss   déclencheurs « perd des PV »    -> terrains qui font perdre des PV
                  (shocks, pain, fetchs...) favorisés. Sans cette synergie, ces terrains restent
                  autorisés (même à 3+ couleurs) mais subissent un malus (sauf les shocks :
                  perte de PV optionnelle)
    --style lifegain   déclencheurs « gagne des PV »   -> terrains qui font gagner des PV

Autres options :
    --commander NOM   fixe l'identité couleur (sinon : union des cartes du deck)
    --taille N        taille cible du deck sans le commandant (défaut 99, ou la taille
                      du fichier à partir de 150 cartes). Tout est proportionnel à
                      cette taille : terrains conseillés, sources par couleur, seuils ; des
                      terrains sont ajoutés s'il manque des cartes, au plus jusqu'à
                      « conseillés + 3 » (plafond levé avec la synergie landfall)
    --tribal TYPE     autorise les terrains liés à un type de créature (répétable)
    --no-tribal       force la NON-tribalisation : aucun terrain lié à un type de
                      créature n'est gardé ni proposé (prime sur --tribal)
    --mot-cle "M1>M2" types / mots-clés non tribaux (instant, sorcery, prepared...) : les
                      terrains dont le texte en cite un sont autorisés (même mono-couleur,
                      même à mana restreint) et favorisés, le premier mot plus que les
                      suivants (répétable)
    --allow-game-changers    autorise les Game Changers
    --libre           ne verrouille aucun terrain sauf les basiques, Temple of the False God
                      et Reliquary Tower : tous les autres peuvent être remplacés
    --sans-basiques   aucun terrain de base ; exclut aussi les terrains qui cherchent des
                      basiques (Evolving Wilds...) ; favorise duals/triomes/shocks cherchables
                      par type. Automatique si le ramp du deck cherche par type
    --avec-basiques   empêche ce mode sans basiques automatique
    --sans-degats     exclut les terrains qui infligent des dégâts ou font perdre de la vie
                      (painlands, Horizon lands, Ancient Tomb, City of Brass...) ; les
                      shocklands ne sont pas touchés
    --bilands-engages [PRIX]  exclut (et retire du deck) les bi-lands qui entrent non engagés
                      et coûtent au moins PRIX $ (défaut 10) ; remplacés par des versions
                      engagées ou moins chères
    --biland NOM...   impose ces terrains : toujours dans le deck, même avec --bilands-engages
    --sans-dependance-types  exclut les terrains dépendant des types de base
    --sims N          parties simulées (défaut 5000, 0 = aucune)
    --iterations N    itérations du recuit simulé par essai (défaut 10000)
    --restarts N      essais indépendants, en parallèle sur les processeurs (défaut 8)
    --seed N          graine aléatoire
    --bonus-multi X   bonus par couleur supplémentaire d'un terrain (défaut 0.100)
    --refresh         retélécharge le bulk Scryfall
    --interactif      écran des terrains : retraits / ajouts à cocher (ajouté par le lanceur) ;
                      sans lui, les changements proposés sont appliqués d'office
    --nom FICHIER     nom du deck quand l'entrée est une liste intermédiaire (chaîne,
                      relance après équilibrage)

Fichiers (à la racine du projet, le parent de src/) : les rapports et la liste proposée
vont dans rapports/ ; les données Scryfall dans scryfall_data/.
Terrains bannis pour tous les decks : liste « terrains_bannis » (noms) de
config/choix_cartes.json ; jamais proposés, retirés du deck s'ils y sont.

Bibliothèque standard uniquement. Les tableaux Karsten et la formule du nombre de
terrains sont des repères approchés pour du Commander à 99 cartes.
"""

import argparse
import hashlib
import json
import math
import re
import statistics
import time
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from collections.abc import Set as AbstractSet
from pathlib import Path
from typing import Any, NamedTuple

import manabase_optim as mo
import regles_speciales as rs
import styles
from erreurs import EntreeInvalideError
from ordre import Ordre
from scryfall_bulk import LINE_RE
from styles import LANDFALL_RE, LIFEGAIN_RE, LIFELOSS_RE
from synergie import CREATURE_TYPES, cited_creature_types, creature_words, profile, relevance
from synergie import strip_reminder as _strip_reminder

type Carte = dict[str, Any]
# carte de l'index par nom Scryfall en minuscules, et nom de decklist -> nom de l'index
type Index = Mapping[str, Carte]
type Alias = Mapping[str, str]
# ligne de decklist lue par parse_lines : raw, qty, name (None hors deck), bloc, side
type Entree = dict[str, Any]
# (carte, exemplaires) : sorts, cailloux, cartes doubles face terrain
type Paire = tuple[Carte, int]
# terrains du deck par nom en minuscules : (carte, exemplaires)
type Terrains = Mapping[str, tuple[Carte, int]]
# contexte des exclusions (run) : cmds, families, avail_types, spells, tribal, no_tribal, scale
type Contexte = Mapping[str, Any]
# ce que mana_needs lit de la courbe : terrains, ideal, pip_total, needs, avg_mv, n_ramp
type Besoins = dict[str, Any]

# ---------------------------------------------------------------------------
# Paramètres modifiables
# ---------------------------------------------------------------------------
COLORS = "WUBRG"
COLOR_NAMES = {"W": "Blanc", "U": "Bleu", "B": "Noir", "R": "Rouge", "G": "Vert"}
BASIC_FOR_COLOR = {"W": "Plains", "U": "Island", "B": "Swamp", "R": "Mountain", "G": "Forest"}
BASIC_NAMES = {"plains": "W", "island": "U", "swamp": "B", "mountain": "R", "forest": "G", "wastes": "C"}
BASIC_TYPE_COLOR = {"Plains": "W", "Island": "U", "Swamp": "B", "Mountain": "R", "Forest": "G"}

KARSTEN_SINGLE = [19, 18, 16, 15, 13, 12, 11]
KARSTEN_DOUBLE = [30, 28, 26, 23, 21, 19, 17]
KARSTEN_TRIPLE = [36, 33, 31, 28, 26, 24, 22]
TOP_N_NEEDS = 3
RATIO_LOW = 0.85
RATIO_HIGH = 1.25
MAX_TAPPED_OK = 8

# Bonus d'énergie (l'énergie = probabilité de jouer les sorts à la courbe ∈ [0,1]) :
MULTI_BONUS = 0.100  # par couleur supplémentaire d'un terrain
FAMILY_BONUS = 0.400  # par terrain d'une famille active (Gate, Cave...)
MULTI_5C_BONUS = 0.150  # par couleur utile au-delà de la 1re, terrain multicolore à 4-5 couleurs
MULTI_5C_BASEFREE = 2.0  # multiplicateur max quand aucun sort ne cherche de basiques
FORCE_BILANDS: set[str] = set()  # --biland NOM... : terrains imposés, exemptés de --bilands-engages
BANNED_LANDS: set[str] = set()  # « terrains_bannis » de config/choix_cartes.json : jamais gardés ni proposés
# --bilands-engages : seuil de prix (USD) au-dessus duquel un bi-land qui entre non engagé est exclu
BI_ENGAGES: list[float | None] = [None]
NO_PAIN = [False]  # --sans-degats : exclut les terrains qui infligent des dégâts / font perdre de la vie
NO_BASICS = [False]  # mode sans terrains de base (ramp par type : Farseek, Nature's Lore...)
TYPED_TARGETS: list[set[str]] = [set()]  # types de base cherchés PAR TYPE (« Forest card ») par les sorts du deck
TYPED_SEARCHERS = [0]  # nb de sorts qui cherchent par type (et non « basic land »)
TYPED_REACH: list[dict[str, set[str]]] = [
    {}
]  # type de base -> couleurs des terrains du deck qui le portent (cibles des fetchs typées)
TYPED_LAND_BONUS = 0.100  # par type de base porté par un terrain (duals, triomes, shocks...)
BASIC_SEARCHERS = [0]  # nb de sorts du deck qui cherchent des terrains de base
COLORLESS_5C_MALUS = 0.500  # terrain incolore dans un deck à 5 couleurs
THRIVING_MALUS = 0.200  # léger malus des terrains Thriving (une seule couleur au choix)
KEYWORD_BONUS = 0.400  # par terrain citant un mot-clé donné avec --mot-cle
LANDFALL_BONUS = 0.250  # par fetchland (moitié pour un karoo / terrain à rebond)
LIFELOSS_BONUS = 0.200  # par terrain qui fait perdre des PV
LIFELOSS_MALUS = 0.100  # par terrain qui fait perdre des PV si la synergie n'est pas active
LIFELOSS_MALUS_3C = 0.200  # idem pour un terrain à dégâts à 3 couleurs ou plus
LIFEGAIN_BONUS = 0.150  # par terrain qui fait gagner des PV

# Règles de mana base (repères qui suivent la taille du deck : DeckScale)
# garde-fou : baisse des sorts jouables à leur courbe (fraction) en deçà de laquelle un échange reste du bruit de
# simulation (décision de l'utilisateur)
GUARD_NOISE = 0.02
# Fiabilité d'une source obtenue par fetch (le terrain cherché doit rester dans le
# deck) : typé (Polluted Delta...) ; « basic land » (Evolving Wilds...) ; coût en mana.
FETCH_TYPED_FACTOR = 0.9
FETCH_BASIC_FACTOR = 0.6
FETCH_SLOW_FACTOR = 0.7
BASIC_RAMP_STEP = 0.02
BASIC_RAMP_CAP = 0.25
MAX_COLORS_HURTING = 2  # terrain qui fait mal : malus plus fort à 3 couleurs ou plus
MIN_ENERGY_GENERATORS = 1
# [[Cartes/Rainbow Vale]] ; [[Cartes/Undiscovered Paradise]] : interdits par nom (changent de contrôleur / reviennent en main)
EXCLUDED_LAND_NAMES = {"rainbow vale", "undiscovered paradise"}  # interdits par nom


def leaves_board_for_nothing(c: Carte, text: str) -> bool:
    """Terrain qui QUITTE le champ de bataille de force (rebond sur soi-même à l'entretien,
    sacrifice automatique, compteurs d'épuisement / vanishing / cumulative upkeep) sans rien
    créer ni aller chercher de terrain. Ne sont PAS concernés : les fetchs (search your
    library), les créateurs de jetons, les taxes d'arrivée (« sacrifice it unless you pay /
    return / tap ») et les sacrifices OPTIONNELS en coût d'une capacité (Horizon Canopy...)."""
    t = text.replace(c["name"], "~").replace(c["name"].split(",")[0], "~")
    t = re.sub(r"\bthis land\b|\bthis permanent\b", "~", t, flags=re.IGNORECASE)
    if re.search(r"search your library|\bcreate\b", t, re.IGNORECASE):
        return False
    if re.search(r"\bvanishing\b|\bcumulative upkeep\b|\bsacrifice it unless you pay its upkeep", t, re.IGNORECASE):
        return True
    if re.search(r"\bno [a-z]+ counters on ~[^.]*sacrifice (?:it|~)", t, re.IGNORECASE):  # épuisement
        return True
    for line in t.split("\n"):
        eff = line.split(":", 1)[1] if ":" in line else line  # le coût d'une capacité est un choix
        if re.search(r"return ~ to (?:its owner's|your) hand", eff, re.IGNORECASE):  # Undiscovered Paradise
            return True
        if re.search(r"beginning of [^.]*?,\s*(?:if [^,]*,\s*)?sacrifice ~", line, re.IGNORECASE):  # Thran Quarry
            return True
    return False


# Fixing pur malgré un effet annexe (Path of Ancestry : toutes les couleurs de l'identité + scry)
# [[Cartes/Path of Ancestry]] : fixing pur malgré le scry
PURE_FIXING_EXCEPTIONS = {"path of ancestry"}
# [[Cartes/Temple of the False God]] ; [[Cartes/Reliquary Tower]] : seuls terrains gardés avec --libre
LIBRE_KEEP = {"temple of the false god", "reliquary tower"}
# [[Cartes/The World Tree]] ; [[Cartes/Temple of the False God]] ; [[Cartes/Bojuka Bog]] : toujours autorisés
ALWAYS_ALLOWED_LANDS = {"world tree", "the world tree", "temple of the false god", "bojuka bog"}
# [[Cartes/Urborg, Tomb of Yawgmoth]] ; [[Cartes/Bojuka Bog]] : imposés dans tout deck avec du noir
FORCED_B_LANDS = ["urborg, tomb of yawgmoth", "bojuka bog"]  # tout deck avec du noir
MAZE_MIN_GATES = 10  # Gates de noms différents pour que Maze's End gagne
# [[Cartes/Yavimaya, Cradle of Growth]] : imposé dans tout deck avec du vert
FORCED_G_LANDS = ["yavimaya, cradle of growth"]  # tout deck avec du vert

# Terrains rattachés explicitement à une famille (en plus de la détection par texte)
# [[Cartes/Maze's End]] : famille Gate sans le type Gate
FAMILY_BY_NAME = {"maze's end": "gate"}

# Familles de terrains à synergie
FAMILIES = {
    "gate": {"sub": r"\bGate\b", "ref": r"\bGates?\b"},
    "cave": {"sub": r"\bCave\b", "ref": r"\bCaves?\b"},
    "lair": {"sub": r"\bLair\b", "ref": r"\bLairs?\b"},
    "desert": {"sub": r"\bDesert\b", "ref": r"\bDeserts?\b"},
    "planet": {"sub": r"\bPlanet\b", "ref": r"\bPlanets?\b"},
    "town": {"sub": r"\bTown\b", "ref": r"\bTowns?\b"},
}
# motifs des synergies landfall / perte de vie / gain de vie : définis dans styles.py (styles du même nom)

CARD_TYPE_WORDS = {
    "Artifact",
    "Creature",
    "Instant",
    "Sorcery",
    "Enchantment",
    "Planeswalker",
    "Land",
    "Legendary",
    "Historic",
    "Saga",
    "Aura",
    "Equipment",
    "Vehicle",
    "Battle",
    "Multicolored",
    "Colorless",
    "Noncreature",
    "Spell",
    "Permanent",
    "Nonland",
    "Colored",
}
TYPE_WORDS = (
    "artifact",
    "creature",
    "instant",
    "sorcery",
    "enchantment",
    "planeswalker",
    "legendary",
    "historic",
    "multicolored",
    "colorless",
    "noncreature",
)

# ---------------------------------------------------------------------------
# Affichage
# ---------------------------------------------------------------------------
IDENTITY: set[str] = set()


def options_hash(options: object) -> str:
    """Empreinte des options d'un lancement : mêmes options (dans n'importe quel ordre) = même empreinte."""
    return hashlib.sha1(
        json.dumps(options, sort_keys=True, ensure_ascii=False).encode("utf-8"), usedforsecurity=False
    ).hexdigest()


# ---------------------------------------------------------------------------
# Deck
# ---------------------------------------------------------------------------


def parse_lines(text: str) -> list[Entree]:
    """Entrées d'une decklist (texte déjà lu par le contrôleur)."""
    entries: list[Entree] = []
    side = False  # après SIDEBOARD: / MAYBEBOARD: : lignes gardées, hors du deck
    bloc, vide = 0, False  # bloc : groupe de lignes séparé par des lignes vides (commander_in_list)
    for raw in text.splitlines():
        if not raw.strip():
            vide = True
            continue
        if vide and entries:
            bloc += 1
        vide = False
        side = side or raw.strip().rstrip(":").lower() in ("sideboard", "maybeboard")
        m = None if side else LINE_RE.match(raw)
        if m:
            entries.append({"raw": raw, "qty": int(m["qty"]), "name": m["name"].strip(), "bloc": bloc})
        else:
            entries.append({"raw": raw, "qty": 0, "name": None, "side": side, "bloc": bloc})
    return entries


def can_command(c: Carte) -> bool:
    """Carte qui peut être commandant : créature légendaire, ou texte « can be your commander »."""
    return ("Legendary" in c["type"] and "Creature" in c["type"]) or "can be your commander" in c["text"]


def find_commanders(cards: Index, alias: Alias, text: str) -> list[Carte]:
    """--commander « A », ou « A ; B » pour des partenaires (décision de l'utilisateur) -> [cartes]. EntreeInvalideError si
    un nom est introuvable, s'il y en a plus de deux, ou si le couple n'est pas permis (pas de repli sur un seul)."""
    names = [n.strip() for n in text.split(";")]
    if len(names) > 2 or not all(names):
        raise EntreeInvalideError(f"--commander : un nom, ou deux séparés par « ; », pas « {text} »")
    cmds: list[Carte] = []
    for n in names:
        c = find_card(cards, alias, n)
        if c is None:
            raise EntreeInvalideError(f"Commandant introuvable : {n}")
        cmds.append(c)
    why = rs.pair_problem(*cmds) if len(cmds) == 2 else None
    if why:
        raise EntreeInvalideError(why)
    return cmds


def commander_in_list(entries: Sequence[Entree], cards: Index, alias: Alias) -> str | None:
    """--commander écrit dans la liste (« A » ou « A ; B »), ou None : dernier bloc (après une ligne vide) d'une
    carte qui peut être commandant, ou de deux partenaires permis, à un exemplaire chacune. Place des commandants
    dans les exports, même après SIDEBOARD: (ils y sont alors hors du deck). Une liste d'un seul bloc n'en a pas."""
    if not entries or entries[-1]["bloc"] == 0:
        return None
    last = [e for e in entries if e["bloc"] == entries[-1]["bloc"]]
    ms = [m for e in last if (m := LINE_RE.match(e["raw"])) and int(m["qty"]) == 1] if len(last) <= 2 else []
    if len(ms) != len(last):
        return None
    cs = [c for m in ms if (c := find_card(cards, alias, m["name"].strip())) is not None]
    # un Background n'est pas une créature : seul le second d'un couple peut l'être
    if len(cs) != len(ms) or not can_command(cs[0]) or not (can_command(cs[-1]) or len(cs) == 2):
        return None
    if len(cs) == 2 and rs.pair_problem(*cs):
        return None
    return " ; ".join(c["name"] for c in cs)


def set_qty(raw: str, qty: int) -> str:
    """Remplace la quantité en tête de ligne, en gardant le format « 2x » s'il y est."""
    return re.sub(r"^\s*\d+(x?)", lambda m: f"{qty}{m.group(1)}", raw, count=1)


def build_proposed_lines(
    entries: Iterable[Entree],
    resolve: Callable[[str], str | None],
    to_cut: Mapping[str, int],
    add_total: Mapping[str, int],
) -> list[str]:
    """Lignes de la liste proposée : retraits appliqués, ajouts fusionnés.

    entries : sortie de parse_lines ; resolve(nom) -> nom Scryfall en minuscules (ou None) ;
    to_cut : {nom Scryfall minuscule: exemplaires à retirer} ; add_total : {nom Scryfall: nombre}.
    Une carte ajoutée déjà présente dans le deck principal voit la quantité de sa première
    ligne augmenter (set et numéro conservés) ; sinon elle va sur une nouvelle ligne avant le
    sideboard, jamais dedans."""
    reste = Counter(to_cut)
    lines: list[str] = []
    kept: dict[str, list[int]] = {}  # nom -> [index de la ligne, quantité]
    side_at = None
    for e in entries:
        if e["name"] is None:
            if e.get("side") and side_at is None:
                side_at = len(lines)
            lines.append(e["raw"])
            continue
        k = resolve(e["name"])
        qty = e["qty"]
        if k and reste[k] > 0:
            cut_n = min(reste[k], qty)
            reste[k] -= cut_n
            qty -= cut_n
            if not qty:
                continue
        if k and k not in kept:
            kept[k] = [len(lines), qty]
        lines.append(e["raw"] if qty == e["qty"] else set_qty(e["raw"], qty))
    added: list[str] = []
    for nm, n in add_total.items():
        k = nm.lower()
        if k in kept:
            kept[k][1] += n
            lines[kept[k][0]] = set_qty(lines[kept[k][0]], kept[k][1])
        else:
            added.append(f"{n} {nm.replace(' // ', ' / ')}")
    side_at = len(lines) if side_at is None else side_at
    lines[side_at:side_at] = added
    return lines


def find_card(cards: Index, alias: Alias, name: str) -> Carte | None:
    """Carte de l'index pour un nom de decklist (minuscules, alias, face avant d'une carte double) ; None si absente."""
    for n in (name, name.replace(" / ", " // "), name.split(" / ", maxsplit=1)[0], name.split(" // ", maxsplit=1)[0]):
        k = n.lower()
        if k in cards:
            return cards[k]
        if k in alias and alias[k] in cards:
            return cards[alias[k]]
    return None


# ---------------------------------------------------------------------------
# Analyse d'une carte
# ---------------------------------------------------------------------------


def is_land(c: Carte) -> bool:
    """Vrai si le type de la carte contient Land."""
    return "Land" in c["type"]


def is_basic(c: Carte) -> bool:
    """Vrai pour un terrain de base, enneigé compris."""
    return c["name"].lower() in BASIC_NAMES or c["name"].lower().startswith("snow-covered ")


def basic_color(c: Carte) -> str | None:
    """Couleur produite par un terrain de base (W, U, B, R, G), None pour Wastes ou un autre terrain."""
    return BASIC_NAMES.get(c["name"].lower().replace("snow-covered ", ""))


def is_snow(c: Carte) -> bool:
    """Vrai pour une carte de type Snow."""
    return bool(re.search(r"\bSnow\b", c["type"]))


def pips(cost: str | None) -> dict[str, float]:
    """{couleur : symboles} d'un coût de mana ; un symbole hybride compte pour une fraction dans chacune de ses couleurs."""
    res = dict.fromkeys(COLORS, 0.0)
    for tok in re.findall(r"\{([^}]+)\}", cost or ""):
        if tok in COLORS:
            res[tok] += 1
        elif "/" in tok:
            parts = tok.split("/")
            for p in parts:
                if p in COLORS:
                    res[p] += 1 / len(parts)
    return res


def hard_pips(cost: str | None, identity: Collection[str]) -> list[str]:
    """Symboles monocolores du coût dans l'identité (les hybrides, plus faciles à payer, n'y sont pas)."""
    return [tok for tok in re.findall(r"\{([^}]+)\}", cost or "") if tok in COLORS and tok in identity]


class DeckScale(NamedTuple):
    """Repères adaptés à la taille visée du deck (sans le commandant) ; ceux d'origine sont pour 99 cartes."""

    factor: float  # taille visée / 99 : repères Karsten et seuils
    min_basics_per_color: int
    family_colorless_max: int  # terrains incolores d'une famille active, au plus
    land_extra: int  # terrains ajoutés au plus : conseillés + land_extra (sauf landfall)
    auto_refs: int  # détection d'une famille : cartes (hors terrains) qui la citent
    auto_lands: int  # détection d'une famille : ses terrains déjà dans le deck
    min_landfall: int
    min_life_refs: int
    min_snow_cards: int
    min_restriction_cards: int


def deck_scale(size: int) -> DeckScale:
    """Repères (sources, terrains de base mini, plafonds, seuils de détection) pour une taille visée du deck
    (sans le commandant) ; deck_scale(99) : les valeurs d'origine."""
    f = max(0.2, size / 99)

    def sc(n: int) -> int:
        return max(1, round(n * f))

    # land_extra jamais sous 3 pour un petit deck : à 40 cartes, sc(3) donnait +1 et bridait les terrains d'un
    # deck complété (décision de l'utilisateur) ; grandit avec un deck de 400
    return DeckScale(f, sc(3), sc(3), max(3, sc(3)), sc(3), sc(4), sc(4), sc(3), sc(3), sc(3))


def karsten_need(p: float, cmc: float, factor: float) -> int:
    """Sources de Karsten pour p symboles à ce MV, à l'échelle du deck (factor : DeckScale.factor)."""
    n = max(1, math.ceil(p - 0.01))
    table = KARSTEN_SINGLE if n == 1 else KARSTEN_DOUBLE if n == 2 else KARSTEN_TRIPLE
    return math.ceil(table[min(max(round(cmc), 1), 7) - 1] * factor - 1e-9)


def tapped_status(c: Carte) -> str:
    """« tapped », « conditional » (engagé sauf si...) ou « untapped » d'après le texte de la carte."""
    status = "untapped"
    for s in re.split(r"(?<=[.\n])\s*", c["text"]):
        if re.search(r"enters?( the battlefield)? tapped", s, re.IGNORECASE):
            if re.search(r"unless|if you|as long as|you may|pay|reveal", s, re.IGNORECASE):
                status = "conditional" if status == "untapped" else status
            else:
                return "tapped"
    return status


def make_basic_card(col: str) -> Carte:
    """Carte de l'index pour le terrain de base de la couleur col (ajout de basiques aux propositions)."""
    # sous-type comme la vraie carte : une fetch typée (Flooded Strand) cherche le type Plains, pas le nom
    return {
        "name": BASIC_FOR_COLOR[col],
        "type": f"Basic Land — {BASIC_FOR_COLOR[col]}",
        "cost": "",
        "cmc": 0,
        "text": "",
        "produced": {col},
        "identity": {col},
        "legal": True,
        "gc": False,
        "mdfc_land": False,
    }


def is_vanilla_colorless(c: Carte) -> bool:
    """Vrai pour une carte dont tout le texte est « {T}: Add {C} »."""
    return bool(re.fullmatch(r"\{T\}: Add \{C\}\.?", c["text"].strip()))


def is_mana_rock(c: Carte) -> bool:
    """Vrai pour un caillou : artefact ou créature à 4 ou moins qui s'engage pour produire du mana."""
    if is_land(c) or not c["produced"]:
        return False
    return (
        ("Artifact" in c["type"] or "Creature" in c["type"])
        and "{T}" in c["text"]
        and "Add" in c["text"]
        and c["cmc"] <= 4
    )


MEDALLION_RE = re.compile(r"spells you cast that are ([a-z]+) cost \{1\} less", re.IGNORECASE)
_COLOR_WORD = {"white": "W", "blue": "U", "black": "B", "red": "R", "green": "G"}


# [[Cartes/Leyline of the Guildpact]] : rend tous les terrains non basiques de toutes les couleurs
def is_leyline_guildpact(c: Carte) -> bool:
    """Vrai pour Leyline of the Guildpact (tous les terrains non basiques de toutes les couleurs)."""
    return c["name"].lower() == "leyline of the guildpact"


def medallion_color(c: Carte) -> str | None:
    """Couleur d'un médaillon (réducteur de coût de sorts d'une couleur), sinon None."""
    if is_land(c) or "Artifact" not in c["type"]:
        return None
    m = MEDALLION_RE.search(c["text"])
    return _COLOR_WORD.get(m.group(1).lower()) if m else None


def is_cheap_ramp_or_draw(c: Carte) -> bool:
    """Vrai pour un sort à 3 ou moins qui accélère (caillou, médaillon, terrain cherché ou posé) ou pioche."""
    if is_land(c) or c["cmc"] > 3:
        return False
    if is_mana_rock(c) or medallion_color(c):
        return True
    t = c["text"]
    if re.search(r"search your library for[^.]*\bland\b", t, re.IGNORECASE) and re.search(r"battlefield|hand", t):
        return True
    if re.search(r"put[^.]*land card[^.]*onto the battlefield", t, re.IGNORECASE):
        return True
    return bool(re.search(r"draw (a|two|three|\d+) cards?", t, re.IGNORECASE))


# --- fetchlands -------------------------------------------------------------


def fetch_spec(c: Carte) -> dict[str, Any] | None:
    """Terrain qui se sacrifie pour chercher un terrain : renvoie
    {"colors", "typed", "types", "basic", "tapped", "slow"} ou None ("basic" : ne cherche que des basiques ; "types" :
    types de base cités, la cible doit en avoir un si "typed"). Les couleurs = types de base cités
    (ou toute l'identité pour « basic land card » / « land card »)."""
    if not is_land(c) or is_basic(c):
        return None
    for line in _strip_reminder(c["text"]).splitlines():
        if ":" not in line:
            continue
        cost, effect = line.split(":", 1)
        if "Sacrifice" not in cost or "Search your library for" not in effect:
            continue
        head = effect.split("onto the battlefield")[0]
        if not re.search(r"land card|Plains|Island|Swamp|Mountain|Forest", head):
            continue
        types = set(re.findall(r"\b(Plains|Island|Swamp|Mountain|Forest)\b", head))
        # \b : « Island card » contient « land card » ; sans lui, Flooded Strand passait pour non typée
        typed = bool(types) and not re.search(r"\bbasic land\b|\bland card", head)
        cols = {BASIC_TYPE_COLOR[t] for t in types} if types else set(IDENTITY)
        return {
            "colors": frozenset(cols & IDENTITY),
            "typed": typed,
            "types": frozenset(types),
            "basic": "basic" in head.lower(),
            "tapped": "tapped" in effect.split("onto the battlefield", 1)[-1],
            "slow": bool(re.search(r"\{\d+\}", cost)),
        }
    return None


CMD_IDENTITY: list[set[str] | None] = [
    None
]  # identité du commandant (main) ; None sans commandant : pas de restriction


def produced_colors(c: Carte, identity: AbstractSet[str]) -> set[str]:
    """Couleurs utiles que la carte produit. « any color in your commander's color identity » (Command Tower,
    Arcane Signet...) : celles du commandant seulement, même si le deck sert d'autres couleurs (Rulebreaker)."""
    cols = c["produced"] & set(COLORS) & identity
    if CMD_IDENTITY[0] is not None and "commander's color identity" in c["text"]:
        cols &= CMD_IDENTITY[0]
    return cols


def land_colors(c: Carte, identity: AbstractSet[str]) -> set[str]:
    """Couleurs de l'identité qu'un terrain apporte, couleurs atteintes par une fetch comprises."""
    if is_basic(c):
        col = basic_color(c)
        return {col} & set(COLORS) & identity if col else set()
    cols = produced_colors(c, identity)
    fs = fetch_spec(c)
    if fs:
        cols = cols | (set(fs["colors"]) & identity)
        if fs["typed"]:  # Windswept Heath va chercher Scrubland : noir compris, pas seulement W et G
            for t in fs["types"]:
                cols |= TYPED_REACH[0].get(t, set()) & identity
    return cols


def land_status(c: Carte) -> str:
    """Statut d'entrée d'un terrain (« tapped », « conditional », « untapped ») ; une fetch n'est jamais untapped."""
    st = tapped_status(c)
    # Sans basiques, « engagé sauf si vous contrôlez deux terrains de base » (Canopy Vista,
    # Prairie Stream...) entre toujours engagé.
    if (
        st == "conditional"
        and NO_BASICS[0]
        and re.search(
            r"enters?( the battlefield)? tapped unless you control [^.]*\bbasic lands?\b", c["text"], re.IGNORECASE
        )
    ):
        return "tapped"
    fs = fetch_spec(c)
    if fs:
        if fs["tapped"] or fs["slow"] or st == "tapped":
            return "tapped"
        return "conditional"
    return st


def source_mult(c: Carte) -> float:
    """Facteur de fiabilité des sources d'un terrain (1.0 sauf fetchlands)."""
    fs = fetch_spec(c)
    if not fs:
        return 1.0
    m = FETCH_TYPED_FACTOR if fs["typed"] else FETCH_BASIC_FACTOR
    return m * (FETCH_SLOW_FACTOR if fs["slow"] else 1.0)


def is_bounce(c: Carte) -> bool:
    """Vrai pour un terrain rebond (renvoie un terrain que l'on contrôle dans la main)."""
    return bool(
        re.search(
            r"return (?:a|an|another) (?:non-\w+ )?land you control to its owner's hand", c["text"], re.IGNORECASE
        )
    )


def loses_life(c: Carte) -> bool:
    """Vrai si la carte fait perdre des PV à son contrôleur (blessures, paiement de PV)."""
    return bool(
        re.search(
            r"deals? \d+ damage to you|pay \d+ life|(?:you )?lose \d+ life", _strip_reminder(c["text"]), re.IGNORECASE
        )
    )


def gains_life(c: Carte) -> bool:
    """Vrai si la carte fait gagner des PV."""
    return bool(re.search(r"you gain \d+ life", _strip_reminder(c["text"]), re.IGNORECASE))


_FAMILY_CACHE: dict[tuple[str, str], str | None] = {}


def family_of(c: Carte) -> str | None:
    """Famille d'un terrain : par sous-type (Gate, Cave...) OU parce que son propre
    texte parle de la famille (« Gates you control », « Cave card »...)."""
    key = (c["name"], c["type"])
    if key in _FAMILY_CACHE:
        return _FAMILY_CACHE[key]
    res = FAMILY_BY_NAME.get(c["name"].lower())
    if res:
        _FAMILY_CACHE[key] = res
        return res
    t = c["type"]
    if "Land" in t:
        subs = t.split("—", 1)[1] if "—" in t else ""
        for k, f in FAMILIES.items():
            if re.search(f["sub"], subs) and not (k == "cave" and "Urza's" in subs):
                res = k
                break
        if res is None:
            text = _strip_reminder(c["text"])
            for nm in {c["name"], c["name"].split(",")[0]}:
                text = text.replace(nm, " ")
            for k, f in FAMILIES.items():
                if re.search(f["ref"], text):
                    res = k
                    break
    _FAMILY_CACHE[key] = res
    return res


KEYWORDS: list[str] = []  # types / mots-clés non tribaux du deck (option --mot-cle)
# types tribaux du deck en minuscules (--tribal), plus ceux que le deck soutient (run) : passés au profil de synergie
TRIBAL: list[str] = []


def keyword_hit(c: Carte) -> list[str]:
    """Mots-clés (--mot-cle) cités par le texte du terrain (nom retiré)."""
    if not KEYWORDS or "Land" not in c["type"]:
        return []
    text = _strip_reminder(c["text"])
    for nm in {c["name"], c["name"].split(",")[0]}:
        text = text.replace(nm, " ")
    # les simples restrictions de timing ne sont pas une synergie
    text = re.sub(
        r"(?:as|at the speed of|any time you could cast) an? (?:sorcery|instant)(?: speed)?"
        r"|at (?:sorcery|instant) speed",
        " ",
        text,
        flags=re.IGNORECASE,
    )
    hits = [k for k in KEYWORDS if re.search(rf"\b{re.escape(k)}(?:s|es|ed)?\b", text, re.IGNORECASE)]
    if "token" in hits and TRIBAL:
        # deck tribal : seul un jeton du type (ou changelin, ou copie d'une créature du deck) le sert ; Treasure,
        # Zombie de Field of the Dead... ne sont que du bruit
        tribal = "|".join(re.escape(t) for t in TRIBAL)
        if not any(
            re.search(rf"\b(?:{tribal})s?\b|\bchangeling\b|\bcopy of [^.]*\bcreature you control", s, re.IGNORECASE)
            for s in re.findall(r"\bcreate\b[^.]*\btokens?\b[^.]*", text, re.IGNORECASE)
        ):
            hits.remove("token")
    return hits


def is_pure_fixing(c: Carte) -> bool:
    """Terrain dont le seul rôle est de produire du mana (éventuellement engagé,
    avec PV, scry/surveil, cycling, rebond de terrain)."""
    # [[Cartes/Gingerbread Cabin]] : le rappel du jeton Food (« You gain 3 life ») n'est pas un gain de vie du terrain
    for raw in _strip_reminder(c["text"]).splitlines():
        line = raw.strip()
        if not line or (line.startswith("(") and line.endswith(")")):
            continue
        if re.match(r"^\{T\}(, Pay \d+ life)?: Add ", line):
            if re.search(r"spend this mana only", line, re.IGNORECASE):
                return False
            if re.search(
                r"\bamong\b|graveyard|\bexiled\b|\bthat\b|\bfor each\b|"
                r"\bnumber of\b|\bequal to\b",
                line,
            ):
                return False  # mana conditionnel (cartes, permanents...)
            continue
        if re.search(r"enters( the battlefield)? tapped", line, re.IGNORECASE):
            continue
        if re.search(r"enters.*(you gain \d+ life|scry \d+|surveil \d+)", line, re.IGNORECASE):
            continue
        if re.search(r"you may pay \d+ life", line, re.IGNORECASE):
            continue
        if re.match(r"^(basic )?(land)?(type)?cycling\b", line, re.IGNORECASE):
            continue
        if re.search(r"return a (?:non-\w+ )?land you control to its owner's hand", line, re.IGNORECASE):
            continue
        return False
    return True


def is_fixing(c: Carte) -> bool:
    """Vrai pour un terrain qui corrige les couleurs : fetch ou terrain de pure correction."""
    return bool(fetch_spec(c)) or is_pure_fixing(c)


def source_amount(c: Carte) -> int:
    """Mana produit par activation (2 pour « Add {C}{C} »), 1 par défaut."""
    m = re.search(r"Add ((?:\{[WUBRGC]\})+)", c["text"])
    if m:
        syms = re.findall(r"\{([WUBRGC])\}", m.group(1))
        if len(syms) > 1 and len(set(syms)) == 1:
            return len(syms)
    return 1


def type_dependent(c: Carte) -> bool:
    """Vrai pour un terrain dont l'effet dépend des terrains de base ou de leurs types (check lands, Canopy Vista)."""
    t = c["text"]
    return bool(
        re.search(r"basic land|\b(Plains|Island|Swamp|Mountain|Forest)\b", t)
        and "{T}: Add" not in t.split("\n")[0][:12]
    )


def off_identity_mana(c: Carte) -> bool:
    """Vrai pour une carte qui produit du mana coloré, mais d'aucune couleur de l'identité."""
    return bool(c["produced"] & set(COLORS)) and not land_colors(c, IDENTITY)


# ---------------------------------------------------------------------------
# Sources / cibles par couleur (rapport)
# ---------------------------------------------------------------------------


def count_sources(
    lands: Terrains, rocks: Iterable[Paire], mdfcs: Iterable[Paire], identity: AbstractSet[str]
) -> dict[str, float]:
    """Sources par couleur : terrains, cailloux, et cartes doubles face terrain pour moitié."""
    src = dict.fromkeys(COLORS, 0.0)
    for c, q in lands.values():
        for col in land_colors(c, identity):
            src[col] += q
    for c, q in rocks:
        for col in produced_colors(c, identity):
            src[col] += q
    for c, q in mdfcs:
        for col in produced_colors(c, identity):
            src[col] += 0.5 * q
    return src


def color_verdict(ratio: float, pips: float) -> str:
    """Verdict d'une couleur selon sources / cible (couleur d'affichage : vues/texte.py)."""
    if pips == 0:
        return "aucun symbole, sources inutiles ?"
    if ratio < RATIO_LOW:
        return "SOUS-ALIMENTÉE"
    if ratio > RATIO_HIGH:
        return "sur-alimentée"
    return "OK"


def ideal_sources(needs: Mapping[str, list[int]]) -> dict[str, float]:
    """Sources visées par couleur : moyenne des TOP_N_NEEDS besoins de Karsten les plus forts."""
    ideal: dict[str, float] = {}
    for col in COLORS:
        top = sorted(needs[col], reverse=True)[:TOP_N_NEEDS]
        ideal[col] = statistics.mean(top) if top else 0.0
    return ideal


def targets(needs: Mapping[str, list[int]], src: Mapping[str, float]) -> tuple[dict[str, float], dict[str, float]]:
    """(sources idéales, sources visées) par couleur ; les visées sont réduites quand le budget de sources ne suffit pas."""
    ideal = ideal_sources(needs)
    budget = sum(src.values())
    total = sum(ideal.values())
    scale = min(1.0, budget / total) if total else 1.0
    return ideal, {col: ideal[col] * scale for col in COLORS}


def mana_needs(spells: Sequence[Paire], identity: Collection[str], scale: DeckScale) -> Besoins:
    """Ce que la manabase lit de la courbe, à l'échelle du deck (scale : deck_scale) : terrains conseillés, sources visées par
    couleur (ideal), symboles par couleur, besoins de Karsten, MV moyenne, ramp. spells : [(carte, quantité)]."""
    pip_total = dict.fromkeys(COLORS, 0.0)
    needs: dict[str, list[int]] = {k: [] for k in COLORS}
    for c, q in spells:
        p = pips(c["cost"])
        for col in COLORS:
            if p[col] > 0 and col in identity:
                pip_total[col] += p[col] * q
                needs[col].append(karsten_need(p[col], c["cmc"], scale.factor))
    nonland_mv = [c["cmc"] for c, q in spells for _ in range(q)]
    avg_mv = statistics.mean(nonland_mv) if nonland_mv else 0
    n_ramp = sum(q for c, q in spells if is_cheap_ramp_or_draw(c))
    # formule calée sur 99 cartes (30-40 terrains), proportionnelle à la taille visée
    rec_99 = max(30, min(40, round(31.42 + 3.13 * avg_mv - 0.28 * n_ramp / scale.factor)))
    return {
        "terrains": round(rec_99 * scale.factor),
        "ideal": ideal_sources(needs),
        "pip_total": pip_total,
        "needs": needs,
        "avg_mv": avg_mv,
        "n_ramp": n_ramp,
    }


def list_needs(entries: Iterable[Entree], cmds: Sequence[Carte], cards: Index, alias: Alias, taille: int) -> Besoins:
    """mana_needs d'une liste, sans optimisation (chaîne : comparer avant / après l'équilibrage). Mêmes cartes
    et même identité que run : cartes introuvables ignorées, couleurs servies = commandant + sorts du deck."""
    deck = [(e["qty"], c) for e in entries if e["name"] for c in [find_card(cards, alias, e["name"])] if c]
    if cmds:
        identity = rs.mana_colors(cmds, [c for _, c in deck])
    else:
        identity = set[str]().union(*(c["identity"] for _, c in deck if not is_land(c))) & set(COLORS)
    return mana_needs([(c, q) for q, c in deck if not is_land(c)], identity, deck_scale(taille))


def needs_change(before: Besoins, after: Besoins) -> list[str]:
    """Raisons de refaire la manabase après l'équilibrage (vide : la courbe n'a pas assez changé) : terrains
    conseillés différents, ou sources visées d'une couleur qui bougent d'au moins 1."""
    why: list[str] = []
    if before["terrains"] != after["terrains"]:
        why.append(f"terrains conseillés {before['terrains']} → {after['terrains']}")
    for col in COLORS:
        a, b = before["ideal"][col], after["ideal"][col]
        if abs(b - a) >= 1:
            why.append(f"{COLOR_NAMES[col]} : sources visées {a:.1f} → {b:.1f}")
    return why


def build_library(
    lands_dict: Terrains, rocks: Iterable[Paire], identity: AbstractSet[str], size: int
) -> list[tuple[Any, ...]]:
    """Bibliothèque de size cartes pour simulate : terrains, cailloux, puis autres cartes (format : docstring de simulate)."""
    lib: list[tuple[Any, ...]] = []
    for c, q in lands_dict.values():
        for _ in range(q):
            fs = fetch_spec(c)
            # fetch typée : couleurs de ses cibles (TYPED_REACH) ; la simulation la trouve par les types (dernier champ)
            lib.append(
                (
                    "L",
                    frozenset(land_colors(c, identity)),
                    "untapped" if is_basic(c) else land_status(c),
                    source_amount(c),
                    "basic" if is_basic(c) else "fetch" if fs else "other",
                    bool(fs and fs["basic"]),
                    frozenset(land_basic_types(c)),
                    fs["types"] if fs and fs["typed"] else None,
                )
            )
    for c, q in rocks:
        lib += [("R", frozenset(produced_colors(c, identity)), source_amount(c), round(c["cmc"]))] * q
    while len(lib) < size:
        lib.append(("X",))
    return lib[:size] if len(lib) > size else lib


# ---------------------------------------------------------------------------
# Exclusions de terrains
# ---------------------------------------------------------------------------


def pays_mana_to_produce(c: Carte) -> bool:
    """Vrai pour une carte dont une capacité de mana coûte du mana (terrain filtre)."""
    for line in c["text"].splitlines():
        if ":" not in line:
            continue
        cost, effect = line.split(":", 1)
        if effect.strip().startswith("Add") and re.search(r"\{(?:\d+|[WUBRG]/[WUBRGP2]|[WUBRG])\}", cost):
            return True
    return False


def count_matching(word: str, deck_spells: Iterable[Paire]) -> int:
    """Exemplaires des sorts qui répondent à word : multicolore, incolore, historique, type de carte, ou mot du texte."""
    n = 0
    for c, q in deck_spells:
        t, typ, cost = c["text"], c["type"], c["cost"]
        if word == "multicolored":
            ok = len(set(re.findall(r"\{([WUBRG])[/}]", cost))) >= 2
        elif word == "colorless":
            ok = (not re.search(r"\{[WUBRG]", cost)) or bool(re.search(r"\bDevoid\b", t))
        elif word == "historic":
            ok = bool(re.search(r"Legendary|Artifact|Saga", typ))
        elif word in TYPE_WORDS:
            ok = word.lower() in typ.lower()
        else:
            ok = bool(re.search(rf"\b{re.escape(word)}\b", t, re.IGNORECASE))
        if ok:
            n += q
    return n


EFFECT_SIGS = {
    "return": r"\breturn\b[^.]*\b(?:target|up to)\b",
    "destroy": r"\b(?:destroy|exile) (?:target|up to)\b",
    "draw": r"\bdraw (?:a|an|\d+|two|three) cards?\b",
    "token": r"\bcreate\b[^.]*\btokens?\b",
    "counter": r"\bcounter target\b",
}


def effect_sigs(text: str) -> set[str]:
    """Familles d'effets d'un texte (hors capacités de mana et recherche de terrain)."""
    t = "\n".join(ln for ln in _strip_reminder(text).split("\n") if not re.search(r"\bAdd \{", ln))
    return {k for k, rx in EFFECT_SIGS.items() if re.search(rx, t, re.IGNORECASE)}


def copies_commander_effect(c: Carte, cmds: Sequence[Carte]) -> bool:
    """Terrain non basique à effet annexe (Channel, face de sort de MDFC...) qui refait,
    en moins bien, l'effet du commandant et n'apporte pas de grande diversité de couleurs."""
    if not cmds or is_basic(c) or len(land_colors(c, IDENTITY)) > 2:
        return False
    return any(effect_sigs(c["text"]) & effect_sigs(m["text"]) for m in cmds)


def land_price(c: Carte) -> float | None:
    """Prix USD de l'impression la moins chère (papier), ou None si inconnu."""
    ps = [p["usd"] for p in c.get("prints", []) if p.get("usd") and not p.get("digital")]
    return min(ps) if ps else None


def is_strong_untapped_bi(c: Carte, seuil: float) -> bool:
    """Bi-land (2+ couleurs) qui entre non engagé et dont la version la moins chère dépasse `seuil` USD
    (duals d'origine, Mana Confluence, City of Brass...)."""
    if is_basic(c) or len(set(c.get("produced", ())) & set("WUBRG")) < 2:
        return False
    if land_status(c) != "untapped":
        return False
    pr = land_price(c)
    return pr is not None and pr >= seuil


def deals_damage_to_you(text: str) -> bool:
    """Painlands, Horizon lands, Ancient Tomb, City of Brass, Mana Confluence… : dégâts ou perte de vie en produisant du mana.
    Les shocklands / fastlands (payer 2 vies à l'entrée) ne sont pas concernés."""
    return bool(
        re.search(
            r"deals? \d+ damage to you|you lose \d+ life|deals? \d+ damage to (?:its|that) controller",
            text,
            re.IGNORECASE,
        )
    )


def land_exclusion(c: Carte, ctx: Contexte, *, proposal: bool) -> str | None:
    """Raison d'exclusion d'un terrain, ou None. `proposal` : le terrain est
    candidat à l'ajout (la règle « famille inactive » ne s'applique alors qu'à
    lui ; un terrain déjà dans le deck n'est jamais verrouillé pour ça)."""
    name = c["name"].lower()
    text = _strip_reminder(c["text"])
    if name in BANNED_LANDS:
        return "interdit (terrains_bannis des préférences)"
    if BI_ENGAGES[0] is not None and name not in FORCE_BILANDS and is_strong_untapped_bi(c, BI_ENGAGES[0]):
        return f"interdit (--bilands-engages) : bi-land non engagé trop cher / trop fort (≥ {BI_ENGAGES[0]:g} $)"
    if NO_PAIN[0] and deals_damage_to_you(text):
        return "interdit (--sans-degats) : inflige des dégâts / fait perdre de la vie"
    if name in ALWAYS_ALLOWED_LANDS:
        return None
    m = re.search(r"Each land is an? (Plains|Island|Swamp|Mountain|Forest) in addition", text)
    if m:
        col = BASIC_TYPE_COLOR[m.group(1)]
        if col in IDENTITY:
            return None
        return f"change tous les terrains en {m.group(1)} mais le deck n'a pas cette couleur"
    if proposal and copies_commander_effect(c, ctx["cmds"]):
        return "refait en moins bien l'effet du commandant sans diversité de couleurs"
    if name in EXCLUDED_LAND_NAMES or re.search(r"opponent gains control of", text, re.IGNORECASE):
        return "interdit : donne le terrain à l'adversaire (type Rainbow Vale)"
    if leaves_board_for_nothing(c, text):
        return "interdit : quitte le champ de bataille sans rien créer ni chercher (type Undiscovered Paradise)"
    if re.search(r"(?:doesn't|does not) untap during your (?:next )?untap step", text, re.IGNORECASE):
        return "interdit : ne se dégage pas à la prochaine étape de dégagement (type Rootwater Depths)"
    if proposal and NO_BASICS[0] and searches_basic_only(c):
        return "cherche des terrains de base alors que le deck n'en joue pas (mode sans basiques)"
    fam = family_of(c)
    fam_on = bool(fam and fam in ctx["families"])
    kw = keyword_hit(c)
    if proposal and fam and not fam_on and not kw:
        return f"famille {fam.capitalize()} inactive (utilise --{fam})"
    if fam_on and fam == "gate":  # famille Gate active : tout terrain de type Gate est accepté
        return None  # (Cliffgate, Baldur's Gate, Heap Gate...) : ils comptent pour la victoire
    if pays_mana_to_produce(c) or re.search(r"unless any player pays", text, re.IGNORECASE):
        return "effet type Shimmering Grotto (mana payant / filtre)"
    if (
        re.search(r"doesn't untap during your untap step", text, re.IGNORECASE)
        or re.search(r"(exile|discard)s? (a|an|two|\d+) cards?\b[^.]*\bhand", text, re.IGNORECASE)
        or re.search(r"discard (a|an|two|\d+) cards?", text, re.IGNORECASE)
    ):
        return "coût en cartes / ne se dégage pas (type Forsaken City)"
    if (
        not fam_on
        and not kw
        and (
            re.search(r"\bCreate\b", text)
            or any(
                re.search(r"\bsacrifice\b", ln, re.IGNORECASE) and "Search your library" not in ln
                for ln in text.splitlines()
            )
        )
    ):
        return "terrain gadget : jeton / sacrifice (type Artificial Anomaly, Glimmervoid)"
    if re.search(r"\b(Disguise|Morph|Megamorph|Manifest|Cloak)\b|turned face up|face down", text):
        return "terrain face cachée / disguise (type Branch of Vitu-Ghazi)"
    if re.search(r"choose a colou?r|the chosen colou?r", text, re.IGNORECASE):
        return "choix d'une seule couleur (Thriving, Mirage Mesa...)"
    body = text.replace(c["name"], " ")
    referenced = set(re.findall(r"\b(Plains|Island|Swamp|Mountain|Forest)\b", body))
    if referenced and not (referenced & ctx["avail_types"]):
        return "dépend de types de terrain absents du deck : " + ", ".join(sorted(referenced))
    if re.search(r"\{E\}|\benergy\b", text):
        gens = sum(
            q
            for dc, q in ctx["spells"]
            if re.search(r"\bget(?:s)? (?:an? |two |three |\d+ )?(?:\{E\})+|\{E\}\{E\}", dc["text"])
        )
        if gens < MIN_ENERGY_GENERATORS:
            return f"dépend de l'énergie (le deck n'a que {gens} générateur(s))"
    if kw:  # terrain qui cite un mot-clé choisi par l'utilisateur : accepté
        return None
    # Mana restreint : types de créature / mots-clés du deck
    tribal_types = ctx["tribal"]
    no_tribal = ctx.get("no_tribal", False)
    generic_tribal = bool(re.search(r"creature type|chosen (creature )?type", text, re.IGNORECASE))
    named_types: list[str] = []
    words: list[str] = []
    unknown = False
    for line in text.splitlines():
        mm = re.search(r"spend this mana only (?:to cast|on|for)\s+(.*)", line, re.IGNORECASE)
        if not mm:
            continue
        clause = mm.group(1)
        named_types += [
            w
            for w in re.findall(r"(?:an? |the )?([A-Z][A-Za-z']+)", clause)
            if w.lower() not in TYPE_WORDS and w not in CARD_TYPE_WORDS and w.lower() != "spend"
        ]
        mk = re.search(r"\bwith ([a-z]+)", clause, re.IGNORECASE)
        found: list[str] = []
        if mk and mk.group(1).lower() not in ("mana", "x"):
            found.append(mk.group(1).lower())
        found += [w for w in TYPE_WORDS if re.search(rf"\b{w}\b", clause, re.IGNORECASE)]
        if "{x}" in clause.lower() or "mana value" in clause.lower() or not (found or named_types or generic_tribal):
            unknown = True
        words += found
    types_found = creature_words(c)
    if generic_tribal or named_types or types_found:
        cited_set = {x.lower() for x in types_found | set(named_types)}
        if no_tribal:
            cited = ", ".join(sorted(types_found | set(named_types))) or "générique"
            return f"interdit : lié à un type de créature : {cited} (--no-tribal)"
        if tribal_types and (
            generic_tribal
            or any(t.lower() in cited_set for t in tribal_types)
            or (not CREATURE_TYPES and any(t.lower() in text.lower() for t in tribal_types))
        ):
            return None
        cited = ", ".join(sorted(types_found | set(named_types))) or "générique"
        return f"lié à un type de créature : {cited} (utilise --tribal pour autoriser)"
    if unknown:
        return "mana restreint non reconnu (par prudence)"
    if words:
        best = max((count_matching(w, ctx["spells"]), w) for w in words)
        if best[0] < ctx["scale"].min_restriction_cards:
            return (
                f"mana restreint à « {best[1]} » (le deck n'a que {best[0]} carte(s) "
                f"concernée(s), il en faut ≥ {ctx['scale'].min_restriction_cards})"
            )
    return None


def proposal_rejection(c: Carte, ctx: Contexte) -> str | None:
    """Pour les ajouts : du vrai fixing (bilands, trilands, karoos, fetchs, Command
    Tower...), ou un terrain d'une famille active."""
    fam = family_of(c)
    fam_on = bool(fam and fam in ctx["families"]) or bool(keyword_hit(c))
    t = _strip_reminder(c["text"])
    if re.search(r"could produce", t):
        return "mana dépendant d'autres terrains"
    if not fam_on and c["name"].lower() not in PURE_FIXING_EXCEPTIONS:
        if not is_fixing(c):
            return "effet utilitaire / mana conditionnel (pas du fixing pur)"
        if re.search(r"Activate only", t):
            return "activation conditionnelle"
    return None


# ---------------------------------------------------------------------------
# Synergies
# ---------------------------------------------------------------------------


def count_refs(spells, pattern, flags=0):
    """Exemplaires des sorts dont le type ou le texte (sans rappels) répond à pattern."""
    rx = re.compile(pattern, flags)
    return sum(q for c, q in spells if not is_land(c) and rx.search(c["type"] + "\n" + _strip_reminder(c["text"])))


def detect_synergies(args, lands, spells, scale):
    """Synergies du deck : familles de terrains, landfall, perte et gain de PV, forcées par les options ou détectées."""
    syn = {"fam": {}, "landfall": None, "lifeloss": None, "lifegain": None}
    for k, f in FAMILIES.items():
        forced = getattr(args, k)
        refs = count_refs(spells, f["ref"])
        n_lands = sum(q for c, q in lands.values() if family_of(c) == k)
        auto = (not args.no_auto) and (refs >= scale.auto_refs or n_lands >= scale.auto_lands)
        if forced or auto:
            poids = 1.0 if forced else min(1.0, max(0.5, refs / 6, n_lands / 8))
            syn["fam"][k] = {"scale": poids, "forced": forced, "refs": refs, "lands": n_lands}
    for key, rx, mn in (
        ("landfall", LANDFALL_RE, scale.min_landfall),
        ("lifeloss", LIFELOSS_RE, scale.min_life_refs),
        ("lifegain", LIFEGAIN_RE, scale.min_life_refs),
    ):
        flag = key in args.style  # --style landfall / lifeloss / lifegain force la synergie
        n = count_refs(spells, rx.pattern, rx.flags)
        if flag or ((not args.no_auto) and n >= mn):
            syn[key] = {
                "scale": max(1.0, min(1.5, n / 6)) if flag else min(1.5, max(0.5, n / 6)),
                "forced": flag,
                "refs": n,
            }
    return syn


def colorless_in_5c(c):
    """Terrain sans mana coloré dans un deck pentacolore (à minimiser, même pour ses autres effets)."""
    return len(IDENTITY) >= 5 and not land_colors(c, IDENTITY)


CMD_CHANGELING = [False]  # commandant changelin : Path of Ancestry fait scry à chaque créature


_TYPE_ALT = r"(?:Plains|Island|Swamp|Mountain|Forest)"
_TYPED_SEARCH_RE = re.compile(
    rf"search your library for (?:a|an|up to \w+) ((?:{_TYPE_ALT})(?:(?:, | or |, or ){_TYPE_ALT})*)(?: or [a-z]+)? cards?",
    re.IGNORECASE,
)


def basic_specific_searcher(c):
    """Sort qui cherche explicitement des « basic land » (Cultivate, Kodama's Reach...)."""
    return bool(re.search(r"search your library for[^.]*\bbasic\b", c["text"], re.IGNORECASE))


def typed_search_types(c):
    """Types de terrain cherchés PAR TYPE (Farseek, Nature's Lore, Three Visits...) : un terrain
    non basique qui a ce type (dual, triome, shock...) est une cible valable."""
    if basic_specific_searcher(c):
        return set()
    m = _TYPED_SEARCH_RE.search(c["text"])
    return set(re.findall(_TYPE_ALT, m.group(1))) if m else set()


def searches_basic_only(c):
    """Terrain qui cherche UNIQUEMENT des terrains de base (Evolving Wilds, Terramorphic...) :
    inutile dans un deck sans basiques."""
    if not fetch_spec(c):
        return False
    return bool(
        re.search(r"\bbasic\b", _strip_reminder(c["text"]), re.IGNORECASE)
    )  # « basic land », « basic Island... »


def land_basic_types(c):
    """Types de base écrits sur un terrain (Plains, Island...)."""
    if "—" not in c["type"]:
        return set()
    return set(re.findall(_TYPE_ALT, c["type"].split("—", 1)[1]))


_SEARCH_COUNT = {"two": 2, "three": 3}


# shortcut: les sorts « basic land or Gate » (Circuitous Route...) sont comptés comme cherchant des basiques,
# majorant ; à affiner si un deck à Gates perd des fetchs de basiques à cause d'eux
def basics_searched(c):
    """Basiques qu'un sort de ramp va chercher dans la bibliothèque (Cultivate : 2, Rampant Growth : 1)."""
    if not basic_specific_searcher(c):
        return 0
    m = re.search(r"search your library for (?:up to )?(two|three)\b", c["text"], re.IGNORECASE)
    return _SEARCH_COUNT[m.group(1).lower()] if m else 1


def basic_fetch_limits(opts, card_of, locked, spells, weight_of):
    """Contrainte de l'optimiseur : une fetch qui ne cherche que des basiques ne donne rien quand ils manquent, donc
    pas plus de fetchs de basiques que de basiques. Verrouillés (basiques neige, fetchs gardées) comptés de chaque côté ;
    les sorts qui cherchent des basiques (Cultivate...) en consomment aussi. [] sans fetch de basiques en option."""
    names = {o["name"] for o in opts if o["fetch"] and fetch_spec(card_of[o["name"]])["basic"]}
    if not names:
        return []
    fixed = (
        sum(q for c, q in locked.values() if is_basic(c))
        - sum(q for c, q in locked.values() if (fs := fetch_spec(c)) and fs["basic"])
        - sum(q * basics_searched(c) for c, q in spells)
    )
    return [
        {
            "names": names,
            "ratio": 1.0,
            "base": {o["name"] for o in opts if o["basic"]},
            "fixed_base": fixed,
            "weight": weight_of(names),
        }
    ]


def typed_fetch_limits(opts, card_of, locked, weight_of):
    """Contraintes de l'optimiseur sur les fetchs typées (Flooded Strand : Plains ou Island) : une fetch ne prend
    qu'un terrain de ses types, et chaque cible ne sert qu'une fois. Condition de Hall : pour tout ensemble U de types
    de base, les fetchs qui ne cherchent que dans U ne dépassent pas les terrains ayant un type de U (options et
    terrains verrouillés). Sans elle, onze fetchs typées se partageaient quelques Plains (Karador) : le score les
    comptait comme sources, la simulation les trouvait sans cible."""
    typed = {}
    for o in opts:
        fs = fetch_spec(card_of[o["name"]]) if o["fetch"] else None
        if fs and fs["typed"]:
            typed[o["name"]] = fs["types"]
    types = sorted(set().union(*typed.values())) if typed else []
    out = []
    for mask in range(1, 2 ** len(types)):
        u = {t for i, t in enumerate(types) if mask >> i & 1}
        names = {n for n, ts in typed.items() if ts <= u}
        if not names:
            continue
        base = {o["name"] for o in opts if o["name"] not in typed and land_basic_types(card_of[o["name"]]) & u}
        # verrouillés : leurs cibles s'ajoutent, leurs fetchs typées de U en consomment déjà
        fixed = sum(q for c, q in locked.values() if land_basic_types(c) & u) - sum(
            q for c, q in locked.values() if (fs := fetch_spec(c)) and fs["typed"] and fs["types"] <= u
        )
        out.append({"names": names, "ratio": 1.0, "base": base, "fixed_base": fixed, "weight": weight_of(names)})
    return out


def land_bonus(c, syn):
    """Bonus de score d'un terrain pour le deck : famille, mot-clé, synergies, ramp par type, nombre de couleurs."""
    b = 0.0
    # [[Cartes/Path of Ancestry]] : bonus avec un commandant changelin (tous les types de créature)
    if CMD_CHANGELING[0] and c["name"].lower() == "path of ancestry":
        b += KEYWORD_BONUS
    if colorless_in_5c(c):
        return -COLORLESS_5C_MALUS  # aucun bonus de famille / mot-clé / synergie
    fam = family_of(c)
    if fam and fam in syn["fam"]:
        b += FAMILY_BONUS * syn["fam"][fam]["scale"]
    if TYPED_SEARCHERS[0] and not is_basic(c):  # ramp par type : duals / triomes / shocks favorisés
        hit = land_basic_types(c) & TYPED_TARGETS[0]
        if hit:
            b += TYPED_LAND_BONUS * len(hit) * min(1.5, TYPED_SEARCHERS[0] / 3)
    # 4-5 couleurs : bi/trilands favorisés, surtout sans ramp de basiques ; pas les fetchs, qui ne posent qu'un
    # terrain d'une couleur (sinon 1.2 par fetch à 5 couleurs, plus que tout le score exact)
    if len(IDENTITY) >= 4 and not fetch_spec(c):
        extra = len(land_colors(c, IDENTITY)) - 1
        if extra > 0:
            k = 1 + (MULTI_5C_BASEFREE - 1) * max(0.0, 1 - BASIC_SEARCHERS[0] / 6)
            b += MULTI_5C_BONUS * extra * k
    hits = keyword_hit(c)
    if hits:
        # --mot-cle "a>b>c" : le premier mot cité vaut le bonus entier, le n-ième (n − position) / n ; à 4 couleurs
        # ou plus, un terrain monocolore n'apporte pas de diversité : bonus réduit
        rang = min(KEYWORDS.index(k) for k in hits)
        b += (
            KEYWORD_BONUS
            * (len(KEYWORDS) - rang)
            / len(KEYWORDS)
            * (0.25 if len(IDENTITY) >= 4 and len(land_colors(c, IDENTITY)) <= 1 else 1)
        )
    if syn["landfall"]:
        if fetch_spec(c):
            b += LANDFALL_BONUS * syn["landfall"]["scale"]
        elif is_bounce(c):
            b += 0.5 * LANDFALL_BONUS * syn["landfall"]["scale"]
    if loses_life(c):
        if syn["lifeloss"]:
            b += LIFELOSS_BONUS * syn["lifeloss"]["scale"]
        elif re.search(r"you may pay \d+ life", c["text"], re.IGNORECASE) and not deals_damage_to_you(c["text"]):
            pass  # shock : perte de PV optionnelle et unique, pas de malus
        elif len(land_colors(c, IDENTITY)) > MAX_COLORS_HURTING:
            b -= LIFELOSS_MALUS_3C  # autorisé, mais la perte de PV n'est pas voulue
        else:
            b -= LIFELOSS_MALUS
    if c["name"].lower().startswith("thriving "):
        b -= THRIVING_MALUS
    if syn["lifegain"] and gains_life(c):
        b += LIFEGAIN_BONUS * syn["lifegain"]["scale"]
    return b


def land_tags(c, syn):
    """Étiquettes d'un terrain pour les rapports : famille, mots-clés, fetch ou rebond, PV."""
    tags = []
    fam = family_of(c)
    if fam and fam in syn["fam"]:
        tags.append(fam.capitalize())
    tags.extend(f"mot-clé : {k}" for k in keyword_hit(c))
    if fetch_spec(c):
        tags.append("fetch")
    elif is_bounce(c):
        tags.append("rebond")
    if loses_life(c):
        tags.append("perd des PV")
    if gains_life(c):
        tags.append("gagne des PV")
    return tags


def describe(c, syn):
    """Description courte d'un terrain pour les rapports : couleurs, statut d'entrée, étiquettes."""
    rel = "".join(sorted(land_colors(c, IDENTITY), key=COLORS.index)) or "incolore"
    kind = (
        "basique"
        if is_basic(c)
        else {"untapped": "entre untap", "conditional": "engagé sous condition", "tapped": "entre engagé"}[
            land_status(c)
        ]
    )
    tags = land_tags(c, syn)
    return f"({rel} ; {kind}{' ; ' + ', '.join(tags) if tags else ''})"


# ---------------------------------------------------------------------------
# Programme principal
# ---------------------------------------------------------------------------


def utility_label(c, identity):
    """Libellé d'une carte de mana non terrain : Leyline of the Guildpact, médaillon ou caillou de ses couleurs."""
    if is_leyline_guildpact(c):
        return "toutes les couleurs pour les terrains non basiques"
    mc = medallion_color(c)
    if mc:
        return f"médaillon {COLOR_NAMES[mc]}"
    cols = "".join(x for x in COLORS if x in produced_colors(c, identity))
    return f"caillou {cols or 'incolore'}"


def identity_ok(c, identity, legal, rule):
    """Utilitaire permis : dans l'identité permise, ou autorisé par le Rulebreaker et dans les couleurs servies."""
    return c["identity"] <= legal or (rs.allowed_off_identity(rule, c) and c["identity"] <= identity)


def propose_utilities(
    cards, deck_names, identity, spells, medallions, room, allow_gc, keywords=(), legal=None, rule=None
):
    """Propose jusqu'à `room` utilitaires de mana pertinents (cailloux, médaillons, Leyline).
    identity : couleurs servies ; legal : identité permise aux utilitaires (défaut : identity), élargie aux
    cartes que le Rulebreaker du commandant (rule, regles_speciales.rule_of) autorise dans ces couleurs."""
    legal = identity if legal is None else legal
    n_col = len(identity)
    spells_by_col = {k: sum(q for c, q in spells if pips(c["cost"])[k] > 0) for k in COLORS}
    have_medal = {medallion_color(c) for c, _ in medallions}
    scored, seen = [], set()
    for c in cards.values():
        if id(c) in seen:
            continue
        seen.add(id(c))
        nm = c["name"].lower()
        if nm in deck_names or not c["legal"] or is_land(c) or not identity_ok(c, identity, legal, rule):
            continue
        if c["gc"] and not allow_gc:
            continue
        t = c["text"]
        if re.search(r"\{E\}|\benergy\b", t, re.IGNORECASE) and not any(
            "energy" in k.lower() or "énergie" in k.lower() for k in keywords
        ):
            continue  # cartes à énergie (Solar Transformer...) : seulement avec --mot-cle energy
        if is_leyline_guildpact(c):
            if n_col < 3:
                continue
            scored.append((n_col * 1.0 + 0.5, c))
            continue
        mc = medallion_color(c)
        if mc:
            if mc not in identity or mc in have_medal or spells_by_col[mc] < 12 or c["cmc"] > 3:
                continue
            scored.append((0.6 + spells_by_col[mc] / 40 - 0.1 * c["cmc"], c))
            continue
        if not ("Artifact" in c["type"] and "Creature" not in c["type"] and is_mana_rock(c)):
            continue
        if c["cmc"] > 3 or re.search(r"Equipment|Vehicle|Aura|Snow", c["type"]):
            continue
        if not re.search(r"^\{T\}: Add", t, re.MULTILINE) or re.search(
            r"tap an untapped|tap another|\{\d\}, \{T\}|Tap (?:an|two|three)", t
        ):
            continue
        if re.search(
            r"doesn't untap|does not untap|deals? \d+ damage to you|lose[s]? \d+ life|"
            r"sacrifice (?:it|~|this)|each (?:opponent|player)|spend this mana only|"
            r"enters? with|counter on|charge counter|tapped\b[^.]*unless|"
            r"target|exile|discard|opponent|\bamong\b|if you control|metalcraft|\bunless\b|activate only|if you(?:.ve)? ",
            t,
            re.IGNORECASE,
        ):
            continue
        cols = set(produced_colors(c, identity))
        if not cols and "C" not in c["produced"]:
            continue
        any_col = bool(re.search(r"any color|any one color|one mana of any", t, re.IGNORECASE)) or len(cols) >= 2
        tapped = bool(re.search(r"enters? (?:the battlefield )?tapped", t, re.IGNORECASE))
        score = (
            (1.0 + 0.4 * min(len(cols), n_col) if any_col else 0.2 + 0.2 * len(cols))
            + 0.3 * (3 - c["cmc"])
            - (0.3 if tapped else 0)
        )
        if "Add {C}{C}" in t:  # Sol Ring & co
            score += 0.8
        scored.append((score, c))
    scored.sort(key=lambda x: (-x[0], x[1]["cmc"], x[1]["name"]))
    return [c for _, c in scored[:room]]


def candidate_lands(cards, in_deck, identity, ctx, syn, allow_gc, no_type_dep, legal=None):
    """Terrains proposables à l'ajout, et Counter des raisons d'exclusion."""
    candidates, seen = [], set()
    excl = Counter()
    for c in cards.values():
        if id(c) in seen:
            continue
        seen.add(id(c))
        if not is_land(c) or is_basic(c) or "Basic" in c["type"]:
            continue
        if c["name"].lower() in in_deck or not c["legal"]:
            continue
        if c["gc"] and not allow_gc:
            continue
        if not c["identity"] <= (identity if legal is None else legal):  # non basique : identité permise
            continue
        fam = family_of(c)
        fam_on = bool(fam and fam in ctx["families"]) or bool(keyword_hit(c))
        cols = land_colors(c, identity)
        colorless_ok = fam_on and "C" in c["produced"] and len(identity) < 5
        if not cols and not colorless_ok:
            continue
        if no_type_dep and type_dependent(c):
            continue
        reason = land_exclusion(c, ctx, proposal=True) or proposal_rejection(c, ctx)
        if reason:
            excl[reason.split(" (")[0]] += 1
            continue
        mono_ok = fam_on or (fetch_spec(c) and syn["landfall"])
        if len(cols) < 2 and not mono_ok:
            continue
        candidates.append(c)
    return candidates, excl


# couleur des permanents du deck que le terrain demande ; pas « a 2/2 green Bear creature token » (il le crée)
COLOR_CITED_RE = re.compile(
    r"\b(white|blue|black|red|green)(?: legendary)? (?:creatures?|permanents?)\b(?! token)", re.IGNORECASE
)


# section « Terrains utilitaires (à choisir) » du rapport : les premiers seulement, la liste peut en compter des
# centaines (137 pour Ayula) ; l'écran interactif les montre tous
UTILITY_REPORTED = 15


def utility_lands(cards, skip, legal, ctx, basic_counts=None):
    """Terrains de l'identité permise que candidate_lands ne propose pas, l'optimiseur ne sachant chiffrer que les
    couleurs : effets (Arena, Rogue's Passage), une seule couleur, game changers, double face sort / terrain. Pour la
    section « Terrains utilitaires » de l'écran, où le joueur choisit lui-même. skip : noms minuscules à ne pas lister
    (deck, candidats, refusés). Exclus : les « interdit », le mana seul (fetchs, is_fixing) et les terrains auxquels rien
    ne répond dans le deck. Renvoie [(nom, raison · ce qui répond dans le deck)],
    du plus pertinent pour ce deck au moins pertinent (synergie.relevance), puis par rang EDHREC."""
    out, seen = [], set()
    prof = profile(ctx["spells"], ctx["cmds"], TRIBAL)
    for c in cards.values():
        if id(c) in seen:
            continue
        seen.add(id(c))
        if not (is_land(c) or c.get("mdfc_land")) or is_basic(c) or "Basic" in c["type"] or not c["legal"]:
            continue
        if c["name"].lower() in skip or not c["identity"] <= legal:
            continue
        # fetch d'un terrain ou mana seul : chiffré par l'optimiseur, pas un effet ; une fetch de deux terrains
        # ([[Cartes/Blighted Woodland]]) est de la rampe : gardée
        ramp = bool(re.search(r"search your library for (?:up to )?(?:two|three|\d+)", c["text"], re.IGNORECASE))
        if not c.get("mdfc_land") and is_fixing(c) and not ramp:
            continue
        r = None if c.get("mdfc_land") else land_exclusion(c, ctx, proposal=True) or proposal_rejection(c, ctx)
        if r and r.startswith("interdit"):
            continue
        # [[Cartes/Mountain Stronghold]] : identité incolore, mais ne sert que les créatures rouges
        if not {_COLOR_WORD[w.lower()] for w in COLOR_CITED_RE.findall(c["text"])} <= legal:
            continue
        cols = land_colors(c, legal)
        why = (
            "game changer"
            if c["gc"]
            else "double face : sort / terrain"
            if c.get("mdfc_land")
            else "sans mana"
            if not c["produced"]
            else "incolore"
            if not cols
            else "une seule couleur"
            if len(cols) < 2
            else r.split(" (")[0]
            if r
            else "non retenu"
        )
        score, hits = relevance(c, prof, basic_counts)
        if not hits:
            continue  # rien dans le deck n'y répond : la moitié de la liste, du bruit
        out.append((-score, c["edhrec"] or 10**9, c["name"], why + (" · " + ", ".join(hits) if hits else "")))
    return [(n, why) for _, _, n, why in sorted(out)]


LARGE_DECK = 150  # dès 150 cartes : grand format (400...) ; en dessous, un deck Commander trop long


def default_size(n):
    """Taille visée sans --taille : 99, ou n pour un grand format (n >= LARGE_DECK). Une liste de 102
    cartes vise 99 : les cartes en trop sont à retirer, ce n'est pas un format à 102."""
    return n if n >= LARGE_DECK else 99


def guard_start(orig, hard_min, size, opts, score):
    """Repli du garde-fou : les terrains du deck (sans ceux que l'optimisation refuse), complétés des minimums
    imposés, puis ramenés à `size` places en retirant ou ajoutant à chaque pas le terrain qui garde le meilleur
    score(cfg). None si les minimums imposés dépassent `size` ou si aucun terrain ne peut combler."""
    by_name = {o["name"]: o for o in opts}
    cfg = {k: q for k, q in orig.items() if by_name[k]["allowed_in"]}
    for k, v in hard_min.items():
        if v:
            cfg[k] = max(cfg.get(k, 0), v)
    while sum(cfg.values()) > size:
        donors = [k for k in cfg if cfg[k] > hard_min.get(k, 0)]
        if not donors:
            return None
        d = max(donors, key=lambda k: score({**cfg, k: cfg[k] - 1}))
        cfg[d] -= 1
        if not cfg[d]:
            del cfg[d]
    while sum(cfg.values()) < size:
        cands = [
            o["name"]
            for o in opts
            if o["allowed_in"] and (o["max_qty"] is None or cfg.get(o["name"], 0) < o["max_qty"])
        ]
        if not cands:
            return None
        a = max(cands, key=lambda k: score({**cfg, k: cfg.get(k, 0) + 1}))
        cfg[a] = cfg.get(a, 0) + 1
    return cfg


def trim_slots(init_cfg, min_cfg, excess, basics):
    """Retire `excess` places de init_cfg (deck trop long après l'écran des terrains), d'abord au-dessus
    des minimums, le terrain le plus nombreux d'abord. Si rien ne dépasse son minimum, un basique
    (basics : noms en minuscules) passe quand même sous son minimum, plancher ou quantité gardée à
    l'écran, le plus nombreux d'abord : 3 Plains passent à 2 plutôt que laisser le deck trop long.
    Modifie init_cfg et min_cfg ; renvoie (places retirées, [basiques passés sous leur minimum])."""
    done, lowered = 0, []
    for _ in range(excess):
        donors = [k for k in init_cfg if init_cfg[k] > min_cfg.get(k, 0)]
        if not donors:
            low = [k for k in init_cfg if k in basics]
            if not low:
                break
            donors = [max(low, key=lambda k: init_cfg[k])]
            min_cfg[donors[0]] -= 1
            lowered.append(donors[0])
        d = max(donors, key=lambda k: init_cfg[k])
        init_cfg[d] -= 1
        if init_cfg[d] == 0:
            del init_cfg[d]
        done += 1
    return done, lowered


def cap_basics(init_cfg, basics, opts):
    """Ramène chaque basique de basics ({nom : nombre exact}) à son nombre dans init_cfg : la copie en trop (place
    comblée au départ par ce basique) passe à un autre basique, sinon à un terrain absent du départ ; s'il n'y en a
    aucun (deck monocolore sans candidat), la place est vidée. Modifie init_cfg ; renvoie le nombre de places vidées."""
    empty = 0
    for nm, q in basics.items():
        while init_cfg.get(nm, 0) > q:
            to = next(
                (
                    o["name"]
                    for o in opts
                    if o["basic"] and o["allowed_in"] and o["max_qty"] != 0 and o["name"] not in basics
                ),
                None,
            ) or next(
                (o["name"] for o in opts if not o["basic"] and o["allowed_in"] and o["name"] not in init_cfg), None
            )
            init_cfg[nm] -= 1
            if to is None:
                empty += 1
            else:
                init_cfg[to] = init_cfg.get(to, 0) + 1
    return empty


def deck_land_rules(args, prefs):
    """Terrains imposés (--biland) et bannis (config) de ce deck : vidés d'abord, sinon la relance de tous les decks
    (un seul processus) garderait les --biland d'un deck pour les suivants."""
    FORCE_BILANDS.clear()
    FORCE_BILANDS.update(n.strip().lower() for n in args.biland)
    BANNED_LANDS.clear()
    BANNED_LANDS.update(n.strip().lower() for n in prefs.get("terrains_bannis", []))


def take_one_from_donor(init_cfg, min_cfg, nm):
    """Retire de la configuration de départ un exemplaire du terrain le plus nombreux au-dessus de son minimum
    (autre que nm), pour faire place à nm. False si aucun terrain ne peut céder sa place."""
    donors = [k for k in init_cfg if init_cfg[k] > min_cfg.get(k, 0) and k != nm]
    if not donors:
        return False
    d = max(donors, key=lambda k: init_cfg[k])
    init_cfg[d] -= 1
    if init_cfg[d] == 0:
        del init_cfg[d]
    return True


def resolve_deck(entries, cards, alias, dire):
    """[(entrée, carte)] des lignes de la liste trouvées dans l'index ; les autres sont signalées."""
    deck, missing = [], []
    for e in entries:
        if e["name"] is None:
            continue
        c = find_card(cards, alias, e["name"])
        if c is None:
            missing.append(e["name"])
            continue
        deck.append((e, c))
    for m in missing:
        dire("warn", f'Introuvable (ignorée dans l\'analyse) : "{m}" (carte renommée ?)')
    return deck


def deck_identity(args, cards, alias, deck, dire):
    """(commandants, identité couleur, identité permise aux terrains) ; règle CMD_IDENTITY, CMD_CHANGELING et
    IDENTITY. EntreeInvalideError si --commander ne désigne aucune carte."""
    # --- Identité ---
    cmds = []
    CMD_IDENTITY[0] = None
    CMD_CHANGELING[0] = False  # relance dans le même processus : rien ne doit rester du deck précédent
    if args.commander:
        cmds = find_commanders(cards, alias, args.commander)  # EntreeInvalideError (nom introuvable...) : au contrôleur
        # carte hors identité au deck (Rulebreaker, zozoterie entre amis) : ses couleurs sont servies,
        # par des basiques seulement (legal_ids : terrains non basiques et cailloux dans l'identité permise)
        identity = rs.mana_colors(cmds, [c for _, c in deck])
        legal_ids = rs.land_identity(cmds)
        CMD_IDENTITY[0] = rs.identity(cmds)
        CMD_CHANGELING[0] = any(re.search(r"^\s*Changeling\b", m["text"], re.IGNORECASE | re.MULTILINE) for m in cmds)
    else:
        identity = set()
        for _, c in deck:
            if not is_land(c):
                identity |= c["identity"]
        legal_ids = set(identity) & set(COLORS)
    identity &= set(COLORS)
    IDENTITY.clear()
    IDENTITY.update(identity)
    if not identity:
        dire("warn", "Identité couleur vide (deck incolore ?). Analyse limitée.")
    return cmds, identity, legal_ids


def classify_deck(deck):
    """Terrains ({nom : (carte, qté)}), cailloux, faces terrain des MDFC, sorts et médaillons de la liste."""
    # --- Classement ---
    lands, rocks, mdfcs, spells, medallions = {}, [], [], [], []
    for e, c in deck:
        q = e["qty"]
        if is_land(c):
            key = c["name"].lower()
            lands[key] = (c, lands.get(key, (c, 0))[1] + q)
        else:
            spells.append((c, q))
            if is_mana_rock(c):
                rocks.append((c, q))
            elif is_leyline_guildpact(c):  # chaque terrain non basique donne toutes les couleurs
                rocks.append(({**c, "produced": set(COLORS)}, q))
            if medallion_color(c):
                medallions.append((c, q))
            if c["mdfc_land"]:
                mdfcs.append((c, q))
    return lands, rocks, mdfcs, spells, medallions


def set_typed_reach(lands, identity):
    """TYPED_REACH : couleurs atteintes par type de basique (Forest, Island...) dans les terrains du deck."""
    # shortcut: cibles des fetchs typées lues dans le deck d'origine, pas dans la configuration essayée par
    # l'optimisation ; à revoir si elle retire des doubles typés que des fetchs gardées comptaient
    TYPED_REACH[0] = {}
    reach = {}
    for c, _q in lands.values():
        for t in land_basic_types(c):
            reach.setdefault(t, set()).update(land_colors(c, identity))
    TYPED_REACH[0] = reach


def set_land_modes(args, prefs, cards, lands, spells, dire):
    """Modes du deck (sans basiques, sans dégâts, bi-lands engagés) et règles de terrains (--biland, bannis)."""
    BASIC_SEARCHERS[0] = sum(q for c, q in spells if basic_specific_searcher(c))
    TYPED_SEARCHERS[0] = sum(q for c, q in spells if typed_search_types(c))
    TYPED_TARGETS[0] = set().union(*[typed_search_types(c) for c, q in spells]) if spells else set()
    had_basics_in_deck = any(is_basic(c) and q > 0 for c, q in lands.values())
    auto_nb = BASIC_SEARCHERS[0] <= 1 and TYPED_SEARCHERS[0] >= 2 and not had_basics_in_deck and not args.avec_basiques
    NO_BASICS[0] = bool(args.sans_basiques or auto_nb)
    NO_PAIN[0] = bool(args.sans_degats)
    BI_ENGAGES[0] = args.bilands_engages
    deck_land_rules(args, prefs)
    for n in sorted(BANNED_LANDS - set(cards)):
        dire("warn", f"  terrains_bannis : « {n} » ne correspond à aucune carte (faute de frappe ?)")
    if NO_BASICS[0]:
        dire(
            "info",
            "  Mode SANS TERRAINS DE BASE"
            + (
                " (automatique : le ramp cherche par type, "
                f"{TYPED_SEARCHERS[0]} sort(s) contre {BASIC_SEARCHERS[0]} « basic land » ; --avec-basiques pour l'éviter)"
                if auto_nb and not args.sans_basiques
                else " (--sans-basiques)"
            )
            + f" : duals/triomes/shocks cherchables ({', '.join(sorted(TYPED_TARGETS[0])) or '—'}) favorisés.",
        )


def analysis_report(deck_name, args, identity, lands, spells, rocks, medallions, mn, src, ideal, tgt, syn):
    """Début du rapport (vue d'ensemble, couleurs, synergies) et {couleur : sources / cible}."""
    pip_total, avg_mv, n_ramp, rec_lands = (mn[k] for k in ("pip_total", "avg_mv", "n_ramp", "terrains"))
    total_cards = sum(q for _, q in spells) + sum(q for _, q in lands.values())
    n_lands = sum(q for _, q in lands.values())
    n_basics = sum(q for c, q in lands.values() if is_basic(c))
    # ----------------------------------------------------------------
    # rapport : données seulement (nombres, noms) ; la mise en forme est dans vues/texte.py
    rap = {
        "deck": deck_name,
        "identite": [COLOR_NAMES[c] for c in COLORS if c in identity],
        "commandant_option": args.commander,
        "vue": {
            "cartes": total_cards,
            "terrains": n_lands,
            "basiques": n_basics,
            "cailloux": sum(q for c, q in rocks if not is_leyline_guildpact(c)),
            "leyline": sum(q for c, q in rocks if is_leyline_guildpact(c)),
            "medaillons": [c["name"] for c, _ in medallions],
            "medaillons_qte": sum(q for _, q in medallions),
            "mv_moyenne": avg_mv,
            "ramp": n_ramp,
            "terrains_conseilles": rec_lands,
        },
    }
    rap["couleurs"] = []
    status_col = {}
    for col in COLORS:
        if col not in identity and pip_total[col] == 0:
            continue
        ratio = src[col] / tgt[col] if tgt[col] else 99
        status_col[col] = ratio
        rap["couleurs"].append(
            {
                "nom": COLOR_NAMES[col],
                "symboles": pip_total[col],
                "ideal": ideal[col],
                "cible": tgt[col],
                "sources": src[col],
                "ratio": ratio,
                "verdict": color_verdict(ratio, pip_total[col]),
            }
        )
    rap["synergies"] = {
        "familles": [
            {"nom": k, "forcee": v["forced"], "cartes": v["refs"], "terrains": v["lands"], "bonus": v["scale"]}
            for k, v in syn["fam"].items()
        ],
        "effets": [
            {"effet": key, "force": syn[key]["forced"], "cartes": syn[key]["refs"], "bonus": syn[key]["scale"]}
            for key in ("landfall", "lifeloss", "lifegain")
            if syn[key]
        ],
        "mots_cles": list(KEYWORDS),
    }
    return rap, status_col


def available_basic_types(lands, identity):
    """Types de basiques (Forest, Island...) présents ou cherchables dans ce deck."""
    avail_types = {t for t, col in BASIC_TYPE_COLOR.items() if col in identity}
    for c, _q in lands.values():
        avail_types |= set(re.findall(r"\b(Plains|Island|Swamp|Mountain|Forest)\b", c["type"]))
        if is_basic(c):
            avail_types |= {t for t in BASIC_TYPE_COLOR if t.lower() == c["name"].lower()}
        for mm in re.finditer(r"Each land is an? (Plains|Island|Swamp|Mountain|Forest) in addition", c["text"]):
            avail_types.add(mm.group(1))
    return avail_types


def split_lands(lands, locked_excluded, libre_free, libre, snow_lock, identity):
    """Terrains du deck verrouillés et déplaçables par l'optimisation, et basiques neige gardés par couleur."""
    locked, movable = {}, {}
    snow_basic_q = Counter()
    for key, (c, q) in lands.items():
        if key in locked_excluded:
            locked[key] = (c, q)
        elif (libre or key in libre_free) and not is_basic(c) and key not in LIBRE_KEEP:
            movable[key] = (c, q)
        elif snow_lock and is_snow(c):
            locked[key] = (c, q)
            if is_basic(c) and basic_color(c):
                snow_basic_q[basic_color(c)] += q
        elif (
            is_basic(c)
            or (is_fixing(c) and land_colors(c, identity))
            or (not land_colors(c, identity) and (is_vanilla_colorless(c) or off_identity_mana(c)))
        ):
            movable[key] = (c, q)
        else:
            locked[key] = (c, q)
    return locked, movable, snow_basic_q


def fixed_sources(locked, rocks, mdfcs, identity):
    """Sources fixes par couleur (pondérées) et sources distinctes possibles (fetchs exclues, mo.land_caps)."""
    fixed_k = dict.fromkeys(COLORS, 0.0)
    fixed_n = dict.fromkeys(COLORS, 0)
    for c, q in locked.values():
        w = mo.STATUS_WEIGHT[land_status(c)] * source_mult(c)
        for col in land_colors(c, identity):
            fixed_k[col] += w * q
            if fetch_spec(c) is None:
                fixed_n[col] += q
    for c, q in rocks + mdfcs:
        for col in produced_colors(c, identity):
            fixed_n[col] += q
    for c, q in rocks:
        for col in produced_colors(c, identity):
            fixed_k[col] += q
    for c, q in mdfcs:
        for col in produced_colors(c, identity):
            fixed_k[col] += 0.5 * q
    return fixed_k, fixed_n


def spell_groups(spells, cmds, identity):
    """Groupes de sorts de la simulation (symboles exigés, MV, poids ; commandant pesé triple)."""
    spell_list = []
    for c, q in spells:
        cmc = round(c["cmc"])
        if cmc < 1:
            continue
        w = q / (1 + 0.1 * cmc) * (3.0 if any(c is m for m in cmds) else 1.0)
        spell_list.append({"pips": hard_pips(c["cost"], identity), "cmc": cmc, "weight": w})
    return mo.build_groups(spell_list)


def simulated_commander(cmds, identity):
    """Commandant lancé par la simulation, ses couleurs produites et sa source ((couleurs, tour) ou None)."""
    # commandant qui produit du mana (The Unluckiest Planeswalker, Arzakon...) : une source de plus après son tour
    # shortcut: partenaires, la simulation ne lance qu'un commandant (celui qui produit du mana, le moins cher) ; à
    # affiner si les simulations le demandent
    producers = [m for m in cmds if produced_colors(m, identity)]
    cmd = min(producers or cmds, key=lambda m: m["cmc"]) if cmds else None
    cmd_cols = frozenset(produced_colors(cmd, identity)) if cmd else frozenset()
    cmd_src = (cmd_cols, mo.commander_turn(hard_pips(cmd["cost"], identity), cmd["cmc"])) if cmd_cols else None
    return cmd, cmd_cols, cmd_src


def basic_ramp_count(spells):
    """Sorts de ramp qui cherchent un terrain de base (ou un type de basique) dans la bibliothèque."""
    return sum(
        q
        for c, q in spells
        if re.search(
            r"search your library for[^.]*\b(basic land|Plains|Island|Swamp|Mountain|Forest)\b",
            c["text"],
            re.IGNORECASE,
        )
    )


def swaps_report(lands, locked, cur, card_of, orig_cfg, final_cfg, cuts, adds, scores, syn, identity):
    """Section « échanges » du rapport : scores avant / après (scores), multicolores, familles, fetchs et PV,
    retraits et ajouts."""
    score_before, score_after = scores

    def n_multi(cfg):
        return sum(q for nm, q in cfg.items() if nm in card_of and len(land_colors(card_of[nm], identity)) >= 2) + sum(
            q for c, q in locked.values() if len(land_colors(c, identity)) >= 2
        )

    cut_counts = Counter(c["name"] for c in cuts)
    add_counts = Counter(c["name"] for c in adds)
    add_card = {c["name"]: c for c in adds}
    return {
        "score_avant": score_before,
        "score_apres": score_after,
        "multicolores": [n_multi(orig_cfg), n_multi(final_cfg)],
        "familles": [
            {
                "nom": k,
                "avant": sum(q for c, q in lands.values() if family_of(c) == k),
                "apres": sum(q for c, q in cur.values() if family_of(c) == k),
            }
            for k in syn["fam"]
        ],
        "fetch_pv": (
            {
                "fetch": [
                    sum(q for c, q in lands.values() if fetch_spec(c)),
                    sum(q for c, q in cur.values() if fetch_spec(c)),
                ],
                "pv": [
                    sum(q for c, q in lands.values() if loses_life(c)),
                    sum(q for c, q in cur.values() if loses_life(c)),
                ],
            }
            if syn["landfall"] or syn["lifeloss"] or syn["lifegain"]
            else None
        ),
        "retraits": [{"nom": nm, "qte": n} for nm, n in sorted(cut_counts.items())],
        "ajouts": [{"nom": nm, "qte": n, "desc": describe(add_card[nm], syn)} for nm, n in sorted(add_counts.items())],
    }


def sources_after(cur, rocks, mdfcs, identity, needs, status_col, src, pip_total):
    """Sources par couleur avant / après les échanges, et couleurs sous- ou sur-alimentées après."""
    src_new = count_sources(cur, rocks, mdfcs, identity)
    _, tgt_new = targets(needs, src_new)
    fed = {"SOUS-ALIMENTÉE": [], "sur-alimentée": []}  # après échanges : ligne d'état de l'écran
    rows = []
    for col in COLORS:
        if col in status_col:
            verdict = color_verdict(src_new[col] / tgt_new[col] if tgt_new[col] else 99, pip_total[col])
            fed.get(verdict, []).append(COLOR_NAMES[col])
            rows.append(
                {
                    "nom": COLOR_NAMES[col],
                    "avant": src[col],
                    "apres": src_new[col],
                    "cible": tgt_new[col],
                    "verdict": verdict,
                }
            )
    return rows, fed


def final_basics(cur, identity, n_basics):
    """Terrains de base de la liste proposée par couleur de l'identité, ou None si le deck n'en a ni avant ni après."""
    return (
        [
            {
                "nom": BASIC_FOR_COLOR[c],
                "qte": sum(q for cc, q in cur.values() if is_basic(cc) and basic_color(cc) == c),
            }
            for c in COLORS
            if c in identity
        ]
        if n_basics or any(is_basic(c) for c, q in cur.values())
        else None
    )


def simulation_report(args, lands, cur, rocks, identity, groups, commander, demand, dire):
    """Section « simulation » du rapport : parties simulées avant / après (args.sims), ou None sans simulation."""
    # --- Simulation ---
    sim = None
    if args.sims > 0:
        t0 = time.time()
        res_b = mo.simulate(
            build_library(lands, rocks, identity, args.taille), groups, commander, demand, args.sims, args.seed
        )
        res_a = mo.simulate(
            build_library(cur, rocks, identity, args.taille), groups, commander, demand, args.sims, args.seed
        )
        dire("muted", f"  simulation : {time.time() - t0:.1f} s")
        rows = [("Sorts jouables à leur courbe (pondéré)", "castable", True, "pct")]
        if commander:
            t = res_a["commander_turn"]
            rows += [
                (f"Commandant jouable au tour {t}", "commander_on_curve", True, "pct"),
                (f"Commandant jouable au tour {t + 1}", "commander_plus1", True, "pct"),
            ]
        rows += [
            ("≥ 4 terrains au tour 4", "four_lands_t4", True, "pct"),
            ("Mana disponible au tour 4 (moyenne)", "mana_t4", True, "num"),
            ("Couleur manquante au tour 5", "color_screw_t5", False, "pct"),
            ("Terrain manqué avant le tour 5", "missed_drop", False, "pct"),
        ]
        sim = {
            "parties": args.sims,
            "lignes": [
                {
                    "metrique": label,
                    "avant": res_b[key],
                    "apres": res_a[key],
                    "plus_haut_mieux": higher_better,
                    "type": kind,
                }
                for label, key, higher_better, kind in rows
            ],
        }
    return sim


def run(
    args,
    entries,
    deck_name,
    cards,
    alias,
    prefs,
    keep=None,
    refuse=frozenset(),
    trim=None,
    basics=None,
    *,
    dire,
    workers=None,
):
    """Analyse + optimisation de la manabase d'une liste (entries : parse_lines) ; rend le rapport (texte et
    JSON) et la liste proposée, que le contrôleur écrit. prefs : choix de cartes (controleurs/config.load_choix).
    dire(niveau, texte) : messages de progression et avertissements, affichés par la vue (vues/messages.py).
    EntreeInvalideError (commandant introuvable, identité vide) : le contrôleur l'affiche et arrête.
    Relançable dans le même processus (KEYWORDS repart de zéro) : l'écran des terrains
    (LandSession) relance avec keep ({nom minuscule : quantité minimale} gardée), refuse (noms
    minuscules jamais ajoutés pendant cette session) et trim (nombre de terrains à retirer, au-dessus du
    plafond ; relance de l'écran : aucun terrain ajouté pour compléter le deck, c'est le rôle de l'équilibrage).
    basics : {basique minuscule : nombre exact} réglé à l'écran (touches + / -), ni plus ni moins."""
    keep, basics = keep or {}, basics or {}
    KEYWORDS[:] = list(dict.fromkeys(k.strip().lower() for k in args.mot_cle if k.strip()))
    TRIBAL[:] = [] if args.no_tribal else [t.strip().lower() for t in args.tribal if t.strip()]
    stem = Path(deck_name).stem
    # terrains imposés (et planchers de basiques) retirés de ce deck avec la touche r de l'écran
    retired = {n.lower() for n in prefs["terrains_retires"].get(stem, [])}
    # touche e : jamais proposés pour ce deck, traités comme un refus permanent (les autres decks gardent le terrain)
    refuse = set(refuse) | {n.lower() for n in prefs["terrains_exclus"].get(stem, [])}
    deck = resolve_deck(entries, cards, alias, dire)

    cmds, identity, legal_ids = deck_identity(args, cards, alias, deck, dire)

    lands, rocks, mdfcs, spells, medallions = classify_deck(deck)
    if TRIBAL:  # mot-clé token : les types que le deck soutient comptent comme le tribal déclaré
        cited = {t: n for t, n in cited_creature_types([c for c, _ in spells] + cmds).items() if t not in TRIBAL}
        TRIBAL.extend(sorted(cited))
        if cited and "token" in KEYWORDS:
            dire(
                "info",
                "  Jetons du tribal, types aussi soutenus par le deck : "
                + ", ".join(f"{t.capitalize()} ({n})" for t, n in sorted(cited.items())),
            )
    n_lands = sum(q for _, q in lands.values())
    n_basics = sum(q for c, q in lands.values() if is_basic(c))

    # --- Taille visée du deck (sans commandant) : repères adaptés ---
    in_list = {id(find_card(cards, alias, e["name"])) for e in entries if e["name"] is not None}
    cmds_in_list = [m for m in cmds if id(m) in in_list]  # commandants écrits dans le deck : hors des 99
    deck_cards = sum(e["qty"] for e in entries if e["name"] is not None) - len(cmds_in_list)
    if args.taille is None:
        args.taille = default_size(deck_cards)
    scale = deck_scale(args.taille)

    mn = mana_needs(spells, identity, scale)
    pip_total, needs, rec_lands = (mn[k] for k in ("pip_total", "needs", "terrains"))
    set_typed_reach(lands, identity)
    src = count_sources(lands, rocks, mdfcs, identity)
    ideal, tgt = targets(needs, src)

    # --- Synergies ---
    syn = detect_synergies(args, lands, spells, scale)
    set_land_modes(args, prefs, cards, lands, spells, dire)

    rap, status_col = analysis_report(
        deck_name, args, identity, lands, spells, rocks, medallions, mn, src, ideal, tgt, syn
    )

    # --- Contexte d'exclusion ---
    avail_types = available_basic_types(lands, identity)
    ctx = {
        "cmds": cmds,
        "tribal": args.tribal,
        "no_tribal": args.no_tribal,
        "spells": spells,
        "avail_types": avail_types,
        "families": set(syn["fam"]),
        "lifeloss_on": bool(syn["lifeloss"]),
        "scale": scale,
    }

    # --- Candidats à l'ajout ---
    deck_names = {c["name"].lower() for _, c in deck}
    candidates, excl = candidate_lands(
        cards, set(lands), identity, ctx, syn, args.allow_game_changers, args.sans_dependance_types, legal_ids
    )
    candidates = [c for c in candidates if c["name"].lower() not in refuse]
    deck_basics = Counter()
    for c, q in lands.values():
        if is_basic(c) and basic_color(c):
            deck_basics[BASIC_FOR_COLOR[basic_color(c)]] += q
    extras = utility_lands(
        cards,
        deck_names | {c["name"].lower() for c in candidates} | set(refuse),
        identity if legal_ids is None else legal_ids,
        ctx,
        deck_basics,
    )

    locked_excluded = {}
    libre_free = set()
    for key, (c, _q) in lands.items():
        if not is_basic(c):
            reason = land_exclusion(c, ctx, proposal=False)
            if reason:
                locked_excluded[key] = reason
    # Terrains INTERDITS déjà dans le deck : on n'hésite pas à les remplacer (ils sont
    # retirés, leurs places repartent dans l'optimisation) ; les autres exclusions
    # (règles de prudence) restent verrouillées.
    dropped = {k: lands[k] for k, r in locked_excluded.items() if r.startswith("interdit")}
    rap["retires"] = [{"nom": c["name"], "qte": q, "raison": locked_excluded[k]} for k, (c, q) in dropped.items()]
    rap["remplacables"] = []
    dropped_q = sum(q for c, q in dropped.values())
    for k in dropped:
        del locked_excluded[k]
        del lands[k]
    n_lands -= dropped_q
    # --libre : ces terrains restent dans le deck mais deviennent remplaçables ; les terrains Thriving sont
    # toujours remplaçables (jamais proposés, jamais verrouillés) ; touche d de l'écran : ce terrain, pour ce deck
    unlocked = {n.lower() for n in prefs["terrains_deverrouilles"].get(stem, [])}
    for key in [
        k for k in locked_excluded if k not in LIBRE_KEEP and (args.libre or k.startswith("thriving ") or k in unlocked)
    ]:
        rap["remplacables"].append(
            {
                "nom": lands[key][0]["name"],
                "raison": locked_excluded[key],
                "libre": bool(args.libre),
                "deverrouille": key in unlocked,
            }
        )
        del locked_excluded[key]
        libre_free.add(key)
    rap["exclus"] = [{"raison": reason, "terrains": n} for reason, n in excl.most_common()]
    rap["verrouilles"] = [{"nom": lands[key][0]["name"], "raison": reason} for key, reason in locked_excluded.items()]
    fam_counts = Counter(family_of(c) for c in candidates if family_of(c))
    if fam_counts:
        dire(
            "muted",
            "  Candidats de familles actives : " + ", ".join(f"{k.capitalize()} {n}" for k, n in fam_counts.items()),
        )
    # le texte (et la raison d'un 0) est dans vues/texte.py ; extras : section « Terrains utilitaires » de l'écran
    rap["candidats"] = {
        "n": len(candidates),
        "fetchs": sum(1 for c in candidates if fetch_spec(c)),
        "couleurs": len(identity),
        "utilitaires": len(extras),
        "interactif": bool(args.interactif),
        "ecartes": [[r, n] for r, n in excl.most_common(3)],
    }
    rap["terrains_utilitaires"] = [{"nom": n, "raison": why} for n, why in extras[:UTILITY_REPORTED]]

    # --- Taille / basiques ---
    deck_size0 = sum(e["qty"] for e in entries if e["name"] is not None)
    deck_size0 -= len(cmds_in_list)
    deck_size0 -= dropped_q
    orig_missing = max(0, args.taille - deck_size0) if trim is None else 0
    # Plafond : terrains conseillés + land_extra, sauf synergie landfall
    missing_wanted = orig_missing
    land_cap = None
    if not syn["landfall"]:
        land_cap = rec_lands + scale.land_extra
        orig_missing = max(0, min(orig_missing, land_cap - n_lands))
    if not identity:
        raise EntreeInvalideError("Identité vide : impossible d'optimiser.")

    dire("info", f"\nOptimisation (recuit simulé × {args.restarts} essais, {args.iterations} itérations)...")
    card_of, opts = {}, []
    n_snow = count_refs(spells, r"\b[Ss]now\b")
    snow_lock = n_snow >= scale.min_snow_cards
    if snow_lock:
        sl = [c["name"] for c, q in lands.values() if is_snow(c)]
        if sl:
            dire("muted", f"  Synergie neige ({n_snow} cartes) : {len(sl)} terrain(s) neige verrouillé(s).")
    locked, movable, snow_basic_q = split_lands(lands, locked_excluded, libre_free, args.libre, snow_lock, identity)

    def add_opt(key, c, max_qty, *, allowed, basic=False):
        card_of[key] = c
        cols = frozenset(land_colors(c, identity))
        opts.append(
            {
                "name": key,
                "colors": cols,
                "status": "untapped" if basic else land_status(c),
                "max_qty": max_qty,
                "allowed_in": allowed,
                "basic": basic,
                "mult": 1.0 if basic else source_mult(c),
                "fetch": not basic and fetch_spec(c) is not None,
                "bonus": 0.0 if basic else land_bonus(c, syn),
            }
        )

    for col in COLORS:
        if col in identity:
            nm = BASIC_FOR_COLOR[col].lower()
            # basique refusé à l'écran : plus d'ajout, ses copies du deck restent possibles
            cap = movable[nm][1] if nm in movable else 0
            add_opt(
                nm,
                movable[nm][0] if nm in movable else make_basic_card(col),
                basics[nm] if nm in basics else 0 if NO_BASICS[0] else cap if nm in refuse else None,
                allowed=True,
                basic=True,
            )
    for key, (c, _q) in movable.items():
        if key in card_of:
            continue
        if is_basic(c):
            add_opt(key, c, None, allowed=bool(land_colors(c, identity)), basic=True)
        else:
            add_opt(
                key,
                c,
                1,
                allowed=bool(land_colors(c, identity)) or bool(family_of(c) in ctx["families"]) or bool(keyword_hit(c)),
            )
    for c in candidates:
        key = c["name"].lower()
        if key not in card_of:
            add_opt(key, c, 1, allowed=True)

    orig_cfg = {k: q for k, (c, q) in movable.items()}
    if NO_BASICS[0]:  # les basiques « libres » du deck sont remplacés, pas conservés
        for k in [k for k in orig_cfg if is_basic(card_of[k]) and k not in basics]:
            orig_missing += orig_cfg.pop(k)
    n_slots = sum(orig_cfg.values()) + orig_missing
    init_cfg = dict(orig_cfg)
    id_cols = [c for c in COLORS if c in identity]
    if NO_BASICS[0]:  # départ : les meilleurs terrains multicolores (le recuit affine ensuite)
        starters = sorted(
            (o for o in opts if not o["basic"] and o["max_qty"] == 1 and o["name"] not in init_cfg and o["colors"]),
            key=lambda o: (-len(o["colors"]), -o["bonus"]),
        )
        for o in starters[:orig_missing]:
            init_cfg[o["name"]] = 1
    else:
        for i in range(orig_missing):
            nm = BASIC_FOR_COLOR[id_cols[i % len(id_cols)]].lower()
            init_cfg[nm] = init_cfg.get(nm, 0) + 1
    # Plancher de basiques : TOUJOURS appliqué à chaque couleur de l'identité (même si la liste
    # n'a aucun basique au départ), relevé selon le nombre de cartes qui cherchent des basiques
    # (Cultivate, Kodama's Reach, Gatecreeper Vine...).
    n_basic_searchers = BASIC_SEARCHERS[0]
    if NO_BASICS[0]:
        floor_per_color = 0
        min_cfg = {BASIC_FOR_COLOR[col].lower(): 0 for col in id_cols}
        dire("muted", "  Plancher de basiques : aucun (mode sans basiques).")
    else:
        floor_per_color = max(scale.min_basics_per_color, math.ceil(1.5 * n_basic_searchers / max(1, len(id_cols))))
        min_cfg = {BASIC_FOR_COLOR[col].lower(): max(0, floor_per_color - snow_basic_q[col]) for col in id_cols}
        dire(
            "muted",
            f"  Plancher de basiques : {floor_per_color} par couleur "
            f"({n_basic_searchers} carte(s) du deck cherchent des terrains de base).",
        )
    for nm_ in retired & set(min_cfg):  # plancher retiré de ce deck (touche r)
        min_cfg[nm_] = 0
    for nm_, n_ in prefs["planchers"].get(stem, {}).items():  # plancher fixé à la main (touche p)
        if nm_.lower() in min_cfg:
            min_cfg[nm_.lower()] = n_
    floor = {nm_: mn_ for nm_, mn_ in min_cfg.items() if mn_}
    floor_shown = dict(min_cfg)
    for k_, q_ in keep.items():  # choix gardés à l'écran des terrains
        if k_ in card_of:
            min_cfg[k_] = max(min_cfg.get(k_, 0), q_)
    min_cfg.update(basics)  # nombre réglé à l'écran : passe avant plancher et choix gardés
    for nm_, mn_ in min_cfg.items():  # le départ respecte déjà le plancher
        if init_cfg.get(nm_, 0) < mn_:
            need = mn_ - init_cfg.get(nm_, 0)
            for _ in range(need):
                if not take_one_from_donor(init_cfg, min_cfg, nm_):
                    break
                init_cfg[nm_] = init_cfg.get(nm_, 0) + 1

    empty = cap_basics(init_cfg, basics, opts)  # départ au-dessus du nombre réglé (relance qui comble)
    n_slots -= empty  # place sans terrain pour la remplir : utilitaires, équilibrage
    orig_missing = max(0, orig_missing - empty)

    # Noir : Urborg et Bojuka Bog ; Vert : Yavimaya
    forced_lands = (FORCED_B_LANDS if "B" in legal_ids else []) + (FORCED_G_LANDS if "G" in legal_ids else [])
    # Maze's End : imposé dès que le deck contient assez de Gates (10 noms différents) pour gagner
    gate_names = {
        c["name"] for c, q in lands.values() if re.search(r"\bGate\b", c["type"].split("—")[-1]) and "—" in c["type"]
    }
    gate_pool = set(gate_names) | {
        c["name"] for c in candidates if "—" in c["type"] and re.search(r"\bGate\b", c["type"].split("—")[-1])
    }
    # Gates déjà au deck, ou famille Gate active avec assez de Gates différents disponibles
    maze_forced = len(gate_names) >= MAZE_MIN_GATES or ("gate" in syn["fam"] and len(gate_pool) >= MAZE_MIN_GATES)
    # [[Cartes/Maze's End]] : imposé à partir de MAZE_MIN_GATES Gates (condition de victoire)
    if maze_forced:
        forced_lands = forced_lands + ["maze's end"]
        dire(
            "info",
            f"  {len(gate_pool)} Gates de noms différents disponibles : Maze's End est imposé (condition de victoire).",
        )
    # [[Cartes/Gond Gate]] : imposé dans tout deck Gate (Gates dégagées en entrant + toutes leurs couleurs)
    if "gate" in syn["fam"] or gate_names:
        forced_lands = forced_lands + ["gond gate"]
    forced_lands = forced_lands + [n for n in sorted(FORCE_BILANDS) if n not in forced_lands]
    forced_lands = [n for n in forced_lands if n not in retired and n not in refuse]
    imposed = []  # (nom, raison) : section « Imposés » de l'écran
    if forced_lands:
        for fnm in forced_lands:
            if fnm in lands:
                imposed.append(lands[fnm][0]["name"])
                if fnm in movable:
                    min_cfg[fnm] = 1
                continue
            fc = find_card(cards, alias, fnm)
            if fc is None or not fc["legal"]:
                dire("warn", f"Terrain imposé introuvable ou illégal : {fnm}")
                continue
            if fnm not in card_of:
                add_opt(fnm, fc, 1, allowed=True)
            min_cfg[fnm] = 1
            take_one_from_donor(init_cfg, min_cfg, fnm)
            init_cfg[fnm] = 1
            imposed.append(fc["name"])
            dire("info", f"  Terrain imposé : {fc['name']}")
    excess = trim or 0  # écran des terrains : terrains au-dessus du plafond
    trimmed, lowered = trim_slots(
        init_cfg, min_cfg, excess, {v.lower() for v in BASIC_FOR_COLOR.values()} - set(basics)
    )

    fixed_k, fixed_n = fixed_sources(locked, rocks, mdfcs, identity)

    groups = spell_groups(spells, cmds, identity)
    N = args.taille
    cmd, cmd_cols, cmd_src = simulated_commander(cmds, identity)

    ramp_basic = basic_ramp_count(spells)
    n_lands_total = sum(q for c, q in locked.values()) + n_slots
    floor_ratio = min(BASIC_RAMP_CAP, BASIC_RAMP_STEP * ramp_basic)
    min_basics = math.ceil(n_lands_total * floor_ratio - 1e-9)
    limits = [{"names": {o["name"] for o in opts if o["basic"]}, "min": min_basics}]

    # poids : une fetch en trop coûte plus que son bonus de synergie + tout le score (au plus 1)
    def weight_of(names):
        return (1.0 + max(o["bonus"] for o in opts if o["name"] in names)) / mo.LIB_FORCED_PENALTY

    limits += basic_fetch_limits(opts, card_of, locked, spells, weight_of)
    limits += typed_fetch_limits(opts, card_of, locked, weight_of)
    colorless_fam = {
        o["name"]
        for o in opts
        if not o["colors"] and not o["basic"] and (family_of(card_of[o["name"]]) or keyword_hit(card_of[o["name"]]))
    }
    if colorless_fam:
        limits.append({"names": colorless_fam, "max": scale.family_colorless_max})
    if ramp_basic:
        dire(
            "muted",
            f"  {ramp_basic} sort(s) de ramp cherchant des basiques : plancher de "
            f"{min_basics} terrain(s) de base ({floor_ratio:.1%} des {n_lands_total}).",
        )

    t0 = time.time()
    final_cfg, score_after, _, _ = mo.best_of_restarts(
        {
            "opts": opts,
            "fixed_k": fixed_k,
            "groups": groups,
            "N": N,
            "init": init_cfg,
            "min_counts": min_cfg,
            "orig": orig_cfg,
            "iters": args.iterations,
            "limits": limits,
            "multi_bonus": args.bonus_multi,
            "fixed_n": fixed_n,
            "cmd_src": cmd_src,
        },
        range(args.seed, args.seed + args.restarts),
        workers,
    )
    contrib = {o["name"]: dict.fromkeys(o["colors"], mo.STATUS_WEIGHT[o["status"]] * o["mult"]) for o in opts}

    def score(cfg):
        return mo.exact_score(
            groups,
            N,
            mo.effective_sources(cfg, contrib, fixed_k),
            caps=mo.land_caps(cfg, opts, fixed_n),
            cmd_src=cmd_src,
            k_fetch=mo.fetch_k(cfg, opts),
        )

    score_before = score(orig_cfg)
    dire("muted", f"  terminé en {time.time() - t0:.1f} s")

    demand = [c for c in COLORS if c in identity and pip_total[c] > 0]
    commander = None
    if cmd is not None:
        commander = {"pips": hard_pips(cmd["cost"], identity), "cmc": round(cmd["cmc"]), "produced": cmd_cols}
    # Garde-fou : les terrains du deck restent (complétés des terrains imposés) si l'échange fait baisser le score
    # exact ou les sorts jouables à leur courbe au-delà du bruit. Plancher de basiques et limites de fetchs sont
    # des réglages par défaut : ils ne s'imposent pas aux terrains d'origine ; les choix de l'utilisateur, si.
    auto_floor = set() if NO_BASICS[0] else {BASIC_FOR_COLOR[col].lower() for col in id_cols}
    hand_floor = {nm_.lower() for nm_ in prefs["planchers"].get(stem, {})}
    hard_min = {k: v for k, v in min_cfg.items() if k not in auto_floor or k in keep or k in basics or k in hand_floor}
    fallback = guard_start(orig_cfg, hard_min, sum(final_cfg.values()), opts, score) if final_cfg != orig_cfg else None
    if fallback is not None and fallback != final_cfg:
        score_fb = score(fallback)
        worse = score_after < score_fb
        if args.sims > 0 and not worse:

            def castable(cfg):
                lib = dict(locked) | {nm: (card_of[nm], q) for nm, q in cfg.items() if q > 0}
                return mo.simulate(
                    build_library(lib, rocks, identity, args.taille), groups, commander, demand, args.sims, args.seed
                )["castable"]

            worse = castable(final_cfg) < castable(fallback) - GUARD_NOISE
        if worse:
            dire(
                "info",
                "  Garde-fou : l'échange proposé fait baisser le score ou les sorts jouables à leur courbe, "
                "les terrains du deck sont gardés.",
            )
            final_cfg, score_after = fallback, score_fb

    cur = dict(locked)
    for nm, q in final_cfg.items():
        if q > 0:
            cur[nm] = (card_of[nm], q)
    cuts, adds = [], []
    for nm in sorted(set(orig_cfg) | set(final_cfg)):
        d = final_cfg.get(nm, 0) - orig_cfg.get(nm, 0)
        if d < 0:
            cuts += [card_of[nm]] * (-d)
        elif d > 0:
            adds += [card_of[nm]] * d

    scores = (score_before, score_after)
    rap["echanges"] = swaps_report(lands, locked, cur, card_of, orig_cfg, final_cfg, cuts, adds, scores, syn, identity)

    rap["avant_apres"], fed = sources_after(cur, rocks, mdfcs, identity, needs, status_col, src, pip_total)

    rap["taille"] = {
        "cartes": deck_size0,
        "cible": args.taille,
        "en_trop": excess,
        "retires": trimmed,
        "basiques_baisses": [{"nom": card_of[k]["name"], "qte": n} for k, n in Counter(lowered).items()],
        "manquantes": missing_wanted,
        "ajoutes": orig_missing,
        "terrains_conseilles": rec_lands,
        "marge": scale.land_extra,
        "plafond": land_cap,
    }

    # --- Utilitaires de mana : s'il reste de la place dans le deck ---
    util_adds = []
    rap["utilitaires"] = None
    room = missing_wanted - orig_missing
    if room > 0:
        util_adds = propose_utilities(
            cards,
            deck_names | set(refuse),
            identity,
            spells,
            medallions,
            room,
            args.allow_game_changers,
            KEYWORDS,
            legal_ids,
            rs.deck_rule(cmds),
        )
        rap["utilitaires"] = {
            "places": room,
            "ajouts": [{"nom": c["name"], "mv": int(c["cmc"]), "desc": utility_label(c, identity)} for c in util_adds],
        }
        if util_adds:
            rocks = rocks + [(c, 1) for c in util_adds if produced_colors(c, identity) or is_leyline_guildpact(c)]
            rocks = [({**c, "produced": set(COLORS)} if is_leyline_guildpact(c) else c, q) for c, q in rocks]

    rap["basiques_finaux"] = final_basics(cur, identity, n_basics)

    rap["simulation"] = simulation_report(args, lands, cur, rocks, identity, groups, commander, demand, dire)

    # --- Rapport en données (affiché et écrit par le contrôleur, mis en forme par vues/texte.py) ---
    options = {k: v for k, v in vars(args).items() if k != "deck"}
    report_json = {
        "version": 1,
        "commandant": " ; ".join(m["name"] for m in cmds) or None,
        "options": options,
        "empreinte": options_hash(options),
        "rapport": rap,
    }

    def resolve(name):
        c = find_card(cards, alias, name)
        return c["name"].lower() if c else None

    def apply(cut_q, add_q):
        """(lignes, taille sans commandant) de la liste d'entrée avec ces retraits / ajouts ({nom : qté}). Les
        terrains interdits du deck sont toujours retirés."""
        to_cut = Counter({n.lower(): q for n, q in cut_q.items()})
        for c_, q_ in dropped.values():
            to_cut[c_["name"].lower()] += q_
        new_lines = build_proposed_lines(entries, resolve, to_cut, Counter(add_q))
        for m in reversed([m for m in cmds if m not in cmds_in_list]):  # homogénéisés avec le deck, puis
            new_lines.insert(0, f"1 {m['name'].replace(' // ', ' / ')}")  # sortis de la decklist (--commandant)
        return new_lines, deck_size0 - sum(cut_q.values()) + sum(add_q.values())

    cut_q, add_q = Counter(c["name"] for c in cuts), Counter(c["name"] for c in adds + util_adds)
    proposal, _ = apply(cut_q, add_q)
    desc = {c["name"]: describe(c, syn) for c in cuts + adds}
    desc.update({c["name"]: utility_label(c, identity) for c in util_adds})
    for nm_ in floor:
        desc.setdefault(card_of[nm_]["name"], "basique")
    return {
        "report_json": report_json,
        "proposal": proposal,
        "cmds": cmds,
        "cuts": cut_q,
        "adds": add_q,
        "lands": n_lands,
        "desc": desc,
        "apply": apply,
        "total": deck_size0,
        "land_cap": land_cap,
        "imposed": [
            (n, "imposé par règle (" + ("--biland" if n.lower() in FORCE_BILANDS else "manabase") + ")")
            for n in imposed
        ],
        "locked": [(d["nom"], d["raison"]) for d in rap["verrouilles"]],
        "extras": extras,
        "basics": [
            {
                "name": card_of[nm_]["name"],
                "deck": lands[nm_][1] if nm_ in lands else 0,
                "proposed": cur[nm_][1] if nm_ in cur else 0,
                "floor": fl_,
            }
            for nm_, fl_ in floor_shown.items()
        ],
        "state": f"Terrains conseillés : ~{rec_lands}"
        + "".join(f" · {k.lower()}(s) : {', '.join(v)}" for k, v in fed.items() if v),
    }


class LandSession:
    """Logique de l'écran des terrains, sans affichage (contrôleur terminal : controleurs/ecrans.terrains, plus tard le web) :
    retraits / ajouts proposés par run, tout coché au départ ; les changements cochés sont appliqués. La boucle
    suit le plafond de terrains (conseillés + 3), pas la taille du deck (les places libres ou en trop sont pour
    l'équilibrage) : au-dessus du plafond, une case « J'accepte plus de N terrains » (décochée) ; tant qu'elle
    l'est, run est relancé pour retirer le surplus (choix gardés en keep, ajouts décochés refusés pour la
    session) et l'écran revient ; si plus rien n'est retirable d'office, tous les terrains du deck sont à cocher.
    Seul Échap sort avant. ban (tous les decks), exclude (ce deck) et retire (un imposé, de ce deck et du deck :
    propositions refaites) viennent des touches b, e et r. Chaque écran validé envoie ses choix au journal.
    Aucun fichier : les touches, le journal et les choix relus avant une relance passent par store (fourni par le
    contrôleur : ban_land(n), exclude_land(stem, n), unlock_land(stem, n), set_floor(stem, n, q),
    retire_land(stem, n), journal(lignes), prefs()).
    Usage : tant que not done, afficher screen(), puis submit(coches) ; res = dernier résultat de run,
    res["proposal"] = liste choisie (lignes)."""

    def __init__(self, args, deck_name, cards, alias, res, store) -> None:
        """args : options de la manabase ; cards, alias : index ; res : résultat du premier run ; store : voir la classe."""
        self.args, self.deck_name, self.cards, self.alias, self.res = args, deck_name, cards, alias, res
        self.store = store
        self.stem = Path(deck_name).stem
        self.work: list[str] = []  # liste cochée de cet écran (lignes)
        self.keep: dict[str, Any] = {}
        self.refuse: set[str] = set()
        self.msg, self.pre = "", True
        self.option: dict[str, Any] | None = None  # case d'acceptation, cochée par la vue (option["checked"])
        self.retired: list[str] = []
        # touches b et e depuis le dernier écran validé (journal)
        self.banned: list[str] = []
        self.excluded: list[str] = []
        self.unlocked: list[str] = []  # touche d depuis le dernier écran validé
        self.basics: list[dict[str, Any]] = []  # lignes de basiques de l'écran, qty réglée par la vue (+ / -)
        self.exact: dict[str, int] = {}  # {basique minuscule : nombre exact voulu} pour les relances de la session
        self.size_loop = False  # un basique monté : retraits proposés jusqu'à la taille du deck
        self.done = False

    def deck_lands(self, lines):
        """{nom : quantité} des terrains de la liste (commandant exclu : jamais un terrain)."""
        q = Counter()
        for e in parse_lines("\n".join(lines)):
            c = find_card(self.cards, self.alias, e["name"]) if e["name"] else None
            if c and is_land(c):
                q[c["name"]] += e["qty"]
        return q

    def curve(self):
        """Courbe de mana des sorts de la liste (ni terrains ni commandant), comme à l'équilibrage : les choix de
        terrains ne la changent pas, elle sert à juger la manabase."""
        deck, mv = [], {}
        for e in parse_lines("\n".join(self.res["proposal"])):
            c = find_card(self.cards, self.alias, e["name"]) if e["name"] else None
            if c and not is_land(c) and all(c is not m for m in self.res["cmds"]):
                deck += [c["cmc"]] * e["qty"]
                mv[c["name"]] = c["cmc"]
        return {"deck": deck, "mv": mv}

    def screen(self):
        """Ce que la vue affiche : lignes d'ajout / retrait, imposés, case, message, état, cochés au départ."""
        res, cap = self.res, self.res["land_cap"]  # cap None avec la synergie landfall : pas de plafond
        if self.option is None and cap is not None and sum(self.deck_lands(res["proposal"]).values()) > cap:
            self.option = {"name": f"J'accepte plus de {cap} terrains (plafond conseillé)", "checked": False}

        def rows(qs):
            return [
                {"name": n, "qty": q, "desc": res["desc"].get(n, ""), "cats": [], "rank": None}
                for n, q in sorted(qs.items())
            ]

        self.basics = [dict(b, qty=b["proposed"]) for b in res["basics"]]
        return {
            "adds": rows(res["adds"]),
            "cuts": rows(res["cuts"]),
            "total": res["total"],
            "target": self.args.taille,
            "msg": self.msg,
            "state": res["state"],
            "lands": res["lands"],
            "preselect": self.pre,
            "option": self.option,
            "basics": self.basics,
            "curve": self.curve(),
            "imposed": [{"name": n, "desc": d, "cats": [], "rank": None} for n, d in res["imposed"]],
            "locked": [{"name": n, "desc": d, "cats": [], "rank": None} for n, d in res.get("locked", ())],
            "extras": [
                {"name": n, "desc": d, "cats": [], "rank": self.cards[n.lower()]["edhrec"]}
                for n, d in res.get("extras", ())
            ],
        }

    def ban(self, n):
        """Bannit le terrain n de la manabase pour tous les decks (touche b) ; renvoie le message à afficher."""
        self.store.ban_land(n)
        self.banned.append(n)
        return f"{n} : banni de la manabase, pour tous les decks (config/choix_cartes.json)."

    def exclude(self, n):
        """Le terrain n n'est plus proposé en ajout pour ce deck (touche e)."""
        self.store.exclude_land(self.stem, n)
        self.excluded.append(n)

    def unlock(self, n):
        """Rend remplaçable pour ce deck le terrain n, verrouillé par prudence (touche d)."""
        self.store.unlock_land(self.stem, n)
        self.unlocked.append(n)

    def floor(self, n, q):
        """Fixe à q le plancher du basique n pour ce deck (touche p)."""
        self.store.set_floor(self.stem, n, q)

    def retire(self, n):
        """Retire de ce deck le terrain imposé n (touche r)."""
        self.store.retire_land(self.stem, n)
        self.retired.append(n)

    def _journal(self, picked, retired):
        """Choix de cet écran (Échap : seulement b, e et r, déjà écrits dans config/choix_cartes.json)."""
        lignes, vus = [], set()
        for sens, props, coches in (
            ("ajout", self.res["adds"], picked[1] if picked else ()),
            ("retrait", self.res["cuts"], picked[0] if picked else ()),
        ):
            for n in props:
                action = (
                    "bannie"
                    if n in self.banned
                    else "exclue"
                    if n in self.excluded
                    else "cochee"
                    if n in coches
                    else "ignoree"
                    if picked is not None
                    else None
                )
                if action:
                    vus.add(n)
                    lignes.append({"carte": n, "sens": sens, "action": action, "precochee": self.pre})
        # imposés (hors propositions) : bannis ou retirés de ce deck
        lignes += [
            {"carte": n, "sens": "retrait", "action": a}
            for a, names in (("bannie", self.banned), ("retiree", retired), ("deverrouillee", self.unlocked))
            for n in names
            if n not in vus
        ]
        self.store.journal(lignes)
        self.banned, self.excluded = [], []

    def submit(self, picked):
        """picked : (retraits cochés, ajouts cochés), ou None (Échap : la liste d'entrée de cet écran)."""
        res, cap, retired = self.res, self.res["land_cap"], self.retired
        self.retired = []
        self._journal(picked, retired)
        if picked is None:
            res["proposal"], _ = res["apply"](Counter(), Counter())
            self.done = True
            return
        cut_q = Counter({n: res["cuts"][n] for n in picked[0]})
        add_q = Counter({n: res["adds"].get(n, 1) for n in picked[1]})  # absent : terrain utilitaire coché
        # terrain utilitaire ajouté : il ne prend la place de rien, retraits proposés jusqu'à la taille du deck
        self.size_loop |= any(n not in res["adds"] for n in picked[1])
        lowered = False
        for b in self.basics:  # + / - : ce basique au nombre voulu, quels que soient les choix cochés
            if b["qty"] == b["proposed"]:
                continue
            n = b["name"]
            d = b["qty"] - (b["deck"] - cut_q[n] + add_q[n])
            if d > 0:
                add_q[n] += d
            else:
                cut_q[n] -= d
            self.exact[n.lower()] = b["qty"]
            lowered |= b["qty"] < b["proposed"]
            self.size_loop |= b["qty"] > b["proposed"]
        for n in retired:  # imposé retiré : sort aussi du deck (plancher de basique : non)
            if n in res["adds"]:
                add_q.pop(n, None)
            elif n not in BASIC_FOR_COLOR.values():
                cut_q[n] += 1
        self.work, total = res["apply"](cut_q, add_q)
        lands = self.deck_lands(self.work)
        for n in [n for n in res["cuts"] if n not in cut_q] + list(add_q):
            if n in lands:  # double face sort / terrain : un sort pour la manabase
                self.keep[n.lower()] = lands[n]
        self.refuse |= {n.lower() for n in res["adds"] if n not in add_q}
        # retrait accepté : ne revient pas en ajout (un basique, si)
        self.refuse |= {n.lower() for n in cut_q if n not in BASIC_FOR_COLOR.values()}
        accepted = bool(self.option and self.option["checked"])
        over = 0 if cap is None or accepted else max(0, sum(lands.values()) - cap)
        size_over = max(0, total - self.args.taille) if self.size_loop and not accepted else 0
        if size_over:
            # sans elle, garder ces terrains et retirer des sorts ensuite oblige à Échap ; cochée, elle vaut
            # aussi pour le plafond de terrains
            self.option = {
                "name": f"Garder ces terrains : {total} cartes pour {self.args.taille}, sorts à retirer "
                "ensuite (équilibrage)",
                "checked": False,
            }
        unlocked, self.unlocked = self.unlocked, []
        if not over and not size_over and not retired and not lowered and not unlocked:
            res["proposal"] = self.work
            self.done = True
            return
        # basique baissé : la relance comble la place libérée (trim None) ; sinon rien n'est ajouté
        self.res = res = run(
            self.args,
            parse_lines("\n".join(self.work)),
            self.deck_name,
            self.cards,
            self.alias,
            self.store.prefs(),
            self.keep,
            self.refuse,
            trim=max(over, size_over) or (None if lowered else 0),
            basics=self.exact,
            dire=self.store.dire,
        )
        self.store.afficher(res)
        self.msg = (
            f"{total} cartes pour {self.args.taille} : retraits proposés jusqu'à la taille du deck."
            if size_over
            else f"{sum(lands.values())} terrains pour un plafond de {cap} : nouvelles propositions de retrait."
            if over
            else "Basiques réglés : propositions refaites."
            if lowered
            else "Terrain déverrouillé : propositions refaites."
            if unlocked
            else "Terrain imposé retiré : propositions refaites."
        )
        over = max(over, size_over)
        self.pre = True
        if not (res["cuts"] or res["adds"]):
            if not over:
                if not lowered:  # basique baissé : l'écran revient, les basiques restent réglables
                    self.done = True  # plus rien à proposer : run a rendu la liste choisie telle quelle
                return
            # trop de terrains et plus rien de retirable d'office (tout gardé ou imposé) : pas de sortie
            # sans Échap (ou la case cochée), tous les terrains du deck à cocher
            res["cuts"] = Counter(dict.fromkeys(sorted(self.deck_lands(self.work)), 1))
            self.pre = False
            self.msg = (
                (
                    f"{total} cartes pour {self.args.taille}"
                    if size_over
                    else f"{sum(lands.values())} terrains pour un plafond de {cap}"
                )
                + " : coche les terrains à retirer"
                + (", ou la case pour accepter" if self.option else "")
                + " (Échap garde la liste)."
            )


def parser():
    """Options de la manabase (lues par controleurs/deck.py ; leur aide est aussi celle du menu du lanceur)."""
    ap = argparse.ArgumentParser(
        prog="lanceur.py manabase", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("deck")
    ap.add_argument("--commander", metavar="NOM", help="Commandant : fixe l'identité couleur")
    ap.add_argument(
        "--taille",
        type=int,
        default=None,
        metavar="N",
        help="Taille cible du deck sans commandant (défaut 99 ; terrains et sources s'adaptent)",
    )
    ap.add_argument("--sims", type=int, default=5000, metavar="N", help="Parties simulées (défaut 5000, 0 = aucune)")
    ap.add_argument(
        "--iterations", type=int, default=10000, metavar="N", help="Itérations du recuit simulé (défaut 10000)"
    )
    ap.add_argument("--restarts", type=int, default=8, metavar="N", help="Essais indépendants, en parallèle (défaut 8)")
    ap.add_argument("--seed", type=int, default=1, metavar="N", help="Graine aléatoire")
    ap.add_argument(
        "--bonus-multi",
        type=float,
        default=MULTI_BONUS,
        metavar="X",
        help="Bonus par couleur supplémentaire d'un terrain (défaut 0.100)",
    )
    ap.add_argument(
        "--tribal", action="append", default=[], metavar="TYPE", help="Autorise les terrains d'un type de créature"
    )
    ap.add_argument(
        "--no-tribal", action="store_true", help="Force la non-tribalisation : exclut/retire tous les terrains tribaux"
    )
    ap.add_argument(
        "--mot-cle",
        action=Ordre,
        metavar='"M1>M2"',
        help="Types / mots-clés non tribaux à favoriser, le 1er d'abord (instant, sorcery, prepared...)",
    )
    ap.add_argument("--allow-game-changers", action="store_true", help="Autorise les Game Changers")
    ap.add_argument(
        "--sans-dependance-types", action="store_true", help="Exclut les terrains dépendant des types de base"
    )
    familles = {
        "gate": "Maximise les Gates (guildgates...)",
        "cave": "Maximise les Caves",
        "lair": "Maximise les Lairs (trilands à rebond)",
        "desert": "Maximise les Deserts",
        "planet": "Maximise les Planets",
        "town": "Maximise les Towns",
    }
    for k in FAMILIES:
        ap.add_argument(f"--{k}", action="store_true", help=familles[k])
    ap.add_argument(
        "--style",
        action="append",
        default=[],
        choices=list(styles.STYLES),
        metavar="NOM",
        help="Style de jeu ; landfall (fetchlands, karoos), lifeloss (shocks, pain, fetchs) et lifegain forcent "
        "la synergie du même nom, les autres sont sans effet sur la manabase (cumulable)",
    )
    styles.alias_styles(ap)
    ap.add_argument("--no-auto", action="store_true", help="Désactive la détection automatique des synergies")
    ap.add_argument(
        "--libre",
        "--no-lock",
        dest="libre",
        action="store_true",
        help="Ne verrouille aucun terrain (sauf basiques, Temple of the False God, Reliquary Tower)",
    )
    ap.add_argument(
        "--sans-basiques",
        action="store_true",
        help="Aucun terrain de base (exclut aussi Evolving Wilds & co) ; favorise duals/triomes/shocks "
        "pour le ramp par type. Auto si le ramp cherche par type",
    )
    ap.add_argument(
        "--sans-degats",
        action="store_true",
        help="Exclut les terrains qui infligent des dégâts / font perdre de la vie (painlands, Horizon "
        "lands, Ancient Tomb, City of Brass…)",
    )
    ap.add_argument(
        "--bilands-engages",
        nargs="?",
        const=10.0,
        type=float,
        default=None,
        metavar="PRIX",
        help="Remplace les bi-lands chers qui entrent non engagés (≥ PRIX $, défaut 10) par des versions "
        "engagées / moins chères",
    )
    ap.add_argument(
        "--biland",
        nargs="+",
        action="extend",
        default=[],
        metavar="NOM",
        help="Impose ces terrains (toujours dans le deck, même avec --bilands-engages)",
    )
    ap.add_argument("--avec-basiques", action="store_true", help="Empêche le mode sans basiques automatique")
    ap.add_argument("--refresh", action="store_true", help="Retélécharge les données Scryfall et MTGJSON")
    ap.add_argument(
        "--interactif",
        action="store_true",
        help="écran des terrains : retraits / ajouts proposés à cocher (ajouté par le lanceur)",
    )
    ap.add_argument("--nom", help=argparse.SUPPRESS)  # nom du deck quand l'entrée est une liste intermédiaire (chaîne)
    ap.add_argument("--chaine", action="store_true", help=argparse.SUPPRESS)  # passage de la chaîne : elle valide
    return ap
