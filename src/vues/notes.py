"""Vue markdown du vault Obsidian : notes de deck, de carte, de rapport, de mot-clé et de type, plan de jeu
et liens. Reçoit des données déjà lues (le contrôleur controleurs/vault.py lit et écrit les fichiers) et
l'analyse de vault_obsidian (archétypes, finisseurs, rôles) ; rend des lignes ou des textes."""

import datetime as dt
import re
import unicodedata
import urllib.parse
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from typing import Any

import regles_speciales as rs
import vues.texte as vt
from vault_obsidian import (
    ARCHETYPES,
    card_keywords,
    creature_tags,
    creature_types,
    detect_archetypes,
    detect_roles,
    keyword_rule,
    known_finishers,
    main_type,
    print_arts,
    safe,
    split_cmd,
    tts_list,
    win_groups,
)

# carte de l'index partagé ; find(nom) : la carte ou None ; lien_carte : find quand les notes de carte existent
type Carte = dict[str, Any]
type Find = Callable[[str], Carte | None]
# carte d'un groupe de la liste : (quantité, nom de la decklist, carte ou None, set, numéro)
type Entree = tuple[int, str, Carte | None, str | None, str | None]
type Groupes = dict[str, list[Entree]]
# carte trouvée du deck : (quantité, nom, carte) ; archétype : (nom, cartes, noms) ; finisseurs : (catégorie, noms)
type Jouee = tuple[int, str, Carte]
type Archetype = tuple[str, int, list[str]]
type Finisseurs = list[tuple[str, Iterable[str]]]
# (set, numéro) -> (nom du set, date, petite image, illustrations) : scryfall_bulk.build_prints
type IndexImpressions = dict[tuple[str, str], tuple[Any, ...]]

TYPE_ORDER = [
    "Commandant",
    "Creature",
    "Planeswalker",
    "Instant",
    "Sorcery",
    "Artifact",
    "Enchantment",
    "Battle",
    "Land",
]


TYPE_FR = {
    "Commandant": "Commandant",
    "Creature": "Créatures",
    "Planeswalker": "Planeswalkers",
    "Instant": "Éphémères",
    "Sorcery": "Rituels",
    "Artifact": "Artefacts",
    "Enchantment": "Enchantements",
    "Battle": "Batailles",
    "Land": "Terrains",
    "Autre": "Autres",
}


# tag ASCII des notes de carte et de type (couleur dans le graphe)
TYPE_TAG = {
    "Creature": "creature",
    "Planeswalker": "planeswalker",
    "Instant": "instant",
    "Sorcery": "sorcery",
    "Artifact": "artifact",
    "Enchantment": "enchantment",
    "Battle": "battle",
    "Land": "land",
    "Autre": "other",
}


def tts_block(
    identity: str | None,
    commanders: Sequence[str],
    cards: Sequence[Any],
    find: Find,
    urls: dict[str, str],
    moxfield: str | None = None,
    stem: str | None = None,
    side: Sequence[Any] = (),
    tokens: Sequence[Any] = (),
    table: dict[str, Any] | None = None,
) -> list[str]:
    """Section « Tabletop Simulator » de la note du deck : dos, playmat (urls, lues dans config/tts.json) et liste
    pour l'importeur."""
    L = ["## Tabletop Simulator", ""]
    for key, label in (("dos", "Dos de carte"), ("playmat", "Playmat")):
        url = urls.get(key)
        if not url:
            L += [
                (
                    f"**{label}** : _aucune URL pour ce deck ni pour l'identité « {identity or '?'} » "
                    "dans config/tts.json_"
                ),
                "",
            ]
            continue
        L += [f"**{label}** : {url}", "", f"![{label}]({url})", ""]
        if key == "playmat":
            L += ["Commande à coller dans le chat TTS :", "", "```", f"playmat {url}", "```", ""]
    lines, custom = tts_list(commanders, cards, find, side, tokens, stem, table)
    if moxfield:
        L += [f"Lien à coller dans l'importeur : {moxfield}", "", "Ou, sans Moxfield, la liste :", ""]
    else:
        L += ["Liste à coller dans l'importeur :", ""]
    L += ["```"] + lines + ["```", ""]
    if stem:
        L += [
            f"Ou, dans un terminal : `lanceur.py tts {stem}` copie la liste, puis le dos et le playmat, un par un.",
            "",
        ]
    if custom:
        L += ["_Cartes maison non incluses, à ajouter à la main : " + ", ".join(custom) + "._", ""]
    return L


def scry_url(card: Carte, setn: str | None = None, num: str | None = None) -> str:
    """Lien Scryfall de l'impression (set, numéro), sinon de la première impression connue, sinon une recherche par nom exact."""
    if setn and num:
        return f"https://scryfall.com/card/{setn.lower()}/{num}"
    pr = card.get("prints") or []
    if pr:
        return f"https://scryfall.com/card/{pr[0]['set']}/{pr[0]['num']}"
    return "https://scryfall.com/search?q=" + urllib.parse.quote(f'!"{card["name"]}"')


def edhrec_url(name: str) -> str:
    """Lien EDHREC de la carte (face avant pour une carte double)."""
    slug = re.sub(r"[^a-z0-9 -]", "", name.split("//", 1)[0].strip().lower().replace("'", ""))
    return "https://edhrec.com/cards/" + re.sub(r"\s+", "-", slug)


def dshow(e: dict[str, Any]) -> str:
    """Date d'une entrée de l'historique, à la minute ; une date non numérique est gardée telle quelle."""
    return e["date"][:16] if e["date"][:1].isdigit() else e["date"]


