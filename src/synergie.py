"""synergie.py : pertinence d'une carte pour un deck, commune aux terrains utilitaires (manabase.py, écran des terrains)
et aux « Cartes qui synergisent » de l'équilibrage. Ne dépend pas du rang EDHREC : une carte maison (custom/) y a sa
place ; le rang ne sert qu'à départager (au plus 1 point).

Usage : prof = profile(sorts, commandants), puis relevance(carte, prof) pour chaque candidate. Le profil est calculé une
fois : parcourir l'oracle entier ne relit pas le deck à chaque carte.
"""

import math
import re
from collections import Counter

import styles
from scryfall_bulk import creature_subtypes

CREATURE_TYPES = set()  # types de créature de l'index (load_creature_types), sans les types de terrain


def strip_reminder(text):
    """Texte sans les rappels de règles (entre parenthèses)."""
    return re.sub(r"\([^)]*\)", "", text)


def load_creature_types(cards, land_subtypes=()):
    """Remplit CREATURE_TYPES d'après l'index (une fois par processus)."""
    if CREATURE_TYPES:
        return
    lands = set(land_subtypes)
    for ci in cards.values():
        t = ci["type"]
        if "—" not in t:
            continue
        if re.search(r"Creature|Kindred|Tribal", t):
            # Time Lord en un seul type (pas Time ni Lord) ; carte non légale (B.F.M.) : pas de faux type « The »
            if ci.get("legal", True):
                CREATURE_TYPES.update(creature_subtypes(t))
        elif "Land" in t:
            lands.update(t.split("—", 1)[1].split())
    CREATURE_TYPES.difference_update(lands)


def creature_words(c):
    """Types de créature cités dans le texte de la carte (pluriels compris), hors rappels, nom de la carte et « non-X »."""
    if not CREATURE_TYPES:
        return set()
    text = strip_reminder(c["text"])
    for nm in {c["name"], c["name"].split(",")[0]}:
        text = text.replace(nm, " ")
    found = set()
    for m in re.finditer(r"\b[A-Z][a-z']+\b", text):
        w = m.group()
        if text[max(0, m.start() - 4) : m.start()].lower() == "non-":
            continue  # [[Cartes/Drannith Ruins]] : « non-Human » exclut ce type, ne le cite pas
        for cand in (
            w,
            w[:-1] if w.endswith("s") else None,
            w[:-3] + "f" if w.endswith("ves") else None,
            w[:-3] + "man" if w.endswith("men") else None,
        ):
            if cand and cand in CREATURE_TYPES:
                found.add(cand)
    return found


def cited_creature_types(spells):
    """{type minuscule : première carte qui le cite} : types que les sorts du deck soutiennent (« Saprolings you
    control », « other Merfolk », « that's a Fungus or Saproling »). Un type seulement nommé (jeton donné à
    l'adversaire par Beast Within) ou exclu (« non-Human ») ne compte pas."""
    out = {}
    for c in spells:
        text = strip_reminder(c["text"])
        for w in sorted(creature_words(c)):
            t = re.escape(w)
            if re.search(
                rf"\b(?:other|each|another|that's an?)\b(?: \w+(?:,| or| and))* {t}s?\b"
                rf"|(?<!non-)(?<!Non-)\b{t}s?(?: (?:creatures?|permanents?))? (?:you control|spells?|cards?)\b",
                text,
            ):
                out.setdefault(w.lower(), c["name"])
    return out


