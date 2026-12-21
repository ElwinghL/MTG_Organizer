#!/usr/bin/env python3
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
À chaque passage : <vault>/Types/ (une note par type de carte), <vault>/Types-creatures/ (une par type de créature), <vault>/Code/ (une note par module, lue dans le source) et les couleurs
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
import datetime as dt
import re, unicodedata
import sys
import urllib.parse
from collections import Counter
from pathlib import Path

from scryfall_bulk import LINE_RE, creature_subtypes  # lecteur de ligne commun
from roles import ROLE_PATTERNS, card_roles
import regles_speciales as rs
import vues.texte as vt

TYPE_ORDER = ["Commandant", "Creature", "Planeswalker", "Instant", "Sorcery", "Artifact",
              "Enchantment", "Battle", "Land"]
TYPE_FR = {"Commandant": "Commandant", "Creature": "Créatures", "Planeswalker": "Planeswalkers",
           "Instant": "Éphémères", "Sorcery": "Rituels", "Artifact": "Artefacts",
           "Enchantment": "Enchantements", "Battle": "Batailles", "Land": "Terrains",
           "Autre": "Autres"}
TYPE_TAG = {"Creature": "creature", "Planeswalker": "planeswalker", "Instant": "instant", "Sorcery": "sorcery",
            "Artifact": "artifact", "Enchantment": "enchantment", "Battle": "battle", "Land": "land",
            "Autre": "other"}   # tag ASCII des notes de carte et de type (couleur dans le graphe)
BAD_FILE = re.compile(r'[\\/:*?"<>|#^\[\]]')


def safe(name):
    return BAD_FILE.sub("-", name).strip()


def deck_lines(text, side=False):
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


def deck_token_prints(entries, find, links, prints, forced=None):
    """[(jeton, nom, set, num)] des jetons créés par les cartes (q, nom, set, num), un par jeton (l'importeur
    TTS en crée un exemplaire par jeton). Impression : celle forcée dans les préférences (« jetons »), sinon
    le set de jetons d'un set du deck (« tcmm » pour CMM), le plus utilisé d'abord, sinon celle que Scryfall
    lie à la carte. Cartes sans set : première impression connue de la carte."""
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

    out = []
    for key in sorted(linked, key=lambda k: prints[k]["name"]):
        if key in forced:
            s, n = forced[key][0], forced[key][1]
        else:
            s, n = max(prints[key]["prints"], key=lambda s_n: score(key, s_n))
            if score(key, (s, n))[0] == 0:
                s, n = linked[key]
        out.append((key, prints[key]["name"], s, n))
    return out


def deck_tokens(entries, find, links, prints, forced=None):
    """Lignes « 1 Nom (SET) num » de deck_token_prints, pour l'importeur TTS."""
    return [f"1 {name} ({s.upper()}) {n}" for _k, name, s, n in deck_token_prints(entries, find, links, prints, forced)]


def lookup(oracle, alias, n):
    """Carte de l'index d'après un nom de decklist (alias, « A / B » de Moxfield, face avant seule)."""
    k = re.sub(r"\s+/{1,2}\s+", " // ", n.lower().strip())     # « A / B » (Moxfield) -> « A // B »
    return (oracle.get(k) or oracle.get(alias.get(k, "")) or oracle.get(k.split(" // ")[0])
            or oracle.get(alias.get(k.split(" // ")[0], "")))


def deck_identity(ccard, cards):
    """Lettres WUBRG (« C » si incolore) : celles du commandant, sinon, commandant inconnu, celles des
    non-terrains du deck (même déduction que manabase.py). cards peut contenir None (carte introuvable)."""
    src = [ccard] if ccard else [c for c in cards if c and main_type(c) != "Land"]
    return "".join(x for x in "WUBRG" if any(x in c["identity"] for c in src)) or "C"


def commander_entry(stem, commander, table):
    """(1, nom, set, num) du commandant absent de la decklist : impression notée dans table (config/commandants.json :
    homogénéisation de la chaîne avec --commander, ou choix sur la page d'aperçu), sinon sans impression."""
    name, st, num = table.get(stem) or ("", "", "")
    norm = lambda n: n.strip().lower().replace(" // ", " / ")
    if stem and name and norm(name) == norm(commander):
        return (1, name, st or None, num or None)
    return (1, commander, None, None)


def tts_list(commander, cards, find, side=(), tokens=(), stem=None, table=None):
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

    is_cmd = lambda e: commander and e[1].lower() == commander.lower()
    lines = []
    if commander:
        cmd = [e for e in cards if is_cmd(e)] or [commander_entry(stem, commander, table or {})]
        lines += ["Commander"] + tts_lines(cmd) + ["", "Deck"]
    by_type = lambda es: sorted(es, key=lambda e: type_rank(find(e[1])))   # stable : ordre du fichier par type
    lines += tts_lines(by_type([e for e in cards if not is_cmd(e)]))
    if side or tokens:
        lines += ["", "Sideboard"] + tts_lines(by_type(side))
    if tokens:                                    # « // » : ligne ignorée par l'importeur
        lines += ["// Jetons"] + list(tokens)
    return lines, custom


def tts_block(identity, commander, cards, find, urls, moxfield=None, stem=None, side=(), tokens=(), table=None):
    """Section « Tabletop Simulator » de la note du deck : dos, playmat (urls, lues dans config/tts.json) et liste
    pour l'importeur."""
    L = ["## Tabletop Simulator", ""]
    for key, label in (("dos", "Dos de carte"), ("playmat", "Playmat")):
        url = urls.get(key)
        if not url:
            L += [f"**{label}** : _aucune URL pour ce deck ni pour l'identité « {identity or '?'} » "
                  "dans config/tts.json_", ""]
            continue
        L += [f"**{label}** : {url}", "", f"![{label}]({url})", ""]
        if key == "playmat":
            L += ["Commande à coller dans le chat TTS :", "", "```", f"playmat {url}", "```", ""]
    lines, custom = tts_list(commander, cards, find, side, tokens, stem, table)
    if moxfield:
        L += [f"Lien à coller dans l'importeur : {moxfield}", "", "Ou, sans Moxfield, la liste :", ""]
    else:
        L += ["Liste à coller dans l'importeur :", ""]
    L += ["```"] + lines + ["```", ""]
    if stem:
        L += [f"Ou, dans un terminal : `lanceur.py tts {stem}` copie la liste, puis le dos et le playmat, "
              "un par un.", ""]
    if custom:
        L += ["_Cartes maison non incluses, à ajouter à la main : " + ", ".join(custom) + "._", ""]
    return L


