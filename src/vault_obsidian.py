"""Génère / met à jour un vault Obsidian qui documente les decks.

Pour chaque decklist : une note <vault>/Decks/<deck>.md avec
  - commandant, identité couleur, nombre de cartes, date de mise à jour ;
  - les OPTIONS utilisées : dernière commande rejouable de chaque script (historique du lanceur) ;
  - la liste des cartes par type, chacune avec un lien Scryfall (page de la carte, où
    figurent les rulings) et un lien EDHREC ; les cartes personnalisées sont signalées ;
  - les rapports de manabase et d'impressions (rapports/<deck>.manabase.json,
    <deck>.manabase_proposee.homogeneisation.json) dans une note jointe.
Avec --cartes : une note par carte (<vault>/Cartes/<nom>.md : texte, liens, decks qui
l'utilisent, liens [[wiki]] pour le graphe Obsidian).
Avec --rulings : télécharge les rulings officiels (API Scryfall, mis en cache dans
scryfall_data/rulings_cache.json) et les recopie dans les notes de cartes (--cartes).
À chaque passage : <vault>/Types/ (une note par type de carte), <vault>/Types-creatures/ (une par type de créature), <vault>/Projet/ (doc du projet publiée par la CI : README, code, couverture, qualité) et les couleurs
du graphe (.obsidian/graph.json : code, decks, mots-clés, une couleur par type de carte) ; le vault
s'ouvre sur la vue graphique globale (.obsidian/workspace.json, à générer Obsidian fermé).

Usage :
    lanceur.py vault decklist/MonDeck.txt [autres.txt ...] [--vault vault]
                              [--cartes] [--rulings] [--commander NOM]
    lanceur.py vault --scan [DOSSIER]   # tous les decks existants (decklist/ uniquement)
    lanceur.py vault "decklist/*.txt"  # ou un dossier, ou plusieurs fichiers

--scan : reprend tous les .txt de decklist/ (ou du dossier indiqué), jamais ceux de la racine sans rien refaire. Les options sont retrouvées, par
ordre de priorité, dans l'historique du lanceur (vault/.historique.jsonl), dans la mémoire des
options du lanceur (config/lanceur.json) et, à défaut, le commandant est lu dans le rapport
de manabase (rapports/<deck>.manabase.json).
"""

import re
from collections import Counter
from pathlib import Path

from erreurs import EntreeInvalideError
from roles import ROLE_PATTERNS, card_roles
from scryfall_bulk import LINE_RE, creature_subtypes  # lecteur de ligne commun

BAD_FILE = re.compile(r'[\\/:*?"<>|#^\[\]]')


def safe(name):
    """Nom de carte utilisable comme nom de fichier de note (caractères interdits par Obsidian remplacés par -)."""
    return BAD_FILE.sub("-", name).strip()


def deck_lines(text, *, side=False):
    """Cartes du deck (q, nom, set, num), ou avec side=True celles après SIDEBOARD: / MAYBEBOARD: (hors du deck)."""
    cards, in_side = [], False
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith(("//", "#")):
            continue
        header = raw.strip().rstrip(":").lower()
        if header in ("sideboard", "commander", "maybeboard"):
            in_side = in_side or header != "commander"
            continue
        m = LINE_RE.match(raw)
        if m and in_side == side:
            cards.append((int(m.group(1)), m.group(2).strip(), m.group(3), m.group(4)))
    return cards


MOXFIELD_RE = re.compile(r"https://(www\.)?moxfield\.com/decks/[\w-]+/?")