def synth_manabase(data: dict[str, Any]) -> str:
    """Synthèse markdown du rapport de manabase, lue dans les données JSON (pas dans le texte)."""
    r = data["rapport"]
    v, x, t = r["vue"], r["echanges"], r["taille"]
    pct = "{:.1%}".format
    L = [
        f"- Identité : {' '.join(r['identite']) or 'aucune'}"
        + (f" · commandant : {data['commandant']}" if data.get("commandant") else ""),
        f"- Score (sorts jouables à la courbe) : {pct(x['score_avant'])} → {pct(x['score_apres'])}",
        (
            f"- Terrains : {v['terrains']} ({v['basiques']} basiques), conseillé ~{v['terrains_conseilles']} · "
            f"cailloux / créatures de mana : {v['cailloux']}"
            f"{', Leyline of the Guildpact ×' + str(v['leyline']) if v['leyline'] else ''}"
            f"{', médaillons ×' + str(v['medaillons_qte']) + ' (' + ', '.join(v['medaillons']) + ')' if v['medaillons'] else ''}"
            f" · MV moyenne {v['mv_moyenne']:.2f} · "
            f"ramp / pioche à bas coût : {v['ramp']}"
        ),
        f"- Taille du deck : {t['cartes']} / {t['cible']}",
        "",
    ]
    after = {c["nom"]: c for c in r["avant_apres"]}
    L += [
        "## Couleurs",
        "",
        "| Couleur | Symboles | Cible | Sources avant | Sources après | Verdict après |",
        "|---|---|---|---|---|---|",
    ]
    for c in r["couleurs"]:
        a = after.get(c["nom"])
        L.append(
            f"| {c['nom']} | {c['symboles']:.0f} | {c['cible']:.0f} | {c['sources']:.1f} | "
            f"{a['apres']:.1f} | {a['verdict']} |"
            if a
            else f"| {c['nom']} | {c['symboles']:.0f} | {c['cible']:.0f} | {c['sources']:.1f} | | {c['verdict']} |"
        )
    s = r["synergies"]
    syn = (
        [
            f"Famille {f['nom'].capitalize()} ({'forcée' if f['forcee'] else 'détectée'}, {f['cartes']} carte(s))"
            for f in s["familles"]
        ]
        + [
            f"{e['effet'].capitalize()} ({'forcé' if e['force'] else 'détecté'}, {e['cartes']} carte(s))"
            for e in s["effets"]
        ]
        + ([f"Mots-clés : {', '.join(s['mots_cles'])}"] if s["mots_cles"] else [])
    )
    L += ["", "## Synergies retenues", ""] + ([f"- {x_}" for x_ in syn] or ["Aucune."])
    L += ["", "## Échanges proposés", ""]
    if x["retraits"] or x["ajouts"]:
        L += [f"- **−{c['qte']}** {c['nom']}" for c in x["retraits"]]
        L += [f"- **+{c['qte']}** {c['nom']} _{c['desc']}_" for c in x["ajouts"]]
    else:
        L.append("Aucun échange : la mana base est déjà cohérente.")
    if r["utilitaires"] and r["utilitaires"]["ajouts"]:
        L += ["", "## Utilitaires de mana ajoutés", ""]
        L += [f"- **+1** {c['nom']} (MV {c['mv']}, {c['desc']})" for c in r["utilitaires"]["ajouts"]]
    if r["basiques_finaux"]:
        L += ["", "Basiques finaux : " + ", ".join(f"{b['nom']} {b['qte']}" for b in r["basiques_finaux"])]
    if r["exclus"] or r["verrouilles"] or r["retires"]:
        L += ["", "## Terrains exclus", ""]
        if r["exclus"]:
            L += [f"{sum(e['terrains'] for e in r['exclus'])} terrains jamais proposés. Principales raisons :", ""]
            L += [f"- {e['terrains']} : {e['raison']}" for e in r["exclus"][:5]]
        if r["retires"] or r["verrouilles"]:
            L += ["", "Déjà dans le deck :", ""]
            L += [f"- **Retiré** {d['nom']} ×{d['qte']} ({d['raison']})" for d in r["retires"]]
            L += [f"- Gardé : {d['nom']} ({d['raison']})" for d in r["verrouilles"]]
    sim = r["simulation"]
    if sim:
        L += ["", f"## Simulation ({sim['parties']} parties)", "", "| Métrique | Avant | Après |", "|---|---|---|"]
        for m in sim["lignes"]:
            f = pct if m["type"] == "pct" else "{:.2f}".format
            L.append(f"| {m['metrique']} | {f(m['avant'])} | {f(m['apres'])} |")
    return "\n".join(L) + "\n"


def synth_sets(data: dict[str, Any]) -> str:
    """Synthèse markdown de l'homogénéisation, lue dans rapports/<deck>.homogeneisation.json (pas dans le texte)."""
    r = data["rapport"]
    s = r["sets"]
    L = [
        f"- {r['changes']} changements, {r['optimales']} déjà optimales, {r['introuvables']} introuvables",
        f"- Total : {vt.sets_total(r)}",
    ]
    if s["preferes"]:
        L += ["- Sets préférés : " + ", ".join(f"{c.upper()} ({n} carte(s))" for c, n in s["preferes"])]
    if s["autorises"]:
        L += [f"- Sets autorisés retenus ({len(s['autorises'])}) : " + ", ".join(c.upper() for c, _ in s["autorises"])]
    if s["bannis"]:
        L += [
            "- Dernier recours (bannis/repli) : "
            + "; ".join(f"{c.upper()} (seule option pour {n} carte(s))" for c, n in s["bannis"])
        ]
    banned = [e for e in r["lignes"] if e["etat"] == "change" and e["banni"]]
    if banned:
        L += ["", "### Cartes imprimées dans un set banni (aucune alternative)", ""]
        L += [f"- {e['carte']} → ({e['apres'][0]}) {e['apres'][1]}" for e in banned]
    return "\n".join(L) + "\n"