SORT_ORDER = [("Planeswalker", "Planeswalkers"), ("Battle", "Batailles"), ("Creature", "Créatures"),
              ("Artifact", "Artefacts"), ("Enchantment", "Enchantements"), ("Instant", "Éphémères"),
              ("Sorcery", "Rituels"), ("Land", "Terrains")]


def type_rank(c):
    """Rang de la carte dans SORT_ORDER (len(SORT_ORDER) : autre ou inconnue), d'après la face avant :
    une créature-artefact est une créature, un artefact-terrain un terrain, un MDFC rituel // terrain un rituel."""
    t = (c or {}).get("type", "").split("//")[0].split("—")[0]
    if "Land" in t:
        return len(SORT_ORDER) - 1
    return next((i for i, (k, _) in enumerate(SORT_ORDER) if k in t), len(SORT_ORDER))


def main_type(c):
    t = c["type"].split("—")[0]
    for k in ["Land", "Creature", "Planeswalker", "Battle", "Instant", "Sorcery",
              "Artifact", "Enchantment"]:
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


def scry_url(card, setn=None, num=None):
    if setn and num:
        return f"https://scryfall.com/card/{setn.lower()}/{num}"
    pr = card.get("prints") or []
    if pr:
        return f"https://scryfall.com/card/{pr[0]['set']}/{pr[0]['num']}"
    return "https://scryfall.com/search?q=" + urllib.parse.quote(f'!"{card["name"]}"')


def edhrec_url(name):
    slug = re.sub(r"[^a-z0-9 -]", "", name.split("//")[0].strip().lower().replace("'", ""))
    return "https://edhrec.com/cards/" + re.sub(r"\s+", "-", slug)


def dshow(e):
    return e["date"][:16] if e["date"][:1].isdigit() else e["date"]


REPORT_RE = re.compile(r"\.(manabase(_proposee)?|rapport|sets_choisis)(\.|$)|manabase_proposee|\.rapport\.|\.sets_choisis\.")


def is_report(path):
    p = Path(path)
    return bool(REPORT_RE.search(p.name)) or p.parent.name == "rapports"


MANABASE_JSON_VERSION = 1
HOMOGENEISATION_JSON_VERSION = 1


def synth_manabase(data):
    """Synthèse markdown du rapport de manabase, lue dans les données JSON (pas dans le texte)."""
    r = data["rapport"]
    v, x, t = r["vue"], r["echanges"], r["taille"]
    pct = "{:.1%}".format
    L = [f"- Identité : {' '.join(r['identite']) or 'aucune'}"
         + (f" · commandant : {data['commandant']}" if data.get("commandant") else ""),
         f"- Score (sorts jouables à la courbe) : {pct(x['score_avant'])} → {pct(x['score_apres'])}",
         f"- Terrains : {v['terrains']} ({v['basiques']} basiques), conseillé ~{v['terrains_conseilles']} · "
         f"cailloux / créatures de mana : {v['cailloux']}"
         f"{', Leyline of the Guildpact ×' + str(v['leyline']) if v['leyline'] else ''}"
         f"{', médaillons ×' + str(v['medaillons_qte']) + ' (' + ', '.join(v['medaillons']) + ')' if v['medaillons'] else ''}"
         f" · MV moyenne {v['mv_moyenne']:.2f} · "
         f"ramp / pioche à bas coût : {v['ramp']}",
         f"- Taille du deck : {t['cartes']} / {t['cible']}", ""]
    after = {c["nom"]: c for c in r["avant_apres"]}
    L += ["## Couleurs", "", "| Couleur | Symboles | Cible | Sources avant | Sources après | Verdict après |",
          "|---|---|---|---|---|---|"]
    for c in r["couleurs"]:
        a = after.get(c["nom"])
        L.append(f"| {c['nom']} | {c['symboles']:.0f} | {c['cible']:.0f} | {c['sources']:.1f} | "
                 f"{a['apres']:.1f} | {a['verdict']} |" if a else
                 f"| {c['nom']} | {c['symboles']:.0f} | {c['cible']:.0f} | {c['sources']:.1f} | | {c['verdict']} |")
    s = r["synergies"]
    syn = ([f"Famille {f['nom'].capitalize()} ({'forcée' if f['forcee'] else 'détectée'}, {f['cartes']} carte(s))"
            for f in s["familles"]]
           + [f"{e['effet'].capitalize()} ({'forcé' if e['force'] else 'détecté'}, {e['cartes']} carte(s))"
              for e in s["effets"]]
           + ([f"Mots-clés : {', '.join(s['mots_cles'])}"] if s["mots_cles"] else []))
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


def synth_sets(data):
    """Synthèse markdown de l'homogénéisation, lue dans rapports/<deck>.homogeneisation.json (pas dans le texte)."""
    r = data["rapport"]
    s = r["sets"]
    L = [f"- {r['changes']} changements, {r['optimales']} déjà optimales, {r['introuvables']} introuvables",
         f"- Total : {vt.sets_total(r)}"]
    if s["preferes"]:
        L += ["- Sets préférés : " + ", ".join(f"{c.upper()} ({n} carte(s))" for c, n in s["preferes"])]
    if s["autorises"]:
        L += [f"- Sets autorisés retenus ({len(s['autorises'])}) : " + ", ".join(c.upper() for c, _ in s["autorises"])]
    if s["bannis"]:
        L += ["- Dernier recours (bannis/repli) : "
              + "; ".join(f"{c.upper()} (seule option pour {n} carte(s))" for c, n in s["bannis"])]
    banned = [e for e in r["lignes"] if e["etat"] == "change" and e["banni"]]
    if banned:
        L += ["", "### Cartes imprimées dans un set banni (aucune alternative)", ""]
        L += [f"- {e['carte']} → ({e['apres'][0]}) {e['apres'][1]}" for e in banned]
    return "\n".join(L) + "\n"


def card_keywords(c, all_kw):
    """Mots-clés d'une carte : champ Scryfall ; pour une carte personnalisée, repérés dans le texte."""
    kws = list(c.get("kw") or [])
    if c.get("custom") or not kws:
        for ln in (c.get("text") or "").splitlines():
            for tok in re.split(r"[,;]", re.sub(r"\(.*?\)", "", ln)):
                w = tok.strip()
                for k in all_kw:
                    if w == k or w.startswith(k + " ") or w.startswith(k + "\u2014"):
                        if k not in kws:
                            kws.append(k)
    return sorted(set(kws))


FIND = None   # recherche de carte du lancement en cours avec --cartes (posée par controleurs/vault.py), pour card_link


