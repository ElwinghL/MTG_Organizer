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
from typing import Any

ROLE_PATTERNS = {
    # [[Cartes/Nature's Lore]] ; [[Cartes/Farseek]] : terrain cherché par son type (« Forest card »), du ramp
    # [[Cartes/Grim Hireling]] : Trésors sans texte de rappel (« Add one mana » absent), du ramp
    "Ramp": r"search your library for [^.]*\b(?:basic land|land card|(?:Plains|Island|Swamp|Mountain|Forest) cards?)"
    r"[^.]*onto the battlefield|put (?:a|up to \w+) lands? [^.]*onto the battlefield|\{T\}: Add \{"
    r"|adds? (?:an additional|\w+ mana)|\bcreates? [^.]*\btreasure tokens?",
    # « would draw » : rappel de Dredge. « opponent / its controller / its owner draws » : la pioche va à un
    # autre joueur
    # [[Cartes/Smothering Tithe]] ; [[Cartes/Prophesied End]] ; [[Cartes/Master of the Feast]] ; [[Cartes/Apple of Eden, Isu Relic]] : pioche d'un autre joueur, hors Pioche
    "Pioche": r"(?<!would )(?<!opponent )(?<!its controller )(?<!its owner )\bdraws? (?:a|two|three|\w+) (?:additional )?cards?\b",
    # [[Cartes/Rest in Peace]] : exil d'un cimetière ou d'une carte d'un cimetière, « Exil du cimetière », pas du removal
    # (« target permanent card with mana value 3 or less from your graveyard » : la carte n'est pas en jeu)
    # dégâts à un joueur ou à un adversaire seul : du drain ou de la pression, pas du removal
    # renvoi dans la bibliothèque de son propriétaire, mélangée ou au-dessus/au-dessous : du removal
    # « gets -4/-0 » n'ôte que de la force : la créature reste, pas du removal ; « creatures ... get -2/-2 » : balayage
    "Suppression ciblée": r"(?:destroy|exile) target (?!(?:[\w-]+ ){0,2}creatures? you control|player's graveyard"
    r"|(?:[\w-]+ ){0,3}cards?\b[^.]*\bgraveyard)"
    r"|deals? (?:\d+|x) damage to (?:any (?:other )?target|target (?!opponents?\b|players?\b))"
    r"|(?<!each creature )\b(?:gets|target creature get) -(?:\d+|x)/-(?:[1-9]\d*|x)\b|return target [^.]*to its owner's hand"
    r"|(?:owner of target [^.]*shuffles it|(?:put|shuffle) target (?!(?:[\w-]+ ){0,3}cards?\b)[^.]*)"
    r" (?:into|on (?:the )?(?:top|bottom) of) (?:their|its owner's) library",
    # [[Cartes/Crux of Fate]] : « non-Dragon creatures », balayage
    # [[Cartes/Cyclonic Rift]] : la surcharge d'une suppression ciblée en fait un balayage, ajouté par card_roles
    # le renvoi seul ne suffit pas, « return all creature cards from your graveyard » est de la récursion ; vers la
    # main de leurs propriétaires (« return all attacking creatures to their owner's hand ») ou dans leur
    # bibliothèque, c'est un balayage, sauf pour ses propres créatures (« each other creature you control »)
    "Balayage": r"(?:destroy|exile) (?:all|each) (?:non-?[\w-]+ )?(?:creature|nonland|permanent|artifact|enchantment)"
    r"|return (?:all|each) [^.]*you don't control"
    r"|(?:each creature gets|creatures (?!you control)[^.]*?\bget) -(?:\d+|x)/-(?:[1-9]\d*|x)\b"
    r"|-1/-1 counters? on each creature"
    r"|return (?:all|each) (?![^.]*(?:graveyard|you control))[^.]*to (?:their|its) owners?(?:'s?)? hands?"
    r"|(?:put|shuffle) (?:all|each) [^.]*(?:into|on (?:the )?(?:top|bottom) of) their owners?(?:'s?)? librar(?:y|ies)"
    r"|deals? (?:\d+|x) damage to each (?:other )?creature",
    "Protection": r"hexproof|indestructible|protection from|counter target (?:spell|noncreature)|phase[sd]? out|prevent all (?:combat )?damage|can't be countered|(?<!can't be )regenerate",
    # [[Cartes/Reanimate]] : « put ... from a graveyard onto the battlefield », réanimation sans le mot « return »
    "Recursion": r"return [^.]*(?:card|permanent|creature)[^.]*from (?:your|a) graveyard|from your graveyard (?:onto|to)"
    r"|play lands? from your graveyard|put [^.]*from (?:a|any|an opponent's) graveyard onto the battlefield",
    "Recherche (tutor)": r"search your library for (?:a|an|up to \w+) (?!basic land|land card|Plains|Island|Swamp|Mountain|Forest)",
    # [[Cartes/Bident of Thassa]] : créatures adverses, ciblées ou toutes forcées d'attaquer
    # [[Cartes/Juggernaut]] : « This creature attacks each combat if able », contrainte sur sa propre créature, hors catégorie
    "Attaque forcée": r"\bgoad(?:s|ed)?\b"
    r"|creatures? (?:your opponents control|an opponent controls|(?:target|that) (?:opponent|player)"
    r" controls|defending player controls) [^.]*\battacks? [^.]*if able"
    r"|\b(?:target|all|each) creatures? [^.]*\battacks? (?:this|each) (?:turn|combat) if able",
    # [[Cartes/Jeska's Will]] : exil du dessus de la bibliothèque jouable ensuite, pas « Pioche »
    # sauf dans un deck qui joue hors de la main (equilibrage.EXILE_DECK_RE)
    "Impulse draw": r"exile the top [^.]*\.(?: [^.]*\.)? (?:until [^,]*, )?you may (?:play|cast)",
    # jetons de créature seulement : Trésor, Indice, Nourriture... relèvent d'autres fonctions (Ramp)
    "Jetons de créature": r"\bcreates? [^.]*?\bcreature tokens?\b",
    # « spells you cast cost {1} less » ; pas « This spell costs {1} less », réduction de la carte elle-même
    "Réduction de coût": r"(?:spells?|abilities)\b[^.]*? cost (?:\{\d+\}|\{[WUBRGC]\})[^.]* less",
    "Anthem": r"creatures you control get \+\d+/\+\d+",
    # capacité donnée à toute l'équipe (vol, hâte, lien de vie...) ; « get +1/+1 » relève d'Anthem
    "Mots-clés donnés": r"creatures you control (?:gain|have) [a-z]",
    "Copie de sort": r"\bcopy (?:target|that|it|the next) [^.]*?(?:spell|instant|sorcery)",
    "Tour supplémentaire": r"extra turn",
    # [[Cartes/Impact Tremors]] : perte de vie ou dégâts infligés à toute la table adverse
    "Drain": r"(?:each|target) opponents? loses? (?:\d+|x|that much) life"
    r"|deals? (?:\d+|x|that much) damage to each opponent",
    "Compteurs +1/+1": r"\+1/\+1 counters?",
    "Clones": r"(?:token that's a copy|enters? as a copy|becomes? a copy) of",
    # [[Cartes/Dig Through Time]] : regarder le dessus et prendre en main sans le mot « draw »
    "Sélection": r"look at the top [^.]*\.[^.]*(?:put|reveal) [^.]*into your hand",
    # lu sans texte de rappel (card_roles) : suspend, rebound ne sont pas des lancements gratuits ; cascade et
    # discover le sont
    # [[Cartes/Archaeomancer's Map]] : terrain posé depuis la main, pas de la triche
    "Lancement gratuit": r"without paying (?:its|their) mana cost|\bcascade\b|\bdiscover \d"
    r"|put (?:a|an) (?![^.]*\bland card)[^.]*card from your hand onto the battlefield",
    "Blink": r"exile [^.]*\. return (?:it|that card|them|those cards) to the battlefield"
    r"|return (?:it|that card|them|those cards) to the battlefield under (?:its|their) owner's control",
    # sources et récompenses (« whenever you gain life ») ; lien de vie compris
    # [[Cartes/Soul Warden]] : source de gain de vie
    # [[Cartes/Swords to Plowshares]] : « Its controller gains life », la vie va à un adversaire
    "Gain de vie": r"\byou gain (?:\d+|x|that much|life)|(?<!controller )\bgains? life\b|life you(?:'ve)? gained|\blifelink\b",
    "Aristocrates": r"whenever (?:a|another|one or more) (?:nontoken )?creatures? (?:you control )?dies?"
    r"|^sacrifice (?:a|another) (?:creature|permanent|artifact)[^:]*:",
    "Combat supplémentaire": r"additional combat phase",
    "Mill": r"(?:target|each) (?:opponent|player)s? mills?\b|(?:target|each) opponent puts the top [^.]* graveyard",
    # « Mill three cards. » à l'impératif ou « you mill » : sa propre bibliothèque
    "Self-mill": r"(?:^|[.,:]\s*)mill (?:a|one|two|three|four|five|six|seven|eight|nine|ten|x|\d+) cards?"
    r"|\byou mill|put the top [^.]* of your library into your graveyard",
    "Exil du cimetière": r"exile (?:target player's|each opponent's|each player's|all) graveyards?"
    r"|exile all cards from all graveyards|exile (?:up to \w+ )?target cards? from (?:a|an opponent's) graveyard",
    "Stax": r"can't cast more than|cost \{\d\} more|don't untap during",
    # [[Cartes/Lightning Greaves]] ; [[Cartes/All That Glitters]] : équipement ou aura qui renforce sa créature
    # [[Cartes/Pacifism]] : « Enchanted creature can't attack », une aura qui handicape, hors catégorie
    "Équipements et Auras": r"\bequipped creature\b|enchanted creature (?:gets \+|has|gains)",
    # [[Cartes/Insurrection]] : prendre le contrôle des permanents adverses
    "Vol de contrôle": r"gain control of",
    # [[Cartes/Panharmonicon]] ; [[Cartes/Doubling Season]] : déclenchements, jetons ou marqueurs doublés
    "Doubleurs": r"triggers an additional time|twice that many|double the number|that many plus one",
    # [[Cartes/Veyran, Voice of Duality]] : récompense des éphémères et rituels lancés
    "Déclencheurs de sorts": r"whenever you cast (?:a|an|your) (?:instant|sorcery|noncreature)|\bmagecraft\b"
    r"|\bprowess\b",
    # [[Cartes/Whispersilk Cloak]] : la créature passe sans être bloquée
    "Imblocable": r"can't be blocked",
    # [[Cartes/Ram Through]] ; [[Cartes/Chandra's Ignition]] : dégâts égaux à la force d'une créature
    "Fling": r"damage equal to (?:its|that creature's|the sacrificed creature's) power",
}