def card_link(name: str, lien_carte: Find | None) -> str:
    """Lien vers la note de la carte, nommée d'après le nom Scryfall : le nom de la decklist peut différer
    (Moxfield « A / B » contre « A // B », nom alternatif), et un lien vers une note absente crée une note
    vide au clic dans Obsidian. Carte introuvable : pas de note, donc pas de lien. lien_carte : recherche de carte
    quand les notes de carte existent (--cartes), sinon None : pas de lien."""
    c = lien_carte(name) if lien_carte else None
    return f"[[Cartes/{safe(c['name'])}|{name}]]" if c else name


def card_line(q: int, name: str, c: Carte | None, st: str | None, num: str | None, lien_carte: Find | None) -> str:
    """Ligne de la liste d'un deck : quantité, nom (lien vers la note si --cartes), Scryfall, EDHREC."""
    nm = card_link(name, lien_carte)
    if c and c.get("custom"):
        return f"- {q} {nm} · _carte personnalisée_"
    c0 = c or {"name": name, "prints": []}
    return f"- {q} {nm} · [S]({scry_url(c0, st, num)}) · [E]({edhrec_url(name)})"


def print_label(pr: tuple[str, str], pindex: IndexImpressions) -> str:
    """« Nom du set (SET #num) » relié à la page Scryfall de l'impression."""
    name = pindex[pr][0] if pr in pindex else ""
    code = f"{pr[0].upper()} #{pr[1]}"
    return f"[{name} ({code})]({scry_url({}, *pr)})" if name else f"[{code}]({scry_url({}, *pr)})"


def report_note(
    stem: str,
    manabase: dict[str, Any] | None = None,
    sets: dict[str, Any] | None = None,
    *,
    old_manabase: bool = False,
    old_sets: bool = False,
) -> str:
    """Note Decks/Rapports/<deck> - rapport.md : synthèses lues dans les rapports JSON (manabase, sets : données
    chargées) ; old_* : seul un rapport texte d'avant le JSON existe (pas de relecture du texte)."""
    body = [
        f'---\ndeck: "{stem}"\ntags: [report]\n---\n\n# Rapport : {stem}\n',
        f"Retour : [[Decks/{safe(stem)}|{stem}]]\n",
        "# Manabase\n",
    ]
    if manabase:
        body.append(synth_manabase(manabase))
    elif old_manabase:
        body.append(
            "_Rapport de manabase à régénérer : relancer la manabase sur ce deck "
            f"(le vault lit `rapports/{stem}.manabase.json`)._\n"
        )
    else:
        body.append("_Pas de rapport de manabase._\n")
    if sets:
        body += ["", "# Impressions (sets)", "", synth_sets(sets)]
    elif old_sets:
        body += [
            "",
            "# Impressions (sets)",
            "",
            (
                "_Rapport d'impressions à régénérer : relancer l'homogénéisation sur ce deck "
                f"(le vault lit `rapports/{stem}.manabase_proposee.homogeneisation.json`)._\n"
            ),
        ]
    return "\n".join(body)


def _frontmatter_deck(
    stem: str, commanders: Sequence[str], identity: str, total: int, finishers: Finisseurs
) -> list[str]:
    """Propriétés de la note du deck ; un tag finisher-<catégorie> par finisseur reconnu du plan généré."""
    tg = [
        re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFD", c.lower()).encode("ascii", "ignore").decode()).strip(
            "-"
        )
        for c, _ in finishers
    ]
    return [
        "---",
        f'deck: "{stem}"',
        f'commandant: "{" ; ".join(commanders)}"',
        f'identite: "{identity}"',
        f"cartes: {total}",
        f"maj: {dt.date.today().isoformat()}",
        "tags: [deck, " + ", ".join("finisher-" + t for t in tg) + "]" if tg else "tags: [deck]",
        "---",
        "",
        f"# {stem}",
        "",
    ]


def _resume_deck(
    commanders: Sequence[str], ccards: Sequence[Carte], identity: str, moxfield: str | None, lien_carte: Find | None
) -> list[str]:
    """Commandants, identité et lien Moxfield en tête de note."""
    L: list[str] = []
    if commanders:
        L.append(
            f"**Commandant{'s' if len(commanders) > 1 else ''}** : "
            + " ; ".join(card_link(n, lien_carte) for n in commanders)
        )
    if identity:
        L.append(f"**Identité** : {identity}" + ("" if ccards else " (déduite des cartes du deck)"))
    if moxfield:
        L.append(f"**Moxfield** : {moxfield}")
    return L


def _regles_du_commandant(ccards: Sequence[Carte], groups: Groupes, lien_carte: Find | None) -> list[str]:
    """Règle spéciale du commandant (texte officiel) et cartes hors règles (avertissement)."""
    L: list[str] = []
    for c in ccards:
        rule_line = next(
            (ln for ln in c["text"].splitlines() if rs.rule_of(c) and re.search(r"Rulebreaker|deck can include", ln)),
            None,
        )
        if rule_line:  # texte officiel Scryfall de la règle
            L += ["> [!info] Règle du commandant", f"> {rule_line}", ""]
    warn = rs.warnings(ccards, [(q, c) for g in groups.values() for q, _n, c, _s, _nm in g if c])
    if warn:
        L += ["> [!warning] Hors règles (avertissement seulement : le deck reste tel quel)"]
        L += [f"> - {card_link(n, lien_carte)} : {why}" for n, why in warn] + [""]
    return L


def _options_utilisees(hist: Sequence[dict[str, Any]]) -> list[str]:
    """Dernier lancement de chaque script sur ce deck (historique)."""
    L = ["## Options utilisées", ""]
    if not hist:
        return [
            *L,
            (
                "_Aucun lancement enregistré pour ce deck (lance-le depuis le lanceur : "
                "chaque exécution est historisée dans `vault/.historique.jsonl`)._"
            ),
            "",
        ]
    last = {split_cmd(e["cmd"])[0]: e for e in hist}  # dernier lancement de chaque script
    L += ["```bash"]
    for e in last.values():
        shown = e["cmd"][1:] if any(a.endswith(".py") for a in e["cmd"]) else ["lanceur.py", *e["cmd"]]
        L += [f"# {dshow(e)}", " ".join(f'"{a}"' if " " in a or "'" in a else a for a in shown)]
    return [*L, "```", ""]


