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
    # exil d'un cimetière ou d'une carte d'un cimetière : « Exil du cimetière », pas du removal (Rest in Peace)
    "Suppression ciblée": r"(?:destroy|exile) target (?!(?:[\w-]+ ){0,2}creatures? you control|player's graveyard"
                          r"|(?:[\w-]+ ){0,3}cards? from [^.]*graveyard)|deals? \d+ damage to (?:any|target)|gets? -\d+/-\d+|return target [^.]*to its owner's hand",
    # « non-Dragon creatures » (Crux of Fate) ; « return each ... you don't control » (Cyclonic Rift surchargé) :
    # le renvoi seul ne suffit pas, « return all creature cards from your graveyard » est de la récursion
    "Balayage": r"(?:destroy|exile) (?:all|each) (?:non-?[\w-]+ )?(?:creature|nonland|permanent|artifact|enchantment)|return (?:all|each) [^.]*you don't control|each creature gets -",
    "Protection": r"hexproof|indestructible|protection from|counter target (?:spell|noncreature)|phase[sd]? out|prevent all (?:combat )?damage|can't be countered|(?<!can't be )regenerate",
    "Recursion": r"return [^.]*(?:card|permanent|creature)[^.]*from (?:your|a) graveyard|from your graveyard (?:onto|to)|play lands? from your graveyard",
    "Recherche (tutor)": r"search your library for (?:a|an|up to \w+) (?!basic land|land card|Plains|Island|Swamp|Mountain|Forest)",
    # créatures adverses, ciblées ou toutes forcées d'attaquer (Bident of Thassa) ; pas « This creature attacks
    # each combat if able », contrainte sur sa propre créature (Juggernaut)
    "Attaque forcée": r"\bgoad(?:s|ed)?\b"
                      r"|creatures? (?:your opponents control|an opponent controls|(?:target|that) (?:opponent|player)"
                      r" controls|defending player controls) [^.]*\battacks? [^.]*if able"
                      r"|\b(?:target|all|each) creatures? [^.]*\battacks? (?:this|each) (?:turn|combat) if able",
    # exil du dessus de la bibliothèque jouable ensuite (Jeska's Will) : pas « Pioche », sauf dans un deck qui
    # joue hors de la main (equilibrage.EXILE_DECK_RE)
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
    # perte de vie ou dégâts infligés à toute la table adverse (Impact Tremors)
    "Drain": r"(?:each|target) opponents? loses? (?:\d+|x|that much) life"
             r"|deals? (?:\d+|x|that much) damage to each opponent",
    "Compteurs +1/+1": r"\+1/\+1 counters?",
    "Clones": r"(?:token that's a copy|enters? as a copy|becomes? a copy) of",
    # regarder le dessus et prendre en main sans le mot « draw » (Dig Through Time)
    "Sélection": r"look at the top [^.]*\.[^.]*(?:put|reveal) [^.]*into your hand",
    # lu sans texte de rappel (card_roles) : suspend, rebound ne sont pas des lancements gratuits ; cascade et
    # discover le sont. Terrain posé depuis la main (Archaeomancer's Map) : pas de la triche
    "Lancement gratuit": r"without paying (?:its|their) mana cost|\bcascade\b|\bdiscover \d"
                         r"|put (?:a|an) (?![^.]*\bland card)[^.]*card from your hand onto the battlefield",
    "Blink": r"exile [^.]*\. return (?:it|that card|them|those cards) to the battlefield"
             r"|return (?:it|that card|them|those cards) to the battlefield under (?:its|their) owner's control",
    # sources (Soul Warden) et récompenses (« whenever you gain life ») ; lien de vie compris
    # « Its controller gains life » (Swords to Plowshares) : la vie va à un adversaire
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
}


# Jetons de mana (Trésors...) créés par un autre joueur, phrase et texte de rappel : leur « Add one mana »
# fait rampe un adversaire, pas soi (An Offer You Can't Refuse, Buy Your Silence, Wanted Scoundrels) ; de même
# pour les jetons de créature (Swan Song : l'oiseau est pour le joueur contré).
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
    """Clés de ROLE_PATTERNS dont le motif trouve le texte de la carte (Ramp, jetons : hors ce qui est donné à
    un autre joueur)."""
    gifted = re.sub(GIFTED_MANA_RE, "", c["text"], flags=re.I)
    no_reminder = re.sub(r"\([^)]*\)", "", c["text"])
    text = {"Ramp": gifted, "Jetons de créature": gifted, "Lancement gratuit": no_reminder}
    return {r for r, pat in ROLE_PATTERNS.items() if re.search(pat, text.get(r, c["text"]), re.I | re.M)}
