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
    python3 vault_obsidian.py decklist/MonDeck.txt [autres.txt ...] [--vault vault]
                              [--cartes] [--rulings] [--commander NOM]
    python3 vault_obsidian.py --scan [DOSSIER]   # tous les decks existants (decklist/ uniquement)
    python3 vault_obsidian.py "decklist/*.txt"  # ou un dossier, ou plusieurs fichiers

--scan : reprend tous les .txt de decklist/ (ou du dossier indiqué), jamais ceux de la racine sans rien refaire. Les options sont retrouvées, par
ordre de priorité, dans l'historique du lanceur (vault/.historique.jsonl), dans la mémoire des
options du lanceur (config/lanceur.json) et, à défaut, le commandant est lu dans le rapport
de manabase (rapports/<deck>.manabase.json).
"""
import argparse
import datetime as dt
import json
import re, unicodedata
import shlex
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent if HERE.name == "src" else HERE
sys.path.insert(0, str(HERE))

from scryfall_bulk import LINE_RE, lien  # noqa: E402  (lecteur de ligne commun)
from roles import ROLE_PATTERNS, card_roles  # noqa: E402
from sets_config import load_commanders, load_config  # noqa: E402
import regles_speciales as rs  # noqa: E402
import vues.texte as vt  # noqa: E402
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


def parse_deck(path, side=False):
    """Cartes du deck, ou avec side=True celles après SIDEBOARD: / MAYBEBOARD: (hors du deck)."""
    cards, in_side = [], False
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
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


def moxfield_links(config_dir, set_stem=None, set_url=None):
    """Liens decklist -> Moxfield (config/moxfield.json, {nom du deck: URL}).
    Avec set_stem/set_url : valide l'URL, l'enregistre et renvoie la table à jour."""
    p = Path(config_dir) / "moxfield.json"
    links = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    if set_stem:
        if not MOXFIELD_RE.fullmatch(set_url):
            raise ValueError(f"lien Moxfield invalide : {set_url} (attendu : https://moxfield.com/decks/<id>)")
        links[set_stem] = set_url.rstrip("/")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(links, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return links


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


def deck_commander(stem, explicit, cmd_mana, oracle, find):
    """(nom, carte) du commandant : donné, sinon --commander du dernier lancement de manabase
    (historique), sinon rapports/<deck>.manabase.json,
    sinon config/commandants.json. Un nom partiel est complété (« Arzakon »)."""
    commander = explicit
    if not commander and cmd_mana:
        _, o = split_cmd(cmd_mana["cmd"])
        commander = next((v for k, v in o if k == "--commander"), None)
    if not commander:
        rp = next((p for p in (ROOT / "rapports" / f"{stem}.manabase.json",
                               Path("rapports") / f"{stem}.manabase.json") if p.exists()), None)
        if rp:
            commander = load_manabase_json(rp)["commandant"]
    if not commander:   # deck jamais passé par manabase avec --commander : nom noté dans config/commandants.json
        commander = load_commanders().get(stem, [None])[0]
    ccard = find(commander) if commander else None
    if commander and ccard is None:          # nom partiel (« Arzakon » -> « Arzakon, Primal Genius »)
        cl = commander.lower()
        cand = sorted((k for k in oracle if k.startswith(cl + ",") or k.startswith(cl + " //")
                       or k.startswith(cl + " ")), key=len)
        ccard = oracle[cand[0]] if cand else None
        if ccard:
            commander = ccard["name"]
    return commander, ccard


def deck_identity(ccard, cards):
    """Lettres WUBRG (« C » si incolore) : celles du commandant, sinon, commandant inconnu, celles des
    non-terrains du deck (même déduction que manabase.py). cards peut contenir None (carte introuvable)."""
    src = [ccard] if ccard else [c for c in cards if c and main_type(c) != "Land"]
    return "".join(x for x in "WUBRG" if any(x in c["identity"] for c in src)) or "C"


def last_manabase_cmd(deck_file):
    """Dernier lancement de chaine.py ou manabase.py sur ce deck (historique du lanceur), ou None."""
    return next((e for e in reversed(load_history(deck_file))
                 if any(a.endswith(("chaine.py", "manabase.py")) for a in e["cmd"])), None)


def tts_urls(identity, stem, config_dir):
    """{"dos": URL, "playmat": URL} de config/tts.json : entrée du deck, sinon de son identité
    (lettres WUBRG, "C" pour incolore, None si commandant inconnu)."""
    p = Path(config_dir) / "tts.json"
    try:
        conf = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        return {**{k: v for k, v in conf.get(identity or "", {}).items() if v},
                **{k: v for k, v in conf.get(stem or "", {}).items() if v}}   # le deck prime sur l'identité
    except (ValueError, OSError) as e:
        print(f"  config/tts.json illisible ({e.__class__.__name__}: {e}) : section TTS sans images.")
        return {}


def commander_entry(stem, commander, table=None):
    """(1, nom, set, num) du commandant absent de la decklist : impression de config/commandants.json
    (homogénéisation de la chaîne avec --commander, ou choix sur la page d'aperçu), sinon sans impression."""
    name, st, num = (load_commanders() if table is None else table).get(stem) or ("", "", "")
    norm = lambda n: n.strip().lower().replace(" // ", " / ")
    if stem and name and norm(name) == norm(commander):
        return (1, name, st or None, num or None)
    return (1, commander, None, None)


def tts_list(commander, cards, find, side=(), tokens=(), stem=None):
    """(lignes, cartes maison exclues) de la liste à coller dans l'importeur TTS. Format vérifié à l'import
    (tests/tts/FORMAT.md) : en-têtes Arena Commander / Deck / Sideboard, un bloc chacun ; le commandant
    arrive alors dans une pile à part ; les jetons, rangés par type, vont dans le bloc Sideboard.
    Deck et sideboard sont triés par type (SORT_ORDER)."""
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
        cmd = [e for e in cards if is_cmd(e)] or [commander_entry(stem, commander)]
        lines += ["Commander"] + tts_lines(cmd) + ["", "Deck"]
    by_type = lambda es: sorted(es, key=lambda e: type_rank(find(e[1])))   # stable : ordre du fichier par type
    lines += tts_lines(by_type([e for e in cards if not is_cmd(e)]))
    if side or tokens:
        lines += ["", "Sideboard"] + tts_lines(by_type(side))
    if tokens:                                    # « // » : ligne ignorée par l'importeur
        lines += ["// Jetons"] + list(tokens)
    return lines, custom


def tts_block(identity, commander, cards, find, config_dir, moxfield=None, stem=None, side=(), tokens=()):
    """Section « Tabletop Simulator » de la note du deck : dos, playmat et liste pour l'importeur."""
    urls = tts_urls(identity, stem, config_dir)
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
    lines, custom = tts_list(commander, cards, find, side, tokens, stem)
    if moxfield:
        L += [f"Lien à coller dans l'importeur : {moxfield}", "", "Ou, sans Moxfield, la liste :", ""]
    else:
        L += ["Liste à coller dans l'importeur :", ""]
    L += ["```"] + lines + ["```", ""]
    if stem:
        L += [f"Ou, dans un terminal : `python3 src/tts.py {stem}` copie la liste, puis le dos et le playmat, "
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
    head, _, sub = c.get("printed_type", c["type"]).split("//")[0].partition("—")
    if not any(k in head for k in ("Creature", "Kindred", "Tribal")):
        return []
    # Règle 205.3m : Time Lord est le seul type de créature en deux mots (la ligne de type sépare par des espaces).
    return [w.replace("_", " ") for w in sub.replace("Time Lord", "Time_Lord").split()]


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


def load_history(deck_file):
    """Lancements du lanceur concernant ce deck (vault/.historique.jsonl)."""
    out = []
    hist = ROOT / "vault" / ".historique.jsonl"
    for p in {hist, Path(ARGS.vault) / ".historique.jsonl"}:
        if not p.exists():
            continue
        for ln in p.read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(ln)
            except ValueError:
                continue
            if any(Path(a).name == Path(deck_file).name for a in e.get("cmd", [])):
                out.append(e)
    uniq = {(e["date"], tuple(e["cmd"])): e for e in out}
    if not uniq:                              # decks antérieurs au journal : mémoire du lanceur
        try:
            st = {}
            for sp in (ROOT / "config" / "lanceur.json", Path("config") / "lanceur.json",
                       Path.home() / ".mtg_lanceur.json"):
                if sp.exists():
                    st = json.loads(sp.read_text(encoding="utf-8"))
                    break
            for script, argline in st.get("memo_decks", {}).get(Path(deck_file).name, {}).items():
                if script.endswith(".py"):
                    uniq[("0", script)] = {"date": "mémoire du lanceur",
                                           "cmd": ["python", script, Path(deck_file).name] + shlex.split(argline or "")}
        except (OSError, ValueError):
            pass
    return sorted(uniq.values(), key=lambda e: e["date"])


def dshow(e):
    return e["date"][:16] if e["date"][:1].isdigit() else e["date"]


REPORT_RE = re.compile(r"\.(manabase(_proposee)?|rapport|sets_choisis)(\.|$)|manabase_proposee|\.rapport\.|\.sets_choisis\.")


def is_report(path):
    p = Path(path)
    return bool(REPORT_RE.search(p.name)) or p.parent.name == "rapports"


MANABASE_JSON_VERSION = 1
HOMOGENEISATION_JSON_VERSION = 1


def load_report_json(path, version, relance):
    """Données d'un rapports/<deck>.*.json ; une version inconnue arrête le script (format changé :
    le vault doit être mis à jour, pas deviner)."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("version") != version:
        sys.exit(f"{path} : version {data.get('version')!r} inconnue (attendue : {version}). "
                 f"Mettre à jour vault_obsidian.py ou {relance}.")
    return data


def load_manabase_json(path):
    return load_report_json(path, MANABASE_JSON_VERSION, "relancer la manabase")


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


FIND = None   # recherche de carte du lancement en cours (main), pour card_link


def card_link(name):
    """Lien vers la note de la carte, nommée d'après le nom Scryfall : le nom de la decklist peut différer
    (Moxfield « A / B » contre « A // B », nom alternatif), et un lien vers une note absente crée une note
    vide au clic dans Obsidian. Carte introuvable : pas de note, donc pas de lien."""
    c = FIND(name) if ARGS.cartes and FIND else None
    return f"[[Cartes/{safe(c['name'])}|{name}]]" if c else name


def card_line(q, name, c, st, num):
    """Ligne de la liste d'un deck : quantité, nom (lien vers la note si --cartes), Scryfall, EDHREC."""
    nm = card_link(name)
    if c and c.get("custom"):
        return f"- {q} {nm} · _carte personnalisée_"
    c0 = c or {"name": name, "prints": []}
    return f"- {q} {nm} · [S]({scry_url(c0, st, num)}) · [E]({edhrec_url(name)})"


def deck_prints(deck_files, find):
    """{nom Scryfall: {deck: (set, numéro)}} : impression jouée par chaque deck, sideboard compris."""
    out = {}
    for f in deck_files:
        stem = Path(f).stem
        for _q, name, st, num in parse_deck(f) + parse_deck(f, side=True):
            c = find(name)
            if c is not None and st and num:
                out.setdefault(c["name"], {}).setdefault(stem, (st.lower(), num))
    return out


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


def deck_membership(deck_files, find, all_kw):
    """Appartenance calculée sur TOUTES les decklists (pas seulement celles du lancement) :
    {carte: decks}, {mot-clé: cartes}, {mot-clé: decks}, {carte: decks où elle n'est qu'au
    sideboard}. Clés = noms Scryfall des cartes ; le sideboard ne compte pas pour les mots-clés."""
    card_decks, kw_cards, kw_decks, card_side = {}, {}, {}, {}
    for f in deck_files:
        stem = Path(f).stem
        for _q, name, _s, _n in parse_deck(f, side=True):
            c = find(name)
            if c is not None:
                card_side.setdefault(c["name"], set()).add(stem)
        for _q, name, _s, _n in parse_deck(f):
            c = find(name)
            if c is None:
                continue
            card_decks.setdefault(c["name"], set()).add(stem)
            for k in card_keywords(c, all_kw):
                kw_cards.setdefault(k, set()).add(c["name"])
                kw_decks.setdefault(k, set()).add(stem)
    for name, decks in list(card_side.items()):
        decks -= card_decks.get(name, set())
        if not decks:
            del card_side[name]
    return card_decks, kw_cards, kw_decks, card_side


def split_cmd(cmd):
    """(script, [(option, valeur)]) à partir de la ligne de commande enregistrée."""
    script = next((Path(a).name for a in cmd if a.endswith(".py")), "?")
    toks = cmd[cmd.index(next(a for a in cmd if a.endswith(".py"))) + 1:]
    opts, i = [], 0
    while i < len(toks):
        t = toks[i]
        if t.startswith("--"):
            if i + 1 < len(toks) and not toks[i + 1].startswith("--"):
                opts.append((t, toks[i + 1])); i += 2; continue
            opts.append((t, ""))
        i += 1
    return script, opts


BULK_RULINGS = {}      # {oracle_id: [rulings]} chargé une fois (fichier bulk)
_API_LOCK = None
_API_LAST = [0.0]
_WARNED = []


def _api_wait():
    """Cadence globale (tous fils confondus) : une requête toutes les 0,15 s au plus."""
    import threading
    import time
    global _API_LOCK
    if _API_LOCK is None:
        _API_LOCK = threading.Lock()
    with _API_LOCK:
        d = _API_LAST[0] + 0.15 - time.time()
        if d > 0:
            time.sleep(d)
        _API_LAST[0] = time.time()


def fetch_rulings(card, cache):
    """Rulings d'une carte : bulk Scryfall d'abord (instantané), sinon API carte par carte
    (cache disque, cadence limitée, reprise sur erreur 429). None = échec (on réessaiera)."""
    import time
    key = card["name"].lower()
    if key in cache:
        return cache[key]
    if BULK_RULINGS:
        if card.get("oid"):
            return BULK_RULINGS.get(card["oid"], [])
        if not _WARNED:
            _WARNED.append(1)
            print("  ⚠ l'index n'a pas les identifiants Oracle : supprime scryfall_data/*.idx "
                  "(ou lance « Données Scryfall ») pour le reconstruire ; rulings ignorés sans eux.")
        return None
    prints = card.get("prints") or []
    if card.get("custom") or not prints:
        return []
    pr = prints[0]
    url = ("https://api.scryfall.com/cards/" + urllib.parse.quote(str(pr["set"]).lower(), safe="")
           + "/" + urllib.parse.quote(str(pr["num"]), safe="") + "/rulings")
    last_err = None
    for attempt in range(6):
        _api_wait()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "MTG_Organizer/1.0",
                                                       "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.load(r)["data"]
            res = [{"date": d["published_at"], "text": d["comment"]} for d in data]
            cache[key] = res
            return res
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code == 429:                      # trop de requêtes : on attend puis on réessaie
                try:
                    wait = float(e.headers.get("Retry-After", ""))
                except ValueError:
                    wait = 2.0 * (attempt + 1)
                time.sleep(min(wait, 30))
                continue
            if e.code == 404:                      # impression sans rulings connue
                cache[key] = []
                return []
            break
        except Exception as e:
            last_err = e
            time.sleep(1)
    print(f"  rulings indisponibles pour {card['name']} ({last_err.__class__.__name__}: {last_err})")
    return None

def main():
    global ARGS
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("decks", nargs="*", help="decklists, dossiers ou motifs (decklist/*.txt)")
    ap.add_argument("--scan", nargs="?", const="", metavar="DOSSIER",
                    help="scanne tous les .txt de decklist/ (ou de DOSSIER)")
    ap.add_argument("--vault", default=str(ROOT / "vault"), help="dossier du vault (défaut : vault/)")
    ap.add_argument("--commander", help="commandant (sinon déduit de l'historique des options)")
    ap.add_argument("--reset", action="store_true",
                    help="efface tout ce que le script a généré dans le vault (Decks/, Cartes/, Mots-cles/, Types/, Types-creatures/, "
                         "Code/) puis reconstruit tout de zéro depuis decklist/ (avec --cartes)")
    ap.add_argument("--oui", action="store_true", help="avec --reset : pas de confirmation")
    ap.add_argument("--reset-historique", action="store_true",
                    help="avec --reset : efface aussi l'historique des options (.historique.jsonl)")
    ap.add_argument("--cartes", action="store_true", help="une note par carte")
    ap.add_argument("--rulings", action="store_true", help="récupère les rulings (réseau) pour les notes de cartes")
    ap.add_argument("--moxfield", metavar="URL",
                    help="associe le deck (un seul) à son lien Moxfield, enregistré dans config/moxfield.json")
    ARGS = ap.parse_args()
    if ARGS.reset:
        import shutil
        vroot = Path(ARGS.vault)
        gen = [vroot / "Decks", vroot / "Cartes", vroot / "Mots-cles", vroot / "Types", vroot / "Types-creatures", vroot / "Code"]
        if ARGS.reset_historique:
            gen.append(vroot / ".historique.jsonl")
        present = [p for p in gen if p.exists()]
        print("RESET du vault : seront supprimés (puis régénérés) :")
        for p in present:
            print(f"  - {p}")
        print("Jamais touchés : tes autres dossiers/notes (ex. Notes/), .obsidian/"
              + ("" if ARGS.reset_historique else ", l'historique des options (.historique.jsonl)") + ".")
        if present and not ARGS.oui:
            try:
                rep = input("Confirmer (o/N) ? ").strip().lower()
            except EOFError:
                rep = ""
            if rep not in ("o", "oui", "y", "yes"):
                print("Annulé.")
                sys.exit(0)
        for p in present:
            shutil.rmtree(p) if p.is_dir() else p.unlink()
        ARGS.cartes = ARGS.rulings = True      # reconstruction complète : rulings recopiés comme dans la chaîne
        if not ARGS.decks and ARGS.scan is None:
            ARGS.scan = ""

    # Expansion : fichier, dossier (tous ses .txt) ou motif (decklist/*.txt), sans doublon
    def expand(items):
        import glob
        out = []
        for it in items:
            p = Path(it)
            if p.is_dir():
                out += sorted(str(x) for x in p.glob("*.txt"))
            elif any(ch in it for ch in "*?["):
                out += sorted(glob.glob(it))
            else:
                out.append(it)
        return list(dict.fromkeys(out))

    decks = expand(ARGS.decks)
    if ARGS.scan is not None:
        folders = [Path(ARGS.scan)] if ARGS.scan else [
            p for p in (Path("decklist"), ROOT / "decklist") if p.is_dir()][:1]
        for f in folders:
            decks += sorted(str(p) for p in f.glob("*.txt"))
        decks = list(dict.fromkeys(str(Path(d)) for d in decks))
    # on ne garde que les vraies decklists (au moins 3 lignes « quantité nom »)
    skipped = [d for d in decks if is_report(d)]
    ARGS.decks = [d for d in decks if not is_report(d) and Path(d).is_file() and len(parse_deck(d)) >= 3]
    if skipped:
        print(f"{len(skipped)} rapport(s) ignoré(s) comme decks (leur synthèse est dans la note du deck)")
    if ARGS.scan is not None or len(decks) > 1:
        print(f"{len(ARGS.decks)} decklist(s) à traiter")
    if not ARGS.decks:
        ap.error("indique au moins un deck, ou utilise --scan")
    if ARGS.moxfield:
        if len(ARGS.decks) != 1:
            ap.error("--moxfield s'utilise avec un seul deck")
        try:
            moxfield_links(ROOT / "config", Path(ARGS.decks[0]).stem, ARGS.moxfield)
        except ValueError as e:
            ap.error(str(e))
        print(f"Lien Moxfield enregistré pour {Path(ARGS.decks[0]).stem}")
    MOXFIELD = moxfield_links(ROOT / "config")

    import scryfall_bulk as sb
    oracle, alias = sb.get_shared_index()            # télécharge le bulk s'il manque
    global TOKENS
    TOKENS = sb.get_token_index()
    real = [c for c in oracle.values() if not c.get("custom")]
    if real and not all("oid" in c and "kw" in c for c in real[:200]):
        print("Index Scryfall ancien (sans identifiants Oracle / mots-clés) : reconstruction forcée.")
        oracle, alias = sb.get_shared_index(force=True)

    def find(n):
        return lookup(oracle, alias, n)
    global FIND
    FIND = find

    # Cartes introuvables : on cherche d'abord une version plus récente du bulk Scryfall
    # (nouveau set), on ré-indexe si besoin, puis on relance la détection.
    def unknown_cards():
        return sorted({n for d in ARGS.decks for s in (False, True)
                       for _q, n, _s, _nm in parse_deck(d, side=s) if find(n) is None})

    miss = unknown_cards()
    if miss:
        print(f"{len(miss)} carte(s) introuvable(s) dans l'index : recherche d'une version plus récente de Scryfall...")
        try:
            sb.download_bulk_file(force_refresh=True)
            oracle, alias = sb.get_shared_index()
        except Exception as e:
            print(f"  mise à jour impossible ({e.__class__.__name__}: {e}).")
        still = unknown_cards()
        print(f"  {len(miss) - len(still)} carte(s) retrouvée(s) ; {len(still)} toujours introuvable(s).")

    vault = Path(ARGS.vault)
    (vault / "Decks").mkdir(parents=True, exist_ok=True)
    all_kw = sorted({k for c in oracle.values() for k in c.get("kw", [])}, key=lambda k: -len(k))
    rcache_p = ROOT / "scryfall_data" / "rulings_cache.json"
    rcache = json.loads(rcache_p.read_text(encoding="utf-8")) if rcache_p.exists() else {}
    used = {}                                   # nom de carte -> [decks]
    commanders = {}                             # nom Scryfall du commandant -> decks (hors decklist)

    for deck_file in ARGS.decks:
        stem = Path(deck_file).stem
        cards = parse_deck(deck_file)
        hist = load_history(deck_file)
        cmd_mana = last_manabase_cmd(deck_file)
        commander, ccard = deck_commander(stem, ARGS.commander, cmd_mana, oracle, find)
        if ccard:   # le commandant n'est plus dans decklist/ : sans ça, pas de note de carte pour lui
            used.setdefault(ccard["name"], []).append(stem)
            commanders.setdefault(ccard["name"], set()).add(stem)
        side = parse_deck(deck_file, side=True)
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
            used.setdefault(name, []).append(stem)
        identity = deck_identity(ccard, [c for g in groups.values() for _, _, c, _, _ in g])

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
        if MOXFIELD.get(stem):
            L.append(f"**Moxfield** : {MOXFIELD[stem]}")
        L += [f"**Cartes** : {total}", ""]
        rule_line = next((ln for ln in (ccard or {}).get("text", "").splitlines()
                          if rs.rule_of(ccard) and re.search(r"Rulebreaker|deck can include", ln)), None)
        if rule_line:                       # texte officiel Scryfall de la règle
            L += ["> [!info] Règle du commandant", f"> {rule_line}", ""]
        warn = rs.warnings(ccard, [(q, c) for g in groups.values() for q, _n, c, _s, _nm in g if c])
        if warn:
            L += ["> [!warning] Hors règles (avertissement seulement : le deck reste tel quel)"]
            L += [f"> - {card_link(n)} : {why}" for n, why in warn] + [""]
        deck_kw = {}
        for t_, items_ in groups.items():
            for q_, name_, c_, _s, _n in items_:
                if c_:
                    for k_ in card_keywords(c_, all_kw):
                        deck_kw.setdefault(k_, []).append(name_)
        L += presentation_block(stem, ccard, groups, deck_kw, ROOT / "config")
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
                L += [f"# {dshow(e)}", " ".join(f'"{a}"' if " " in a or "'" in a else a for a in e["cmd"][1:])]
            L += ["```", ""]

        def find_rep(*suffixes):
            for d in (ROOT / "rapports", Path("rapports")):
                for sf in suffixes:
                    p = d / f"{stem}.{sf}"
                    if p.exists():
                        return p
            return None

        rap = find_rep("manabase.json")
        old_txt = find_rep("manabase.txt")
        hom = find_rep("manabase_proposee.homogeneisation.json", "homogeneisation.json")
        sets_p = find_rep("manabase_proposee.sets_choisis.txt", "sets_choisis.txt")
        if rap or old_txt or hom or sets_p:
            rn = f"{stem} - rapport"
            body = [f"---\ndeck: \"{stem}\"\ntags: [report]\n---\n\n# Rapport : {stem}\n",
                    f"Retour : [[Decks/{safe(stem)}|{stem}]]\n", "# Manabase\n"]
            if rap:
                body.append(synth_manabase(load_manabase_json(rap)))
            elif old_txt:                        # rapport d'avant le JSON : pas de relecture du texte
                body.append("_Rapport de manabase à régénérer : relancer la manabase sur ce deck "
                            f"(le vault lit `rapports/{stem}.manabase.json`)._\n")
            else:
                body.append("_Pas de rapport de manabase._\n")
            if hom:
                body += ["", "# Impressions (sets)", "",
                         synth_sets(load_report_json(hom, HOMOGENEISATION_JSON_VERSION, "relancer l'homogénéisation"))]
            elif sets_p:                         # rapport d'avant le JSON : pas de relecture du texte
                body += ["", "# Impressions (sets)", "",
                         "_Rapport d'impressions à régénérer : relancer l'homogénéisation sur ce deck "
                         f"(le vault lit `rapports/{stem}.manabase_proposee.homogeneisation.json`)._\n"]
            (vault / "Decks" / "Rapports").mkdir(exist_ok=True)
            (vault / "Decks" / "Rapports" / f"{rn}.md").write_text("\n".join(body), encoding="utf-8")
            for old in (vault / "Decks" / f"{rn}.md", vault / "Decks" / f"{stem} - rapport manabase.md"):
                old.unlink(missing_ok=True)              # anciens emplacements (avant le sous-dossier)
            L += ["## Rapport", "", f"Synthèse manabase + sets : [[Decks/Rapports/{rn}|{rn}]]", ""]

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
                used.setdefault(name, []).append(stem)
            L.append("")
        L += tts_block(identity if ccard else None, commander, cards, find, ROOT / "config",
                       MOXFIELD.get(stem), stem, side,
                       deck_tokens(cards + side + [(1, commander, None, None)] * bool(commander), find, *TOKENS,
                                   forced=load_config().get("jetons")))
        if missing:
            L += ["## Cartes introuvables dans l'index", ""] + [f"- {m}" for m in missing] + [""]
        (vault / "Decks" / f"{safe(stem)}.md").write_text("\n".join(L), encoding="utf-8")
        print(f"Note du deck : {lien(vault / 'Decks' / (safe(stem) + '.md'))}")

    dl = ROOT / "decklist"
    every_deck = list(dict.fromkeys(ARGS.decks + [str(p) for p in sorted(dl.glob("*.txt"))
                                                  if not is_report(p) and len(parse_deck(p)) >= 3]))
    card_decks, kw_cards, kw_decks, card_side = deck_membership(every_deck, find, all_kw)
    for n, ds in commanders.items():
        card_decks.setdefault(n, set()).update(ds)
        for k in card_keywords(find(n), all_kw):
            kw_cards.setdefault(k, set()).add(n)
            kw_decks.setdefault(k, set()).update(ds)
    import scryfall_bulk as _sb
    write_keyword_notes(vault, kw_cards, kw_decks, ARGS.cartes, _sb.download_comp_rules())
    write_type_notes(vault, card_decks, find, ARGS.cartes)
    write_creature_type_notes(vault, card_decks, find, ARGS.cartes)
    if ARGS.cartes:
        (vault / "Cartes").mkdir(exist_ok=True)
        prints_of, pindex = deck_prints(every_deck, find), _sb.get_print_index()
        in_code = refs_by_card(card_refs(code_files()))
        for n in resolve_card_refs(in_code, find).values():   # carte citée dans le code : sa note, même sans deck
            used.setdefault(n, [])
        for n, ds in commanders.items():     # commandant hors decklist : impression de config/commandants.json
            for d in ds:
                _q, _n, st, num = commander_entry(d, n)
                if st and num:
                    prints_of.setdefault(n, {})[d] = (st.lower(), num)
        if ARGS.rulings:
            import scryfall_bulk as _sb
            global BULK_RULINGS
            BULK_RULINGS = _sb.download_rulings() or {}
            if BULK_RULINGS:
                print(f"  {len(BULK_RULINGS)} cartes avec rulings (bulk) : aucune requête par carte.")
            else:
                # repli : API carte par carte, en parallèle (5 fils, ~10 requêtes/s max)
                from concurrent.futures import ThreadPoolExecutor
                todo = [find(n) for n in used if find(n) and not find(n).get("custom")
                        and find(n)["name"].lower() not in rcache]
                print(f"  Repli API : {len(todo)} carte(s) à interroger (3 en parallèle, cadence limitée)...")
                with ThreadPoolExecutor(max_workers=3) as ex:
                    list(ex.map(lambda cc: fetch_rulings(cc, rcache), todo))
        written = set()
        for name in used:
            c = find(name)
            if c is None or c["name"] in written:
                continue
            written.add(c["name"])
            decks = card_decks.get(c["name"], set())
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
            played = prints_of.get(c["name"], {})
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
                if ARGS.rulings:
                    r = fetch_rulings(c, rcache)
                    if r:
                        L += ["## Rulings", ""] + [f"- **{x['date']}** : {x['text']}" for x in r] + [""]
                    elif r == []:
                        L += ["## Rulings", "", "_Aucun ruling._", ""]
            else:
                L += ["_Carte personnalisée._", ""]
            if safe(c["name"]) in in_code:
                L += ["## Dans le code", ""] + [f"- [[Code/{m}#{safe(c['name'])}|{m}]] ligne {ln}" + (f" : {why}" if why else "")
                                                 for m, ln, why in in_code[safe(c["name"])]] + [""]
            imp = {d: f" · {print_label(played[d], pindex)}" for d in played if not c.get("custom")}
            rows = ([f"- [[Decks/{safe(d)}|{d}]]{imp.get(d, '')}" for d in sorted(decks)]
                    + [f"- [[Decks/{safe(d)}|{d}]] (sideboard){imp.get(d, '')}"
                       for d in sorted(card_side.get(c["name"], ()))])
            L += ["## Decks", ""] + (rows or ["_Dans aucun deck : note créée pour les liens depuis le code._"]) + [""]
            (vault / "Cartes" / f"{safe(c['name'])}.md").write_text("\n".join(L), encoding="utf-8")
        if ARGS.rulings:
            rcache_p.parent.mkdir(exist_ok=True)
            rcache_p.write_text(json.dumps(rcache, ensure_ascii=False), encoding="utf-8")
        print(f"{len(written)} note(s) de carte dans {lien(vault / 'Cartes')}")
    write_code_notes(vault)
    write_graph_colors(vault)
    write_graph_startup(vault)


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


def presentation_block(stem, ccard, groups, deck_kw, cfg_dir):
    """Présentation du deck GÉNÉRÉE automatiquement (archétype, plan de jeu, wincon, type de jeu,
    points d'attention) ; config/presentations/<deck>.md = notes personnelles ajoutées."""
    L = ["## Présentation", ""]
    allc = [(q, n, c) for items in groups.values() for q, n, c, _s, _nm in items if c]
    spells = [(q, n, c) for q, n, c in allc if "Land" not in c["type"]]
    nspell = sum(q for q, *_ in spells)
    comp = {k: sum(q for q, *_ in groups[k]) for k in groups if k not in ("Land", "Commandant")}
    roles = detect_roles(spells)
    wins = sorted({n for q, n, c in allc if WIN_RE.search(c["text"])})
    total_gc = sum(q for q, n, c in allc if c.get("gc"))
    manual, replace = None, False
    for d in (cfg_dir, Path("config")):
        p = Path(d) / "presentations" / f"{stem}.md"
        if p.exists():
            raw = p.read_text(encoding="utf-8")
            fm = re.match(r"\A---\n(.*?)\n---\s*", raw, flags=re.S)
            replace = bool(fm and re.search(r"^mode:\s*remplace", fm.group(1), re.M))
            manual = re.sub(r"\A---.*?---\s*", "", raw, flags=re.S).strip()
            break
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


def write_keyword_notes(vault, kw_cards, kw_decks, with_cards, cr=None):
    """cr : texte des Comprehensive Rules (règle de chaque mot-clé recopiée dans sa note), None si indisponible."""
    d = vault / "Mots-cles"
    d.mkdir(parents=True, exist_ok=True)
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
        (d / f"{safe(k)}.md").write_text("\n".join(L), encoding="utf-8")
    print(f"{len(kw_cards)} note(s) de mot-clé dans {lien(d)}")


def write_type_notes(vault, card_decks, find, with_cards):
    """Une note par type de carte (<vault>/Types/<type>.md) : decks et cartes de ce type, d'après le type
    principal (main_type) des cartes de toutes les decklists (card_decks : {nom Scryfall: decks})."""
    d = vault / "Types"
    d.mkdir(parents=True, exist_ok=True)
    by_type = {}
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
        (d / f"{safe(TYPE_FR[t])}.md").write_text("\n".join(L), encoding="utf-8")
    print(f"{len(by_type)} note(s) de type dans {lien(d)}")


def write_creature_type_notes(vault, card_decks, find, with_cards):
    """Une note par type de créature présent dans les decks (<vault>/Types-creatures/<type>.md) : decks et
    cartes de ce type. Les notes de carte y renvoient : chaque type devient un nœud du graphe."""
    d = vault / "Types-creatures"
    d.mkdir(parents=True, exist_ok=True)
    by_type = {}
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
        (d / f"{safe(t)}.md").write_text("\n".join(L), encoding="utf-8")
    print(f"{len(by_type)} note(s) de type de créature dans {lien(d)}")


# Obsidian colore un nœud avec le PREMIER groupe qui correspond (code d'abord).
GRAPH_GROUPS = [("tag:#code", 0x4A90D9), ("tag:#deck", 0xF1C40F), ("tag:#keyword", 0x3F51B5),
                ("tag:#creature-type", 0x00E5FF), ("tag:#creature", 0x27AE60), ("tag:#planeswalker", 0x9B59B6),
                ("tag:#instant", 0x48C9B0), ("tag:#sorcery", 0xC0392B),
                ("tag:#artifact", 0xCDDC39), ("tag:#enchantment", 0xF5A0C8),
                ("tag:#battle", 0xA0522D), ("tag:#land", 0xC8A165),
                ("tag:#other", 0x666666), ("tag:#report", 0xE67E22)]


CARD_REF = re.compile(r"\[\[Cartes/([^\]|#]+)(?:\|[^\]]*)?\]\]")


def code_files():
    """Modules documentés dans Code/ (et lus pour les liens vers les cartes)."""
    return sorted((ROOT / "src").glob("*.py")) + [ROOT / "lanceur.py"]


def card_refs(paths):
    """{module: [(ligne, note de carte, raison)]} lus dans les commentaires « # [[Cartes/<note>]] : raison » :
    chaque exception du code pour une carte est reliée à sa note, et la note à l'exception."""
    import tokenize
    out = {}
    for p in paths:
        with open(p, "rb") as f:
            for tok in tokenize.tokenize(f.readline):
                if tok.type == tokenize.COMMENT and CARD_REF.search(tok.string):
                    why = CARD_REF.sub("", tok.string).lstrip("#").strip(" :;,")
                    for n in CARD_REF.findall(tok.string):
                        out.setdefault(Path(p).stem, []).append((tok.start[0], n.strip(), why))
    return out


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


def code_notes(paths, tests=()):
    """{module: note Code/<module>.md} lues dans le source : docstring, modules du projet importés
    (liens [[Code/...]] entre notes de code seulement : un îlot à part des decks dans le graphe),
    fonctions et classes de premier niveau, fichiers de tests qui importent le module."""
    import ast
    trees = {p.stem: (p, ast.parse(p.read_text(encoding="utf-8"))) for p in paths}
    refs = card_refs(paths)

    def imported(tree):
        out = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                out |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.module:
                out.add(n.module.split(".")[0])
        return out

    tested = {}
    for t in tests:
        for m in imported(ast.parse(t.read_text(encoding="utf-8"))):
            tested.setdefault(m, []).append(t.name)
    notes = {}
    for m, (p, tree) in trees.items():
        rel = p.relative_to(ROOT) if p.is_relative_to(ROOT) else p
        doc = ast.get_docstring(tree) or "(pas de docstring)"
        L = ["---", "tags: [code, module]", f'fichier: "{rel}"', "---", "", f"# {m}", "", f"`{rel}`", "",
             "```text", doc, "```", ""]                     # bloc de code : un [[...]] du docstring ne crée pas de lien
        deps = sorted((imported(tree) & trees.keys()) - {m})
        if deps:
            L += ["## Utilise", ""] + [f"- [[Code/{d}|{d}]]" for d in deps] + [""]
        defs = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
        if defs:
            L += ["## Fonctions et classes", ""]
            for n in defs:
                d = (ast.get_docstring(n) or "").split("\n")[0]
                L.append(f"- `{n.name}` (ligne {n.lineno})" + (f" : {d}" if d else ""))
            L.append("")
        if m in tested:
            L += ["## Tests", ""] + [f"- `tests/{t}`" for t in sorted(tested[m])] + [""]
        if m in refs:            # un titre par carte : cible des liens [[Code/<module>#<carte>]] des notes de carte
            L += ["## Cartes particulières", ""]
            for n, where in sorted(refs_by_card({m: refs[m]}).items()):
                L += [f"### {n}", "", f"[[Cartes/{n}|{n}]]", ""]
                L += [f"- ligne {ln}" + (f" : {why}" if why else "") for _m, ln, why in where] + [""]
        notes[m] = "\n".join(L)
    idx = ["---", "tags: [code, index]", "---", "", "# Code du projet", "",
           "Notes générées depuis le source à chaque passage de vault_obsidian.py : ne pas les modifier à la main.", "",
           "| Module | Rôle |", "|---|---|"]
    for m, (p, tree) in trees.items():
        first = (ast.get_docstring(tree) or "").strip().split("\n")[0]
        first = re.sub(rf"^{re.escape(p.name)}\s*\S\s*", "", first)    # « tts.py — prépare... » -> « prépare... »
        idx.append(f"| [[Code/{m}\\|{m}]] | {first} |")
    notes["Index du code"] = "\n".join(idx + [""])
    return notes


def write_code_notes(vault):
    d = vault / "Code"
    d.mkdir(parents=True, exist_ok=True)
    notes = code_notes(code_files(), sorted((ROOT / "tests").glob("test_*.py")))
    for old in d.glob("*.md"):                                  # module supprimé ou renommé
        if old.stem not in notes:
            old.unlink()
    for m, txt in notes.items():
        (d / f"{m}.md").write_text(txt, encoding="utf-8")
    print(f"{len(notes)} note(s) de code dans {lien(d)}")


def write_graph_colors(vault):
    """Groupes de couleur du graphe Obsidian (.obsidian/graph.json) : code d'un côté, decks et cartes de
    l'autre. Garde les autres réglages et groupes de l'utilisateur."""
    p = vault / ".obsidian" / "graph.json"
    try:
        cfg = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except ValueError:
        print(f"{p} illisible : couleurs du graphe non écrites.")
        return
    ours = {q for q, _ in GRAPH_GROUPS} | {"tag:#mtg"}   # tag:#mtg : ancien groupe de ce script, retiré
    cfg["colorGroups"] = ([{"query": q, "color": {"a": 1, "rgb": c}} for q, c in GRAPH_GROUPS]
                          + [g for g in cfg.get("colorGroups", []) if g.get("query") not in ours])
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_graph_startup(vault):
    """Obsidian rouvre la disposition de .obsidian/workspace.json : la zone principale y devient un seul
    onglet, la vue graphique globale (panneaux latéraux gardés), pour que le vault s'ouvre sur le graphe."""
    p = vault / ".obsidian" / "workspace.json"
    try:
        cfg = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except ValueError:
        print(f"{p} illisible : ouverture sur le graphe non réglée.")
        return
    leaf = "6d7467677261706b"     # identifiants fixes au format d'Obsidian (16 chiffres hexadécimaux)
    cfg["main"] = {"id": "6d74676d61696e30", "type": "split", "direction": "vertical", "children": [
        {"id": "6d74677461627330", "type": "tabs", "children": [
            {"id": leaf, "type": "leaf", "state": {"type": "graph", "state": {}}}]}]}
    cfg["active"] = leaf
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