def deck_token_prints(entries, find, links, prints, forced=None, regles=None):
    """[(jeton, nom, set, num)] des jetons créés par les cartes (q, nom, set, num), un par jeton (l'importeur
    TTS en crée un exemplaire par jeton). Impression : celle forcée dans les préférences (« jetons »), sinon,
    parmi les impressions du meilleur niveau des réglages esthétiques (regles : esthetique.Regles), le set de
    jetons d'un set du deck (« tcmm » pour CMM), le plus utilisé d'abord, sinon celle que Scryfall lie à la
    carte. Cartes sans set : première impression connue de la carte."""
    forced = forced or {}
    use = Counter((st or "").lower() for _q, _n, st, _nm in entries if st)
    linked = {}
    for _q, name, st, num in entries:
        c = find(name)
        where = ((st or "").lower(), num or "")
        if where not in links and c:
            where = next(((p["set"], p["num"]) for p in c.get("prints", []) if (p["set"], p["num"]) in links), None)
        for key, s, n in links.get(where, ()):
            linked.setdefault(key, (s, n))

    def score(key, s_n):
        s = s_n[0]
        return (use[s[1:]] if s.startswith("t") else use[s], s_n == linked[key])

    def rang(key, s_n):
        look = prints[key].get("look", {}).get(s_n)
        return regles.niveau(look, "cartes")[0] if regles and look else 0

    out = []
    for key in sorted(linked, key=lambda k: prints[k]["name"]):
        if key in forced:
            s, n = forced[key][0], forced[key][1]
        else:
            meilleur = min(rang(key, s_n) for s_n in prints[key]["prints"])
            pool = [s_n for s_n in prints[key]["prints"] if rang(key, s_n) == meilleur]
            s, n = max(pool, key=lambda s_n: score(key, s_n))
            if score(key, (s, n))[0] == 0 and rang(key, linked[key]) == meilleur:
                s, n = linked[key]
        out.append((key, prints[key]["name"], s, n))
    return out


def deck_tokens(entries, find, links, prints, forced=None, regles=None):
    """Lignes « 1 Nom (SET) num » de deck_token_prints, pour l'importeur TTS."""
    return [
        f"1 {name} ({s.upper()}) {n}"
        for _k, name, s, n in deck_token_prints(entries, find, links, prints, forced, regles)
    ]


def lookup(oracle, alias, n):
    """Carte de l'index d'après un nom de decklist (alias, « A / B » de Moxfield, face avant seule)."""
    k = re.sub(r"\s+/{1,2}\s+", " // ", n.lower().strip())  # « A / B » (Moxfield) -> « A // B »
    return (
        oracle.get(k)
        or oracle.get(alias.get(k, ""))
        or oracle.get(k.split(" // ")[0])
        or oracle.get(alias.get(k.split(" // ")[0], ""))
    )


def deck_identity(ccards, cards):
    """Lettres WUBRG (« C » si incolore) : celles des commandants (union), sinon, commandant inconnu, celles des
    non-terrains du deck (même déduction que manabase.py). cards peut contenir None (carte introuvable)."""
    src = ccards or [c for c in cards if c and main_type(c) != "Land"]
    return "".join(x for x in "WUBRG" if any(x in c["identity"] for c in src)) or "C"


def commander_entry(stem, commander, table):
    """(1, nom, set, num) du commandant absent de la decklist : impression notée dans table (config/commandants.json :
    homogénéisation de la chaîne avec --commander, ou choix sur la page d'aperçu), sinon sans impression."""
    norm = lambda n: n.strip().lower().replace(" // ", " / ")
    for name, st, num in table.get(stem, []):  # un commandant, ou deux partenaires
        if norm(name) == norm(commander):
            return (1, name, st or None, num or None)
    return (1, commander, None, None)


