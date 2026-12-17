#!/usr/bin/env python3
"""
apercu_prints.py — page locale qui montre les impressions des cartes d'un deck de decklist/.

Chaque carte du deck (sideboard compris) est affichée dans son impression actuelle, avec son origine :
    choisi  = impression choisie ici (config/sets_config.json, « impressions »)
    forcé   = impression imposée par homogeneise_sets.py (Sol Ring, terrains de base...)
    préféré = set favori
    algo    = choisie par l'homogénéisation
Un clic sur une carte affiche ses autres impressions, par set (bordure verte = lisible, orange = second
choix, rouge = évitée, selon les règles de homogeneise_sets.py), avec :
    « Choisir » : impose cette impression pour TOUS les decks et réécrit tout de suite la ligne de la
                  carte dans decklist/<deck>.txt ;
    ★ Favori / Neutre / ⚠ Déconseillé / ⛔ Banni : état du set, pris en compte à la prochaine
                  homogénéisation.

Le script lance un petit serveur local (127.0.0.1) et ouvre la page ; Ctrl+C pour arrêter. Les images
viennent du CDN de Scryfall (il faut une connexion).

Utilisation :
    python3 src/apercu_prints.py                 premier deck de decklist/ (un menu permet d'en changer)
    python3 src/apercu_prints.py Kenrith         nom (ou début de nom) d'un deck, ou chemin
    python3 src/apercu_prints.py --port 8800 --refresh
"""

import argparse
import html
from collections import Counter
import json
import mimetypes
import re
import secrets
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))

import scryfall_bulk as sb  # noqa: E402
import homogeneise_sets as hs  # noqa: E402
import sets_config as sc  # noqa: E402
import vault_obsidian as vo  # noqa: E402
from vault_obsidian import lookup  # noqa: E402

ORIGINS = {"choisi": "choisi", "force": "forcé", "prefere": "préféré", "algo": "algo", "aucune": "sans impression"}
STATE_LABELS = (("favori", "★ Favori"), ("neutre", "Neutre"),
                ("deconseille", "⚠ Déconseillé"), ("banni", "⛔ Banni"))


def classify(p, card_type, name):
    """(classe CSS, libellé) d'une impression, selon les règles de homogeneise_sets.py."""
    c = dict(p, type_line=card_type)
    is_land = "Land" in card_type
    if "Basic" in card_type:
        c = hs.basic_relaxed(c)          # full art autorisé pour les basiques
    if c.get("digital"):
        return "bad", "numérique"
    if hs.is_foil_only(c):
        return "bad", "foil seulement"
    if is_land:
        if hs.is_readable_land_print(c):
            return "ok", "lisible"
        if hs.is_ugly_land_print(c):
            return "bad", "à éviter (scène / promo / effet de cadre...)"
        return "mid", "second choix (cadre ancien / bordure blanche)"
    if name.lower() in hs.ROCK_NAMES:
        return ("ok", "lisible") if hs.is_rock_print_ok(c) else ("bad", "à éviter")
    if hs.is_visually_coherent(c):
        return "ok", "lisible"
    return "mid", "second choix (cadre ancien / bordure / effet)"


def origin(key, set_code, num, cfg):
    """Origine de l'impression actuelle d'une carte (clé = nom Scryfall en minuscules)."""
    if not set_code:
        return "aucune"
    s, n = set_code.lower(), str(num or "")
    if cfg.get("impressions", {}).get(key) == [s, n]:
        return "choisi"
    fp = hs.FORCED_PRINTS.get(key)
    if (fp and fp[0] == s and fp[1] in (None, n)) or (key in hs.SKIP_NAMES and s == cfg["terrains"]):
        return "force"
    if s in cfg["favoris"]:
        return "prefere"
    return "algo"


def deck_cards(path, find):
    """[(qté, nom, set, num, carte)] du deck puis du sideboard, sans doublon de nom."""
    seen, out = set(), []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = sb.LINE_RE.match(line)
        if m and m["name"].strip().lower() not in seen:
            seen.add(m["name"].strip().lower())
            out.append((int(m["qty"]), m["name"].strip(), m["set"], m["num"], find(m["name"])))
    return out


