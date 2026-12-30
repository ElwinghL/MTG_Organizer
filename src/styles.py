"""styles.py — styles de jeu d'un deck (--style NOM) : chacun est une recette de motifs qui repère ses cartes.

Une carte suit un style si un motif « texte » trouve son texte Oracle, ou si un motif « carte » trouve son coût
de mana ou sa ligne de type (un artefact compte pour le style artifacts, un sort à {X} pour x-spells). Les
motifs déjà définis comme fonctions (roles.ROLE_PATTERNS) sont repris tels quels : une seule définition.
L'équilibrage compte ces cartes dans la catégorie Thème et les met en avant dans les suggestions par synergie ;
la manabase n'est concernée que par landfall, lifeloss et lifegain (SYNERGIES : ils forcent sa synergie).
"""

import argparse
import re
from collections.abc import Iterable, Sequence
from typing import Any, NamedTuple

from roles import ROLE_PATTERNS as R

# déclencheurs des synergies de la manabase (manabase.py les compte pour activer une synergie, l'équilibrage les
# compte en Thème) ; LANDFALL_RE est sensible à la casse (« Landfall » mot-clé, « whenever » en début de phrase)
LANDFALL_RE = re.compile(
    r"Landfall|[Ww]henever (?:a |one or more |another )?(?:nonbasic |basic )?lands? "
    r"(?:you control )?(?:enters?|are put)|[Ww]henever you (?:play|put) a land"
)
# quantité (« lost 2 or more life », « gain X life ») : seulement dans la condition du déclencheur, avant la première
# virgule (Bloodchief Ascension) ; dans l'effet, elle prenait toutes les cartes qui drainent (« each
# opponent loses 1 life » : 400 cartes de plus en perte, 570 en gain)
_QTY_IF = r"\b(?:whenever|if|each time)\b[^.,\n]*\b"
_QTY = r" (?:\d+|X|that much)(?: or more)? life\b"
LIFELOSS_RE = re.compile(
    r"\b(?:whenever|if|each time)\b[^.\n]*\blos(?:e|es|t) life\b|life (?:you|they|that player) lost"
    rf"|{_QTY_IF}los(?:e|es|t){_QTY}",
    re.IGNORECASE,
)
LIFEGAIN_RE = re.compile(
    r"\b(?:whenever|if|each time)\b[^.\n]*\bgain(?:s|ed)? life\b|life you(?:'ve)? gained"
    rf"|{_QTY_IF}gain(?:s|ed)?{_QTY}",
    re.IGNORECASE,
)

# nom anglais (vocabulaire courant des tags) : (libellé, motifs du texte, motifs du coût et de la ligne de type)
_BLINK = [R["Blink"], r"\bexile [^.]*\breturn (?:it|that card|them|those cards) to the battlefield", r"\bflicker"]