def tts_list(commanders, cards, find, side=(), tokens=(), stem=None, table=None):
    """(lignes, cartes maison exclues) de la liste à coller dans l'importeur TTS. Format vérifié à l'import
    (tests/tts/FORMAT.md) : en-têtes Arena Commander / Deck / Sideboard, un bloc chacun ; le commandant
    arrive alors dans une pile à part ; les jetons, rangés par type, vont dans le bloc Sideboard.
    Deck et sideboard sont triés par type (SORT_ORDER). table : impressions des commandants (commander_entry)."""
    custom = []

    def tts_lines(entries):
        out = []
        for q, name, st, num in entries:
            c = find(name)
            if c and c.get("custom"):
                custom.append(name)
            else:
                tts_name = name.replace(" / ", " // ")  # l'importeur TTS veut « A // B » (Moxfield écrit « A / B »)
                out.append(f"{q} {tts_name}" + (f" ({st}) {num}" if st and num else f" ({st})" if st else ""))
        return out

    lows = {n.lower() for n in commanders}
    is_cmd = lambda e: e[1].lower() in lows
    lines = []
    if commanders:
        cmd = [
            next((e for e in cards if e[1].lower() == n.lower()), None) or commander_entry(stem, n, table or {})
            for n in commanders
        ]
        lines += ["Commander"] + tts_lines(cmd) + ["", "Deck"]
    by_type = lambda es: sorted(es, key=lambda e: type_rank(find(e[1])))  # stable : ordre du fichier par type
    lines += tts_lines(by_type([e for e in cards if not is_cmd(e)]))
    if side or tokens:
        lines += ["", "Sideboard"] + tts_lines(by_type(side))
    if tokens:  # « // » : ligne ignorée par l'importeur
        lines += ["// Jetons"] + list(tokens)
    return lines, custom


SORT_ORDER = [
    ("Planeswalker", "Planeswalkers"),
    ("Battle", "Batailles"),
    ("Creature", "Créatures"),
    ("Artifact", "Artefacts"),
    ("Enchantment", "Enchantements"),
    ("Instant", "Éphémères"),
    ("Sorcery", "Rituels"),
    ("Land", "Terrains"),
]


def type_rank(c):
    """Rang de la carte dans SORT_ORDER (len(SORT_ORDER) : autre ou inconnue), d'après la face avant :
    une créature-artefact est une créature, un artefact-terrain un terrain, un MDFC rituel // terrain un rituel."""
    t = (c or {}).get("type", "").split("//")[0].split("—")[0]
    if "Land" in t:
        return len(SORT_ORDER) - 1
    return next((i for i, (k, _) in enumerate(SORT_ORDER) if k in t), len(SORT_ORDER))


def main_type(c):
    """Type principal de la face avant (Land, Creature...), « Autre » si aucun ne figure dans la liste."""
    t = c["type"].split("—")[0]
    for k in ["Land", "Creature", "Planeswalker", "Battle", "Instant", "Sorcery", "Artifact", "Enchantment"]:
        if k in t:
            return k
    return "Autre"


def creature_types(c):
    """Types de créature de la face avant (Merfolk, Time Lord), pour une créature ou une carte Kindred (ex-Tribal).
    Un changelin maison garde ses types écrits (printed_type) : Shapeshifter sert à le retrouver."""
    return creature_subtypes(c.get("printed_type", c["type"]))


def creature_tags(c):
    """Tags des types de créature (time-lord) : sans groupe dans GRAPH_GROUPS, ils ne colorent pas la carte."""
    return [t.lower().replace(" ", "-") for t in creature_types(c)]


REPORT_RE = re.compile(
    r"\.(manabase(_proposee)?|rapport|sets_choisis)(\.|$)|manabase_proposee|\.rapport\.|\.sets_choisis\."
)


def is_report(path):
    """Vrai pour un rapport (manabase, homogénéisation, sets choisis) ou un fichier du dossier rapports/, à ne pas lire comme un deck."""
    p = Path(path)
    return bool(REPORT_RE.search(p.name)) or p.parent.name == "rapports"


MANABASE_JSON_VERSION = 1
HOMOGENEISATION_JSON_VERSION = 1


def card_keywords(c, all_kw):
    """Mots-clés d'une carte : champ Scryfall ; pour une carte personnalisée, repérés dans le texte."""
    kws = list(c.get("kw") or [])
    if c.get("custom") or not kws:
        for ln in (c.get("text") or "").splitlines():
            for tok in re.split(r"[,;]", re.sub(r"\(.*?\)", "", ln)):
                w = tok.strip()
                for k in all_kw:
                    if (w == k or w.startswith((k + " ", k + "\u2014"))) and k not in kws:
                        kws.append(k)
    return sorted(set(kws))


