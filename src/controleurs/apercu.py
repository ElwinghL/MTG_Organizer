"""apercu — page locale qui montre les impressions des cartes d'un deck de decklist/.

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
import mimetypes
import sys
import threading
from collections.abc import Callable
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import quote

import apercu_prints as ap
import esthetique as es
import sets_config as sc
import vault_obsidian as vo
from controleurs import config, donnees, serveur
from controleurs import vault as cv
from scryfall_bulk import LINE_RE
from vault_obsidian import lookup

# carte de l'index partagé ; find(nom) : la carte, ou None si le nom est inconnu
type Carte = dict[str, Any]
type Find = Callable[[str], Carte | None]
# (set, numéro) -> (nom du set, date, petite image, illustrations) : scryfall_bulk.build_prints
type IndexImpressions = dict[tuple[str, str], tuple[Any, ...]]

WEB = Path(__file__).resolve().parent.parent / "vues" / "web" / "apercu"
# liste fermée : le serveur ne sert aucun autre fichier (pas de chemin construit à partir de l'URL)
STATIC = {"/": WEB / "index.html", "/apercu.css": WEB / "apercu.css", "/apercu.js": WEB / "apercu.js"}
ORIGINS = {"choisi": "choisi", "force": "forcé", "prefere": "préféré", "algo": "algo", "aucune": "sans impression"}
STATE_LABELS = (("favori", "★ Favori"), ("neutre", "Neutre"), ("deconseille", "⚠ Déconseillé"), ("banni", "⛔ Banni"))


def deck_cards(path: Path | str, find: Find) -> list[tuple[int, str, str | None, str | None, Carte | None]]:
    """[(qté, nom, set, num, carte)] du deck puis du sideboard, sans doublon de nom."""
    seen: set[str] = set()
    out: list[tuple[int, str, str | None, str | None, Carte | None]] = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = LINE_RE.match(line)
        if m and m["name"].strip().lower() not in seen:
            seen.add(m["name"].strip().lower())
            out.append((int(m["qty"]), m["name"].strip(), m["set"], m["num"], find(m["name"])))
    return out


def rewrite_line(path: Path | str, key: str, set_code: str, num: str, find: Find) -> int:
    """Réécrit dans la decklist chaque ligne de la carte (même nom Scryfall) avec (SET) num, en gardant les
    marques de fin de ligne (*F*, *E*). Renvoie le nombre de lignes changées."""
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    lines, n = text.splitlines(), 0
    for i, line in enumerate(lines):
        m = LINE_RE.match(line)
        c = find(m["name"]) if m else None
        if m and c and c["name"].lower() == key:  # m : c n'existe que pour une ligne lue
            # sans cela une ligne foil devenait non foil sans le dire ; +1 : la parenthèse fermante du set
            fin = m.end("num") if m["num"] else m.end("set") + 1 if m["set"] else m.end("name")
            lines[i] = f"{m['qty']} {m['name'].strip()} ({set_code.upper()}) {num}{line[fin:].rstrip()}"
            n += 1
    if n:
        donnees.ecrire_texte(p, "\n".join(lines) + ("\n" if text.endswith("\n") else ""))
    return n


def all_tokens(
    oracle: dict[str, Carte],
    find: Find,
    links: dict[tuple[str, str], Any],
    prints: dict[str, dict[str, Any]],
    regles: es.Regles,
) -> dict[str, dict[str, Any]]:
    """{jeton: {"name", "decks": {deck: (set, num) choisi par l'algo}}} sur toutes les decklists
    (deck, sideboard et commandant), sans tenir compte des jetons forcés ; regles : réglages esthétiques."""
    out: dict[str, dict[str, Any]] = {}
    for f in donnees.deck_files():
        names, _ = cv.deck_commander(f.stem, None, cv.last_manabase_cmd(f), oracle, find)
        entries = cv.parse_deck(f) + cv.parse_deck(f, side=True) + [(1, n, None, None) for n in names]
        for key, name, s, n in vo.deck_token_prints(entries, find, links, prints, regles=regles):
            out.setdefault(key, {"name": name, "decks": {}})["decks"][f.stem] = (s, n)
    return out


def parser() -> argparse.ArgumentParser:
    """Options de l'entrée « apercu » (leur aide est aussi celle du menu du lanceur)."""
    ap = argparse.ArgumentParser(
        prog="lanceur.py apercu", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("deck", nargs="?", help="nom (ou début de nom) d'un deck de decklist/, ou chemin")
    ap.add_argument("--port", type=int, default=8765, metavar="N", help="Port du serveur local (défaut 8765)")
    ap.add_argument("--refresh", action="store_true", help="Retélécharge les données Scryfall et MTGJSON")
    return ap


def main(argv: list[str] | None = None) -> None:
    """Entrée apercu : charge les index puis sert la page locale, ouverte sur le deck demandé (sinon le premier)."""
    args = parser().parse_args(argv)

    donnees.download_bulk_file(force_refresh=args.refresh)
    decks = donnees.deck_files()
    try:
        first = donnees.find_deck(args.deck) if args.deck else (decks[0] if decks else None)
    except ValueError as e:
        sys.exit(str(e))
    if first is None:
        sys.exit("Aucun deck dans decklist/.")
    oracle, alias = donnees.get_shared_index()
    pindex = donnees.get_print_index()
    links, tprints = donnees.get_token_index()
    serve(first, lambda n: lookup(oracle, alias, n), pindex, args.port, (oracle, links, tprints))


def make_server(
    first: Path,
    find: Find,
    pindex: IndexImpressions,
    port: int,
    tok: tuple[dict[str, Carte], dict[tuple[str, str], Any], dict[str, dict[str, Any]]],
) -> ThreadingHTTPServer:
    """Serveur local (controleurs/serveur.py) : page du deck, impressions d'une carte, et enregistrement des choix.
    Essaie port, port+1... ; renvoie le serveur, pas encore lancé."""
    lock = threading.Lock()

    oracle, links, tprints = tok
    valeurs: list[
        dict[str, list[Any]]
    ] = []  # valeurs connues des critères esthétiques : calculées au premier affichage de l'écran

    def valeurs_connues() -> dict[str, list[Any]]:
        if not valeurs:
            valeurs.append(es.valeurs_connues(oracle))
        return valeurs[0]

    def deck_commanders(deck: Path) -> list[str]:
        return cv.deck_commander(deck.stem, None, cv.last_manabase_cmd(deck), oracle, find)[0]

    def deck_named(stem: str) -> Path | None:
        return next((d for d in donnees.deck_files() if d.stem == stem), None)

    def session() -> dict[str, Any]:
        return {
            "premier": first.stem,
            "decks": [d.stem for d in donnees.deck_files()],
            "etats": STATE_LABELS,
            "origines": ORIGINS,
        }

    def get(chemin: str, q: dict[str, str]) -> object:
        if chemin == "/api/esthetique":
            return ap.page_esthetique(config.load_config(), valeurs_connues())
        if chemin == "/api/jetons":
            cfg = config.load_config()
            regles = es.Regles(cfg["esthetique"])
            return ap.tokens_page(all_tokens(oracle, find, links, tprints, regles), tprints, cfg)
        if chemin == "/api/token_prints":
            if q.get("key") not in tprints:
                return 404, "jeton inconnu"
            return ap.token_prints(q["key"], tprints)
        deck = deck_named(q["deck"]) if "deck" in q else first
        if deck is None:
            return 404, "deck introuvable"
        if chemin == "/img_commandant":  # image locale d'un commandant maison (config/commandants.json)
            p = config.commander_image(deck.stem, q.get("carte", ""))
            if p is None or not p.is_file():
                return 404, f"image du commandant introuvable : {p}"
            return 200, p.read_bytes(), mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        if chemin == "/api/deck":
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
            # config relue à chaque requête (set ou impression changés depuis la page ou le menu) ; sans verrou :
            # aucun réglage partagé entre requêtes, et save_config remplace le fichier d'un coup (os.replace)
            cfg = config.load_config()
            tokens = vo.deck_token_prints(
                main + side + [(1, n, None, None) for n in names],
                find,
                links,
                tprints,
                forced=cfg.get("jetons"),
                regles=es.Regles(cfg["esthetique"]),
            )
            return ap.deck_page(deck, cards, pindex, cfg, names, side_only, tokens, tprints, imgs)
        if chemin == "/api/prints":
            card = find(q.get("card", ""))
            if card is None or not card.get("prints"):
                return 404, "carte introuvable"
            return ap.card_prints(card, pindex, config.load_config())  # même raison que /api/deck
        return None

    def post(chemin: str, data: dict[str, Any]) -> object:
        if chemin == "/api/set":
            code, state = str(data["set"]).strip().lower(), data["state"]
            if not code.isalnum() or state not in sc.STATES:
                raise ValueError("requête invalide")
            with lock:
                cfg = config.load_config()
                sc.set_state(cfg, code, state)
                config.save_config(cfg)
            return {}
        if chemin == "/api/esthetique":
            niveau = data["niveau"]
            with lock:
                cfg = config.load_config()
                cfg["esthetique"] = es.regler(
                    cfg["esthetique"], str(data["famille"]), str(data["critere"]), str(data["valeur"]), niveau
                )
                config.save_config(cfg)
            return cfg["esthetique"]
        if chemin == "/api/token":
            key = str(data["key"])
            if key not in tprints:
                raise ValueError("jeton inconnu")
            # sans "set" : forçage retiré (None) ; noms à part de code et num, des textes dans les autres requêtes
            jeton_set, jeton_num = (str(data["set"]).lower(), str(data["num"])) if "set" in data else (None, None)
            if jeton_set and (jeton_set, jeton_num) not in tprints[key]["prints"]:
                raise ValueError(f"{jeton_set.upper()} {jeton_num} n'est pas une impression de {tprints[key]['name']}")
            with lock:
                cfg = config.load_config()
                sc.set_token(cfg, key, jeton_set, jeton_num, tprints[key]["name"])
                config.save_config(cfg)
            return {"img": tprints[key]["img"].get((jeton_set, jeton_num), "") if jeton_set else ""}
        if chemin == "/api/print":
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
            return {"lines": lines, "img": pindex.get((code, num), ("", "", ""))[2], "commandant": is_cmd}
        return None

    return serveur.creer(port, STATIC, get, post, session)


def serve(
    first: Path,
    find: Find,
    pindex: IndexImpressions,
    port: int,
    tok: tuple[dict[str, Carte], dict[tuple[str, str], Any], dict[str, dict[str, Any]]],
) -> None:
    """Lance le serveur de make_server, ouvre la page et tourne jusqu'à Ctrl+C."""
    serveur.servir(
        make_server(first, find, pindex, port, tok),
        "Page interactive",
        f"/?deck={first.stem}",
        f"Les choix sont enregistrés dans {config.CONFIG_FILE} et dans decklist/.\n",
    )