def rewrite_line(path, key, set_code, num, find):
    """Réécrit dans la decklist chaque ligne de la carte (même nom Scryfall) avec (SET) num.
    Renvoie le nombre de lignes changées."""
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    lines, n = text.splitlines(), 0
    for i, line in enumerate(lines):
        m = sb.LINE_RE.match(line)
        c = find(m["name"]) if m else None
        if c and c["name"].lower() == key:
            lines[i] = f"{m['qty']} {m['name'].strip()} ({set_code.upper()}) {num}"
            n += 1
    if n:
        p.write_text("\n".join(lines) + ("\n" if text.endswith("\n") else ""), encoding="utf-8")
    return n


def card_prints(card, pindex, cfg):
    """Impressions d'une carte groupées par set, du plus récent au plus ancien (pour la page)."""
    sets = {}
    for p in card["prints"]:
        set_name, rel, img = pindex.get((p["set"], p["num"]), ("", "", ""))[:3]
        cls, lbl = classify(p, card["type"], card["name"])
        s = sets.setdefault(p["set"], {"code": p["set"], "name": set_name or p["set"].upper(), "rel": rel,
                                       "state": sc.state_of(cfg, p["set"]), "prints": []})
        s["prints"].append({"num": p["num"], "img": img, "cls": cls, "lbl": lbl})
    for s in sets.values():
        s["prints"].sort(key=lambda x: (int(re.sub(r"\D", "", x["num"]) or 0), x["num"]))
    return sorted(sets.values(), key=lambda s: (s["rel"], s["code"]), reverse=True)


def all_tokens(oracle, find, links, prints):
    """{jeton: {"name", "decks": {deck: (set, num) choisi par l'algo}}} sur toutes les decklists
    (deck, sideboard et commandant), sans tenir compte des jetons forcés."""
    vo.ARGS = argparse.Namespace(vault=str(vo.ROOT / "vault"))   # lu par load_history
    out = {}
    for f in sb.deck_files():
        commander, _ = vo.deck_commander(f.stem, None, vo.last_manabase_cmd(f), oracle, find)
        entries = vo.parse_deck(f) + vo.parse_deck(f, side=True) + [(1, commander, None, None)] * bool(commander)
        for key, name, s, n in vo.deck_token_prints(entries, find, links, prints):
            out.setdefault(key, {"name": name, "decks": {}})["decks"][f.stem] = (s, n)
    return out


def build_tokens_html(decks, tokens, prints, cfg, token):
    """Page du mode Jetons : un jeton par tuile, impression forcée ou choisie par l'algo."""
    esc = html.escape
    forced = cfg.get("jetons", {})
    out = [_head("Jetons (tous les decks)", decks, None),
           "<div class='grid'><p class='intro'>Jetons créés par les cartes de toutes les decklists. Sans forçage, le vault choisit "
           "pour chaque deck le set de jetons d'un set du deck. Clic sur un jeton : <b>Forcer</b> une impression "
           "pour tous les decks, ou <b>Laisser faire l'algo</b>.</p>"]
    for key, tk in sorted(tokens.items(), key=lambda kv: kv[1]["name"]):
        picks = Counter(tk["decks"].values())
        if key in forced:
            (s, n), o, note = forced[key][:2], "choisi", ""
        else:
            (s, n), o = picks.most_common(1)[0][0], "algo"
            note = f" · {len(picks)} impressions selon le deck" if len(picks) > 1 else ""
        img = prints[key].get("img", {}).get((s, n), "")
        out.append(f"<div class='tile' data-key='{esc(key)}' data-name='{esc(tk['name'], quote=True)}' "
                   f"data-set='{esc(s)}' data-num='{esc(n)}' title='{esc(', '.join(sorted(tk['decks'])))}'>"
                   f"<img class='img' loading='lazy' src='{esc(img)}'><div>{esc(tk['name'])}</div>"
                   f"<div class='cap'>{esc(s.upper())} {esc(n)}</div><span class='o o-{o}'>{ORIGINS[o]}</span>"
                   f"<div class='lbl'>{len(tk['decks'])} deck(s){esc(note)}</div></div>")
    out.append(_foot("", token))
    return "\n".join(out)