def print_arts(by_deck, pindex):
    """Illustrations d'une carte (une ligne par face) pour les impressions de ses decks, la plus jouée
    d'abord ; une illustration reprise par plusieurs impressions (réimpression) n'apparaît qu'une fois."""
    out, seen = [], set()
    for pr, _n in Counter(by_deck.values()).most_common():
        for ill, url in pindex[pr][3] if pr in pindex else ():
            if (ill or url) not in seen:
                seen.add(ill or url)
                out.append(f"![|300]({url})")  # largeur fixe : plusieurs illustrations sur une ligne
    return out


def split_cmd(cmd):
    """(entrée, [(option, valeur)]) à partir de la ligne de commande enregistrée : [entrée, deck, options...]
    depuis la refonte du lanceur, [python, chemin/script.py, deck, options...] avant (« chaine.py » -> « chaine »)."""
    i = next((k for k, a in enumerate(cmd) if a.endswith(".py")), 0)
    script = Path(cmd[i]).name.removesuffix(".py")
    toks = cmd[i + 1 :]
    opts, i = [], 0
    while i < len(toks):
        t = toks[i]
        if t.startswith("--"):
            if i + 1 < len(toks) and not toks[i + 1].startswith("--"):
                opts.append((t, toks[i + 1]))
                i += 2
                continue
            opts.append((t, ""))
        i += 1
    return script, opts


def group_cards(cards, find, commanders):
    """({type : [(q, nom, carte, set, num)]}, total, [introuvables]) des cartes du deck ; les commandants à part."""
    lows = {n.lower() for n in commanders}
    groups, total, missing = {}, 0, []
    for q, name, st, num in cards:
        c = find(name)
        total += q
        if c is None:
            missing.append(name)
            t = "Autre"
        else:
            t = main_type(c)
        if name.lower() in lows:
            t = "Commandant"
        groups.setdefault(t, []).append((q, name, c, st, num))
    return groups, total, missing


def deck_keywords(groups, all_kw):
    """{mot-clé : [noms]} des cartes du deck (le nom répété autant de fois que de lignes)."""
    deck_kw = {}
    for items in groups.values():
        for _q, name, c, _s, _n in items:
            if c:
                for k in card_keywords(c, all_kw):
                    deck_kw.setdefault(k, []).append(name)
    return deck_kw


WIN_RE = re.compile(
    r"you win the game|each opponent loses|target opponent loses|loses? the game|"
    r"deals? (?:\d+|x) damage to each opponent",
    re.IGNORECASE,
)


ARCHETYPES = {  # clé: (motif sur le texte des cartes, seuil de cartes pour retenir l'archétype)
    "mutation": (r"\bmutate\b|\bmutates\b|\bmutated\b", 4),
    "landfall": (
        r"[Ll]andfall|whenever (?:a|one or more|another) (?:nonbasic |basic )?lands? (?:you control )?enters?",
        5,
    ),
    "gates": (r"\bGates?\b", 5),
    "dévotion": (r"\bdevotion\b", 3),
    "jetons": (r"create[sd]? (?:a|an|\w+) [^.]*\btokens?\b", 7),
    "cimetière": (r"from (?:your|a) graveyard|\bmill\b|\bflashback\b|\bunearth\b|\bescape\b", 7),
    "sacrifice": (r"sacrifice (?:a|another|an|two)\b", 6),
    "marqueurs +1/+1": (r"\+1/\+1 counters?", 8),
    "clignotement": (r"exile (?:target|another|up to)[^.]*(?:then )?return[^.]*battlefield", 4),
    "gain de vie": (r"\bgain[s]? \d+ life|\blifelink\b", 7),
    "prepare": (r"\bprepare[ds]?\b|\bprepared\b", 5),
    "mill": (r"\bmills?\b|\bmilled\b|cards? in your library, you win", 6),
    "copie de sorts": (r"copy (?:it|that spell|target (?:instant|sorcery)|this spell)|\bmagecraft\b|\bstorm\b", 5),
    "pioche": (r"draws? (?:an additional|two|three|\w+ additional)|each player draws|draw two cards instead", 6),
}