def _mots_cles_du_deck(deck_kw: dict[str, list[str]]) -> list[str]:
    if not deck_kw:
        return []
    return [
        "## Mots-clés du deck",
        "",
        " · ".join(
            f"[[Mots-cles/{safe(k)}|{k}]] ({len(set(v_))})"
            for k, v_ in sorted(deck_kw.items(), key=lambda kv: (-len(set(kv[1])), kv[0]))
        ),
        "",
    ]


def _liste(groups: Groupes, lien_carte: Find | None) -> list[str]:
    """Liste du deck, par type."""
    L = ["## Liste", "", "_Liens : **S** = page Scryfall de la carte (rulings en bas de page), **E** = EDHREC._", ""]
    for t in TYPE_ORDER + ["Autre"]:
        if t not in groups:
            continue
        n = sum(q for q, *_ in groups[t])
        L += [f"### {TYPE_FR[t]} ({n})", ""]
        L += [
            card_line(q, name, c, st, num, lien_carte)
            for q, name, c, st, num in sorted(groups[t], key=lambda x: x[1].lower())
        ]
        L.append("")
    return L


def _sideboard(
    side: Sequence[tuple[int, str, str | None, str | None]], find: Find, lien_carte: Find | None
) -> tuple[list[str], list[str]]:
    """(lignes du sideboard, cartes du sideboard introuvables dans l'index)."""
    if not side:
        return [], []
    L = [
        f"## Sideboard ({sum(q for q, *_ in side)})",
        "",
        "_Hors du deck : absent des comptes et de la présentation ; pile à part dans l'import TTS._",
        "",
    ]
    missing: list[str] = []
    for q, name, st, num in sorted(side, key=lambda x: x[1].lower()):
        c = find(name)
        if c is None:
            missing.append(name)
        L.append(card_line(q, name, c, st, num, lien_carte))
    L.append("")
    return L, missing


def _sortis(sortis: dict[str, list[str]] | None, lien_carte: Find | None) -> list[str]:
    if not sortis:
        return []
    L = ["## Cartes commentées sorties du deck", "", "_Commentaires gardés dans config/commentaires.json._", ""]
    for carte, textes in sortis.items():
        L += [f"- {card_link(carte, lien_carte)}"] + [f"  - {t}" for t in textes]
    return [*L, ""]


def deck_note(
    stem: str,
    commanders: Sequence[str],
    ccards: Sequence[Carte],
    identity: str,
    groups: Groupes,
    total: int,
    missing: Iterable[str],
    side: Sequence[tuple[int, str, str | None, str | None]],
    find: Find,
    deck_kw: dict[str, list[str]],
    hist: Sequence[dict[str, Any]],
    moxfield: str | None = None,
    presentation: str | None = None,
    report: str | None = None,
    tts: Iterable[str] = (),
    sortis: dict[str, list[str]] | None = None,
    lien_carte: Find | None = None,
) -> list[str]:
    """Lignes de la note Decks/<deck>.md. hist : lancements du deck (historique) ; presentation : texte de
    config/presentations/<deck>.md ou None ; report : nom de la note de rapport, ou None ; tts : section TTS ;
    sortis : {carte : commentaires} des cartes commentées sorties du deck (config/commentaires.json) ; lien_carte :
    card_link."""
    pres, finishers = presentation_block(ccards, groups, deck_kw, presentation, lien_carte=lien_carte)
    L = _frontmatter_deck(stem, commanders, identity, total, finishers)
    L += _resume_deck(commanders, ccards, identity, moxfield, lien_carte)
    L += [f"**Cartes** : {total}", ""]
    L += _regles_du_commandant(ccards, groups, lien_carte)
    L += pres
    L += _options_utilisees(hist)
    if report:
        L += ["## Rapport", "", f"Synthèse manabase + sets : [[Decks/Rapports/{report}|{report}]]", ""]
    L += _mots_cles_du_deck(deck_kw)
    L += _liste(groups, lien_carte)
    side_lines, side_missing = _sideboard(side, find, lien_carte)
    L += side_lines
    L += list(tts)
    L += _sortis(sortis, lien_carte)
    missing = list(missing) + side_missing
    if missing:
        L += ["## Cartes introuvables dans l'index", ""] + [f"- {m}" for m in missing] + [""]
    return L


def _carte_entete(c: Carte, all_kw: Iterable[str]) -> list[str]:
    """Propriétés, texte, types de créature, règle brisée et mots-clés de la carte."""
    L = [
        "---",
        f'carte: "{c["name"]}"',
        f'type: "{c["type"]}"',
        f"mv: {int(c['cmc'])}",
        "tags: [" + ", ".join(["card", TYPE_TAG[main_type(c)]] + creature_tags(c)) + "]",
        "---",
        "",
        f"# {c['name']}",
        "",
        f"*{c['type']}* · {c['cost'] or '—'} · [[Types/{TYPE_FR[main_type(c)]}|{TYPE_FR[main_type(c)]}]]",
        "",
        c["text"].replace("\n", "\n\n"),
        "",
    ]
    if creature_types(c):
        L += [
            "**Types de créature** : " + " · ".join(f"[[Types-creatures/{safe(t)}|{t}]]" for t in creature_types(c)),
            "",
        ]
    broken = rs.rules_broken(c)
    if broken:
        L += ["> [!warning] Brise une règle"] + [f"> - {b}" for b in broken] + [""]
    ck = card_keywords(c, all_kw)
    if ck:
        L += ["**Mots-clés** : " + " · ".join(f"[[Mots-cles/{safe(k)}|{k}]]" for k in ck), ""]
    return L