def token_prints(key, prints):
    """Impressions d'un jeton groupées par set (même forme que card_prints, sans état de set)."""
    sets = {}
    for s, n in prints[key]["prints"]:
        sets.setdefault(s, {"code": s, "name": s.upper(), "rel": "", "state": None, "prints": []})["prints"].append(
            {"num": n, "img": prints[key].get("img", {}).get((s, n), ""), "cls": "ok", "lbl": ""})
    return sorted(sets.values(), key=lambda x: x["code"])


CSS = """
body{font-family:system-ui,sans-serif;margin:0;background:#1d1f23;color:#e6e6e6;height:100vh;display:flex;flex-direction:column}
main{flex:1;display:flex;min-height:0}
header{background:#111;padding:8px 16px;z-index:5;border-bottom:1px solid #333;
    display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center}
h1{margin:0;font-size:18px} #msg{color:#8ab4f8;font-size:13px}
.legend{font-size:12px;color:#aaa} .legend b{padding:0 6px;border-radius:4px;color:#000}
.grid{flex:1;overflow:auto;display:flex;flex-wrap:wrap;align-content:flex-start;gap:10px;padding:16px} .sec{flex-basis:100%;margin:8px 0 0;font-size:15px;color:#aaa}
.tile{width:146px;font-size:11px;text-align:center;cursor:pointer}
.tile img,.ph{width:146px;height:204px;border-radius:7px;border:3px solid #555;background:#333;display:block}
.intro{flex-basis:100%;margin:0;color:#aaa;font-size:13px}
.ph{display:flex;align-items:center;justify-content:center;color:#999;box-sizing:border-box;padding:6px}
.tile.sel img{outline:3px solid #8ab4f8}
.o{display:inline-block;margin-top:2px;padding:0 6px;border-radius:4px;color:#000;font-weight:600}
.o-choisi{background:#8ab4f8} .o-force{background:#c297ff} .o-prefere{background:#ffd700}
.o-algo{background:#ccc} .o-aucune{background:#f85149}
#panel{flex:0 0 50%;overflow:auto;background:#26292e;border-left:2px solid #444;
    padding:12px 16px;box-sizing:border-box;display:none}
#panel h2{margin:0 0 8px;font-size:18px;display:flex;gap:10px}
#panel .close{margin-left:auto;cursor:pointer;background:#333;color:#ddd;border:1px solid #555;border-radius:5px}
.set{margin:8px 0;padding:8px;background:#1d1f23;border-radius:8px}
.set h3{margin:0 0 6px;font-size:13px;display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.set h3 small{color:#999;font-weight:400}
.st{margin-left:auto;display:flex;gap:4px}
button{background:#333;color:#ddd;border:1px solid #555;border-radius:5px;padding:2px 8px;font-size:12px;cursor:pointer}
button:hover{background:#444}
.st button.act{color:#000;font-weight:700}
.st button[data-s=favori].act{background:#ffd700} .st button[data-s=neutre].act{background:#ccc}
.st button[data-s=deconseille].act{background:#e3a008} .st button[data-s=banni].act{background:#f85149}
.row{display:flex;flex-wrap:wrap;gap:8px}
.pr{width:122px;font-size:11px;text-align:center}
.pr img{width:122px;height:170px;border-radius:6px;border:3px solid #555;display:block}
.pr.ok img{border-color:#3fb950} .pr.mid img{border-color:#e3a008} .pr.bad img{border-color:#f85149;opacity:.8}
.pr.cur img{outline:3px solid #8ab4f8} .pr .lbl{color:#aaa}
"""