def detect_archetypes(allc, ccards, deck_kw):
    """[(archétype, nb de cartes, [noms])] triés ; le texte du commandant compte triple.
    Les terrains ne comptent que pour gates / landfall (leurs effets de terrain ne définissent pas le plan)."""
    res = []
    cmc_of = {n: c["cmc"] for q, n, c in allc}
    for k, (pat, thr) in ARCHETYPES.items():
        pool = allc if k in ("gates", "landfall") else [(q, n, c) for q, n, c in allc if "Land" not in c["type"]]
        names = sorted({n for q, n, c in pool if re.search(pat, c["text"])}, key=lambda n: (cmc_of.get(n, 0), n))
        bonus = 3 if any(re.search(pat, c["text"]) for c in ccards) else 0
        if k == "landfall" and deck_kw.get("Landfall"):
            names = sorted(set(names) | set(deck_kw["Landfall"]))
        if len(names) + bonus >= thr:
            res.append((k, len(names) + bonus, names))
    # types : Shrines, enchantements
    shr = sorted(
        {n for q, n, c in allc if re.search(r"\bShrine\b", c["type"].split("—")[-1] if "—" in c["type"] else "")}
    )
    shr += [c["name"] for c in ccards if "Shrine" in c["type"]]
    if len(shr) >= 4:
        res.append(("shrines", len(shr) + 3, shr))
    volt = voltron_pieces(allc)
    cmd_volt = any(
        re.search(r"equipped|enchanted creature|\bAura\b|\bEquipment\b|commander damage|\bequip\b", c["text"])
        for c in ccards
    )
    if len(volt) >= 7 or (cmd_volt and len(volt) >= 4):
        res.append(("voltron", len(volt) + (3 if cmd_volt else 0), volt))
    ench = sorted({n for q, n, c in allc if "Enchantment" in c["type"] and "Land" not in c["type"]})
    if len(ench) >= 18 and not any(k == "shrines" for k, _, _ in res):
        res.append(("enchantements", len(ench), ench))
    res = sorted(res, key=lambda r: -r[1])
    if res:  # archétypes génériques : gardés seulement s'ils pèsent ou si le commandant les soutient
        top = res[0][1]
        generic = {"cimetière", "gain de vie", "jetons", "pioche", "landfall"}

        def keep(r):
            k, n, _ = r
            if k not in generic or n >= 0.7 * top:
                return True
            return any(re.search(ARCHETYPES[k][0], c["text"]) for c in ccards)

        res = [r for r in res if keep(r)]
    return res