def card_link(name):
    """Lien vers la note de la carte, nommée d'après le nom Scryfall : le nom de la decklist peut différer
    (Moxfield « A / B » contre « A // B », nom alternatif), et un lien vers une note absente crée une note
    vide au clic dans Obsidian. Carte introuvable : pas de note, donc pas de lien."""
    c = FIND(name) if FIND else None
    return f"[[Cartes/{safe(c['name'])}|{name}]]" if c else name


def card_line(q, name, c, st, num):
    """Ligne de la liste d'un deck : quantité, nom (lien vers la note si --cartes), Scryfall, EDHREC."""
    nm = card_link(name)
    if c and c.get("custom"):
        return f"- {q} {nm} · _carte personnalisée_"
    c0 = c or {"name": name, "prints": []}
    return f"- {q} {nm} · [S]({scry_url(c0, st, num)}) · [E]({edhrec_url(name)})"


def print_arts(by_deck, pindex):
    """Illustrations d'une carte (une ligne par face) pour les impressions de ses decks, la plus jouée
    d'abord ; une illustration reprise par plusieurs impressions (réimpression) n'apparaît qu'une fois."""
    out, seen = [], set()
    for pr, _n in Counter(by_deck.values()).most_common():
        for ill, url in pindex[pr][3] if pr in pindex else ():
            if (ill or url) not in seen:
                seen.add(ill or url)
                out.append(f"![|300]({url})")   # largeur fixe : plusieurs illustrations sur une ligne
    return out


def print_label(pr, pindex):
    """« Nom du set (SET #num) » relié à la page Scryfall de l'impression."""
    name = pindex[pr][0] if pr in pindex else ""
    code = f"{pr[0].upper()} #{pr[1]}"
    return f"[{name} ({code})]({scry_url({}, *pr)})" if name else f"[{code}]({scry_url({}, *pr)})"


def split_cmd(cmd):
    """(entrée, [(option, valeur)]) à partir de la ligne de commande enregistrée : [entrée, deck, options...]
    depuis la refonte du lanceur, [python, chemin/script.py, deck, options...] avant (« chaine.py » -> « chaine »)."""
    i = next((k for k, a in enumerate(cmd) if a.endswith(".py")), 0)
    script = Path(cmd[i]).name.removesuffix(".py")
    toks = cmd[i + 1:]
    opts, i = [], 0
    while i < len(toks):
        t = toks[i]
        if t.startswith("--"):
            if i + 1 < len(toks) and not toks[i + 1].startswith("--"):
                opts.append((t, toks[i + 1])); i += 2; continue
            opts.append((t, ""))
        i += 1
    return script, opts



def group_cards(cards, find, commander):
    """({type : [(q, nom, carte, set, num)]}, total, [introuvables]) des cartes du deck ; le commandant à part."""
    groups, total, missing = {}, 0, []
    for q, name, st, num in cards:
        c = find(name)
        total += q
        if c is None:
            missing.append(name); t = "Autre"
        else:
            t = main_type(c)
        if commander and name.lower() == commander.lower():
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


def report_note(stem, manabase=None, sets=None, old_manabase=False, old_sets=False):
    """Note Decks/Rapports/<deck> - rapport.md : synthèses lues dans les rapports JSON (manabase, sets : données
    chargées) ; old_* : seul un rapport texte d'avant le JSON existe (pas de relecture du texte)."""
    body = [f"---\ndeck: \"{stem}\"\ntags: [report]\n---\n\n# Rapport : {stem}\n",
            f"Retour : [[Decks/{safe(stem)}|{stem}]]\n", "# Manabase\n"]
    if manabase:
        body.append(synth_manabase(manabase))
    elif old_manabase:
        body.append("_Rapport de manabase à régénérer : relancer la manabase sur ce deck "
                    f"(le vault lit `rapports/{stem}.manabase.json`)._\n")
    else:
        body.append("_Pas de rapport de manabase._\n")
    if sets:
        body += ["", "# Impressions (sets)", "", synth_sets(sets)]
    elif old_sets:
        body += ["", "# Impressions (sets)", "",
                 "_Rapport d'impressions à régénérer : relancer l'homogénéisation sur ce deck "
                 f"(le vault lit `rapports/{stem}.manabase_proposee.homogeneisation.json`)._\n"]
    return "\n".join(body)