# Ce que le texte d'une carte demande (motif de la carte), mesuré dans le deck (motif du deck, sur le champ donné) ;
# dans l'autre sens (two_way, sorts de l'équilibrage) : ce que la carte est ou fait (motif du deck sur la carte) et
# que le texte du deck demande (motif de la carte sur le deck). Le commandant compte CMD_WEIGHT fois, et le poids
# encore une fois si un de ses déclencheurs ou coûts le porte (plan_text) : il fixe le plan. Rappels compris (Earthbend pose des marqueurs).
# (étiquette, motif de la carte, motif du deck, champ, poids)
SIGNALS = [
    (
        "combat",
        r"\bfights?\b|damage equal to (?:its|their) power",
        r"\bfights?\b|damage equal to (?:its|their) power",
        "text",
        6,
    ),
    ("créatures", r"creatures? you control|target creature you control|creature spells?", r"Creature", "type", 2),
    ("mana par créature", r"for each creature you control", r"Creature", "type", 4),
    ("marqueurs +1/+1", r"\+1/\+1 counter", r"\+1/\+1 counter", "text", 4),
    (
        "terrains",
        r"search your library for [^.]*lands?|put [^.]*lands? [^.]*onto the battlefield",
        r"Landfall|lands? (?:you control )?enters?|search your library for [^.]*land",
        "text",
        4,
    ),
    ("cimetière", r"graveyard", r"graveyard", "text", 2),
    ("artefacts", r"\bartifacts?\b", r"Artifact", "type", 3),
    ("enchantements", r"\benchantments?\b", r"Enchantment", "type", 3),
    ("légendaires", r"\blegendary\b", r"Legendary", "type", 3),
    ("éphémères / rituels", r"\binstant|noncreature spell|sorcery spell", r"Instant|Sorcery", "type", 3),
    ("évasion", r"can't be blocked", r"Creature", "type", 2),
] + [(tok, rf"\b{tok}\b", rf"\b{tok}\b", "text", 4) for tok in ("Food", "Treasure", "Clue", "Blood", "Map")]
CMD_WEIGHT = 5
TYPE_WEIGHT = 6  # type de créature du deck cité (Argoth et ses Bears)
# carte du type tribal déclaré (--tribal) : le plan choisi par l'utilisateur, comme le commandant compte double ses
# signaux ; à TYPE_WEIGHT, un Ours chez Ayula passait derrière les cartes qui cumulent thème et signaux (8e au mieux)
TRIBAL_WEIGHT = 2 * TYPE_WEIGHT
BASIC_WEIGHT = 3  # type de basique du deck cité (Gingerbread Cabin et ses Forests)
# sorts (two_way) : un signal ne compte que si cette part du deck y répond ; sinon une mention isolée
# (« artifact » dans un seul sort) s'additionne aux autres et une carte quelconque remonte
MIN_SHARE = 0.15
# sorts (two_way) : un type de créature non déclaré (--tribal) ne compte que porté par cette part du deck, commandant
# exclu : Tymna, Human comptée CMD_WEIGHT fois, faisait de Kraum + Tymna un deck d'Humains (Hope Against Hope proposée)
TYPE_SHARE = 0.10
# signaux lus sur le type du deck (créatures, artefacts...) : presque tout deck y répond ; additionnés, ils faisaient
# remonter une carte qui les coche tous sans rien de propre au deck (Dust Elemental chez Kraum + Tymna). Sorts
# (two_way) : seul le meilleur d'entre eux compte
GENERIC = {lb for lb, _, _, f, _ in SIGNALS if f == "type"}


MIN_CITERS = 2  # type cité par une seule carte (Riders of Gavony : « Human creatures ») : pas un thème


def _types(c):
    """Types de créature d'une carte ; aucun pour un changelin : tous les types, donc aucun thème
    ([[Cartes/Chat Plot de Paille]], commandant maison, ferait de chaque type cité un type du deck)."""
    return set() if re.search(r"\bChangeling\b", c["text"]) else set(creature_subtypes(c["type"]))


def plan_text(text):
    """Ce que demande le texte d'un commandant : conditions de ses déclencheurs (« Whenever ..., ») et coûts de ses
    capacités (avant « : »). Le reste (effets, capacités statiques) n'est qu'une mention : « for each +1/+1 counter on
    Zimone » ou « return a creature card from your graveyard » de Sauron faisaient compter le commandant comme plan."""
    parts = []
    for line in strip_reminder(text).splitlines():
        if m := re.match(r"(?:When|Whenever|At)\b[^,]*", line):
            parts.append(m.group())
        elif ":" in line:
            parts.append(line.split(":", 1)[0])
    return "\n".join(parts)


def profile(spells, cmds=(), tribal=()):
    """Ce que le deck est et demande, pondéré par les quantités. spells : [(carte, quantité)], hors commandants
    (cmds : liste, partenaires compris) ; tribal : types tribaux du deck en minuscules (--tribal)."""
    sp = list(spells) + [(m, CMD_WEIGHT) for m in cmds]
    n = max(1, sum(q for _, q in sp))
    citers = Counter(t for s, _ in sp for t in cited_creature_types([s]))

    def share(rx, field):
        return sum(q for s, q in sp if re.search(rx, s[field], re.IGNORECASE)) / n

    ctext = "\n".join(plan_text(m["text"]) for m in cmds)
    shares = Counter()
    for s, q in sp[: len(sp) - len(cmds)]:
        for t in _types(s):
            shares[t.lower()] += q
    return {
        "spells": sp,
        "n": n,
        "asks": {lb: share(drx, f) for lb, _, drx, f, _ in SIGNALS},  # le deck a ce que la carte demande
        "gives": {lb: share(crx, "text") for lb, crx, _, _, _ in SIGNALS},  # le texte du deck demande ce motif
        "cmd_does": {lb: f == "text" and bool(re.search(drx, ctext, re.IGNORECASE)) for lb, _, drx, f, _ in SIGNALS},
        "cmd_asks": {lb: bool(re.search(crx, ctext, re.IGNORECASE)) for lb, crx, _, _, _ in SIGNALS},
        "types": [(_types(s), q) for s, q in sp],
        "type_share": {t: k / n for t, k in shares.items()},  # part de chaque type (minuscules), commandants exclus
        "cited": {t for t, k in citers.items() if k >= MIN_CITERS},
        "tribal": set(tribal),
    }