def _carte_scryfall(
    c: Carte, played: dict[str, tuple[str, str]], pindex: IndexImpressions, rulings: list[dict[str, str]] | None
) -> list[str]:
    """Ce qui vient de Scryfall et d'EDHREC : illustrations jouées, liens, saltiness, decks officiels, rulings."""
    if c.get("custom"):
        return ["_Carte personnalisée._", ""]
    L: list[str] = []
    arts = print_arts(played, pindex)
    if arts:
        L += [" ".join(arts), ""]
    top = Counter(played.values()).most_common(1)
    L += [
        (
            f"[Scryfall + rulings]({scry_url(c, *top[0][0]) if top else scry_url(c)}) · "
            f"[EDHREC]({edhrec_url(c['name'])})"
        ),
        "",
    ]
    if c.get("salt") is not None:
        L += [
            f"**Saltiness EDHREC** : {c['salt']:.2f} (0 à ~3, médiane 0.13 : frustration ressentie par la table)",
            "",
        ]
    off = c.get("decks_officiels") or []
    if off:
        # Sol Ring, Command Tower : une centaine de decks ; les plus récents suffisent
        shown = off if len(off) <= 10 else off[-5:]
        L += (
            ["## Decks Commander officiels", ""]
            + ([f"{len(off)} decks ; les 5 plus récents :", ""] if len(off) > 10 else [])
            + [f"- {n} ({code}, {date[:4]})" for n, code, date in reversed(shown)]
            + [""]
        )
    if rulings:
        L += ["## Rulings", ""] + [f"- **{x['date']}** : {x['text']}" for x in rulings] + [""]
    elif rulings == []:
        L += ["## Rulings", "", "_Aucun ruling._", ""]
    return L


def _carte_code_et_commentaires(
    c: Carte, in_code: Sequence[tuple[str, int, str]] | None, commentaires: dict[str, list[str]] | None
) -> list[str]:
    """Endroits du code qui citent la carte, et ses commentaires par deck."""
    L: list[str] = []
    if in_code:
        L += (
            ["## Dans le code", ""]
            + [
                f"- [[Projet/Code/{m}#{safe(c['name'])}|{m}]] ligne {ln}" + (f" : {why}" if why else "")
                for m, ln, why in in_code
            ]
            + [""]
        )
    if commentaires:
        L += ["## Commentaires", ""]
        for d, textes in commentaires.items():
            L += [f"### [[Decks/{safe(d)}|{d}]]", ""] + [f"- {t}" for t in textes] + [""]
    return L


def _carte_decks(
    c: Carte,
    decks: Iterable[str],
    side_decks: Iterable[str],
    played: dict[str, tuple[str, str]],
    pindex: IndexImpressions,
) -> list[str]:
    """Decks qui jouent la carte (sideboard à part), avec l'impression jouée."""
    imp = {d: f" · {print_label(played[d], pindex)}" for d in played if not c.get("custom")}
    rows = [f"- [[Decks/{safe(d)}|{d}]]{imp.get(d, '')}" for d in sorted(decks)] + [
        f"- [[Decks/{safe(d)}|{d}]] (sideboard){imp.get(d, '')}" for d in sorted(side_decks)
    ]
    return ["## Decks", ""] + (rows or ["_Dans aucun deck : note créée pour les liens depuis le code._"]) + [""]


def card_note(
    c: Carte,
    decks: Iterable[str],
    side_decks: Iterable[str],
    all_kw: Iterable[str],
    played: dict[str, tuple[str, str]],
    pindex: IndexImpressions,
    rulings: list[dict[str, str]] | None = None,
    in_code: Sequence[tuple[str, int, str]] | None = None,
    commentaires: dict[str, list[str]] | None = None,
) -> str:
    """Texte de la note Cartes/<carte>.md. decks / side_decks : decks qui la jouent (sideboard seul à part) ;
    played : {deck : (set, num)} ; rulings : liste, [] (aucun) ou None (non demandés ou indisponibles) ;
    in_code : [(module, ligne, raison)] des commentaires [[Cartes/...]] du code, ou None ; commentaires : {deck :
    commentaires} de config/commentaires.json."""
    L = _carte_entete(c, all_kw)
    L += _carte_scryfall(c, played, pindex, rulings)
    L += _carte_code_et_commentaires(c, in_code, commentaires)
    L += _carte_decks(c, decks, side_decks, played, pindex)
    return "\n".join(L)


NUM_WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}


ARCH_DESC = {
    "mutation": "poser des créatures, les **maintenir en vie** et les faire **muter plusieurs fois** pour "
    "**répéter au maximum** les effets liés à la mutation (« quand cette créature mute »)",
    "landfall": "ramper et enchaîner les terrains pour nourrir les effets de **landfall**",
    "gates": "accumuler des **Gates** (portes) et les cartes qui les récompensent",
    "dévotion": "monter la **dévotion** dans plusieurs couleurs avec des permanents",
    "jetons": "créer des **jetons** en masse",
    "cimetière": "tirer parti du **cimetière** (récursion, mill, flashback)",
    "sacrifice": "sacrifier des permanents pour des effets de valeur",
    "marqueurs +1/+1": "empiler des **marqueurs +1/+1**",
    "clignotement": "réutiliser les effets d'**entrée en jeu** par clignotement",
    "gain de vie": "jouer sur le **gain de vie**",
    "prepare": "déployer des créatures **« prepare »** dont le sort associé est lancé (et copié) à répétition",
    "mill": "**vider la bibliothèque** des adversaires (mill) ou gagner avec une grande bibliothèque",
    "copie de sorts": "**copier** ses sorts et profiter des déclencheurs de magecraft",
    "pioche": "accumuler les **cartes** (pioche massive) pour dominer la partie",
    "shrines": "empiler des **Shrines** (sanctuaires) dont les effets grandissent avec leur nombre",
    "voltron": "équiper / enchanter une seule créature (souvent le commandant) pour la rendre énorme et évasive",
    "enchantements": "jouer un deck d'**enchantements** (enchantress) avec leurs déclencheurs de valeur",
}


