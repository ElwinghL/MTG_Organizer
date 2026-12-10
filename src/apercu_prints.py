#!/usr/bin/env python3
"""
apercu_prints.py — génère une page HTML d'aperçus de TOUTES les impressions (par
collection / set) des cartes les plus courantes :

    terrains de base (Plains, Island, Swamp, Mountain, Forest, Wastes),
    les 10 bilands originaux (Tundra, Underground Sea, Badlands, Taiga, Savannah,
    Scrubland, Plateau, Bayou, Volcanic Island, Tropical Island),
    Sol Ring, Counterspell, et les N créatures les plus rééditées
    (calculées dans le bulk Scryfall : 2 par défaut).

Les vignettes viennent du CDN de Scryfall (chargées par ton navigateur quand tu
ouvres la page : il faut une connexion). Chaque impression est encadrée selon ce
que ferait homogeneise_sets.py :
    vert    = impression lisible (candidate normale)
    orange  = acceptable en second choix (cadre ancien, bordure blanche...)
    rouge   = évitée (foil seulement, numérique, borderless / scène, promo...)
Le bandeau du set indique son état : doré = favori, orange = déconseillé, rouge = banni.

Page INTERACTIVE : le script lance un petit serveur local (127.0.0.1) et ouvre la
page ; à côté de chaque set, les boutons ★ Favori / Neutre / ⚠ Déconseillé /
⛔ Banni enregistrent directement dans config/sets_config.json (Ctrl+C pour
arrêter). --statique écrit seulement le fichier HTML (boutons inactifs).

Utilisation :
    python3 apercu_prints.py
    python3 apercu_prints.py --creatures 3 --carte "Lightning Bolt" --carte "Rhystic Study"
    python3 apercu_prints.py --max-par-set 12 --avec-numerique --statique --ouvrir
    python3 apercu_prints.py --refresh

Sortie : rapports/apercu_prints.html
"""

import argparse
import gzip
import html
import json
import secrets
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import scryfall_bulk as sb
import homogeneise_sets as hs
import sets_config as sc

BASICS = ["Plains", "Island", "Swamp", "Mountain", "Forest", "Wastes"]
ORIGINAL_DUALS = ["Tundra", "Underground Sea", "Badlands", "Taiga", "Savannah",
                  "Scrubland", "Plateau", "Bayou", "Volcanic Island", "Tropical Island"]
DEFAULT_CARDS = BASICS + ORIGINAL_DUALS + ["Sol Ring", "Counterspell"]
KEEP = ("name", "set", "set_name", "set_type", "collector_number", "released_at",
        "frame", "border_color", "full_art", "textless", "frame_effects", "promo_types",
        "finishes", "digital", "type_line", "layout", "lang", "image_uris", "card_faces")


def slim(c):
    return {k: c[k] for k in KEEP if k in c}


def image_of(c):
    iu = c.get("image_uris")
    if not iu and c.get("card_faces"):
        iu = c["card_faces"][0].get("image_uris")
    return (iu or {}).get("small") or (iu or {}).get("normal")


def large_image_of(c):
    iu = c.get("image_uris")
    if not iu and c.get("card_faces"):
        iu = c["card_faces"][0].get("image_uris")
    return (iu or {}).get("normal") or (iu or {}).get("large")