def traits(c, themes=()):
    """Ce que relevance lit d'une carte, indépendamment du deck : calculé une fois par carte (atelier : à l'ouverture
    du deck), puis score() ne fait que des comptes. themes : comme relevance."""
    t = c["text"].replace("Activate only as a sorcery", "")
    return {
        "t": t,
        "words": creature_words(c),
        # « creature type » seulement : « the chosen type » de Thran Portal est un type de terrain
        "chosen": bool(re.search(r"\bcreature type\b", t, re.IGNORECASE)),
        "theme": styles.theme_hit(c, themes, t),
        "own": {x.lower() for x in creature_subtypes(c["type"])},
        "asks": {lb for lb, crx, _, _, _ in SIGNALS if re.search(crx, t, re.IGNORECASE)},
        "gives": {lb for lb, _, drx, f, _ in SIGNALS if re.search(drx, c[f], re.IGNORECASE)},
        "rank": c.get("edhrec"),
    }


def relevance(c, prof, basic_counts=None, *, two_way=False, themes=()):
    """(score, [étiquettes]) : part du deck qui répond à ce que demande la carte, poids de SIGNALS ; two_way : aussi
    ce que la carte apporte à ce que le deck demande (son type de créature tribal ou cité, ses motifs). Plus la
    notoriété EDHREC (au plus 1) pour départager. basic_counts : {type de basique : copies au deck}.
    themes : motifs du plan déclaré du deck (equilibrage.theme_patterns : --mot-cle, --landfall...), un seul bonus."""
    return score(traits(c, themes), prof, basic_counts, two_way=two_way)


def score(tr, prof, basic_counts=None, *, two_way=False):
    """relevance sur les traits d'une carte (traits) : sans regex sur la carte, rapide sur tout l'index."""
    t = tr["t"]
    tribal = prof["tribal"]
    score, why = 0.0, []
    types = tr["words"]
    if two_way:
        types = {x for x in types if x.lower() in tribal or prof["type_share"].get(x.lower(), 0) >= TYPE_SHARE}
    if types:
        k = sum(q for ts, q in prof["types"] if ts & types)
        if k:
            score += TYPE_WEIGHT * min(1.0, 3 * k / prof["n"])
            why.append(", ".join(sorted(types)))
    if tribal and tr["chosen"]:
        score += TYPE_WEIGHT  # Cavern of Souls, Path of Ancestry : le type du deck tribal
        why.append("type choisi (tribal)")
    if tr["theme"]:
        score += TYPE_WEIGHT  # le plan déclaré : la dévotion pour le deck des Chats
        why.append("thème du deck")
    if two_way:
        own = tr["own"]
        if own & tribal:
            score += TRIBAL_WEIGHT  # une Bear dans le deck d'Ayula (--tribal Bear)
            why.append(", ".join(sorted(own & tribal)))
        elif cited := {x for x in own & prof["cited"] if prof["type_share"].get(x, 0) >= TYPE_SHARE}:
            # type que le deck cite sans être son tribal (Humans de Sigarda) : pèse selon les cartes de ce type
            k = sum(q for ts, q in prof["types"] if {x.lower() for x in ts} & cited)
            score += TYPE_WEIGHT * min(1.0, 3 * k / prof["n"])
            why.append(", ".join(sorted(cited)))
    # basiques : seulement pour les terrains de la manabase (quelques centaines), le motif dépend du deck
    for b, k in (basic_counts or {}).items():
        if k and re.search(rf"\b{b}s?\b", t):
            score += BASIC_WEIGHT * min(1.0, k / 10)
            why.append(f"{b} ×{k}")
    k = sum((basic_counts or {}).values())
    if k and re.search(r"\bbasic lands?\b", t, re.IGNORECASE):  # Blighted Woodland : cherche des basiques
        score += BASIC_WEIGHT * min(1.0, k / 10)
        why.append(f"basiques ×{k}")
    floor = MIN_SHARE if two_way else 0.0
    generic = 0.0
    for label, _, _, _, w in SIGNALS:
        best = 0.0
        if label in tr["asks"] and prof["asks"][label] > floor:
            best = w * min(1.0, 3 * prof["asks"][label]) + (w if prof["cmd_does"][label] else 0)
            by_cmd = prof["cmd_does"][label]
        if two_way and label in tr["gives"] and prof["gives"][label] > floor:
            back = w * min(1.0, 3 * prof["gives"][label]) + (w if prof["cmd_asks"][label] else 0)
            if back > best:
                best, by_cmd = back, prof["cmd_asks"][label]
        if best and two_way and label in GENERIC:
            generic = max(generic, best)
            why.append(label + (" (commandant)" if by_cmd else ""))
        elif best:
            score += best
            # un effet du commandant (combat, marqueurs), pas son type : tout commandant est une créature
            why.append(label + (" (commandant)" if by_cmd else ""))
    score += generic
    rank = tr["rank"]
    score += max(0.0, 1 - math.log10(rank) / 4) if rank else 0.0
    return score, why