def deck_note(stem, commander, ccard, identity, groups, total, missing, side, find, deck_kw, hist,
              moxfield=None, presentation=None, report=None, tts=()):
    """Lignes de la note Decks/<deck>.md. hist : lancements du deck (historique) ; presentation : texte de
    config/presentations/<deck>.md ou None ; report : nom de la note de rapport, ou None ; tts : section TTS."""
    missing = list(missing)
    L = ["---",
         f"deck: \"{stem}\"",
         f"commandant: \"{commander or ''}\"",
         f"identite: \"{identity}\"",
         f"cartes: {total}",
         f"maj: {dt.date.today().isoformat()}",
         "tags: [deck]", "---", "", f"# {stem}", ""]
    if commander:
        L.append(f"**Commandant** : {card_link(commander)}")
    if identity:
        L.append(f"**Identité** : {identity}" + ("" if ccard else " (déduite des cartes du deck)"))
    if moxfield:
        L.append(f"**Moxfield** : {moxfield}")
    L += [f"**Cartes** : {total}", ""]
    rule_line = next((ln for ln in (ccard or {}).get("text", "").splitlines()
                      if rs.rule_of(ccard) and re.search(r"Rulebreaker|deck can include", ln)), None)
    if rule_line:                       # texte officiel Scryfall de la règle
        L += ["> [!info] Règle du commandant", f"> {rule_line}", ""]
    warn = rs.warnings([ccard] if ccard else [], [(q, c) for g in groups.values() for q, _n, c, _s, _nm in g if c])
    if warn:
        L += ["> [!warning] Hors règles (avertissement seulement : le deck reste tel quel)"]
        L += [f"> - {card_link(n)} : {why}" for n, why in warn] + [""]
    L += presentation_block(stem, ccard, groups, deck_kw, presentation)
    fk = FINISHER_TAGS.get(stem, [])
    if fk:
        tg = [re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFD", c.lower()).encode("ascii", "ignore").decode()).strip("-") for c, _ in fk]
        for i_, l_ in enumerate(L):
            if l_ == "tags: [deck]":
                L[i_] = "tags: [deck, " + ", ".join("finisher-" + t for t in tg) + "]"
                break

    L += ["## Options utilisées", ""]
    if not hist:
        L += ["_Aucun lancement enregistré pour ce deck (lance-le depuis le lanceur : "
              "chaque exécution est historisée dans `vault/.historique.jsonl`)._", ""]
    else:
        last = {split_cmd(e["cmd"])[0]: e for e in hist}     # dernier lancement de chaque script
        L += ["```bash"]
        for e in last.values():
            shown = e["cmd"][1:] if any(a.endswith(".py") for a in e["cmd"]) else ["lanceur.py", *e["cmd"]]
            L += [f"# {dshow(e)}", " ".join(f'"{a}"' if " " in a or "'" in a else a for a in shown)]
        L += ["```", ""]
    if report:
        L += ["## Rapport", "", f"Synthèse manabase + sets : [[Decks/Rapports/{report}|{report}]]", ""]

    if deck_kw:
        L += ["## Mots-clés du deck", "",
              " · ".join(f"[[Mots-cles/{safe(k)}|{k}]] ({len(set(v_))})"
                         for k, v_ in sorted(deck_kw.items(), key=lambda kv: (-len(set(kv[1])), kv[0]))),
              ""]
    L += ["## Liste", "",
          "_Liens : **S** = page Scryfall de la carte (rulings en bas de page), **E** = EDHREC._", ""]
    for t in TYPE_ORDER + ["Autre"]:
        if t not in groups:
            continue
        n = sum(q for q, *_ in groups[t])
        L += [f"### {TYPE_FR[t]} ({n})", ""]
        L += [card_line(q, name, c, st, num)
              for q, name, c, st, num in sorted(groups[t], key=lambda x: x[1].lower())]
        L.append("")
    if side:
        L += [f"## Sideboard ({sum(q for q, *_ in side)})", "",
              "_Hors du deck : absent des comptes et de la présentation ; pile à part dans l'import TTS._", ""]
        for q, name, st, num in sorted(side, key=lambda x: x[1].lower()):
            c = find(name)
            if c is None:
                missing.append(name)
            L.append(card_line(q, name, c, st, num))
        L.append("")
    L += list(tts)
    if missing:
        L += ["## Cartes introuvables dans l'index", ""] + [f"- {m}" for m in missing] + [""]
    return L


def card_note(c, decks, side_decks, all_kw, played, pindex, rulings=None, in_code=None):
    """Texte de la note Cartes/<carte>.md. decks / side_decks : decks qui la jouent (sideboard seul à part) ;
    played : {deck : (set, num)} ; rulings : liste, [] (aucun) ou None (non demandés ou indisponibles) ;
    in_code : [(module, ligne, raison)] des commentaires [[Cartes/...]] du code, ou None."""
    L = ["---", f"carte: \"{c['name']}\"", f"type: \"{c['type']}\"",
         f"mv: {int(c['cmc'])}", "tags: [" + ", ".join(["card", TYPE_TAG[main_type(c)]] + creature_tags(c)) + "]", "---", "",
         f"# {c['name']}", "",
         f"*{c['type']}* · {c['cost'] or '—'} · [[Types/{TYPE_FR[main_type(c)]}|{TYPE_FR[main_type(c)]}]]", "", c["text"].replace("\n", "\n\n"), ""]
    if creature_types(c):
        L += ["**Types de créature** : " + " · ".join(f"[[Types-creatures/{safe(t)}|{t}]]"
                                                 for t in creature_types(c)), ""]
    broken = rs.rules_broken(c)
    if broken:
        L += ["> [!warning] Brise une règle"] + [f"> - {b}" for b in broken] + [""]
    ck = card_keywords(c, all_kw)
    if ck:
        L += ["**Mots-clés** : " + " · ".join(f"[[Mots-cles/{safe(k)}|{k}]]" for k in ck), ""]
    if not c.get("custom"):
        arts = print_arts(played, pindex)
        if arts:
            L += [" ".join(arts), ""]
        top = Counter(played.values()).most_common(1)
        L += [f"[Scryfall + rulings]({scry_url(c, *top[0][0]) if top else scry_url(c)}) · "
              f"[EDHREC]({edhrec_url(c['name'])})", ""]
        if c.get("salt") is not None:
            L += [f"**Saltiness EDHREC** : {c['salt']:.2f} (0 à ~3, médiane 0.13 : frustration ressentie par la table)", ""]
        off = c.get("decks_officiels") or []
        if off:
            # Sol Ring, Command Tower : une centaine de decks ; les plus récents suffisent
            shown = off if len(off) <= 10 else off[-5:]
            L += ["## Decks Commander officiels", ""] + (
                [f"{len(off)} decks ; les 5 plus récents :", ""] if len(off) > 10 else []) + [
                f"- {n} ({code}, {date[:4]})" for n, code, date in reversed(shown)] + [""]
        if rulings:
            L += ["## Rulings", ""] + [f"- **{x['date']}** : {x['text']}" for x in rulings] + [""]
        elif rulings == []:
            L += ["## Rulings", "", "_Aucun ruling._", ""]
    else:
        L += ["_Carte personnalisée._", ""]
    if in_code:
        L += ["## Dans le code", ""] + [f"- [[Code/{m}#{safe(c['name'])}|{m}]] ligne {ln}" + (f" : {why}" if why else "")
                                         for m, ln, why in in_code] + [""]
    imp = {d: f" · {print_label(played[d], pindex)}" for d in played if not c.get("custom")}
    rows = ([f"- [[Decks/{safe(d)}|{d}]]{imp.get(d, '')}" for d in sorted(decks)]
            + [f"- [[Decks/{safe(d)}|{d}]] (sideboard){imp.get(d, '')}" for d in sorted(side_decks)])
    L += ["## Decks", ""] + (rows or ["_Dans aucun deck : note créée pour les liens depuis le code._"]) + [""]
    return "\n".join(L)

WIN_RE = re.compile(r"you win the game|each opponent loses|target opponent loses|loses? the game|"
                    r"deals? (?:\d+|x) damage to each opponent", re.I)


NUM_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
             "nine": 9, "ten": 10}