JS = """
const TOKEN = "__TOKEN__", DECK = __DECK__;
const msg = t => document.getElementById('msg').textContent = t;
async function api(path, body){
  const r = await fetch(path, body ? {method:'POST', headers:{'Content-Type':'application/json','X-Token':TOKEN},
    body:JSON.stringify(body)} : {headers:{'X-Token':TOKEN}});
  if(!r.ok) throw new Error(await r.text());
  return r.json();
}
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let current = null;
async function showPrints(tile){
  document.querySelectorAll('.tile.sel').forEach(t => t.classList.remove('sel'));
  tile.classList.add('sel'); current = tile;
  const panel = document.getElementById('panel');
  panel.style.display = 'block'; panel.innerHTML = 'Chargement...';
  try{
    const sets = await api(tile.dataset.key ? '/api/token_prints?key='+encodeURIComponent(tile.dataset.key)
      : '/api/prints?deck='+encodeURIComponent(DECK)+'&card='+encodeURIComponent(tile.dataset.name));
    const curSet = tile.dataset.set, curNum = tile.dataset.num;
    panel.innerHTML = '<h2>'+esc(tile.dataset.name)+(tile.dataset.key ? ' <button class="free">Laisser faire l’algo</button>' : '')+
      ' <button class="close">Fermer</button></h2>' + sets.map(s =>
      '<div class="set" data-set="'+s.code+'"><h3>'+esc(s.name)+' <small>('+s.code.toUpperCase()+
      (s.rel ? ' · '+s.rel.slice(0,4) : '')+')</small>'+(s.state ? '<span class="st">'+
      __STATES__.map(([k,l]) => '<button data-s="'+k+'"'+(k===s.state?' class="act"':'')+'>'+l+'</button>').join('')+
      '</span>' : '')+'</h3><div class="row">'+ s.prints.map(p =>
        '<div class="pr '+p.cls+(s.code===curSet && p.num===curNum ? ' cur' : '')+'">'+
        '<a href="'+esc(p.img.replace('/small/','/normal/'))+'" target="_blank"><img loading="lazy" src="'+esc(p.img)+'"></a>'+
        '<div>'+s.code.toUpperCase()+' '+esc(p.num)+'</div><div class="lbl">'+esc(p.lbl)+'</div>'+
        '<button class="pick" data-num="'+esc(p.num)+'">'+(tile.dataset.key ? 'Forcer' : 'Choisir')+'</button></div>').join('')+'</div></div>').join('');
  }catch(e){ panel.textContent = 'Erreur : '+e.message; }
}
document.addEventListener('click', async e => {
  const tile = e.target.closest('.tile:not(.off)'); if(tile){ showPrints(tile); return; }
  if(e.target.closest('.close')){ document.getElementById('panel').style.display='none'; return; }
  const st = e.target.closest('.st button');
  if(st){
    const code = st.closest('.set').dataset.set, state = st.dataset.s;
    try{ await api('/api/set', {set:code, state:state});
      document.querySelectorAll('.set[data-set="'+code+'"] .st button').forEach(b => b.classList.toggle('act', b.dataset.s===state));
      msg(code.toUpperCase()+' → '+state+' (enregistré ; effet à la prochaine homogénéisation)');
    }catch(err){ msg('Erreur : '+err.message); }
    return;
  }
  if(e.target.closest('.free') && current){
    try{ await api('/api/token', {key:current.dataset.key}); location.reload(); }
    catch(err){ msg('Erreur : '+err.message); }
    return;
  }
  const pick = e.target.closest('.pick');
  if(pick && current && current.dataset.key){
    const code = pick.closest('.set').dataset.set, num = pick.dataset.num;
    try{
      const r = await api('/api/token', {key:current.dataset.key, set:code, num:num});
      current.dataset.set = code; current.dataset.num = num;
      current.querySelector('.img').src = r.img;
      current.querySelector('.cap').textContent = code.toUpperCase()+' '+num;
      const o = current.querySelector('.o'); o.className = 'o o-choisi'; o.textContent = 'choisi';
      msg(current.dataset.name+' → '+code.toUpperCase()+' '+num+' (forcé pour tous les decks)');
      showPrints(current);
    }catch(err){ msg('Erreur : '+err.message); }
    return;
  }
  if(pick && current){
    const code = pick.closest('.set').dataset.set, num = pick.dataset.num;
    try{
      const r = await api('/api/print', {deck:DECK, card:current.dataset.name, set:code, num:num});
      current.dataset.set = code; current.dataset.num = num;
      current.querySelector('.img').outerHTML = '<img class="img" loading="lazy" src="'+esc(r.img)+'">';
      current.querySelector('.cap').textContent = code.toUpperCase()+' '+num;
      const o = current.querySelector('.o'); o.className = 'o o-choisi'; o.textContent = 'choisi';
      msg(current.dataset.name+' → '+code.toUpperCase()+' '+num+' (tous les decks ; '+r.lines+' ligne(s) réécrite(s) dans ce deck'+(r.commandant ? ' ; commandant : config/commandants.json' : '')+')');
      showPrints(current);
    }catch(err){ msg('Erreur : '+err.message); }
  }
});
document.getElementById('deck').addEventListener('change', e => location = e.target.value === '__jetons__'
  ? '/?mode=jetons' : '/?deck='+encodeURIComponent(e.target.value));
"""