# Table de données (cartes rangées par catégorie), pas une exception par carte : pas de lien vers les notes de cartes
KNOWN_FINISHERS = {  # catégorie : cartes qui concluent une partie (ordre = force décroissante)
    "go-wide / jetons": [
        "Craterhoof Behemoth",
        "End-Raze Forerunners",
        "Overwhelming Stampede",
        "Triumph of the Hordes",
        "Overrun",
        "Tyvar Kell",
        "Finale of Devastation",
        "Rhythm of the Wild",
        "Shalai, Voice of Plenty",
        "Rally the Ancestors",
        "Hellkite Charger",
        "Coat of Arms",
        "Door of Destinies",
        "Mirror Entity",
        "Adeline, Resplendent Cathar",
        "Anthem of Rakdos",
        "Cathars' Crusade",
    ],
    "drain / dégâts de masse": [
        "Exsanguinate",
        "Torment of Hailfire",
        "Gray Merchant of Asphodel",
        "Comet Storm",
        "Banefire",
        "Fireball",
        "Crater's Claws",
        "Terror of the Peaks",
        "Purphoros, God of the Forge",
        "Impact Tremors",
        "Rite of the Raging Storm",
        "Rolling Earthquake",
        "Bloodthirsty Blade",
        "Vengeful Bloodwitch",
        "Aetherflux Reservoir",
        "Fault Line",
        "Stensian Sanguinist",
        "Leech Collector",
    ],
    "victoire alternative": [
        "Thassa's Oracle",
        "Laboratory Maniac",
        "Jace, Wielder of Mysteries",
        "Approach of the Second Sun",
        "Revel in Riches",
        "Mayael's Aria",
        "Felidar Sovereign",
        "Test of Endurance",
        "Coalition Victory",
        "Door to Nothingness",
        "Epic Struggle",
        "Barren Glory",
        "Helix Pinnacle",
        "Hellkite Tyrant",
        "Maze's End",
        "Battle of Wits",
        "Biovisionary",
        "Simic Ascendancy",
        "Mortal Combat",
        "Last Stand",
        "Chance Encounter",
        "Near-Death Experience",
        "Lich's Mastery",
    ],
    "mill": [
        "Maddening Cacophony",
        "Traumatize",
        "Fraying Sanity",
        "Fractured Sanity",
        "Persistent Petitioners",
        "Mind Funeral",
        "Increasing Confusion",
        "Psychic Corrosion",
        "Teferi's Tutelage",
        "Altar of the Brood",
        "Mindcrank",
        "Hedron Crab",
        "Archive Trap",
    ],
    "combat supplémentaire": [
        "Aggravated Assault",
        "Relentless Assault",
        "Waves of Aggression",
        "Moraug, Fury of Akoum",
        "Najeela, the Blade-Blossom",
        "Hellkite Charger",
        "Combat Celebrant",
        "Seize the Day",
        "World at War",
        "Karlach, Raging Tiefling",
    ],
    "voltron": [
        "Embercleave",
        "Colossus Hammer",
        "Sword of Feast and Famine",
        "Sword of Fire and Ice",
        "Sword of Body and Mind",
        "Blightsteel Colossus",
        "Shadowspear",
        "Rancor",
        "Helm of the Host",
        "Hammer of Nazahn",
        "Bonesplitter",
        "Ethereal Armor",
        "Sigarda's Aid",
    ],
}


def known_finishers(allc, ccards):
    """[(catégorie, [noms])] : finisseurs connus présents dans le deck (commandants exclus), dans l'ordre de force."""
    have = {n.lower() for q, n, c in allc} - {c["name"].lower() for c in ccards}
    out, seen = [], set()
    for cat, names in KNOWN_FINISHERS.items():
        ns = [n for n in names if n.lower() in have and n not in seen]
        # protection / pose d'équipement : ne sont des finisseurs que dans la catégorie voltron
        seen |= set(ns)
        if ns:
            out.append((cat, ns))
    return out


WIN_GROUPS = [
    ("Victoire directe (« vous gagnez la partie »)", r"you win the game", True),
    (
        "Les adversaires perdent la partie",
        r"(?:target (?:player|opponent)|each opponent|that player) loses the game|loses the game",
        False,
    ),
    (
        "Dégâts / pertes de vie de masse",
        (
            r"deals? (?:\d+|x|twice x|that much) damage to each (?:opponent|creature|player)|deals? damage to each opponent|"
            r"each opponent loses (?:\d+|x|life equal)|damage equal to (?:the )?(?:total |that creature's |number of )?(?:power|[A-Za-z]+s you control)|double (?:the damage|all damage)|"
            r"(?:an )?additional combat phase|doubles? the (?:amount of )?(?:damage|life)"
        ),
        False,
    ),
    (
        "Mill massif (vider la bibliothèque)",
        (
            r"(?:each opponent|target (?:player|opponent)|enchanted player) mills? (?:\w+ cards|half|x)|mills? (?:twelve|\w+) cards.*target player|"
            r"whenever you draw a card, (?:each )?(?:opponent|target opponent) mills"
        ),
        False,
    ),
    (
        "Boost de masse / finisseurs (go-wide, jetons)",
        (
            r"creatures you control (?:each )?(?:get|gain|have) (?:\+|trample|double strike|haste|menace|flying|"
            r"can't be blocked|\w+ and (?:trample|haste))|put (?:a|an additional|\w+) \+1/\+1 counters? on each creature you control|"
            r"for each creature you control|double the power|each creature you control (?:gets|gains|assigns)|"
            r"creatures you control have base power|target creature gets \+x/\+x[^.]*for each"
        ),
        False,
    ),
]


