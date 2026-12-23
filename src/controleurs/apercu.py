"""
apercu — page locale qui montre les impressions des cartes d'un deck de decklist/.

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
import json
import mimetypes
import secrets
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

import apercu_prints as ap
import esthetique as es
import homogeneise_sets as hs
import sets_config as sc
import vault_obsidian as vo
from controleurs import config, donnees
from controleurs import vault as cv
from scryfall_bulk import LINE_RE
from vault_obsidian import lookup

WEB = Path(__file__).resolve().parent.parent / "vues" / "web" / "apercu"
# liste fermée : le serveur ne sert aucun autre fichier (pas de chemin construit à partir de l'URL)
STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/apercu.css": ("apercu.css", "text/css; charset=utf-8"),
    "/apercu.js": ("apercu.js", "text/javascript; charset=utf-8"),
}
ORIGINS = {"choisi": "choisi", "force": "forcé", "prefere": "préféré", "algo": "algo", "aucune": "sans impression"}
STATE_LABELS = (("favori", "★ Favori"), ("neutre", "Neutre"), ("deconseille", "⚠ Déconseillé"), ("banni", "⛔ Banni"))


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
    """Réécrit dans la decklist chaque ligne de la carte (même nom Scryfall) avec (SET) num, en gardant les
    marques de fin de ligne (*F*, *E*). Renvoie le nombre de lignes changées."""
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    lines, n = text.splitlines(), 0
    for i, line in enumerate(lines):
        m = LINE_RE.match(line)
        c = find(m["name"]) if m else None
        if c and c["name"].lower() == key:
            # sans cela une ligne foil devenait non foil sans le dire ; +1 : la parenthèse fermante du set
            fin = m.end("num") if m["num"] else m.end("set") + 1 if m["set"] else m.end("name")
            lines[i] = f"{m['qty']} {m['name'].strip()} ({set_code.upper()}) {num}{line[fin:].rstrip()}"
            n += 1
    if n:
        donnees.ecrire_texte(p, "\n".join(lines) + ("\n" if text.endswith("\n") else ""))
    return n


def all_tokens(oracle, find, links, prints, regles):
    """{jeton: {"name", "decks": {deck: (set, num) choisi par l'algo}}} sur toutes les decklists
    (deck, sideboard et commandant), sans tenir compte des jetons forcés ; regles : réglages esthétiques."""
    out = {}
    for f in donnees.deck_files():
        names, _ = cv.deck_commander(f.stem, None, cv.last_manabase_cmd(f), oracle, find)
        entries = cv.parse_deck(f) + cv.parse_deck(f, side=True) + [(1, n, None, None) for n in names]
        for key, name, s, n in vo.deck_token_prints(entries, find, links, prints, regles=regles):
            out.setdefault(key, {"name": name, "decks": {}})["decks"][f.stem] = (s, n)
    return out


def parser():
    """Options de l'entrée « apercu » (leur aide est aussi celle du menu du lanceur)."""
    ap = argparse.ArgumentParser(
        prog="lanceur.py apercu", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("deck", nargs="?", help="nom (ou début de nom) d'un deck de decklist/, ou chemin")
    ap.add_argument("--port", type=int, default=8765, metavar="N", help="Port du serveur local (défaut 8765)")
    ap.add_argument("--refresh", action="store_true", help="Retélécharge les données Scryfall et MTGJSON")
    return ap


def main(argv=None):
    args = parser().parse_args(argv)

    donnees.download_bulk_file(force_refresh=args.refresh)
    decks = donnees.deck_files()
    try:
        first = donnees.find_deck(args.deck) if args.deck else (decks[0] if decks else None)
    except ValueError as e:
        sys.exit(str(e))
    if first is None:
        sys.exit("Aucun deck dans decklist/.")
    hs.apply_config(config.load_config())  # sets et impressions choisis : homogeneise_sets ne la lit plus
    oracle, alias = donnees.get_shared_index()
    pindex = donnees.get_print_index()
    links, tprints = donnees.get_token_index()
    serve(first, lambda n: lookup(oracle, alias, n), pindex, args.port, (oracle, links, tprints))


def make_server(first, find, pindex, port, tok):
    """Serveur local (127.0.0.1) : page du deck, impressions d'une carte, et enregistrement des choix.
    Essaie port, port+1... ; renvoie le serveur, pas encore lancé."""
    token = secrets.token_hex(16)
    lock = threading.Lock()

    oracle = tok[0]
    valeurs = []  # valeurs connues des critères esthétiques : calculées au premier affichage de l'écran

    def valeurs_connues():
        if not valeurs:
            valeurs.append(es.valeurs_connues(oracle))
        return valeurs[0]

    def deck_commanders(deck):
        return cv.deck_commander(deck.stem, None, cv.last_manabase_cmd(deck), oracle, find)[0]

    def deck_named(stem):
        return next((d for d in donnees.deck_files() if d.stem == stem), None)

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

        def _hote_ok(self):
            # DNS rebinding : un site dont le nom pointe soudain vers 127.0.0.1 passe pour la même origine et
            # lirait le jeton ; son nom reste dans Host. Comparaison exacte, Host absent refusé.
            p = self.server.server_address[1]
            return self.headers.get("Host") in (f"127.0.0.1:{p}", f"localhost:{p}")

        def do_GET(self):
            if not self._hote_ok():
                return self._send(403, "hôte refusé", "text/plain")
            try:
                return self._get()
            except (OSError, SystemExit) as e:  # SystemExit : config invalide (message : fichier et cause)
                return self._send(500, str(e), "text/plain")

        def do_POST(self):
            if not self._hote_ok():
                return self._send(403, "hôte refusé", "text/plain")
            try:
                return self._post()
            except (OSError, SystemExit) as e:
                return self._send(500, str(e), "text/plain")

        def _get(self):
            u = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            oracle, links, tprints = tok
            if u.path in STATIC:
                fichier, ctype = STATIC[u.path]
                return self._send(200, (WEB / fichier).read_bytes(), ctype)
            if u.path == "/api/session":
                # le jeton n'est lisible que par la page elle-même : une autre origine ne peut pas lire la réponse
                return self._json(
                    {
                        "token": token,
                        "premier": first.stem,
                        "decks": [d.stem for d in donnees.deck_files()],
                        "etats": STATE_LABELS,
                        "origines": ORIGINS,
                    }
                )
            if u.path.startswith("/api/") and self.headers.get("X-Token") != token:
                return self._send(403, "refusé", "text/plain")
            if u.path == "/api/esthetique":
                return self._json(ap.page_esthetique(config.load_config(), valeurs_connues()))
            if u.path == "/api/jetons":
                cfg = config.load_config()
                regles = es.Regles(cfg["esthetique"])
                return self._json(ap.tokens_page(all_tokens(oracle, find, links, tprints, regles), tprints, cfg))
            if u.path == "/api/token_prints":
                if q.get("key") not in tprints:
                    return self._send(404, "jeton inconnu", "text/plain")
                return self._json(ap.token_prints(q["key"], tprints))
            deck = deck_named(q["deck"]) if "deck" in q else first
            if deck is None:
                return self._send(404, "deck introuvable", "text/plain")
            if u.path == "/img_commandant":  # image locale d'un commandant maison (config/commandants.json)
                p = config.commander_image(deck.stem, q.get("carte", ""))
                if p is None or not p.is_file():
                    return self._send(404, f"image du commandant introuvable : {p}", "text/plain")
                return self._send(200, p.read_bytes(), mimetypes.guess_type(p.name)[0] or "application/octet-stream")
            if u.path == "/api/deck":
                names = deck_commanders(deck)
                cards = deck_cards(deck, find)
                table = config.load_commanders()
                for c in reversed(names):
                    if not any(e[1].lower() == c.lower() for e in cards):
                        _q, n, st, num = vo.commander_entry(deck.stem, c, table)  # hors de decklist/
                        cards.insert(0, (1, n, st, num, find(n)))
                main, side = cv.parse_deck(deck), cv.parse_deck(deck, side=True)
                side_only = {e[1].lower() for e in side} - {e[1].lower() for e in main}
                imgs = {
                    n.lower(): f"/img_commandant?deck={quote(deck.stem)}&carte={quote(n)}"
                    for n in names
                    if config.commander_image(deck.stem, n)
                }
                # config relue à chaque requête (set ou impression changés depuis la page ou le menu) ; sous le
                # verrou : apply_config vide puis remplit hs.FORCED_PRINTS, qu'une requête parallèle lirait vide
                with lock:
                    cfg = config.load_config()
                    hs.apply_config(cfg)
                    tokens = vo.deck_token_prints(
                        main + side + [(1, n, None, None) for n in names],
                        find,
                        links,
                        tprints,
                        forced=cfg.get("jetons"),
                        regles=es.Regles(cfg["esthetique"]),
                    )
                    page = ap.deck_page(deck, cards, pindex, cfg, names, side_only, tokens, tprints, imgs)
                return self._json(page)
            if u.path == "/api/prints":
                card = find(q.get("card", ""))
                if card is None or not card.get("prints"):
                    return self._send(404, "carte introuvable", "text/plain")
                with lock:  # même raison que /api/deck : classify lit les réglages de hs
                    cfg = config.load_config()
                    hs.apply_config(cfg)
                    sets = ap.card_prints(card, pindex, cfg)
                return self._json(sets)
            return self._send(404, "introuvable", "text/plain")

        def _post(self):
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
                if self.path == "/api/esthetique":
                    niveau = data["niveau"]
                    with lock:
                        cfg = config.load_config()
                        cfg["esthetique"] = es.regler(
                            cfg["esthetique"], str(data["famille"]), str(data["critere"]), str(data["valeur"]), niveau
                        )
                        config.save_config(cfg)
                    return self._json(cfg["esthetique"])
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
                        # deck d'abord : s'il ne peut pas être écrit, la préférence n'est pas enregistrée non plus
                        cfg = config.load_config()
                        lines = rewrite_line(deck, card["name"].lower(), code, num, find)
                        sc.set_print(cfg, card["name"], code, num)
                        config.save_config(cfg)
                        names = deck_commanders(deck)
                        is_cmd = any((find(n) or {}).get("name") == card["name"] for n in names)
                        if is_cmd:  # le partenaire garde son impression notée
                            table = config.load_commanders()
                            config.set_commander(
                                deck.stem,
                                [
                                    (card["name"].replace(" // ", " / "), code, num)
                                    if (find(n) or {}).get("name") == card["name"]
                                    else vo.commander_entry(deck.stem, n, table)[1:]
                                    for n in names
                                ],
                            )
                    img = pindex.get((code, num), ("", "", ""))[2]
                    return self._send(
                        200, json.dumps({"lines": lines, "img": img, "commandant": is_cmd}), "application/json"
                    )
            except (ValueError, KeyError, TypeError) as e:
                return self._send(400, str(e), "text/plain")
            return self._send(404, "introuvable", "text/plain")

    for p in range(port, port + 20):
        try:
            return ThreadingHTTPServer(("127.0.0.1", p), Handler)
        except OSError:
            continue
    sys.exit("Aucun port libre trouvé (essaie --port).")


def serve(first, find, pindex, port, tok):
    """Lance le serveur de make_server, ouvre la page et tourne jusqu'à Ctrl+C."""
    server = make_server(first, find, pindex, port, tok)
    url = f"http://127.0.0.1:{server.server_address[1]}/?deck={first.stem}"
    print(
        f"\nPage interactive : {url}\nLes choix sont enregistrés dans {config.CONFIG_FILE} "
        f"et dans decklist/.\nCtrl+C pour arrêter.",
        flush=True,
    )
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServeur arrêté.")
    finally:
        server.server_close()