TOKENS_OPTION = "__jetons__"


def _head(title, decks, deck):
    esc = html.escape
    return ("<!DOCTYPE html><html lang='fr'><head><meta charset='utf-8'>"
            f"<title>Impressions : {esc(title)}</title><style>{CSS}</style></head><body><header>"
            "<h1>Impressions</h1><select id='deck'>"
            + "".join(f"<option{' selected' if d == deck else ''}>{esc(d.stem)}</option>" for d in decks)
            + f"<option value='{TOKENS_OPTION}'{' selected' if deck is None else ''}>Jetons (tous les decks)</option>"
            "</select><span class='legend'>Origine : <b class='o-choisi'>choisi</b> <b class='o-force'>forcé</b> "
            "<b class='o-prefere'>préféré</b> <b class='o-algo'>algo</b> · clic : les autres impressions</span>"
            "<span id='msg'></span></header><main>")


def _foot(deck_stem, token):
    return ("</div><div id='panel'></div></main><script>"
            + JS.replace("__TOKEN__", token).replace("__DECK__", json.dumps(deck_stem)).replace("__STATES__", json.dumps(STATE_LABELS))
            + "</script></body></html>")


def build_html(deck, decks, cards, pindex, cfg, token, commander=None, side=frozenset(), tokens=(), tprints=None,
               commander_img=None):
    """Page d'un deck : commandant, deck par type (vo.SORT_ORDER), sideboard (side : noms en minuscules des
    cartes hors du deck), puis les jetons du deck [(clé, nom, set, num)], cliquables comme en mode Jetons.
    commander_img : URL de l'image du commandant (config/commandants.json), prioritaire sur Scryfall."""
    esc = html.escape
    out = [_head(deck.stem, decks, deck), "<div class='grid'>"]

    def section(e):
        name = e[1].lower()
        if commander and name == commander.lower():
            return 0, 0, "Commandant"
        if name in side:
            return 2, 0, "Sideboard"
        r = vo.type_rank(e[4])
        return 1, r, (vo.SORT_ORDER[r][1] if r < len(vo.SORT_ORDER) else "Autres")

    last = None
    for e in sorted(cards, key=lambda e: section(e)[:2]):
        q, name, set_code, num, card = e
        if section(e) != last:
            last = section(e)
            out.append(f"<h2 class='sec'>{last[2]}</h2>")
        key = card["name"].lower() if card else name.lower()
        o = origin(key, set_code, num, cfg)
        img = pindex.get(((set_code or "").lower(), num or ""), ("", "", ""))[2]
        if commander_img and last[0] == 0:
            img = commander_img
        pic = (f"<img class='img' loading='lazy' src='{esc(img)}'>" if img
               else f"<div class='img ph'>{esc(name)}</div>")
        attrs = (f"data-name='{esc(name, quote=True)}' data-set='{esc((set_code or '').lower())}' "
                 f"data-num='{esc(num or '')}'")
        if card is None or card.get("custom"):
            out.append(f"<div class='tile off' style='cursor:default' {attrs}>{pic}<div>{esc(name)}</div>"
                       f"<div class='lbl'>{'carte personnalisée' if card else 'introuvable'}</div></div>")
            continue
        out.append(f"<div class='tile' {attrs}>{pic}<div>{q} {esc(name)}</div>"
                   f"<div class='cap'>{esc((set_code or '').upper())} {esc(num or '')}</div>"
                   f"<span class='o o-{o}'>{ORIGINS[o]}</span></div>")
    if tokens:
        out.append("<h2 class='sec'>Jetons</h2>")
    forced = cfg.get("jetons", {})
    for key, name, s, n in tokens:
        o = "choisi" if key in forced else "algo"
        img = tprints[key].get("img", {}).get((s, n), "")
        out.append(f"<div class='tile' data-key='{esc(key)}' data-name='{esc(name, quote=True)}' "
                   f"data-set='{esc(s)}' data-num='{esc(n)}'><img class='img' loading='lazy' src='{esc(img)}'>"
                   f"<div>{esc(name)}</div><div class='cap'>{esc(s.upper())} {esc(n)}</div>"
                   f"<span class='o o-{o}'>{ORIGINS[o]}</span></div>")
    out.append(_foot(deck.stem, token))
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck", nargs="?", help="nom (ou début de nom) d'un deck de decklist/, ou chemin")
    ap.add_argument("--port", type=int, default=8765, help="port du serveur local (défaut 8765)")
    ap.add_argument("--refresh", action="store_true", help="retélécharge le bulk Scryfall")
    args = ap.parse_args()

    sb.download_bulk_file(force_refresh=args.refresh)
    decks = sb.deck_files()
    try:
        first = sb.find_deck(args.deck) if args.deck else (decks[0] if decks else None)
    except ValueError as e:
        sys.exit(str(e))
    if first is None:
        sys.exit("Aucun deck dans decklist/.")
    oracle, alias = sb.get_shared_index()
    pindex = sb.get_print_index()
    links, tprints = sb.get_token_index()
    serve(first, lambda n: lookup(oracle, alias, n), pindex, args.port, (oracle, links, tprints))