def win_groups(allc, ccards, exclude=()):
    """[(libellé, [noms])] : chaque carte du deck (hors commandant) classée dans la première famille qui la reconnaît.
    Seule la famille « vous gagnez la partie » inclut les terrains."""
    seen, out = set(exclude) | {c["name"] for c in ccards}, []
    for label, pat, with_lands in WIN_GROUPS:
        ns = sorted(
            {
                n
                for q, n, c in allc
                if n not in seen
                and (with_lands or "Land" not in c["type"])
                and re.search(pat, c["text"], re.IGNORECASE)
            }
        )
        seen |= set(ns)
        if ns:
            out.append((label, ns))
    return out


def voltron_pieces(allc):
    """Équipements / auras du deck triés par efficacité (bonus de force/endurance, double strike, évasion, protection)."""
    res = []
    for _q, n, c in allc:
        t = c["type"]
        if not ("Equipment" in t or ("Aura" in t and "Enchantment" in t)):
            continue
        txt = c["text"]
        s = 0
        for m in re.finditer(r"\+(\d+)/\+(\d+)", txt):
            s += int(m.group(1)) + int(m.group(2)) * 0.5
        s += 4 * bool(re.search(r"double strike", txt)) + 2 * bool(
            re.search(r"can't be blocked|menace|flying|trample", txt)
        )
        s += 2 * bool(re.search(r"additional combat|untap", txt))
        s += 3 * bool(
            re.search(
                r"equipped creature (?:gets|has) [^.]*(?:for each|equal to)|enchanted creature gets [^.]*(?:for each|equal to)",
                txt,
            )
        )
        if s == 0:  # protection / célérité seule (Greaves, Boots, Darksteel Plate) : pas une pièce voltron
            continue
        s += 2 * bool(re.search(r"hexproof|indestructible|shroud|protection from", txt))
        res.append((s, n))
    return [n for s, n in sorted(res, key=lambda x: (-x[0], x[1]))]


def detect_roles(spells):
    """[(rôle, [noms])] des sorts (q, nom, carte) selon ROLE_PATTERNS."""
    roles = []
    for role in ROLE_PATTERNS:
        names = sorted({n for q, n, c in spells if role in card_roles(c)})
        if names:
            roles.append((role, names))
    return roles


def keyword_rule(cr, name):
    """Texte des Comprehensive Rules (cr) sur un mot-clé, en paragraphes : sa règle (701 / 702), sinon
    son entrée du glossaire, sinon la règle 207.2c s'il est un mot de capacité ; None si rien."""
    m = re.search(rf"^70[12]\.\d+\. {re.escape(name)}$", cr, re.MULTILINE | re.IGNORECASE)
    if m:
        nxt = re.compile(r"^\d{3}\.(?:\d+\.)? ", re.MULTILINE).search(cr, m.end())  # règle suivante
        return [p.strip() for p in cr[m.end() : nxt.start() if nxt else None].split("\n\n") if p.strip()]
    if "\nGlossary\n" in cr:
        for block in cr[cr.rindex("\nGlossary\n") :].split("\n\n")[1:]:  # le 1er « Glossary » est le sommaire
            head, _, rest = block.strip().partition("\n")
            if head.lower() == name.lower() and rest:
                return rest.split("\n")
    m = re.search(r"^(207\.2c .*?) The ability words are (.*)\.$", cr, re.MULTILINE)
    if m and name.lower() in {w.removeprefix("and ").replace("’", "'") for w in m.group(2).split(", ")}:
        return [m.group(1)]
    return None