def _names(ns: Sequence[str], n: int = 8, *, lien_carte: Find | None) -> str:
    liens = [card_link(x, lien_carte) for x in ns[:n]]
    return ", ".join(liens)


def _plan_de_jeu(arch: Sequence[Archetype], ccards: Sequence[Carte], lien_carte: Find | None) -> list[str]:
    """Archétypes détectés et plan de jeu."""
    keys = [a[0] for a in arch]
    L: list[str] = []
    if not arch:
        L += ["**Archétype** : non déterminé automatiquement (peu de synergies détectées).", ""]
    else:
        # plan de jeu
        if "mutation" in keys:
            a = {k: (n, ns) for k, n, ns in arch}["mutation"]
            plan = f"Deck de **mutation** : {ARCH_DESC['mutation']}. {a[0]} carte(s) y participent ({_names(a[1], lien_carte=lien_carte)})."
        elif "landfall" in keys and ("gates" in keys or "dévotion" in keys):
            extra = [x for x in ("gates", "dévotion") if x in keys]
            tail = " et par la ".join(
                {"gates": "possession de **portes (Gates)**", "dévotion": "**dévotion**"}[x] for x in extra
            )
            plan = (
                f"Deck de **ramp / landfall** qui vise la domination par la {tail} : on pose beaucoup de terrains "
                f"(ramp, fetchs, récursion de terrains) pour déclencher les effets de landfall et contrôler la partie."
            )
        else:
            main = arch[:2]
            plan = (
                "Deck orienté "
                + " et ".join(f"**{k}** ({n} cartes)" for k, n, _ in main)
                + " : "
                + "; ".join(ARCH_DESC[k] for k, _, _ in main)
                + "."
            )
        csup = [k for k, n, _ in arch if any(re.search(ARCHETYPES.get(k, ("(?!)", 0))[0], c["text"]) for c in ccards)]
        if csup:
            plan += f" Le commandant soutient directement : {', '.join(csup)}."
        L += [
            f"**Archétype{'s' if len(arch) > 1 else ''}** : " + " · ".join(f"{k} ({n})" for k, n, _ in arch[:4]),
            "",
            "### Plan de jeu",
            "",
            plan,
            "",
        ]
        for k, n, ns in arch[:3]:
            if k == "mutation":
                continue
            L.append(f"- **{k.capitalize()}** ({n}) : {_names(ns, lien_carte=lien_carte)}")
        if arch[:3] and any(k != "mutation" for k, _, _ in arch[:3]):
            L.append("")
    return L


def _victoire(
    ccards: Sequence[Carte], allc: Sequence[Jouee], arch: Sequence[Archetype], lien_carte: Find | None
) -> tuple[list[str], Finisseurs]:
    """(lignes de la condition de victoire, finisseurs reconnus [(catégorie, noms)])."""
    keys = [a[0] for a in arch]
    win: list[str] = []
    ct = "\n".join(c["text"] for c in ccards)
    mw = re.search(
        r"if you control (\w+) (Gates?)[^.]*devotion to each of the five colors is (\w+) or greater[^.]*you win the game",
        ct,
        re.DOTALL,
    )
    if mw and mw.group(1).lower() in NUM_WORDS:
        win.append(
            f"**Principale** : contrôler **{NUM_WORDS[mw.group(1).lower()]} Gates** et avoir une **dévotion ≥ "
            f"{NUM_WORDS.get(mw.group(3).lower(), mw.group(3))} dans chacune des 5 couleurs** (condition du commandant)."
        )
    # le second motif trouve le texte dès que « you win the game » y est : un seul test
    elif m2 := re.search(r"([^.\n]*you win the game[^.\n]*)", ct):
        win.append(f"**Principale** : condition du commandant — « {m2.group(1).strip()} ».")
    if "mutation" in keys:
        win.append(
            "**Principale** : une créature qui grossit à chaque mutation et des déclencheurs répétés "
            "(dégâts de combat + valeur), en gardant les créatures en vie."
        )
    total_cards = sum(q for q, n, c in allc)
    kf = [(cat, ns) for cat, ns in known_finishers(allc, ccards) if not (cat == "voltron" and "voltron" not in keys)]
    if kf:
        win.append("**Finisseurs reconnus** (les plus puissants d'abord) :")
        for cat, ns in kf:
            win.append(f"  - *{cat}* ({len(ns)}) : " + _names(ns, 12, lien_carte=lien_carte))
    known_seen = {n for _, ns in kf for n in ns}
    # [[Cartes/Whtz, the Bibliophile]] : Rulebreaker, taille de deck libre
    if "no maximum deck size" in ct:
        win.append(
            f"**Deck « rulebreaker »** : {total_cards} cartes (le commandant autorise n'importe quelle taille de deck) ; "
            "la taille du deck est ici une arme, pas une contrainte."
        )
    if "mill" in keys:
        fin = sorted(
            {
                n
                for q, n, c in allc
                if re.search(
                    r"mills? (?:ten|eleven|twelve|\w+teen|twenty|half|x)\b|half (?:their|your) library",
                    c["text"],
                    re.IGNORECASE,
                )
            }
        )
        mm = [ns for label, ns in win_groups(allc, ccards) if label.startswith("Mill")]
        if mm:
            win.append(
                "**Principale — mill** : vider la bibliothèque adverse"
                + (f" ; finisseurs (≥ 10 cartes d'un coup) : {_names(fin, 10, lien_carte=lien_carte)}" if fin else "")
                + "."
            )
    for label, ns in win_groups(allc, ccards, known_seen):
        win.append(
            f"**{label}** ({len(ns)}) : "
            + _names(ns, 40 if label.startswith("Victoire") else 12, lien_carte=lien_carte)
        )
    for _q, n, c in allc:
        mm_ = re.search(r"you have (\d+) or more cards in your library, you win", c["text"])
        if mm_ and total_cards >= int(mm_.group(1)):
            win.append(
                f"**{n}** : condition « {mm_.group(1)} cartes en bibliothèque » réalisable ici ({total_cards} cartes dans le deck)."
            )
    if "voltron" in keys:
        vp = {k: ns for k, n, ns in arch}["voltron"]
        win.append(
            "**Voltron** : concentrer les dégâts sur une créature ; équipements / auras les plus efficaces : "
            + _names(vp, 6, lien_carte=lien_carte)
            + "."
        )
    if not win:
        win.append("Dégâts de combat des créatures du deck, soutenus par les synergies ci-dessus.")
    return ["### Condition de victoire", ""] + [w if w.startswith("  - ") else f"- {w}" for w in win] + [""], kf