ARCHETYPES = {          # clé: (motif sur le texte des cartes, seuil de cartes pour retenir l'archétype)
    "mutation": (r"\bmutate\b|\bmutates\b|\bmutated\b", 4),
    "landfall": (r"[Ll]andfall|whenever (?:a|one or more|another) (?:nonbasic |basic )?lands? (?:you control )?enters?", 5),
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


def detect_archetypes(allc, ccard, deck_kw):
    """[(archétype, nb de cartes, [noms])] triés ; le texte du commandant compte triple.
    Les terrains ne comptent que pour gates / landfall (leurs effets de terrain ne définissent pas le plan)."""
    res = []
    cmc_of = {n: c["cmc"] for q, n, c in allc}
    for k, (pat, thr) in ARCHETYPES.items():
        pool = allc if k in ("gates", "landfall") else [(q, n, c) for q, n, c in allc if "Land" not in c["type"]]
        names = sorted({n for q, n, c in pool if re.search(pat, c["text"])}, key=lambda n: cmc_of.get(n, 0))
        bonus = 3 if ccard and re.search(pat, ccard["text"]) else 0
        if k == "landfall" and deck_kw.get("Landfall"):
            names = sorted(set(names) | set(deck_kw["Landfall"]))
        if len(names) + bonus >= thr:
            res.append((k, len(names) + bonus, names))
    # types : Shrines, enchantements
    shr = sorted({n for q, n, c in allc if re.search(r"\bShrine\b", c["type"].split("—")[-1] if "—" in c["type"] else "")})
    if ccard and "Shrine" in ccard["type"]:
        shr.append(ccard["name"])
    if len(shr) >= 4:
        res.append(("shrines", len(shr) + 3, shr))
    volt = voltron_pieces(allc)
    cmd_volt = bool(ccard and re.search(r"equipped|enchanted creature|\bAura\b|\bEquipment\b|commander damage|\bequip\b", ccard["text"]))
    if len(volt) >= 7 or (cmd_volt and len(volt) >= 4):
        res.append(("voltron", len(volt) + (3 if cmd_volt else 0), volt))
    ench = sorted({n for q, n, c in allc if "Enchantment" in c["type"] and "Land" not in c["type"]})
    if len(ench) >= 18 and not any(k == "shrines" for k, _, _ in res):
        res.append(("enchantements", len(ench), ench))
    res = sorted(res, key=lambda r: -r[1])
    if res:                                   # archétypes génériques : gardés seulement s'ils pèsent ou si le commandant les soutient
        top = res[0][1]
        generic = {"cimetière", "gain de vie", "jetons", "pioche", "landfall"}
        def keep(r):
            k, n, _ = r
            if k not in generic or n >= 0.7 * top:
                return True
            return bool(ccard and re.search(ARCHETYPES[k][0], ccard["text"]))
        res = [r for r in res if keep(r)]
    return res


KNOWN_FINISHERS = {       # catégorie : cartes qui concluent une partie (ordre = force décroissante)
    "go-wide / jetons": ["Craterhoof Behemoth", "End-Raze Forerunners", "Overwhelming Stampede", "Triumph of the Hordes", "Overrun",
        "Tyvar Kell", "Finale of Devastation", "Rhythm of the Wild", "Shalai, Voice of Plenty", "Rally the Ancestors", "Hellkite Charger",
        "Coat of Arms", "Door of Destinies", "Mirror Entity", "Adeline, Resplendent Cathar",
        "Anthem of Rakdos", "Cathars' Crusade"],
    "drain / dégâts de masse": ["Exsanguinate", "Torment of Hailfire", "Gray Merchant of Asphodel", "Comet Storm", "Banefire", "Fireball",
        "Crater's Claws", "Terror of the Peaks", "Purphoros, God of the Forge", "Impact Tremors", "Rite of the Raging Storm",
        "Rolling Earthquake", "Bloodthirsty Blade", "Vengeful Bloodwitch", "Aetherflux Reservoir", "Fault Line",
        "Stensian Sanguinist", "Leech Collector"],
    "victoire alternative": ["Thassa's Oracle", "Laboratory Maniac", "Jace, Wielder of Mysteries", "Approach of the Second Sun",
        "Revel in Riches", "Mayael's Aria", "Felidar Sovereign", "Test of Endurance", "Coalition Victory", "Door to Nothingness",
        "Epic Struggle", "Barren Glory", "Helix Pinnacle", "Hellkite Tyrant", "Maze's End", "Battle of Wits", "Biovisionary",
        "Simic Ascendancy", "Mortal Combat", "Last Stand", "Chance Encounter", "Near-Death Experience", "Lich's Mastery"],
    "mill": ["Maddening Cacophony", "Traumatize", "Fraying Sanity", "Fractured Sanity", "Persistent Petitioners", "Mind Funeral",
        "Increasing Confusion", "Psychic Corrosion", "Teferi's Tutelage", "Altar of the Brood", "Mindcrank", "Hedron Crab", "Archive Trap"],
    "combat supplémentaire": ["Aggravated Assault", "Relentless Assault", "Waves of Aggression", "Moraug, Fury of Akoum", "Najeela, the Blade-Blossom",
        "Hellkite Charger", "Combat Celebrant", "Seize the Day", "World at War", "Karlach, Raging Tiefling"],
    "voltron": ["Embercleave", "Colossus Hammer", "Sword of Feast and Famine", "Sword of Fire and Ice", "Sword of Body and Mind",
        "Blightsteel Colossus", "Shadowspear", "Rancor", "Helm of the Host", "Hammer of Nazahn", "Bonesplitter", "Ethereal Armor",
        "Sigarda's Aid", ],
}
FINISHER_TAGS = {}


def known_finishers(allc, ccard):
    """[(catégorie, [noms])] : finisseurs connus présents dans le deck (commandant exclu), dans l'ordre de force."""
    have = {n.lower() for q, n, c in allc}
    if ccard:
        have.discard(ccard["name"].lower())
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
    ("Les adversaires perdent la partie", r"(?:target (?:player|opponent)|each opponent|that player) loses the game|loses the game", False),
    ("Dégâts / pertes de vie de masse", r"deals? (?:\d+|x|twice x|that much) damage to each (?:opponent|creature|player)|deals? damage to each opponent|"
        r"each opponent loses (?:\d+|x|life equal)|damage equal to (?:the )?(?:total |that creature's |number of )?(?:power|[A-Za-z]+s you control)|double (?:the damage|all damage)|"
        r"(?:an )?additional combat phase|doubles? the (?:amount of )?(?:damage|life)", False),
    ("Mill massif (vider la bibliothèque)", r"(?:each opponent|target (?:player|opponent)|enchanted player) mills? (?:\w+ cards|half|x)|mills? (?:twelve|\w+) cards.*target player|"
        r"whenever you draw a card, (?:each )?(?:opponent|target opponent) mills", False),
    ("Boost de masse / finisseurs (go-wide, jetons)", r"creatures you control (?:each )?(?:get|gain|have) (?:\+|trample|double strike|haste|menace|flying|"
        r"can't be blocked|\w+ and (?:trample|haste))|put (?:a|an additional|\w+) \+1/\+1 counters? on each creature you control|"
        r"for each creature you control|double the power|each creature you control (?:gets|gains|assigns)|"
        r"creatures you control have base power|target creature gets \+x/\+x[^.]*for each", False),
]