# Obsidian colore un nœud avec le PREMIER groupe qui correspond (code d'abord).
GRAPH_GROUPS = [
    ("tag:#code", 0x4A90D9),
    ("tag:#deck", 0xF1C40F),
    ("tag:#keyword", 0x3F51B5),
    ("tag:#creature-type", 0x00E5FF),
    ("tag:#creature", 0x27AE60),
    ("tag:#planeswalker", 0x9B59B6),
    ("tag:#instant", 0x48C9B0),
    ("tag:#sorcery", 0xC0392B),
    ("tag:#artifact", 0xCDDC39),
    ("tag:#enchantment", 0xF5A0C8),
    ("tag:#battle", 0xA0522D),
    ("tag:#land", 0xC8A165),
    ("tag:#other", 0x666666),
    ("tag:#report", 0xE67E22),
]


CARD_REF = re.compile(r"\[\[Cartes/([^\]|#]+)(?:\|[^\]]*)?\]\]")


def refs_by_card(refs):
    """{note de carte: [(module, ligne, raison)]} : refs (card_refs) vues depuis les cartes."""
    out = {}
    for m, items in sorted(refs.items()):
        for ln, n, why in items:
            out.setdefault(n, []).append((m, ln, why))
    return out


def resolve_card_refs(by_card, find):
    """{note: nom Scryfall} des cartes citées dans le code. EntreeInvalideError sur un lien qui ne mène à aucune
    note : nom inconnu de l'index, ou écrit autrement que le nom du fichier de la note (casse, « // »)."""
    out = {}
    for n, where in by_card.items():
        c = find(n) or find(n.replace(" -- ", " // "))
        lieux = ", ".join(f"{m}.py ligne {ln}" for m, ln, _ in where)
        if c is None:
            raise EntreeInvalideError(f"Lien [[Cartes/{n}]] ({lieux}) : carte inconnue de l'index Scryfall.")
        if safe(c["name"]) != n:
            raise EntreeInvalideError(
                f"Lien [[Cartes/{n}]] ({lieux}) : écrire [[Cartes/{safe(c['name'])}]] (nom de la note)."
            )
        out[n] = c["name"]
    return out


def graph_colors(cfg):
    """Groupes de couleur du graphe Obsidian (.obsidian/graph.json) : code d'un côté, decks et cartes de
    l'autre. Garde les autres réglages et groupes de l'utilisateur."""
    ours = {q for q, _ in GRAPH_GROUPS} | {"tag:#mtg"}  # tag:#mtg : ancien groupe de ce script, retiré
    cfg["colorGroups"] = [{"query": q, "color": {"a": 1, "rgb": c}} for q, c in GRAPH_GROUPS] + [
        g for g in cfg.get("colorGroups", []) if g.get("query") not in ours
    ]
    return cfg


def graph_startup(cfg):
    """Obsidian rouvre la disposition de .obsidian/workspace.json : la zone principale y devient un seul
    onglet, la vue graphique globale (panneaux latéraux gardés), pour que le vault s'ouvre sur le graphe."""
    leaf = "6d7467677261706b"  # identifiants fixes au format d'Obsidian (16 chiffres hexadécimaux)
    cfg["main"] = {
        "id": "6d74676d61696e30",
        "type": "split",
        "direction": "vertical",
        "children": [
            {
                "id": "6d74677461627330",
                "type": "tabs",
                "children": [{"id": leaf, "type": "leaf", "state": {"type": "graph", "state": {}}}],
            }
        ],
    }
    cfg["active"] = leaf
    return cfg