def collect(wanted_lower, with_digital):
    """Une seule lecture du bulk : impressions des cartes demandées + comptage des
    créatures les plus rééditées."""
    prints = defaultdict(list)
    creature_prints = defaultdict(list)
    with gzip.open(sb.CACHE_FILE, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip().rstrip(",")
            if not line or line in ("[", "]"):
                continue
            try:
                c = json.loads(line)
            except json.JSONDecodeError:
                continue
            if c.get("lang", "en") != "en":
                continue
            if c.get("digital") and not with_digital:
                continue
            name = c.get("name", "")
            key = name.lower()
            if key in wanted_lower:
                prints[key].append(slim(c))
            elif (c.get("layout") in ("normal", "transform", "modal_dfc")
                  and "Creature" in (c.get("type_line") or "")
                  and "Token" not in (c.get("type_line") or "")):
                creature_prints[key].append(slim(c))
    return prints, creature_prints


def classify(c, name):
    """(classe CSS, libellé) d'une impression."""
    is_land = "Land" in (c.get("type_line") or "")
    if "Basic" in (c.get("type_line") or ""):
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
        if hs.is_rock_print_ok(c):
            return "ok", "lisible"
        return "bad", "à éviter"
    if hs.is_visually_coherent(c):
        return "ok", "lisible"
    return "mid", "second choix (cadre ancien / bordure / effet)"


CSS = """
body{font-family:system-ui,sans-serif;margin:0;background:#1d1f23;color:#e6e6e6}
nav{position:sticky;top:0;background:#111;padding:8px 16px;z-index:5;display:flex;
    flex-wrap:wrap;gap:6px 14px;border-bottom:1px solid #333}
nav a{color:#8ab4f8;text-decoration:none;font-size:14px}
h1{margin:16px;font-size:22px} h2{margin:24px 16px 4px;font-size:20px}
.legend{margin:0 16px 10px;font-size:13px;color:#aaa}
.legend span{display:inline-block;padding:1px 8px;border-radius:4px;margin-right:8px;
    border:2px solid}
.set{margin:8px 16px;padding:8px;background:#26292e;border-radius:8px}
.set h3{margin:0 0 6px;font-size:14px;font-weight:600}
.set h3 small{color:#999;font-weight:400}
.row{display:flex;flex-wrap:wrap;gap:8px}
.card{width:146px;font-size:11px;text-align:center}
.card img{width:146px;height:204px;border-radius:7px;border:3px solid #555;
    background:#333;display:block}
.card.ok img{border-color:#3fb950} .card.mid img{border-color:#e3a008}
.card.bad img{border-color:#f85149;opacity:.8}
.card .lbl{color:#aaa;margin-top:2px}
.fav{color:#ffd700}
.more{align-self:center;color:#999;font-size:13px}
.set h3{display:flex;flex-wrap:wrap;align-items:center;gap:6px}
.st{margin-left:auto;display:flex;gap:4px}
.st button{background:#333;color:#ddd;border:1px solid #555;border-radius:5px;padding:2px 8px;
    font-size:12px;cursor:pointer}
.st button:hover{background:#444}
.st button.act{color:#000;font-weight:700}
.st button[data-s=favori].act{background:#ffd700}
.st button[data-s=neutre].act{background:#ccc}
.st button[data-s=deconseille].act{background:#e3a008}
.st button[data-s=banni].act{background:#f85149}
.st.off button{opacity:.45;cursor:not-allowed}
.set.s-favori{box-shadow:inset 4px 0 #ffd700}
.set.s-deconseille{box-shadow:inset 4px 0 #e3a008}
.set.s-banni{box-shadow:inset 4px 0 #f85149;opacity:.7}
body.hide-banni .set.s-banni{display:none}
.tg{background:none;border:none;color:#8ab4f8;font-size:15px;cursor:pointer;padding:0 4px}
.set.closed .row{display:none}
.set.closed{padding-bottom:2px}
.bar{margin:6px 16px;font-size:13px;color:#aaa}
#msg{margin-left:12px;color:#8ab4f8}
"""


STATE_LABELS = (("favori", "★ Favori"), ("neutre", "Neutre"),
                ("deconseille", "⚠ Déconseillé"), ("banni", "⛔ Banni"))

JS = """
const TOKEN = "__TOKEN__", LIVE = __LIVE__;
function paint(code, state){
  document.querySelectorAll('.set[data-set="'+code+'"]').forEach(el=>{
    el.className = 'set s-'+state+(el.classList.contains('closed')?' closed':'');
    el.querySelectorAll('.st button').forEach(b=>b.classList.toggle('act', b.dataset.s===state));
  });
}
async function setState(code, state){
  if(!LIVE){ return; }
  const msg = document.getElementById('msg');
  try{
    const r = await fetch('/api/set',{method:'POST',headers:{'Content-Type':'application/json',
      'X-Token':TOKEN},body:JSON.stringify({set:code,state:state})});
    if(!r.ok) throw new Error(await r.text());
    paint(code,state); msg.textContent = code.toUpperCase()+' → '+state+' (enregistré)';
  }catch(e){ msg.textContent = 'Erreur : '+e.message; }
}
function fold(el, closed){
  el.classList.toggle('closed', closed);
  const t = el.querySelector('.tg'); if(t) t.textContent = closed ? '▸' : '▾';
}
document.addEventListener('click', e=>{
  const t = e.target.closest('.tg');
  if(t){ const el = t.closest('.set'); fold(el, !el.classList.contains('closed')); return; }
  const h = e.target.closest('.set h3');
  if(h && !e.target.closest('.st')){ const el = h.closest('.set'); fold(el, !el.classList.contains('closed')); return; }
  const b = e.target.closest('.st button'); if(!b) return;
  setState(b.closest('.set').dataset.set, b.dataset.s);
});
document.getElementById('hb').addEventListener('change', e=>
  document.body.classList.toggle('hide-banni', e.target.checked));
function stateOf(el){ return (el.className.match(/s-(\\w+)/)||[])[1]; }
function foldAll(closed){
  document.querySelectorAll('.set').forEach(el=>{ if(el.style.display!=='none') fold(el, closed); });
}
document.getElementById('fold').addEventListener('click', ()=>foldAll(true));
document.getElementById('unfold').addEventListener('click', ()=>foldAll(false));
function refresh(){
  const q = document.getElementById('flt').value.trim().toLowerCase();
  const mode = document.getElementById('srt').value;
  const fs = document.getElementById('fst').value;
  const cmp = {
    rel:(a,b)=>a.dataset.rel.localeCompare(b.dataset.rel)||a.dataset.name.localeCompare(b.dataset.name),
    relr:(a,b)=>b.dataset.rel.localeCompare(a.dataset.rel)||a.dataset.name.localeCompare(b.dataset.name),
    az:(a,b)=>a.dataset.name.localeCompare(b.dataset.name),
    za:(a,b)=>b.dataset.name.localeCompare(a.dataset.name),
    code:(a,b)=>a.dataset.set.localeCompare(b.dataset.set)}[mode];
  let shown = 0;
  document.querySelectorAll('.sec').forEach(sec=>{
    const sets = Array.from(sec.querySelectorAll('.set')).sort(cmp);
    sets.forEach(el=>{
      sec.appendChild(el);
      const ok = (!q || el.dataset.name.includes(q) || el.dataset.set.includes(q))
                 && (!fs || stateOf(el)===fs);
      el.style.display = ok ? '' : 'none';
      if(ok) shown++;
    });
  });
  document.getElementById('cnt').textContent = shown+' bloc(s) affiché(s)';
}
['flt','srt','fst'].forEach(id=>document.getElementById(id).addEventListener('input', refresh));
refresh();
"""


def build_html(sections, cfg, live=False, token=""):
    out = ["<!DOCTYPE html><html lang='fr'><head><meta charset='utf-8'>",
           "<title>Aperçu des impressions</title><style>", CSS, "</style></head><body>",
           "<nav>" + "".join(f"<a href='#c{i}'>{html.escape(n)}</a>"
                             for i, (n, _, _) in enumerate(sections)) + "</nav>",
           "<h1>Aperçu des impressions par collection</h1>",
           "<div class='legend'>"
           "<span style='border-color:#3fb950'>lisible</span>"
           "<span style='border-color:#e3a008'>second choix</span>"
           "<span style='border-color:#f85149'>à éviter</span>"
                      "Classement tel que l'applique homogeneise_sets.py.</div>",
           "<div class='bar'>" + (
               "Clique sur ★ / Neutre / ⚠ / ⛔ à côté d'un set pour l'enregistrer "
               "(config/sets_config.json). ★ = favori, ⚠ = déconseillé (dernier recours), "
               "⛔ = banni (dernier recours absolu, après les déconseillés)."
               if live else
               "Page statique : lance sans --statique pour pouvoir changer l'état des sets.")
           + " <label><input type='checkbox' id='hb'> masquer les sets bannis</label>"
           "<span id='msg'></span></div>",
           "<div class='bar'>Filtrer : <input id='flt' type='search' "
           "placeholder='nom ou code de set (ex : alpha, sos, commander)' size='38'> "
           "Trier : <select id='srt'>"
           "<option value='rel'>par date de sortie (anciens d'abord)</option>"
           "<option value='relr'>par date de sortie (récents d'abord)</option>"
           "<option value='az'>alphabétique (A → Z)</option>"
           "<option value='za'>alphabétique (Z → A)</option>"
           "<option value='code'>par code de set</option></select> "
           "État : <select id='fst'><option value=''>tous</option>"
           "<option value='favori'>favoris</option><option value='neutre'>neutres</option>"
           "<option value='deconseille'>déconseillés</option><option value='banni'>bannis</option>"
           "</select> <button id='fold'>Tout replier</button> "
           "<button id='unfold'>Tout déplier</button> <span id='cnt'></span></div>"]
    for i, (name, by_set, total) in enumerate(sections):
        out.append(f"<h2 id='c{i}'>{html.escape(name)} "
                   f"<small style='color:#999;font-size:13px'>({total} impressions, "
                   f"{len(by_set)} collections)</small></h2><div class='sec'>")
        for (code, set_name, set_type, year), cards, extra in by_set:
            st = sc.state_of(cfg, code)
            btns = "".join(f"<button data-s='{k}'{' class=act' if k == st else ''}>{lbl}</button>"
                           for k, lbl in STATE_LABELS)
            rel = cards[0].get("released_at") or ""
            out.append(f"<div class='set s-{st}' data-set='{code}' "
                       f"data-name='{html.escape(set_name.lower(), quote=True)}' data-rel='{rel}'>"
                       f"<h3><button class='tg' title='Replier / déplier ce set'>▾</button>"
                       f"{html.escape(set_name)} "
                       f"<small>({code.upper()} · {year} · {html.escape(set_type)})</small>"
                       f"<span class='st{'' if live else ' off'}'>{btns}</span>"
                       f"</h3><div class='row'>")
            for c in cards:
                cls, lbl = classify(c, name)
                img, big = image_of(c), large_image_of(c)
                tags = [lbl]
                if c.get("finishes") == ["foil"]:
                    pass
                if c.get("frame") != "2015":
                    tags.append(f"cadre {c.get('frame')}")
                if c.get("border_color") != "black":
                    tags.append(c.get("border_color", ""))
                if c.get("full_art"):
                    tags.append("full art")
                fe = c.get("frame_effects") or []
                if fe:
                    tags.append("/".join(fe))
                pt = c.get("promo_types") or []
                if pt:
                    tags.append("/".join(pt))
                alt = f"{name} {code.upper()} {c.get('collector_number')}"
                out.append(
                    f"<div class='card {cls}'><a href='{html.escape(big or '')}' target='_blank'>"
                    f"<img loading='lazy' src='{html.escape(img or '')}' alt='{html.escape(alt)}'></a>"
                    f"<div>{code.upper()} {html.escape(str(c.get('collector_number')))}</div>"
                    f"<div class='lbl'>{html.escape(', '.join(t for t in tags if t))}</div></div>")
            if extra:
                out.append(f"<div class='more'>+ {extra} autre(s) variante(s) dans ce set</div>")
            out.append("</div></div>")
        out.append("</div>")
    out.append("<script>" + JS.replace("__TOKEN__", token)
               .replace("__LIVE__", "true" if live else "false") + "</script>")
    out.append("</body></html>")
    return "\n".join(out)


def group_by_set(plist, max_per_set):
    sets = defaultdict(list)
    for c in plist:
        sets[(c["set"], c.get("set_name", c["set"]), c.get("set_type", ""),
              (c.get("released_at") or "")[:4])].append(c)
    res = []
    for k, cards in sorted(sets.items(), key=lambda kv: (kv[1][0].get("released_at") or "", kv[0][0])):
        def num_key(c):
            n = str(c.get("collector_number", ""))
            digits = "".join(ch for ch in n if ch.isdigit())
            return (int(digits) if digits else 0, n)
        cards.sort(key=num_key)
        # en premier : les variantes lisibles, pour que la limite ne les cache pas
        cards.sort(key=lambda c: {"ok": 0, "mid": 1, "bad": 2}[classify(c, c["name"])[0]])
        res.append((k, cards[:max_per_set], max(0, len(cards) - max_per_set)))
    return res


def main():
    ap = argparse.ArgumentParser(description="Page HTML d'aperçus des impressions par collection")
    ap.add_argument("--carte", action="append", default=[], metavar="NOM",
                    help="carte supplémentaire (répétable)")
    ap.add_argument("--creatures", type=int, default=2,
                    help="nombre de créatures les plus rééditées à inclure (défaut 2)")
    ap.add_argument("--max-par-set", type=int, default=6,
                    help="vignettes max par carte et par set (défaut 6)")
    ap.add_argument("--avec-numerique", action="store_true", help="inclut les impressions numériques")
    ap.add_argument("--sortie", help="fichier HTML de sortie (défaut rapports/apercu_prints.html)")
    ap.add_argument("--statique", action="store_true",
                    help="écrit seulement le fichier HTML (pas de serveur : boutons inactifs)")
    ap.add_argument("--port", type=int, default=8765, help="port du serveur local (défaut 8765)")
    ap.add_argument("--ouvrir", action="store_true",
                    help="(mode --statique) ouvre le fichier dans le navigateur")
    ap.add_argument("--refresh", action="store_true", help="retélécharge le bulk Scryfall")
    args = ap.parse_args()

    sb.download_bulk_file(force_refresh=args.refresh)
    names = DEFAULT_CARDS + args.carte
    wanted = {n.lower() for n in names}
    print("Lecture du bulk Scryfall...", flush=True)
    prints, creature_prints = collect(wanted, args.avec_numerique)

    top = Counter({k: len(v) for k, v in creature_prints.items() if k not in wanted})
    top_names = [k for k, _ in top.most_common(args.creatures)]
    sections = []
    for n in names:
        pl = prints.get(n.lower(), [])
        if not pl:
            print(f"  (aucune impression trouvée pour {n})")
            continue
        sections.append((pl[0]["name"], group_by_set(pl, args.max_par_set), len(pl)))
    for k in top_names:
        pl = creature_prints[k]
        print(f"  Créature la plus rééditée : {pl[0]['name']} ({len(pl)} impressions)")
        sections.append((pl[0]["name"], group_by_set(pl, args.max_par_set), len(pl)))

    out_path = Path(args.sortie) if args.sortie else sb.reports_dir() / "apercu_prints.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if args.statique:
        out_path.write_text(build_html(sections, sc.load_config()), encoding="utf-8")
        print(f"Page générée : {out_path}")
        if args.ouvrir:
            webbrowser.open(out_path.resolve().as_uri())
        return
    serve(sections, args.port, out_path)


def serve(sections, port, out_path):
    """Serveur local (127.0.0.1) : sert la page et enregistre les changements d'état
    des sets dans config/sets_config.json. Ctrl+C pour arrêter."""
    token = secrets.token_hex(16)
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="text/html; charset=utf-8"):
            data = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path.split("?")[0] != "/":
                return self._send(404, "introuvable", "text/plain")
            page = build_html(sections, sc.load_config(), live=True, token=token)
            try:
                out_path.write_text(build_html(sections, sc.load_config()), encoding="utf-8")
            except OSError:
                pass
            self._send(200, page)

        def do_POST(self):
            if self.path != "/api/set" or self.headers.get("X-Token") != token:
                return self._send(403, "refusé", "text/plain")
            try:
                n = int(self.headers.get("Content-Length", 0))
                data = json.loads(self.rfile.read(n).decode("utf-8"))
                code, state = str(data["set"]).strip().lower(), data["state"]
                if not code.isalnum() or state not in sc.STATES:
                    raise ValueError("requête invalide")
                with lock:
                    cfg = sc.load_config()
                    sc.set_state(cfg, code, state)
                    sc.save_config(cfg)
            except (ValueError, KeyError, TypeError) as e:
                return self._send(400, str(e), "text/plain")
            self._send(200, "ok", "text/plain")

    server = None
    for p in range(port, port + 20):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", p), Handler)
            break
        except OSError:
            continue
    if server is None:
        print("Aucun port libre trouvé (essaie --port).")
        sys.exit(1)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"\nPage interactive : {url}\n"
          f"Les boutons ★ / Neutre / ⚠ / ⛔ enregistrent dans {sc.CONFIG_FILE}.\n"
          f"Ctrl+C pour arrêter.", flush=True)
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServeur arrêté.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