def win_groups(allc, ccard, exclude=()):
    """[(libellé, [noms])] : chaque carte du deck (hors commandant) classée dans la première famille qui la reconnaît.
    Seule la famille « vous gagnez la partie » inclut les terrains."""
    seen, out = set(exclude), []
    cname = ccard["name"] if ccard else None
    for label, pat, with_lands in WIN_GROUPS:
        ns = sorted({n for q, n, c in allc if n != cname and n not in seen and (with_lands or "Land" not in c["type"])
                     and re.search(pat, c["text"], re.I)})
        seen |= set(ns)
        if ns:
            out.append((label, ns))
    return out


def voltron_pieces(allc):
    """Équipements / auras du deck triés par efficacité (bonus de force/endurance, double strike, évasion, protection)."""
    res = []
    for q, n, c in allc:
        t = c["type"]
        if not ("Equipment" in t or ("Aura" in t and "Enchantment" in t)):
            continue
        txt = c["text"]
        s = 0
        for m in re.finditer(r"\+(\d+)/\+(\d+)", txt):
            s += int(m.group(1)) + int(m.group(2)) * 0.5
        s += 4 * bool(re.search(r"double strike", txt)) + 2 * bool(re.search(r"can't be blocked|menace|flying|trample", txt))
        s += 2 * bool(re.search(r"additional combat|untap", txt))
        s += 3 * bool(re.search(r"equipped creature (?:gets|has) [^.]*(?:for each|equal to)|enchanted creature gets [^.]*(?:for each|equal to)", txt))
        if s == 0:                   # protection / célérité seule (Greaves, Boots, Darksteel Plate) : pas une pièce voltron
            continue
        s += 2 * bool(re.search(r"hexproof|indestructible|shroud|protection from", txt))
        res.append((s, n))
    return [n for s, n in sorted(res, key=lambda x: (-x[0], x[1]))]


def _names(ns, n=8):
    ns = [card_link(x) for x in ns[:n]]
    return ", ".join(ns)


def generate_plan(stem, ccard, allc, spells, nspell, comp, roles, wins, deck_kw, total_gc):
    """Texte de présentation généré : archétype, plan de jeu, wincon, type de jeu, points d'attention."""
    arch = detect_archetypes(allc, ccard, deck_kw)
    keys = [a[0] for a in arch]
    L = []
    if not arch:
        L += ["**Archétype** : non déterminé automatiquement (peu de synergies détectées).", ""]
    else:
        # plan de jeu
        if "mutation" in keys:
            a = dict((k, (n, ns)) for k, n, ns in arch)["mutation"]
            plan = (f"Deck de **mutation** : {ARCH_DESC['mutation']}. "
                    f"{a[0]} carte(s) y participent ({_names(a[1])}).")
        elif "landfall" in keys and ("gates" in keys or "dévotion" in keys):
            extra = [x for x in ("gates", "dévotion") if x in keys]
            tail = " et par la ".join({"gates": "possession de **portes (Gates)**", "dévotion": "**dévotion**"}[x] for x in extra)
            plan = (f"Deck de **ramp / landfall** qui vise la domination par la {tail} : on pose beaucoup de terrains "
                    f"(ramp, fetchs, récursion de terrains) pour déclencher les effets de landfall et contrôler la partie.")
        else:
            main = arch[:2]
            plan = "Deck orienté " + " et ".join(f"**{k}** ({n} cartes)" for k, n, _ in main) + " : " + \
                   "; ".join(ARCH_DESC[k] for k, _, _ in main) + "."
        csup = [k for k, n, _ in arch if ccard and re.search(ARCHETYPES.get(k, ("(?!)", 0))[0], ccard["text"])]
        if csup:
            plan += f" Le commandant soutient directement : {', '.join(csup)}."
        L += [f"**Archétype{'s' if len(arch) > 1 else ''}** : " + " · ".join(f"{k} ({n})" for k, n, _ in arch[:4]), "",
              "### Plan de jeu", "", plan, ""]
        for k, n, ns in arch[:3]:
            if k == "mutation":
                continue
            L.append(f"- **{k.capitalize()}** ({n}) : {_names(ns)}")
        if arch[:3] and any(k != "mutation" for k, _, _ in arch[:3]):
            L.append("")
    # condition de victoire
    win = []
    ct = ccard["text"] if ccard else ""
    mw = re.search(r"if you control (\w+) (Gates?)[^.]*devotion to each of the five colors is (\w+) or greater[^.]*you win the game", ct, re.S)
    if mw and mw.group(1).lower() in NUM_WORDS:
        win.append(f"**Principale** : contrôler **{NUM_WORDS[mw.group(1).lower()]} Gates** et avoir une **dévotion ≥ "
                   f"{NUM_WORDS.get(mw.group(3).lower(), mw.group(3))} dans chacune des 5 couleurs** (condition du commandant).")
    elif re.search(r"you win the game", ct):
        m2 = re.search(r"([^.\n]*you win the game[^.\n]*)", ct)
        win.append(f"**Principale** : condition du commandant — « {m2.group(1).strip()} ».")
    if "mutation" in keys:
        win.append("**Principale** : une créature qui grossit à chaque mutation et des déclencheurs répétés "
                   "(dégâts de combat + valeur), en gardant les créatures en vie.")
    total_cards = sum(q for q, n, c in allc)
    kf = known_finishers(allc, ccard)
    FINISHER_TAGS[stem] = [(cat, ns) for cat, ns in kf if not (cat == "voltron" and "voltron" not in keys)]
    kf = FINISHER_TAGS[stem]
    if kf:
        win.append("**Finisseurs reconnus** (les plus puissants d'abord) :")
        for cat, ns in kf:
            win.append(f"  - *{cat}* ({len(ns)}) : " + _names(ns, 12))
    known_seen = {n for _, ns in kf for n in ns}
    # [[Cartes/Whtz, the Bibliophile]] : Rulebreaker, taille de deck libre
    if ccard and "no maximum deck size" in ct:
        win.append(f"**Deck « rulebreaker »** : {total_cards} cartes (le commandant autorise n'importe quelle taille de deck) ; "
                   "la taille du deck est ici une arme, pas une contrainte.")
    if "mill" in keys:
        fin = sorted({n for q, n, c in allc if re.search(r"mills? (?:ten|eleven|twelve|\w+teen|twenty|half|x)\b|half (?:their|your) library", c["text"], re.I)})
        mm = [ns for label, ns in win_groups(allc, ccard) if label.startswith("Mill")]
        if mm:
            win.append("**Principale — mill** : vider la bibliothèque adverse"
                       + (f" ; finisseurs (≥ 10 cartes d'un coup) : {_names(fin, 10)}" if fin else "") + ".")
    for label, ns in win_groups(allc, ccard, known_seen):
        win.append(f"**{label}** ({len(ns)}) : " + _names(ns, 40 if label.startswith("Victoire") else 12))
    for q, n, c in allc:
        mm_ = re.search(r"you have (\d+) or more cards in your library, you win", c["text"])
        if mm_ and total_cards >= int(mm_.group(1)):
            win.append(f"**{n}** : condition « {mm_.group(1)} cartes en bibliothèque » réalisable ici ({total_cards} cartes dans le deck).")
    if "voltron" in keys:
        vp = dict((k, ns) for k, n, ns in arch)["voltron"]
        win.append(f"**Voltron** : concentrer les dégâts sur une créature ; équipements / auras les plus efficaces : " + _names(vp, 6) + ".")
    if not win:
        win.append("Dégâts de combat des créatures du deck, soutenus par les synergies ci-dessus.")
    L += ["### Condition de victoire", ""] + [w if w.startswith("  - ") else f"- {w}" for w in win] + [""]
    # type de jeu
    rolecount = {r: len(ns) for r, ns in roles}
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
    L += ["### Type de jeu", "", "- " + " · ".join(style),
          f"- **Game Changers** : {total_gc if total_gc else 'aucun'}"
          + (" (compatible avec un bracket 2)" if not total_gc else " (bracket 3 ou plus)"), ""]
    # points d'attention
    att = []
    if "mutation" in keys:
        att.append("La mutation expose la créature cible : protection / résilience (hexproof, indestructible, contresorts, "
                   "recursion) indispensable pour ne pas perdre la pile de créatures.")
        if prot < 6:
            att.append(f"Seulement {prot} carte(s) de protection détectée(s) : à renforcer pour ce plan.")
    if "gates" in keys and not any("Gate" in n for q, n, c in allc if "Land" in c["type"]):
        att.append("Les Gates sont des terrains : elles viennent de la manabase générée par `manabase.py --gate`.")
    if "dévotion" in keys:
        att.append("Seuls les **permanents** comptent pour la dévotion (pas les sorts) : équilibrer les couleurs de leurs coûts.")
    if rolecount.get("Pioche", 0) < 5:
        att.append(f"Peu de pioche ({rolecount.get('Pioche', 0)} carte(s)) : risque de manquer de ressources.")
    if rolecount.get("Suppression ciblée", 0) + rolecount.get("Balayage", 0) < 3:
        att.append("Peu d'interaction directe : le deck dépend de sa protection et de sa vitesse.")
    if att:
        L += ["### Points d'attention", ""] + [f"- {a}" for a in att] + [""]
    return L