# (libellé, motifs du texte : chaîne ou motif déjà compilé, motifs du coût et de la ligne de type)
STYLES: dict[str, tuple[str, Sequence[str | re.Pattern[str]], list[str]]] = {
    "aristocrats": (
        "Aristocrates",
        [R["Aristocrates"], r"\bsacrifice (?:a|another) creature", r"\bwhenever [^.]*\bcreatures? [^.]*\bdies?\b"],
        [],
    ),
    "voltron": (
        "Voltron (un seul gros attaquant)",
        [R["Équipements et Auras"], r"\bequip\b", r"\bcommander damage\b"],
        [r"\bEquipment\b"],
    ),
    "spellslinger": (
        "Éphémères et rituels",
        [R["Déclencheurs de sorts"], r"\binstant (?:and|or) sorcery\b"],
        [r"\b(?:Instant|Sorcery)\b"],
    ),
    "tokens": (
        "Jetons",
        [R["Jetons de créature"], R["Doubleurs"], r"whenever (?:a|one or more) (?:creature )?tokens?"],
        [],
    ),
    "reanimator": ("Réanimation", [r"graveyards? (?:on)?to the battlefield", r"\bunearth\b"], []),
    "blink": ("Blink (exil puis retour)", _BLINK, []),
    # faire entrer des créatures le plus souvent possible : blink, doubleurs d'effets d'entrée (Panharmonicon,
    # Yarok) et récompenses de chaque créature qui entre (Cathars' Crusade) ; « When this creature enters » seul
    # n'en est pas (des milliers de cartes)
    "etb": (
        "Effets d'entrée (blink, doubleurs)",
        [
            *_BLINK,
            r"\bentering\b[^.]*\bcauses? (?:a|an) triggered abilit(?:y|ies)[^.]*\btriggers? an additional time",
            r"\bwhenever (?:a|an|another|one or more)(?: other)?(?: nontoken)? creatures?(?: you control)? enters?\b",
        ],
        [],
    ),
    "stax": ("Stax (verrous)", [R["Stax"], r"\b(?:players|your opponents|each opponent) can't\b"], []),
    "wheels": (
        "Wheels (mains renouvelées)",
        [
            r"discards? (?:their|your) hands?[^.]*(?:\.[^.]*)?\bdraws?\b",
            r"shuffles? (?:their|your) hands? [^.]*\bdraws?\b",
            r"whenever an opponent draws",
        ],
        [],
    ),
    "theft": (
        "Vol (contrôle et cartes adverses)",
        [R["Vol de contrôle"], r"\byou don't own\b", r"\b(?:an opponent|that player) owns?\b"],
        [],
    ),
    "pillow-fort": (
        "Fort (attaques découragées)",
        [
            r"can't attack you",
            r"\battacks? you[^.]* unless (?:its|their) controller pays",
            r"whenever a creature attacks you",
        ],
        [],
    ),
    "lifegain": ("Gain de vie", [R["Gain de vie"]], []),
    "lifeloss": ("Perte de vie (déclencheurs)", [LIFELOSS_RE], []),
    "landfall": (
        "Landfall",
        [
            LANDFALL_RE,
            r"play (?:an|two|\w+) additional lands?",
            r"play lands? from your graveyard",
            # terrains rendus du cimetière, à la main ou en jeu (Life from the Loam, Splendid Reclamation)
            # de quoi déclencher le landfall, pas de la rampe cherchée
            r"\b(?:return|put)s?\b[^.]*?\bland cards?\b[^.]*?\bfrom (?:your|a) graveyard\b",
        ],
        [],
    ),
    "group-hug": (
        "Group hug (cadeaux à toute la table)",
        [
            r"\beach player (?:draws|may draw|may put|adds?|creates?|gains)",
            r"\beach player's (?:draw step|upkeep)[^.]*\bthat player (?:draws|adds|may)",
            r"\b(?:target|each) opponent (?:draws|creates|gains)",
        ],
        [],
    ),
    "politics": (
        "Politique",
        [
            r"\b(?:target|each|an) opponent may\b",
            r"\bfor each opponent who\b",
            r"\btempting offer\b",
            r"\bjoin forces\b",
            r"\bgift an?\b",
        ],
        [],
    ),
    "votes": ("Votes", [r"\bvotes?\b", r"\bwill of the council\b", r"\bcouncil's dilemma\b"], []),
    "dilemma": ("Dilemmes (l'adversaire choisit)", [r"\bopponents? (?:may )?chooses?\b", r"\bcouncil's dilemma\b"], []),
    "dice": ("Dés", [r"\bd(?:4|6|8|10|12|20)\b", r"\broll(?:s|ed)? (?:a |one or more )?(?:dice|die)\b"], []),
    "coin-flip": (
        "Pile ou face",
        [r"\bflip(?:s|ped)? [^.]*\bcoins?\b", r"\bcoin flips?\b", r"\bwins? (?:a|the) flip\b"],
        [],
    ),
    "counters": ("Marqueurs +1/+1", [R["Compteurs +1/+1"], r"\bproliferate\b"], []),
    "minus-counters": ("Marqueurs -1/-1", [r"[-−]1/[-−]1 counters?", r"\bwither\b", r"\binfect\b"], []),
    "proliferate": ("Prolifération", [r"\bproliferate\b", r"\bfor each kind of counter\b"], []),
    "mill": ("Meule des adversaires", [R["Mill"], r"\bwhenever an opponent mills\b"], []),
    "self-mill": (
        "Meule de soi (cimetière)",
        [R["Self-mill"], r"\bdredge\b", r"\bsurveil\b", r"\bcards? in your graveyard"],
        [],
    ),
    "artifacts": (
        "Artefacts",
        [
            r"\bartifacts? (?:you control|spells?)\b",
            r"whenever (?:an|one or more|another) (?:nontoken )?artifacts?",
            r"\bimprovise\b",
            r"\baffinity for artifacts\b",
            r"\bmetalcraft\b",
        ],
        [r"\bArtifact\b"],
    ),
    "enchantress": (
        "Enchantements",
        [
            r"whenever you cast an? (?:aura|enchantment) spell",
            r"\benchantments? you control\b",
            r"\bconstellation\b",
            r"whenever (?:an|another|one or more) (?:nontoken )?enchantments?",
        ],
        [r"\bEnchantment\b"],
    ),
    "auras": ("Auras", [r"\bauras?\b", r"\benchanted creature\b"], [r"\bAura\b"]),
    "equipment": ("Équipements", [r"\bequip(?:ped|ment)?\b"], [r"\bEquipment\b"]),
    "clones": ("Clones", [R["Clones"]], []),
    "extra-turns": ("Tours supplémentaires", [R["Tour supplémentaire"]], []),
    "extra-combats": (
        "Combats supplémentaires",
        [R["Combat supplémentaire"], r"\buntap all (?:attacking )?creatures"],
        [],
    ),
    "spell-copy": ("Copie de sorts", [R["Copie de sort"]], []),
    "storm": (
        "Tempête (sorts en chaîne)",
        [r"\bstorm\b", r"\bspells? (?:you've )?cast (?:before it )?this turn\b", R["Réduction de coût"]],
        [],
    ),
    "discard": (
        "Défausse des adversaires",
        [r"\b(?:target|each) (?:opponent|player)s? discards?", r"whenever an opponent discards"],
        [],
    ),
    "burn": (
        "Dégâts directs",
        [r"\bdeals? (?:\d+|x|that much) damage to (?:any target|target (?:player|opponent)|each (?:opponent|player))"],
        [],
    ),
    "drain": ("Drain (perte de vie)", [R["Drain"]], []),
    "treasures": ("Trésors", [r"\btreasures?\b"], []),
    "food": ("Nourriture", [r"\bfood\b"], []),
    "clues": ("Indices", [r"\bclues?\b", r"\binvestigate\b"], []),
    "infect": ("Infection et poison", [r"\binfect\b", r"\bpoison counters?\b", r"\btoxic\b", r"\bproliferate\b"], []),
    "superfriends": (
        "Planeswalkers",
        [r"\bplaneswalkers? you control\b", r"\bloyalty (?:abilit|counter)", r"\bproliferate\b"],
        [r"\bPlaneswalker\b"],
    ),
    "sagas": ("Sagas", [r"\bsagas?\b", r"\blore counters?\b"], [r"\bSaga\b"]),
    "vehicles": ("Véhicules", [r"\bvehicles?\b", r"\bcrew(?:s|ed)?\b"], [r"\bVehicle\b"]),
    "counterspells": ("Contresorts", [r"\bcounter (?:target|that|it|all|each|up to)\b[^.]*\b(?:spells?|abilit)"], []),
    "goad": ("Provocation (goad)", [R["Attaque forcée"]], []),
    "punisher": (
        "Punisher (payer ou souffrir)",
        [
            r"\bunless (?:that player|they|its controller|an opponent|target opponent|any player) (?:pays?|sacrifices?|discards?)"
        ],
        [],
    ),
    "edicts": ("Sacrifices imposés", [r"\b(?:target|each|defending) (?:opponent|player)s? sacrifices?"], []),
    "face-down": ("Face cachée", [r"\bface[- ]down\b", r"\b(?:morph|megamorph|disguise|manifest|cloak)\b"], []),
    "graveyard-cast": (
        "Jouer depuis le cimetière",
        [
            r"\b(?:cast|play) [^.]*from (?:your|a|any|an opponent's) graveyard",
            r"\b(?:flashback|escape|jump-start|retrace|unearth|embalm|eternalize|disturb)\b",
        ],
        [],
    ),
    "x-spells": ("Sorts à X", [], [r"\{X\}"]),
    # la taille d'une créature n'est pas dans son texte : le style repère ce qui récompense la force, pas les
    # grosses créatures elles-mêmes
    "big-creatures": (
        "Grosses créatures",
        [r"\bpower (?:\d+|x) or greater\b", r"\bgreatest power\b", r"\bferocious\b", r"\btotal power\b"],
        [],
    ),
    "chaos": ("Chaos (hasard, échanges)", [r"\bat random\b", r"\bexchange control\b", r"\bplanar\b", r"\bchaos\b"], []),
    "lands": (
        "Terrains",
        [
            r"\blandfall\b",
            r"play (?:an|two|\w+) additional lands?",
            r"play lands? from your graveyard",
            r"\blands? you control\b",
            r"whenever (?:a|one or more) lands? (?:you control )?(?:enters|is put into)",
        ],
        [],
    ),
    "cascade": ("Cascade et découverte", [r"\bcascade\b", r"\bdiscover (?:\d+|x)\b"], []),
    "energy": ("Énergie", [r"\{E\}", r"\benergy counters?\b"], []),
    "mutate": ("Mutation", [r"\bmutat"], []),
    "monarch": ("Monarque et initiative", [r"\bmonarch\b", r"\binitiative\b"], []),
    "devotion": ("Dévotion", [r"\bdevotion\b"], []),
    "legends": (
        "Légendaires et historique",
        [r"\blegendary (?:creatures?|spells?|permanents?)\b", r"\bhistoric\b"],
        [r"\bLegendary\b"],
    ),
    "cycling": ("Recyclage", [r"cycling\b", r"\bwhenever you cycle\b", r"\bcycle or discard\b"], []),
    "madness": (
        "Folie et défausse volontaire",
        [r"\bmadness\b", r"whenever you discard", r"(?:^|,\s*)discard (?:a|one|two|three|x) cards?[^.:]*:"],
        [],
    ),
    "flash": (
        "Flash (jeu au tour adverse)",
        [r"\bflash\b", r"as though (?:it|they) had flash", r"during (?:an|each) opponent's turn"],
        [],
    ),
    "ninjutsu": ("Ninjutsu et créatures non bloquées", [r"\bninjutsu\b", r"\bunblocked\b", R["Imblocable"]], []),
    "toughness-matters": (
        "Endurance",
        [
            r"\btoughness rather than\b",
            r"equal to (?:its|their|that creature's|the) toughness",
            r"\bdefender\b",
            r"\btoughness (?:\d+|x) or greater\b",
        ],
        [],
    ),
    "flying": ("Vol et évasion", [r"\bflying\b", r"\bmenace\b", R["Imblocable"]], []),
    "dungeons": ("Donjons", [r"\bventure into\b", r"\bdungeons?\b", r"\binitiative\b"], []),
    "adventures": (
        "Aventures et exil puis lancement",
        [r"\badventures?\b", r"\bforetell", r"\bplot(?:ted)?\b", r"\bcast [^.]*from exile\b"],
        [],
    ),
}