# Jetons de mana (Trésors...) créés par un autre joueur, phrase et texte de rappel : leur « Add one mana »
# fait rampe un adversaire, pas soi ; de même pour les jetons de créature.
# [[Cartes/An Offer You Can't Refuse]] ; [[Cartes/Buy Your Silence]] ; [[Cartes/Wanted Scoundrels]] : Trésors donnés à un adversaire, hors Ramp
# [[Cartes/Swan Song]] : l'oiseau est pour le joueur contré, hors Jetons
# [[Cartes/Guild Artisan]] : « that player, you create » reste du ramp, le sujet doit précéder directement « create »
GIFTED_MANA_RE = (
    r"(?:its controller|target opponent|that player|each opponent|defending player) creates? [^.]*\."
    r"\s*(?:\([^)]*\))?"
)


# Sujets des pioches laissées en Pioche par choix (docstring) : affichées « Pioche* » par equilibrage.py
OTHERS_DRAW_RE = re.compile(r"(?:each player|that player|they|target player|a player) $", re.IGNORECASE)


def draw_by_others(c: dict[str, Any]) -> bool:
    """Vrai si toutes les pioches de la carte sont faites par « each / that / target / a player » ou « they »."""
    ms = list(re.finditer(ROLE_PATTERNS["Pioche"], c["text"], re.IGNORECASE))
    return bool(ms) and all(OTHERS_DRAW_RE.search(c["text"][max(0, m.start() - 20) : m.start()]) for m in ms)


def card_roles(c: dict[str, Any]) -> set[str]:
    """Clés de ROLE_PATTERNS dont le motif trouve le texte de la carte (Ramp, jetons : hors ce qui est donné à
    un autre joueur)."""
    gifted = re.sub(GIFTED_MANA_RE, "", c["text"], flags=re.IGNORECASE)
    no_reminder = re.sub(r"\([^)]*\)", "", c["text"])
    text = {"Ramp": gifted, "Jetons de créature": gifted, "Lancement gratuit": no_reminder}
    out = {
        r for r, pat in ROLE_PATTERNS.items() if re.search(pat, text.get(r, c["text"]), re.IGNORECASE | re.MULTILINE)
    }
    # Overload remplace « target » par « each » : la suppression ciblée devient un balayage, que le texte ne dit pas
    if "Suppression ciblée" in out and re.search(r"^Overload\b", c["text"], re.MULTILINE):
        out.add("Balayage")
    return out
