"""roles.py — fonctions d'une carte (ramp, pioche, removal...) repérées sur son texte Oracle.

Partagé par vault_obsidian.py (composition et présentation des decks) et equilibrage.py
(comptage par catégorie) : une seule définition des rôles.

Classements tranchés carte par carte (docstring : reprise dans la note Code/roles du vault)
- Hors Ramp : jetons de mana créés par un autre joueur (An Offer You Can't Refuse, Buy Your Silence,
  Wanted Scoundrels). Reste Ramp : « that player, you create » (Guild Artisan).
- Hors Pioche : pioche d'un adversaire, du contrôleur ou du propriétaire d'une autre carte
  (Smothering Tithe, Fate Unraveler, Prophesied End, Master of the Feast, Apple of Eden, Isu Relic).
- Laissés en Pioche par choix, alors que ce n'est pas forcément soi qui pioche :
  - « each player draws », pioche symétrique (Nekusar, the Mindrazer ; Círdan the Shipwright ; Fascination) ;
  - « that player draws », surtout la pioche de chaque joueur à son tour (Kami of the Crescent Moon,
    Glademuse) et la cible d'un effet (Lodestone Bauble) ;
  - « they draw », sens variable (Wildfire Howl, Mishra's Command, Coiling Rebirth) ;
  - « target player draws », soi en pratique (Stroke of Genius, Mind Spiral) ;
  - « a player draws », punition de la pioche des autres (Phyrexian Tyranny, Booby Trap, Norn's Decree).
"""
import re

ROLE_PATTERNS = {
    "Ramp": r"search your library for [^.]*\b(?:basic land|land card)[^.]*onto the battlefield|put (?:a|up to \w+) lands? [^.]*onto the battlefield|\{T\}: Add \{|adds? (?:an additional|\w+ mana)",
    # « would draw » : rappel de Dredge. « opponent / its controller / its owner draws » : la pioche va à un
    # autre joueur (Smothering Tithe, Prophesied End, Master of the Feast, Apple of Eden, Isu Relic)
    "Pioche": r"(?<!would )(?<!opponent )(?<!its controller )(?<!its owner )\bdraws? (?:a|two|three|\w+) (?:additional )?cards?\b",
    "Suppression ciblée": r"(?:destroy|exile) target (?!(?:[\w-]+ ){0,2}creatures? you control)|deals? \d+ damage to (?:any|target)|gets? -\d+/-\d+|return target [^.]*to its owner's hand",
    # « non-Dragon creatures » (Crux of Fate) ; « return each ... you don't control » (Cyclonic Rift surchargé) :
    # le renvoi seul ne suffit pas, « return all creature cards from your graveyard » est de la récursion
    "Balayage": r"(?:destroy|exile) (?:all|each) (?:non-?[\w-]+ )?(?:creature|nonland|permanent|artifact|enchantment)|return (?:all|each) [^.]*you don't control|each creature gets -",
    "Protection": r"hexproof|indestructible|protection from|counter target (?:spell|noncreature)|phase[sd]? out|prevent all (?:combat )?damage|can't be countered|regenerate",
    "Recursion": r"return [^.]*(?:card|permanent|creature)[^.]*from (?:your|a) graveyard|from your graveyard (?:onto|to)|play lands? from your graveyard",
    "Recherche (tutor)": r"search your library for (?:a|an|up to \w+) (?!basic land|land card|Plains|Island|Swamp|Mountain|Forest)",
    # créatures adverses, ciblées ou toutes forcées d'attaquer (Bident of Thassa) ; pas « This creature attacks
    # each combat if able », contrainte sur sa propre créature (Juggernaut)
    "Attaque forcée": r"\bgoad(?:s|ed)?\b"
                      r"|creatures? (?:your opponents control|an opponent controls|(?:target|that) (?:opponent|player)"
                      r" controls|defending player controls) [^.]*\battacks? [^.]*if able"
                      r"|\b(?:target|all|each) creatures? [^.]*\battacks? (?:this|each) (?:turn|combat) if able",
}


# Jetons de mana (Trésors...) créés par un autre joueur, phrase et texte de rappel : leur « Add one mana »
# fait rampe un adversaire, pas soi (An Offer You Can't Refuse, Buy Your Silence, Wanted Scoundrels).
# « that player, you create » (Guild Artisan) reste du ramp : le sujet doit précéder directement « create ».
GIFTED_MANA_RE = (r"(?:its controller|target opponent|that player|each opponent|defending player) creates? [^.]*\."
                  r"\s*(?:\([^)]*\))?")


# Sujets des pioches laissées en Pioche par choix (docstring) : affichées « Pioche* » par equilibrage.py
OTHERS_DRAW_RE = re.compile(r"(?:each player|that player|they|target player|a player) $", re.I)


def draw_by_others(c):
    """Vrai si toutes les pioches de la carte sont faites par « each / that / target / a player » ou « they »."""
    ms = list(re.finditer(ROLE_PATTERNS["Pioche"], c["text"], re.I))
    return bool(ms) and all(OTHERS_DRAW_RE.search(c["text"][max(0, m.start() - 20):m.start()]) for m in ms)


def card_roles(c):
    """Clés de ROLE_PATTERNS dont le motif trouve le texte de la carte (Ramp : hors mana donné à un autre)."""
    gifted = re.sub(GIFTED_MANA_RE, "", c["text"], flags=re.I)
    return {r for r, pat in ROLE_PATTERNS.items() if re.search(pat, gifted if r == "Ramp" else c["text"], re.I)}