# motif du coût et de la ligne de type : cherché sur « coût ligne de type », pas sur le texte (theme_hit)
class OnCard(NamedTuple):
    rx: re.Pattern


# styles qui forcent la synergie du même nom dans la manabase
SYNERGIES = ("landfall", "lifeloss", "lifegain")


# anciennes options de thème, lues encore (historique du vault, relance, fiches) : ajoutent le style à --style
ALIAS = {"--landfall": "landfall", "--gain-vie": "lifegain", "--perte-vie": "lifeloss"}


def alias_styles(ap: argparse.ArgumentParser) -> None:
    """Options cachées --landfall, --gain-vie, --perte-vie du parser ap (qui a déjà --style)."""
    for opt, style in ALIAS.items():
        ap.add_argument(opt, dest="style", action="append_const", const=style, help=argparse.SUPPRESS)


def patterns(names: Iterable[str]) -> list[re.Pattern[str] | OnCard]:
    """Motifs compilés des styles nommés : re.Pattern pour le texte, OnCard pour le coût et la ligne de type."""
    out: list[re.Pattern[str] | OnCard] = []
    for n in names:
        _, text, card = STYLES[n]
        # motif déjà compilé (LANDFALL_RE...) : gardé tel quel, l'équilibrage le reconnaît (fetchs du landfall)
        out += [p if isinstance(p, re.Pattern) else re.compile(p, re.IGNORECASE | re.MULTILINE) for p in text]
        out += [OnCard(re.compile(p)) for p in card]
    return out


def theme_hit(c: dict[str, Any], themes: Iterable[re.Pattern[str] | OnCard], text: str | None = None) -> bool:
    """Vrai si un motif du thème trouve la carte ; text : texte à lire à la place de c["text"] (synergie le nettoie)."""
    line = f"{c.get('cost') or ''} {c['type']}"
    text = c["text"] if text is None else text
    return any(p.rx.search(line) if isinstance(p, OnCard) else p.search(text) for p in themes)