def serve(first, find, pindex, port, tok):
    """Serveur local (127.0.0.1) : page du deck, impressions d'une carte, et enregistrement des choix."""
    token = secrets.token_hex(16)
    lock = threading.Lock()

    oracle = tok[0]

    def deck_commander(deck):
        vo.ARGS = argparse.Namespace(vault=str(vo.ROOT / "vault"))   # lu par load_history
        return vo.deck_commander(deck.stem, None, vo.last_manabase_cmd(deck), oracle, find)[0]

    def deck_named(stem):
        return next((d for d in sb.deck_files() if d.stem == stem), None)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="text/html; charset=utf-8"):
            data = body if isinstance(body, bytes) else body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            u = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            oracle, links, tprints = tok
            if u.path == "/" and q.get("mode") == "jetons":
                return self._send(200, build_tokens_html(sb.deck_files(), all_tokens(oracle, find, links, tprints),
                                                         tprints, sc.load_config(), token))
            if u.path == "/api/token_prints" and self.headers.get("X-Token") == token:
                if q.get("key") not in tprints:
                    return self._send(404, "jeton inconnu", "text/plain")
                return self._send(200, json.dumps(token_prints(q["key"], tprints)), "application/json")
            deck = deck_named(q["deck"]) if "deck" in q else first
            if deck is None:
                return self._send(404, "deck introuvable", "text/plain")
            if u.path == "/img_commandant":     # image locale d'un commandant maison (config/commandants.json)
                p = sc.commander_image(deck.stem)
                if p is None or not p.is_file():
                    return self._send(404, f"image du commandant introuvable : {p}", "text/plain")
                return self._send(200, p.read_bytes(), mimetypes.guess_type(p.name)[0] or "application/octet-stream")
            if u.path == "/":
                cfg = sc.load_config()
                commander = deck_commander(deck)
                cards = deck_cards(deck, find)
                if commander and not any(e[1].lower() == commander.lower() for e in cards):
                    _q, n, st, num = vo.commander_entry(deck.stem, commander)   # hors de decklist/
                    cards.insert(0, (1, n, st, num, find(n)))
                main, side = vo.parse_deck(deck), vo.parse_deck(deck, side=True)
                side_only = {e[1].lower() for e in side} - {e[1].lower() for e in main}
                tokens = vo.deck_token_prints(main + side + [(1, commander, None, None)] * bool(commander), find,
                                              links, tprints, forced=cfg.get("jetons"))
                return self._send(200, build_html(deck, sb.deck_files(), cards, pindex, cfg,
                                                  token, commander, side_only, tokens, tprints,
                                                  f"/img_commandant?deck={quote(deck.stem)}"
                                                  if sc.commander_image(deck.stem) else None))
            if u.path == "/api/prints" and self.headers.get("X-Token") == token:
                card = find(q.get("card", ""))
                if card is None or not card.get("prints"):
                    return self._send(404, "carte introuvable", "text/plain")
                return self._send(200, json.dumps(card_prints(card, pindex, sc.load_config())),
                                  "application/json")
            self._send(404, "introuvable", "text/plain")

        def do_POST(self):
            if self.headers.get("X-Token") != token:
                return self._send(403, "refusé", "text/plain")
            try:
                n = int(self.headers.get("Content-Length", 0))
                data = json.loads(self.rfile.read(n).decode("utf-8"))
                if self.path == "/api/set":
                    code, state = str(data["set"]).strip().lower(), data["state"]
                    if not code.isalnum() or state not in sc.STATES:
                        raise ValueError("requête invalide")
                    with lock:
                        cfg = sc.load_config()
                        sc.set_state(cfg, code, state)
                        sc.save_config(cfg)
                    return self._send(200, "{}", "application/json")
                if self.path == "/api/token":
                    key, tprints = str(data["key"]), tok[2]
                    if key not in tprints:
                        raise ValueError("jeton inconnu")
                    code, num = (str(data["set"]).lower(), str(data["num"])) if "set" in data else (None, None)
                    if code and (code, num) not in tprints[key]["prints"]:
                        raise ValueError(f"{code.upper()} {num} n'est pas une impression de {tprints[key]['name']}")
                    with lock:
                        cfg = sc.load_config()
                        sc.set_token(cfg, key, code, num, tprints[key]["name"])
                        sc.save_config(cfg)
                    img = tprints[key]["img"].get((code, num), "") if code else ""
                    return self._send(200, json.dumps({"img": img}), "application/json")
                if self.path == "/api/print":
                    deck, card = deck_named(str(data["deck"])), find(str(data["card"]))
                    code, num = str(data["set"]).lower(), str(data["num"])
                    if deck is None or card is None:
                        raise ValueError("deck ou carte introuvable")
                    if not any(p["set"] == code and p["num"] == num for p in card["prints"]):
                        raise ValueError(f"{code.upper()} {num} n'est pas une impression de {card['name']}")
                    with lock:
                        cfg = sc.load_config()
                        sc.set_print(cfg, card["name"], code, num)
                        sc.save_config(cfg)
                        lines = rewrite_line(deck, card["name"].lower(), code, num, find)
                        cmdr = deck_commander(deck)
                        is_cmd = bool(cmdr) and (find(cmdr) or {}).get("name") == card["name"]
                        if is_cmd:
                            sc.set_commander(deck.stem, card["name"].replace(" // ", " / "), code, num)
                    img = pindex.get((code, num), ("", "", ""))[2]
                    return self._send(200, json.dumps({"lines": lines, "img": img, "commandant": is_cmd}),
                                      "application/json")
            except (ValueError, KeyError, TypeError) as e:
                return self._send(400, str(e), "text/plain")
            self._send(404, "introuvable", "text/plain")

    server = None
    for p in range(port, port + 20):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", p), Handler)
            break
        except OSError:
            continue
    if server is None:
        sys.exit("Aucun port libre trouvé (essaie --port).")
    url = f"http://127.0.0.1:{server.server_address[1]}/?deck={first.stem}"
    print(f"\nPage interactive : {url}\nLes choix sont enregistrés dans {sc.CONFIG_FILE} "
          f"et dans decklist/.\nCtrl+C pour arrêter.", flush=True)
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServeur arrêté.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