def _type_de_jeu(
    rolecount: dict[str, int], spells: Sequence[Jouee], nspell: int, comp: dict[str, int], total_gc: int
) -> list[str]:
    """Style du deck : ramp, courbe, créatures, protection, Game Changers."""
    ramp, prot = rolecount.get("Ramp", 0), rolecount.get("Protection", 0)
    mv = (sum(q * c["cmc"] for q, n, c in spells) / nspell) if nspell else 0
    ncr = comp.get("Creature", 0)
    style = []
    style.append("ramp" if ramp >= 10 else "peu de ramp" if ramp < 5 else "ramp modéré")
    style.append(f"courbe {'haute' if mv >= 3.6 else 'moyenne' if mv >= 3.0 else 'basse'} (MV moyenne {mv:.2f})")
    if nspell and ncr / nspell >= 0.5:
        style.append("orienté créatures")
    elif nspell and ncr / nspell <= 0.25:
        style.append("peu de créatures")
    style.append("protection importante" if prot >= 8 else "protection faible" if prot < 3 else "protection correcte")
    return [
        "### Type de jeu",
        "",
        "- " + " · ".join(style),
        f"- **Game Changers** : {total_gc or 'aucun'}"
        + (" (compatible avec un bracket 2)" if not total_gc else " (bracket 3 ou plus)"),
        "",
    ]


def _points_attention(keys: Sequence[str], rolecount: dict[str, int], allc: Sequence[Jouee]) -> list[str]:
    """Faiblesses du plan : protection, pioche, interaction."""
    prot = rolecount.get("Protection", 0)
    att = []
    if "mutation" in keys:
        att.append(
            "La mutation expose la créature cible : protection / résilience (hexproof, indestructible, contresorts, "
            "recursion) indispensable pour ne pas perdre la pile de créatures."
        )
        if prot < 6:
            att.append(f"Seulement {prot} carte(s) de protection détectée(s) : à renforcer pour ce plan.")
    if "gates" in keys and not any("Gate" in n for q, n, c in allc if "Land" in c["type"]):
        att.append("Les Gates sont des terrains : elles viennent de la manabase générée par `manabase.py --gate`.")
    if "dévotion" in keys:
        att.append(
            "Seuls les **permanents** comptent pour la dévotion (pas les sorts) : équilibrer les couleurs de leurs coûts."
        )
    if rolecount.get("Pioche", 0) < 5:
        att.append(f"Peu de pioche ({rolecount.get('Pioche', 0)} carte(s)) : risque de manquer de ressources.")
    if rolecount.get("Suppression ciblée", 0) + rolecount.get("Balayage", 0) < 3:
        att.append("Peu d'interaction directe : le deck dépend de sa protection et de sa vitesse.")
    return ["### Points d'attention", ""] + [f"- {a}" for a in att] + [""] if att else []


def generate_plan(
    ccards: Sequence[Carte],
    allc: Sequence[Jouee],
    spells: Sequence[Jouee],
    nspell: int,
    comp: dict[str, int],
    roles: Sequence[tuple[str, list[str]]],
    deck_kw: dict[str, list[str]],
    total_gc: int,
    *,
    lien_carte: Find | None = None,
) -> tuple[list[str], Finisseurs]:
    """Présentation générée : (lignes de l'archétype, du plan de jeu, de la wincon, du type de jeu et des points
    d'attention ; finisseurs reconnus, pour les tags de la note)."""
    arch = detect_archetypes(allc, ccards, deck_kw)
    rolecount = {r: len(ns) for r, ns in roles}
    win, finishers = _victoire(ccards, allc, arch, lien_carte)
    L = _plan_de_jeu(arch, ccards, lien_carte) + win
    L += _type_de_jeu(rolecount, spells, nspell, comp, total_gc)
    L += _points_attention([a[0] for a in arch], rolecount, allc)
    return L, finishers


