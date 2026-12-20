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
viennent du CDN de Scryfall (il faut une connexion). La page est faite de fichiers statiques
(src/vues/web/apercu/) ; le serveur ne fournit que des données JSON, que la page affiche.

Utilisation :
    lanceur.py apercu                 premier deck de decklist/ (un menu permet d'en changer)
    lanceur.py apercu Kenrith         nom (ou début de nom) d'un deck, ou chemin
    lanceur.py apercu --port 8800 --refresh
"""

import argparse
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

from controleurs import donnees as sb  # noqa: E402
from scryfall_bulk import LINE_RE  # noqa: E402
import homogeneise_sets as hs  # noqa: E402
import sets_config as sc  # noqa: E402
from controleurs import config  # noqa: E402
import vault_obsidian as vo  # noqa: E402
from vault_obsidian import lookup  # noqa: E402

WEB = Path(__file__).resolve().parent / "vues" / "web" / "apercu"
# liste fermée : le serveur ne sert aucun autre fichier (pas de chemin construit à partir de l'URL)
STATIC = {"/": ("index.html", "text/html; charset=utf-8"), "/apercu.css": ("apercu.css", "text/css; charset=utf-8"),
          "/apercu.js": ("apercu.js", "text/javascript; charset=utf-8")}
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
        m = LINE_RE.match(line)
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
        m = LINE_RE.match(line)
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


def tokens_page(tokens, prints, cfg):
    """Mode Jetons, en données : un jeton par tuile, impression forcée (config) ou la plus choisie par l'algo."""
    forced = cfg.get("jetons", {})
    out = []
    for key, tk in sorted(tokens.items(), key=lambda kv: kv[1]["name"]):
        picks = Counter(tk["decks"].values())
        if key in forced:
            (s, n), o, variantes = forced[key][:2], "choisi", 0
        else:
            (s, n), o, variantes = picks.most_common(1)[0][0], "algo", len(picks)
        out.append({"key": key, "name": tk["name"], "set": s, "num": n, "img": prints[key].get("img", {}).get((s, n), ""),
                    "origine": o, "decks": sorted(tk["decks"]), "variantes": variantes if variantes > 1 else 0})
    return out


def token_prints(key, prints):
    """Impressions d'un jeton groupées par set (même forme que card_prints, sans état de set)."""
    sets = {}
    for s, n in prints[key]["prints"]:
        sets.setdefault(s, {"code": s, "name": s.upper(), "rel": "", "state": None, "prints": []})["prints"].append(
            {"num": n, "img": prints[key].get("img", {}).get((s, n), ""), "cls": "ok", "lbl": ""})
    return sorted(sets.values(), key=lambda x: x["code"])


def deck_page(deck, cards, pindex, cfg, commander=None, side=frozenset(), tokens=(), tprints=None,
              commander_img=None):
    """Page d'un deck, en données : sections commandant, types (vo.SORT_ORDER), sideboard (side : noms en minuscules
    des cartes hors du deck), puis les jetons du deck [(clé, nom, set, num)].
    commander_img : URL de l'image du commandant (config/commandants.json), prioritaire sur Scryfall."""
    def section(e):
        name = e[1].lower()
        if commander and name == commander.lower():
            return 0, 0, "Commandant"
        if name in side:
            return 2, 0, "Sideboard"
        r = vo.type_rank(e[4])
        return 1, r, (vo.SORT_ORDER[r][1] if r < len(vo.SORT_ORDER) else "Autres")

    sections = []
    for e in sorted(cards, key=lambda e: section(e)[:2]):
        q, name, set_code, num, card = e
        sec = section(e)
        if not sections or sections[-1]["titre"] != sec[2]:
            sections.append({"titre": sec[2], "cartes": []})
        key = card["name"].lower() if card else name.lower()
        img = pindex.get(((set_code or "").lower(), num or ""), ("", "", ""))[2]
        if commander_img and sec[0] == 0:
            img = commander_img
        # carte maison ou absente de l'index : affichée, sans autres impressions à proposer
        hors = None if card is not None and not card.get("custom") else ("carte personnalisée" if card else "introuvable")
        sections[-1]["cartes"].append({"qty": q, "name": name, "set": (set_code or "").lower(), "num": num or "",
                                       "img": img, "origine": origin(key, set_code, num, cfg), "hors": hors})
    forced = cfg.get("jetons", {})
    jetons = [{"key": key, "name": name, "set": s, "num": n, "img": tprints[key].get("img", {}).get((s, n), ""),
               "origine": "choisi" if key in forced else "algo"} for key, name, s, n in tokens]
    return {"deck": deck.stem, "sections": sections, "jetons": jetons}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck", nargs="?", help="nom (ou début de nom) d'un deck de decklist/, ou chemin")
    ap.add_argument("--port", type=int, default=8765, help="port du serveur local (défaut 8765)")
    ap.add_argument("--refresh", action="store_true", help="retélécharge le bulk Scryfall")
    args = ap.parse_args(argv)

    sb.download_bulk_file(force_refresh=args.refresh)
    decks = sb.deck_files()
    try:
        first = sb.find_deck(args.deck) if args.deck else (decks[0] if decks else None)
    except ValueError as e:
        sys.exit(str(e))
    if first is None:
        sys.exit("Aucun deck dans decklist/.")
    hs.apply_config(config.load_config())        # sets et impressions choisis : homogeneise_sets ne la lit plus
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

        def _json(self, data):
            return self._send(200, json.dumps(data), "application/json")

        def do_GET(self):
            u = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            oracle, links, tprints = tok
            if u.path in STATIC:
                fichier, ctype = STATIC[u.path]
                return self._send(200, (WEB / fichier).read_bytes(), ctype)
            if u.path == "/api/session":
                # le jeton n'est lisible que par la page elle-même : une autre origine ne peut pas lire la réponse
                return self._json({"token": token, "premier": first.stem, "decks": [d.stem for d in sb.deck_files()],
                                   "etats": STATE_LABELS, "origines": ORIGINS})
            if u.path.startswith("/api/") and self.headers.get("X-Token") != token:
                return self._send(403, "refusé", "text/plain")
            if u.path == "/api/jetons":
                return self._json(tokens_page(all_tokens(oracle, find, links, tprints), tprints, config.load_config()))
            if u.path == "/api/token_prints":
                if q.get("key") not in tprints:
                    return self._send(404, "jeton inconnu", "text/plain")
                return self._json(token_prints(q["key"], tprints))
            deck = deck_named(q["deck"]) if "deck" in q else first
            if deck is None:
                return self._send(404, "deck introuvable", "text/plain")
            if u.path == "/img_commandant":     # image locale d'un commandant maison (config/commandants.json)
                p = config.commander_image(deck.stem)
                if p is None or not p.is_file():
                    return self._send(404, f"image du commandant introuvable : {p}", "text/plain")
                return self._send(200, p.read_bytes(), mimetypes.guess_type(p.name)[0] or "application/octet-stream")
            if u.path == "/api/deck":
                commander = deck_commander(deck)
                cards = deck_cards(deck, find)
                if commander and not any(e[1].lower() == commander.lower() for e in cards):
                    _q, n, st, num = vo.commander_entry(deck.stem, commander)   # hors de decklist/
                    cards.insert(0, (1, n, st, num, find(n)))
                main, side = vo.parse_deck(deck), vo.parse_deck(deck, side=True)
                side_only = {e[1].lower() for e in side} - {e[1].lower() for e in main}
                img = f"/img_commandant?deck={quote(deck.stem)}" if config.commander_image(deck.stem) else None
                # config relue à chaque requête (set ou impression changés depuis la page ou le menu) ; sous le
                # verrou : apply_config vide puis remplit hs.FORCED_PRINTS, qu'une requête parallèle lirait vide
                with lock:
                    cfg = config.load_config()
                    hs.apply_config(cfg)
                    tokens = vo.deck_token_prints(main + side + [(1, commander, None, None)] * bool(commander), find,
                                                  links, tprints, forced=cfg.get("jetons"))
                    page = deck_page(deck, cards, pindex, cfg, commander, side_only, tokens, tprints, img)
                return self._json(page)
            if u.path == "/api/prints":
                card = find(q.get("card", ""))
                if card is None or not card.get("prints"):
                    return self._send(404, "carte introuvable", "text/plain")
                with lock:                      # même raison que /api/deck : classify lit les réglages de hs
                    cfg = config.load_config()
                    hs.apply_config(cfg)
                    sets = card_prints(card, pindex, cfg)
                return self._json(sets)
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
                        cfg = config.load_config()
                        sc.set_state(cfg, code, state)
                        config.save_config(cfg)
                    return self._send(200, "{}", "application/json")
                if self.path == "/api/token":
                    key, tprints = str(data["key"]), tok[2]
                    if key not in tprints:
                        raise ValueError("jeton inconnu")
                    code, num = (str(data["set"]).lower(), str(data["num"])) if "set" in data else (None, None)
                    if code and (code, num) not in tprints[key]["prints"]:
                        raise ValueError(f"{code.upper()} {num} n'est pas une impression de {tprints[key]['name']}")
                    with lock:
                        cfg = config.load_config()
                        sc.set_token(cfg, key, code, num, tprints[key]["name"])
                        config.save_config(cfg)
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
                        cfg = config.load_config()
                        sc.set_print(cfg, card["name"], code, num)
                        config.save_config(cfg)
                        lines = rewrite_line(deck, card["name"].lower(), code, num, find)
                        cmdr = deck_commander(deck)
                        is_cmd = bool(cmdr) and (find(cmdr) or {}).get("name") == card["name"]
                        if is_cmd:
                            config.set_commander(deck.stem, card["name"].replace(" // ", " / "), code, num)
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
    print(f"\nPage interactive : {url}\nLes choix sont enregistrés dans {config.CONFIG_FILE} "
          f"et dans decklist/.\nCtrl+C pour arrêter.", flush=True)
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServeur arrêté.")
    finally:
        server.server_close()