def detect_roles(spells):
    """[(rôle, [noms])] des sorts (q, nom, carte) selon ROLE_PATTERNS."""
    roles = []
    for role in ROLE_PATTERNS:
        names = sorted({n for q, n, c in spells if role in card_roles(c)})
        if names:
            roles.append((role, names))
    return roles


def presentation_block(stem, ccard, groups, deck_kw, raw=None):
    """Présentation du deck GÉNÉRÉE automatiquement (archétype, plan de jeu, wincon, type de jeu,
    points d'attention) ; raw : texte de config/presentations/<deck>.md (notes personnelles ajoutées), ou None."""
    L = ["## Présentation", ""]
    allc = [(q, n, c) for items in groups.values() for q, n, c, _s, _nm in items if c]
    spells = [(q, n, c) for q, n, c in allc if "Land" not in c["type"]]
    nspell = sum(q for q, *_ in spells)
    comp = {k: sum(q for q, *_ in groups[k]) for k in groups if k not in ("Land", "Commandant")}
    roles = detect_roles(spells)
    wins = sorted({n for q, n, c in allc if WIN_RE.search(c["text"])})
    total_gc = sum(q for q, n, c in allc if c.get("gc"))
    manual, replace = None, False
    if raw is not None:
        fm = re.match(r"\A---\n(.*?)\n---\s*", raw, flags=re.S)
        replace = bool(fm and re.search(r"^mode:\s*remplace", fm.group(1), re.M))
        manual = re.sub(r"\A---.*?---\s*", "", raw, flags=re.S).strip()
    if manual and replace:                        # texte rédigé : remplace le texte généré
        L += [manual, ""]
    else:
        L += generate_plan(stem, ccard, allc, spells, nspell, comp, roles, wins, deck_kw, total_gc)
        if manual:
            L += ["### Notes personnelles", "", manual, ""]

    if ccard:
        ctype = ccard["type"]
        if len(ctype) > 90:                      # changeling : liste de tous les types, inutile ici
            ctype = ctype.split("—")[0].strip() + "— tous les types de créature"
        L += [f"**Commandant** : {ccard['name']} — *{ctype}* {ccard.get('cost') or ''}", "",
              "> " + (ccard["text"] or "").replace("\n", "\n> "), ""]
    return L


def keyword_rule(cr, name):
    """Texte des Comprehensive Rules (cr) sur un mot-clé, en paragraphes : sa règle (701 / 702), sinon
    son entrée du glossaire, sinon la règle 207.2c s'il est un mot de capacité ; None si rien."""
    m = re.search(rf"^70[12]\.\d+\. {re.escape(name)}$", cr, re.M | re.I)
    if m:
        nxt = re.compile(r"^\d{3}\.(?:\d+\.)? ", re.M).search(cr, m.end())   # règle suivante
        return [p.strip() for p in cr[m.end():nxt.start() if nxt else None].split("\n\n") if p.strip()]
    if "\nGlossary\n" in cr:
        for block in cr[cr.rindex("\nGlossary\n"):].split("\n\n")[1:]:    # le 1er « Glossary » est le sommaire
            head, _, rest = block.strip().partition("\n")
            if head.lower() == name.lower() and rest:
                return rest.split("\n")
    m = re.search(r"^(207\.2c .*?) The ability words are (.*)\.$", cr, re.M)
    if m and name.lower() in {w.removeprefix("and ").replace("’", "'") for w in m.group(2).split(", ")}:
        return [m.group(1)]
    return None