def presentation_block(
    ccards: Sequence[Carte],
    groups: Groupes,
    deck_kw: dict[str, list[str]],
    raw: str | None = None,
    *,
    lien_carte: Find | None = None,
) -> tuple[list[str], Finisseurs]:
    """Présentation du deck GÉNÉRÉE automatiquement (archétype, plan de jeu, wincon, type de jeu,
    points d'attention) ; raw : texte de config/presentations/<deck>.md (notes personnelles ajoutées), ou None.
    Renvoie (lignes, finisseurs reconnus du plan généré ; aucun si le texte rédigé le remplace)."""
    L = ["## Présentation", ""]
    allc = [(q, n, c) for items in groups.values() for q, n, c, _s, _nm in items if c]
    spells = [(q, n, c) for q, n, c in allc if "Land" not in c["type"]]
    nspell = sum(q for q, *_ in spells)
    comp = {k: sum(q for q, *_ in groups[k]) for k in groups if k not in ("Land", "Commandant")}
    roles = detect_roles(spells)
    total_gc = sum(q for q, n, c in allc if c.get("gc"))
    manual, replace = None, False
    if raw is not None:
        fm = re.match(r"\A---\n(.*?)\n---\s*", raw, flags=re.DOTALL)
        replace = bool(fm and re.search(r"^mode:\s*remplace", fm.group(1), re.MULTILINE))
        manual = re.sub(r"\A---.*?---\s*", "", raw, flags=re.DOTALL).strip()
    finishers: Finisseurs = []
    if manual and replace:  # texte rédigé : remplace le texte généré
        L += [manual, ""]
    else:
        plan, finishers = generate_plan(
            ccards, allc, spells, nspell, comp, roles, deck_kw, total_gc, lien_carte=lien_carte
        )
        L += plan
        if manual:
            L += ["### Notes personnelles", "", manual, ""]

    for ccard in ccards:
        ctype = ccard["type"]
        if len(ctype) > 90:  # changeling : liste de tous les types, inutile ici
            ctype = ctype.split("—")[0].strip() + "— tous les types de créature"
        L += [
            f"**Commandant** : {ccard['name']} — *{ctype}* {ccard.get('cost') or ''}",
            "",
            "> " + (ccard["text"] or "").replace("\n", "\n> "),
            "",
        ]
    return L, finishers


def keyword_notes(
    kw_cards: Mapping[str, Collection[str]],
    kw_decks: Mapping[str, Iterable[str]],
    *,
    with_cards: bool,
    cr: str | None = None,
) -> dict[str, str]:
    """{nom de fichier : texte} des notes Mots-cles/. cr : texte des Comprehensive Rules (règle de chaque mot-clé
    recopiée dans sa note), None si indisponible."""
    notes: dict[str, str] = {}
    for k, names in kw_cards.items():
        q = urllib.parse.quote(f"keyword:{k}")
        L = [
            "---",
            f'motcle: "{k}"',
            "tags: [keyword]",
            "---",
            "",
            f"# {k}",
            "",
            (
                f"[Cartes avec ce mot-clé (Scryfall)](https://scryfall.com/search?q={q}) · "
                f"[EDHREC](https://edhrec.com/search?q={urllib.parse.quote(k)})"
            ),
            "",
            "## Règle",
            "",
        ]
        rule = keyword_rule(cr, k) if cr else None
        if rule:
            L += [x for para in rule for x in (para, "")]
        else:
            L += [
                "_Règles complètes indisponibles (pas de connexion au premier lancement)._"
                if cr is None
                else "_Pas d'entrée dans les règles complètes._",
                "",
            ]
        L += [f"## Cartes de tes decks ({len(names)})", ""]
        L += [(f"- [[Cartes/{safe(n)}|{n}]]" if with_cards else f"- {n}") for n in sorted(names)]
        L += ["", "## Decks", ""] + [f"- [[Decks/{safe(x)}|{x}]]" for x in sorted(kw_decks.get(k, []))] + [""]
        notes[f"{safe(k)}.md"] = "\n".join(L)
    return notes


def _note_de_type(
    proprietes: list[str], titre: str, quoi: str, cards: list[tuple[str, Iterable[str]]], *, with_cards: bool
) -> str:
    """Texte d'une note Types/ ou Types-creatures/ : decks (nombre de cartes du type dans chacun) et cartes.
    cards : [(nom, decks)]."""
    per_deck: dict[str, int] = {}
    for _, decks in cards:
        for x in decks:
            per_deck[x] = per_deck.get(x, 0) + 1
    L = ["---", *proprietes, "---", "", f"# {titre}", "", f"{len(cards)} carte(s) différente(s) {quoi} dans tes decks."]
    L += ["", "## Decks", ""] + [f"- [[Decks/{safe(x)}|{x}]] ({n})" for x, n in sorted(per_deck.items())]
    L += ["", "## Cartes", ""]
    L += [(f"- [[Cartes/{safe(n)}|{n}]]" if with_cards else f"- {n}") for n, _ in sorted(cards)] + [""]
    return "\n".join(L)


def type_notes(card_decks: Mapping[str, Iterable[str]], find: Find, *, with_cards: bool) -> dict[str, str]:
    """{nom de fichier : texte} : une note par type de carte (Types/<type>.md), decks et cartes de ce type, d'après
    le type principal (main_type) des cartes de toutes les decklists (card_decks : {nom Scryfall: decks})."""
    notes: dict[str, str] = {}
    by_type: dict[str, list[tuple[str, Iterable[str]]]] = {}
    for name, decks in card_decks.items():
        by_type.setdefault(main_type(find(name)), []).append((name, decks))
    for t, cards in by_type.items():
        notes[f"{safe(TYPE_FR[t])}.md"] = _note_de_type(
            [f'typecarte: "{t}"', f"tags: [type, {TYPE_TAG[t]}]"],
            TYPE_FR[t],
            "de ce type",
            cards,
            with_cards=with_cards,
        )
    return notes


def creature_type_notes(card_decks: Mapping[str, Iterable[str]], find: Find, *, with_cards: bool) -> dict[str, str]:
    """{nom de fichier : texte} : une note par type de créature présent dans les decks (Types-creatures/<type>.md),
    decks et cartes de ce type. Les notes de carte y renvoient : chaque type devient un nœud du graphe."""
    notes: dict[str, str] = {}
    by_type: dict[str, list[tuple[str, Iterable[str]]]] = {}
    for name, decks in card_decks.items():
        for t in creature_types(find(name)):
            by_type.setdefault(t, []).append((name, decks))
    for t, cards in by_type.items():
        notes[f"{safe(t)}.md"] = _note_de_type(
            [f'typecreature: "{t}"', "tags: [creature-type]"], t, "de ce type de créature", cards, with_cards=with_cards
        )
    return notes