def keyword_notes(kw_cards, kw_decks, with_cards, cr=None):
    """{nom de fichier : texte} des notes Mots-cles/. cr : texte des Comprehensive Rules (règle de chaque mot-clé
    recopiée dans sa note), None si indisponible."""
    notes = {}
    for k, names in kw_cards.items():
        q = urllib.parse.quote(f"keyword:{k}")
        L = ["---", f"motcle: \"{k}\"", "tags: [keyword]", "---", "", f"# {k}", "",
             f"[Cartes avec ce mot-clé (Scryfall)](https://scryfall.com/search?q={q}) · "
             f"[EDHREC](https://edhrec.com/search?q={urllib.parse.quote(k)})", "", "## Règle", ""]
        rule = keyword_rule(cr, k) if cr else None
        if rule:
            L += [x for para in rule for x in (para, "")]
        else:
            L += ["_Règles complètes indisponibles (pas de connexion au premier lancement)._" if cr is None
                  else "_Pas d'entrée dans les règles complètes._", ""]
        L += [f"## Cartes de tes decks ({len(names)})", ""]
        L += [(f"- [[Cartes/{safe(n)}|{n}]]" if with_cards else f"- {n}") for n in sorted(names)]
        L += ["", "## Decks", ""] + [f"- [[Decks/{safe(x)}|{x}]]" for x in sorted(kw_decks.get(k, []))] + [""]
        notes[f"{safe(k)}.md"] = "\n".join(L)
    return notes


def type_notes(card_decks, find, with_cards):
    """{nom de fichier : texte} : une note par type de carte (Types/<type>.md), decks et cartes de ce type, d'après
    le type principal (main_type) des cartes de toutes les decklists (card_decks : {nom Scryfall: decks})."""
    notes, by_type = {}, {}
    for name, decks in card_decks.items():
        by_type.setdefault(main_type(find(name)), []).append((name, decks))
    for t, cards in by_type.items():
        per_deck = {}
        for _, decks in cards:
            for x in decks:
                per_deck[x] = per_deck.get(x, 0) + 1
        L = ["---", f"typecarte: \"{t}\"", f"tags: [type, {TYPE_TAG[t]}]", "---", "", f"# {TYPE_FR[t]}", "",
             f"{len(cards)} carte(s) différente(s) de ce type dans tes decks.", "", "## Decks", ""]
        L += [f"- [[Decks/{safe(x)}|{x}]] ({n})" for x, n in sorted(per_deck.items())]
        L += ["", "## Cartes", ""]
        L += [(f"- [[Cartes/{safe(n)}|{n}]]" if with_cards else f"- {n}") for n, _ in sorted(cards)] + [""]
        notes[f"{safe(TYPE_FR[t])}.md"] = "\n".join(L)
    return notes


def creature_type_notes(card_decks, find, with_cards):
    """{nom de fichier : texte} : une note par type de créature présent dans les decks (Types-creatures/<type>.md),
    decks et cartes de ce type. Les notes de carte y renvoient : chaque type devient un nœud du graphe."""
    notes, by_type = {}, {}
    for name, decks in card_decks.items():
        for t in creature_types(find(name)):
            by_type.setdefault(t, []).append((name, decks))
    for t, cards in by_type.items():
        per_deck = {}
        for _, decks in cards:
            for x in decks:
                per_deck[x] = per_deck.get(x, 0) + 1
        L = ["---", f"typecreature: \"{t}\"", "tags: [creature-type]", "---", "", f"# {t}", "",
             f"{len(cards)} carte(s) différente(s) de ce type de créature dans tes decks.", "", "## Decks", ""]
        L += [f"- [[Decks/{safe(x)}|{x}]] ({n})" for x, n in sorted(per_deck.items())]
        L += ["", "## Cartes", ""]
        L += [(f"- [[Cartes/{safe(n)}|{n}]]" if with_cards else f"- {n}") for n, _ in sorted(cards)] + [""]
        notes[f"{safe(t)}.md"] = "\n".join(L)
    return notes


# Obsidian colore un nœud avec le PREMIER groupe qui correspond (code d'abord).
GRAPH_GROUPS = [("tag:#code", 0x4A90D9), ("tag:#deck", 0xF1C40F), ("tag:#keyword", 0x3F51B5),
                ("tag:#creature-type", 0x00E5FF), ("tag:#creature", 0x27AE60), ("tag:#planeswalker", 0x9B59B6),
                ("tag:#instant", 0x48C9B0), ("tag:#sorcery", 0xC0392B),
                ("tag:#artifact", 0xCDDC39), ("tag:#enchantment", 0xF5A0C8),
                ("tag:#battle", 0xA0522D), ("tag:#land", 0xC8A165),
                ("tag:#other", 0x666666), ("tag:#report", 0xE67E22)]


CARD_REF = re.compile(r"\[\[Cartes/([^\]|#]+)(?:\|[^\]]*)?\]\]")


def refs_by_card(refs):
    """{note de carte: [(module, ligne, raison)]} : refs (card_refs) vues depuis les cartes."""
    out = {}
    for m, items in sorted(refs.items()):
        for ln, n, why in items:
            out.setdefault(n, []).append((m, ln, why))
    return out


def resolve_card_refs(by_card, find):
    """{note: nom Scryfall} des cartes citées dans le code. Arrête le script sur un lien qui ne mène à aucune
    note : nom inconnu de l'index, ou écrit autrement que le nom du fichier de la note (casse, « // »)."""
    out = {}
    for n, where in by_card.items():
        c = find(n) or find(n.replace(" -- ", " // "))
        lieux = ", ".join(f"{m}.py ligne {ln}" for m, ln, _ in where)
        if c is None:
            sys.exit(f"Lien [[Cartes/{n}]] ({lieux}) : carte inconnue de l'index Scryfall.")
        if safe(c["name"]) != n:
            sys.exit(f"Lien [[Cartes/{n}]] ({lieux}) : écrire [[Cartes/{safe(c['name'])}]] (nom de la note).")
        out[n] = c["name"]
    return out


def graph_colors(cfg):
    """Groupes de couleur du graphe Obsidian (.obsidian/graph.json) : code d'un côté, decks et cartes de
    l'autre. Garde les autres réglages et groupes de l'utilisateur."""
    ours = {q for q, _ in GRAPH_GROUPS} | {"tag:#mtg"}   # tag:#mtg : ancien groupe de ce script, retiré
    cfg["colorGroups"] = ([{"query": q, "color": {"a": 1, "rgb": c}} for q, c in GRAPH_GROUPS]
                          + [g for g in cfg.get("colorGroups", []) if g.get("query") not in ours])
    return cfg


def graph_startup(cfg):
    """Obsidian rouvre la disposition de .obsidian/workspace.json : la zone principale y devient un seul
    onglet, la vue graphique globale (panneaux latéraux gardés), pour que le vault s'ouvre sur le graphe."""
    leaf = "6d7467677261706b"     # identifiants fixes au format d'Obsidian (16 chiffres hexadécimaux)
    cfg["main"] = {"id": "6d74676d61696e30", "type": "split", "direction": "vertical", "children": [
        {"id": "6d74677461627330", "type": "tabs", "children": [
            {"id": leaf, "type": "leaf", "state": {"type": "graph", "state": {}}}]}]}
    cfg["active"] = leaf
    return cfg
