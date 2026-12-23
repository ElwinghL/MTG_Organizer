"""Vue terminal (prompt_toolkit) : écrans à cocher de l'équilibrage (suggestions, deck complet) et des terrains
(contrôleur : controleurs/ecrans.py). Affichage et touches seulement : la logique est dans EquilibrageSession et LandSession."""

import os
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from types import SimpleNamespace

from vues.texte import CATEGORIE_LABELS as LABELS
from vues.texte import fonctions as _roles


def _fit(text, width):
    return text if len(text) <= width else text[: max(0, width - 1)] + "…"


def _label(p):
    """Nom affiché : précédé de la quantité quand elle est donnée (terrains : « 3 Island »)."""
    return (f"{p['qty']} " if p.get("qty") else "") + p["name"]


def _row_line(p, checked, cols, name_max, roles_max=40):
    """Ligne de l'écran à cocher, à la largeur du terminal (cols) : le nom prend au plus la moitié de la
    place utile, les fonctions le reste, le rang EDHREC est calé à droite ; un texte trop long est coupé."""
    rank = f"#{p['rank']}" if p["rank"] else ""
    avail = cols - 15  # « [x] », espaces et rang (7 colonnes)
    name_w = min(name_max, max(10, avail // 2))
    roles_w = min(roles_max, max(5, avail - name_w))
    return (
        f"  [{'x' if checked else ' '}] {_fit(_label(p), name_w):<{name_w}} "
        f"{_fit(_roles(p), roles_w):<{roles_w}} {rank:>7}\n"
    )


def total_after(total, cuts_sel, adds_sel):
    return total - len(cuts_sel) + len(adds_sel)


def _state_line(b):
    parts = []
    for k, v in b.items():
        if v["min"] is None and v["max"] is None:
            continue
        if v["min"] is None:  # balayages des brackets 4 et 5 : aucun minimum
            rng = f"≤{v['max']}"
        else:
            rng = f"{v['min']}-{v['max']}" if v["max"] is not None else f"≥{v['min']}"
        bad = (v["min"] is not None and v["n"] < v["min"]) or (v["max"] is not None and v["n"] > v["max"])
        parts.append(f"{LABELS[k]} {v['n']}/{rng}{' ⚠' if bad else ''}")
    return "  ".join(parts)


BLOCKS = " ▁▂▃▄▅▆▇█"
CURVE_COLS = ["0", "1", "2", "3", "4", "5", "6", "7+"]


def curve_lines(before, after, height=5):
    """Courbe de mana dessinée en blocs Unicode : MV des sorts avant et après les cases cochées ; une colonne
    de 6 caractères par MV (0 à 7+), barres de la courbe après, compte dessous, puis l'écart (vert +, rouge -).
    Fragments prompt_toolkit (style, texte)."""

    def hist(mvs):
        h = [0] * len(CURVE_COLS)
        for m in mvs:
            h[min(int(m), len(CURVE_COLS) - 1)] += 1
        return h

    hb, ha = hist(before), hist(after)
    top = max(hb + ha) or 1

    def avg(mvs):
        return sum(mvs) / len(mvs) if mvs else 0.0

    head = f"Courbe de mana (sorts) · MV moyenne {avg(before):.2f}"
    out = [("bold", head + (f" → {avg(after):.2f}" if sorted(before) != sorted(after) else "") + "\n")]
    for r in range(height, 0, -1):  # de haut en bas, 8 huitièmes par ligne
        line = ""
        for n in ha:
            k = max(0, min(8, round(n * height * 8 / top - (r - 1) * 8)))
            if n and r == 1 and not k:
                k = 1  # une carte se voit toujours
            line += "  " + BLOCKS[k] * 2 + "  "
        out.append(("fg:ansicyan", line + "\n"))
    out.append(("", "".join(f"{c:^6}" for c in CURVE_COLS) + "\n"))
    out.append(("", "".join(f"{n:^6}" for n in ha) + "\n"))
    for a, b in zip(ha, hb, strict=True):
        out.append(("fg:ansigreen" if a > b else "fg:ansired" if a < b else "", f"{a - b:^+6}" if a != b else " " * 6))
    out.append(("", "\n"))
    return out


def _give_focus_back(win, active, activate, wait=0.1, tries=50):
    """Attend (5 s au plus) que le navigateur prenne le focus, puis le rend à la fenêtre win."""
    for _ in range(tries):
        if active() != win:
            break
        time.sleep(wait)
    activate(win)


def open_keep_focus(url):
    """Ouvre url dans le navigateur sans quitter le terminal : sous X11 avec xdotool, la fenêtre active
    reprend le focus que le navigateur lui vole. Ailleurs (Wayland, pas de xdotool) le navigateur le garde."""

    def xdo(*a):
        return subprocess.run(["xdotool", *a], capture_output=True, text=True, check=False).stdout.strip()

    win = xdo("getactivewindow") if shutil.which("xdotool") and os.environ.get("DISPLAY") else ""
    if shutil.which("xdg-open"):
        # sorties du navigateur jetées : elles s'imprimeraient par-dessus l'écran plein terminal
        subprocess.Popen(
            ["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True
        )
    else:
        webbrowser.open(url)
    if win:
        threading.Thread(
            target=_give_focus_back,
            daemon=True,
            args=(win, lambda: xdo("getactivewindow"), lambda w: xdo("windowactivate", w)),
        ).start()


def _pt():
    """Classes prompt_toolkit des écrans ; absent (hors venv du lanceur) : arrêt avec la marche à suivre."""
    try:
        from prompt_toolkit import Application
        from prompt_toolkit.application import get_app
        from prompt_toolkit.key_binding import KeyBindings
        from prompt_toolkit.layout import HSplit, Layout, Window
        from prompt_toolkit.layout.controls import FormattedTextControl
    except ImportError:
        sys.exit(
            "L'écran d'équilibrage a besoin de prompt_toolkit (installé dans le venv du lanceur) : "
            "lance depuis le lanceur, ou ajoute --sans-equilibrage."
        )
    return SimpleNamespace(
        Application=Application,
        get_app=get_app,
        KeyBindings=KeyBindings,
        Layout=Layout,
        Window=Window,
        FormattedTextControl=FormattedTextControl,
        HSplit=HSplit,
    )


def _run(text, footer, kb, pt_input, pt_output, header=None):
    """header : en-tête (titre, bilan, courbe), toujours visible en haut ; text : liste qui défile ;
    footer : rappel des touches et message, toujours visibles en bas."""
    pt = _pt()
    # wrap_lines : la ligne d'état (comptes par catégorie) revient à la ligne sur un terminal étroit
    # show_cursor=False : le curseur, placé sur la ligne choisie par [SetCursorPosition], ne sert qu'à faire défiler
    body = pt.Window(pt.FormattedTextControl(text, show_cursor=False), wrap_lines=True)
    foot = pt.Window(pt.FormattedTextControl(footer), wrap_lines=True, dont_extend_height=True)
    head = [pt.Window(pt.FormattedTextControl(header), wrap_lines=True, dont_extend_height=True)] if header else []
    pt.Application(
        layout=pt.Layout(pt.HSplit(head + [body, foot])),
        key_bindings=kb,
        full_screen=True,
        input=pt_input,
        output=pt_output,
    ).run()


def choose(
    b,
    adds,
    cuts,
    total,
    target,
    on_ban,
    *,
    pt_input=None,
    pt_output=None,
    open_url=None,
    on_core=None,
    msg="",
    title="Équilibrage",
    state=None,
    imposed=(),
    on_retire=None,
    preselect=False,
    on_exclude=None,
    option=None,
    basics=(),
    on_floor=None,
    locked=(),
    on_unlock=None,
    extras=(),
    curve=None,
    lands=None,
):
    """Écran 1, liste à cocher : (noms retirés, noms ajoutés) ; None si Échap (sortie de la boucle).
    Aucune proposition : pas d'écran, ([], []).
    ↑ ↓ naviguer, Espace cocher, → ouvrir la carte sur Scryfall (open_url, défaut : open_keep_focus),
    b bannir (on_ban(nom), ligne retirée), c carte du cœur du deck (retraits seulement : on_core(nom),
    ligne retirée ; touche absente sans on_core), Entrée valider (même si le compte est faux : l'appelant
    refait alors des propositions), Échap ou Ctrl+C : sortie, rien de cet écran n'est appliqué.
    msg : message affiché à l'ouverture.
    Écran des terrains (manabase.py) : title, state (ligne d'état à la place du bilan b), lignes avec
    « qty » et « desc », preselect (tout coché au départ), imposed (section « Imposés », non cochable)
    et r (on_retire(nom) : imposé retiré de ce deck, ligne retirée ; touche absente sans on_retire), e
    (on_exclude(nom) : ajout plus jamais proposé pour ce deck, ligne retirée ; touche absente sans on_exclude).
    option : {"name", "checked"}, case en tête de l'écran (Espace la coche), relue par l'appelant après coup
    (terrains : accepter plus de terrains que le plafond conseillé).
    basics : section « Basiques », {"name", "qty" (nombre voulu), "deck", "proposed", "floor"} ; + / - changent qty,
    p (on_floor(nom, qty)) en fait le plancher de ce deck (floor) ; dicts relus par l'appelant après coup.
    locked : section « Verrouillés » (terrains du deck gardés par prudence, non cochable) ; d (on_unlock(nom)) :
    remplaçable pour ce deck, ligne retirée. extras : section « Terrains utilitaires », en dernier, à cocher (jamais
    cochés au départ), rendus avec les ajouts.
    lands : terrains de la liste d'entrée (écran des terrains) : nombre courant en tête, suivant les coches.
    curve : {"deck": [MV des sorts], "mv": {nom : MV}} (équilibrage) : courbe de mana en tête, avant -> après coches.
    Titre, bilan et courbe restent en haut, les touches en bas ; seule la liste défile."""
    if not adds and not cuts and not imposed and not option and not basics and not locked and not extras:
        return [], []
    pt = _pt()
    from vues.notes import scry_url

    open_url = open_url or open_keep_focus
    rows = (
        ([["option", {"name": option["name"], "desc": "", "rank": None}]] if option else [])
        + [["cut", p] for p in cuts]
        + [["syn", p] for p in adds if p.get("syn")]
        + [["add", p] for p in adds if not p.get("syn")]
        + [["imposed", p] for p in imposed]
        + [["locked", p] for p in locked]
        + [["basic", p] for p in basics]
        + [["extra", p] for p in extras]
    )
    checked = {p["name"] for k, p in rows if k in ("cut", "add")} if preselect else set()
    st = {"i": 0, "msg": msg, "result": None, "find": False, "q": ""}

    def visible():
        """Indices des lignes affichées : toutes, ou celles dont le nom contient le filtre de f (option masquée)."""
        q = st["q"].lower()
        return [i for i, (k, p) in enumerate(rows) if not q or (k != "option" and q in p["name"].lower())]

    def snap():
        """Ligne choisie ramenée sur une ligne affichée (filtre changé, ligne retirée par b, e, r ou d)."""
        vis = visible()
        if vis and st["i"] not in vis:
            st["i"] = next((i for i in vis if i > st["i"]), vis[-1])

    def move(step):
        vis = visible()
        if vis:
            snap()
            st["i"] = vis[max(0, min(len(vis) - 1, vis.index(st["i"]) + step))]

    qty = {p["name"]: p.get("qty") or 1 for k, p in rows if k != "basic"}

    def shown(k, p):
        if k != "basic":
            return p
        return dict(p, rank=None, desc=f"au deck {p['deck']} · proposés {p['proposed']} · plancher {p['floor']}")

    def selection():
        return (
            [p["name"] for k, p in rows if k == "cut" and p["name"] in checked],
            [p["name"] for k, p in rows if k in ("syn", "add", "extra") and p["name"] in checked],
        )

    def header():
        cs, ad = selection()
        n = total_after(total, [x for x in cs for _ in range(qty[x])], [x for x in ad for _ in range(qty[x])]) + sum(
            p["qty"] - p["proposed"] for p in basics
        )
        out = [
            (
                "bold",
                f"{title} : {n} / {target}" + ("" if lands is None else f" · {lands + n - total} terrains") + "\n",
            ),
            ("", (_state_line(b) if state is None else state) + "\n"),
        ]
        if curve:
            after = list(curve["deck"])
            for x in cs:
                if x in curve["mv"]:  # terrain (écran des terrains) : hors courbe
                    after.remove(curve["mv"][x])
            out += [("", "\n")] + curve_lines(curve["deck"], after + [curve["mv"][x] for x in ad if x in curve["mv"]])
        return out

    def text():
        snap()  # b, e, r, d retirent une ligne : la sélection reste dans le filtre
        cols = pt.get_app().output.get_size().columns  # relu à chaque affichage : suit le redimensionnement
        name_max = max((len(_label(p)) for _, p in rows), default=10)
        roles_max = max((len(_roles(shown(k, p))) for k, p in rows), default=5)
        out = []
        section = None
        for i in visible():
            k, p = rows[i]
            if k != section:
                section = k
                out.append(
                    (
                        "bold",
                        {
                            "option": "\nOption\n",
                            "cut": "\nRetirer\n",
                            "add": "\nAjouter\n",
                            "syn": "\nCartes qui synergisent (avec ce deck, avant le rang EDHREC)\n",
                            "imposed": "\nImposés (r : retirer de ce deck)\n",
                            "extra": "\nTerrains utilitaires (non chiffrés par la manabase ; Espace : ajouter, "
                            "des retraits suivent jusqu'à la taille du deck)\n",
                            "locked": "\nVerrouillés (d : rendre remplaçable dans ce deck)\n",
                            "basic": "\nBasiques (+ - nombre voulu, p : en faire le plancher de ce deck)\n",
                        }[k],
                    )
                )
            on = option["checked"] if k == "option" else (k in ("imposed", "locked", "basic") or p["name"] in checked)
            line = _row_line(shown(k, p), on, cols, name_max, roles_max)
            if i == st["i"]:
                out.append(("[SetCursorPosition]", ""))  # la fenêtre défile pour garder la ligne visible
            out.append(("reverse" if i == st["i"] else "", line))
        return out

    def footer():
        if st["find"]:
            return [
                ("bold", f"Recherche : {st['q']}▏"),
                ("", f"  ({len(visible())} ligne(s) ; Entrée garder le filtre, Échap l'effacer)"),
            ]
        out = [
            (
                "",
                ("" if not st["q"] else f"Filtre « {st['q']} » (f pour le changer)\n")
                + "↑↓ naviguer  f chercher  Espace cocher  → Scryfall  b bannir (tous les decks)"
                + ("  c cœur du deck" if on_core else "")
                + ("  e exclure de ce deck" if on_exclude else "")
                + ("  r retirer (imposé)" if on_retire else "")
                + ("  + - basiques" if basics else "")
                + ("  p plancher" if on_floor else "")
                + ("  d déverrouiller" if on_unlock else "")
                + "  Entrée valider  Échap sortir",
            )
        ]
        if st["msg"]:
            out.append(("fg:ansired", "\n" + st["msg"]))
        return out

    kb = pt.KeyBindings()
    from prompt_toolkit.filters import Condition
    from prompt_toolkit.keys import Keys

    finding = Condition(lambda: st["find"])
    normal = ~finding  # en recherche, b, e, r... s'écrivent au lieu d'agir

    @kb.add("up")
    def _(_e):
        move(-1)

    @kb.add("down")
    def _(_e):
        move(1)

    @kb.add("pageup")  # terrains utilitaires : des centaines de lignes
    def _(_e):
        move(-20)

    @kb.add("pagedown")
    def _(_e):
        move(20)

    @kb.add("f", filter=normal)
    def _(_e):
        st["find"], st["msg"] = True, ""

    @kb.add(Keys.Any, filter=finding)
    def _(e):
        if e.data.isprintable():
            st["q"] += e.data
            snap()

    @kb.add("backspace", filter=finding)
    def _(_e):
        st["q"] = st["q"][:-1]
        snap()

    @kb.add("enter", filter=finding)
    def _(_e):
        st["find"] = False
        if not visible():  # rien trouvé : le filtre ne masquerait que tout
            st["msg"], st["q"] = f"Aucune ligne pour « {st['q']} » : filtre effacé.", ""

    @kb.add("escape", filter=finding)
    def _(_e):
        st["find"], st["q"] = False, ""

    @kb.add("space", filter=normal)
    def _(_e):
        if rows and rows[st["i"]][0] == "imposed":
            st["msg"] = "Terrain imposé : r pour le retirer de ce deck."
        elif rows and rows[st["i"]][0] == "locked":
            st["msg"] = "Terrain verrouillé : d pour le rendre remplaçable dans ce deck."
        elif rows and rows[st["i"]][0] == "basic":
            st["msg"] = "Basique : + / - pour changer le nombre, p pour en faire le plancher de ce deck."
        elif rows and rows[st["i"]][0] == "option":
            option["checked"] = not option["checked"]
            st["msg"] = ""
        elif rows:
            checked.symmetric_difference_update({rows[st["i"]][1]["name"]})
            st["msg"] = ""

    @kb.add("right", filter=normal)
    def _(_e):
        if rows and rows[st["i"]][0] != "option":
            open_url(scry_url({"name": rows[st["i"]][1]["name"]}))

    @kb.add("b", filter=normal)
    def _(_e):
        if not rows or rows[st["i"]][0] == "option":
            return
        name = rows.pop(st["i"])[1]["name"]
        checked.discard(name)
        said = on_ban(name)  # message de l'appelant : b bannit pour tous les decks, e pour ce deck
        st["i"] = min(st["i"], max(0, len(rows) - 1))
        st["msg"] = said or f"{name} : bannie pour tous les decks (config/choix_cartes.json)."

    if on_core:

        @kb.add("c", filter=normal)
        def _(_e):
            if not rows:
                return
            kind, p = rows[st["i"]]
            if kind != "cut":
                st["msg"] = "c : seulement pour une carte du deck (section Retirer)."
                return
            rows.pop(st["i"])
            checked.discard(p["name"])
            on_core(p["name"])
            st["i"] = min(st["i"], max(0, len(rows) - 1))
            st["msg"] = f"{p['name']} : cœur du deck, plus jamais proposée au retrait (config/choix_cartes.json)."

    if on_exclude:

        @kb.add("e", filter=normal)
        def _(_e):
            if not rows:
                return
            kind, p = rows[st["i"]]
            if kind not in ("add", "syn"):
                st["msg"] = "e : seulement pour un ajout proposé (sections Cartes qui synergisent, Ajouter)."
                return
            rows.pop(st["i"])
            checked.discard(p["name"])
            on_exclude(p["name"])
            st["i"] = min(st["i"], max(0, len(rows) - 1))
            st["msg"] = f"{p['name']} : plus jamais proposé pour ce deck (config/choix_cartes.json)."

    if on_retire:

        @kb.add("r", filter=normal)
        def _(_e):
            if not rows:
                return
            kind, p = rows[st["i"]]
            if kind != "imposed":
                st["msg"] = "r : seulement pour un terrain imposé (section Imposés)."
                return
            rows.pop(st["i"])
            on_retire(p["name"])
            st["i"] = min(st["i"], max(0, len(rows) - 1))
            st["msg"] = f"{p['name']} : retiré de ce deck, plus jamais imposé (config/choix_cartes.json)."

    if on_unlock:

        @kb.add("d", filter=normal)
        def _(_e):
            if not rows:
                return
            kind, p = rows[st["i"]]
            if kind != "locked":
                st["msg"] = "d : seulement pour un terrain verrouillé (section Verrouillés)."
                return
            rows.pop(st["i"])
            on_unlock(p["name"])
            st["i"] = min(st["i"], max(0, len(rows) - 1))
            st["msg"] = (
                f"{p['name']} : remplaçable dans ce deck (config/choix_cartes.json), propositions refaites à Entrée."
            )

    def basic_row():
        if rows and rows[st["i"]][0] == "basic":
            return rows[st["i"]][1]
        st["msg"] = "+ - p : seulement pour un basique (section Basiques)."
        return None

    @kb.add("+", filter=normal)
    def _(_e):
        p = basic_row()
        if p:
            p["qty"] += 1
            st["msg"] = ""

    @kb.add("-", filter=normal)
    def _(_e):
        p = basic_row()
        if p and p["qty"] > 0:
            p["qty"] -= 1
            st["msg"] = (
                f"{p['name']} sous le plancher ({p['floor']}) pour cet écran : p pour en faire le plancher de ce deck."
                if p["qty"] < p["floor"]
                else ""
            )

    if on_floor:

        @kb.add("p", filter=normal)
        def _(_e):
            p = basic_row()
            if p:
                p["floor"] = p["qty"]
                on_floor(p["name"], p["qty"])
                st["msg"] = f"{p['name']} : plancher de ce deck fixé à {p['qty']} (config/choix_cartes.json)."

    @kb.add("enter", filter=normal)
    def _(e):
        st["result"] = selection()  # compte faux : la session applique et repropose de quoi combler
        e.app.exit()

    @kb.add("escape", filter=normal)
    @kb.add("c-c")
    def _(e):
        e.app.exit()

    _run(text, footer, kb, pt_input, pt_output, header)
    return st["result"]


def choose_categories(rows, pt_input=None, pt_output=None, deck="", msg=""):
    """Écran des catégories, avant les suggestions de l'équilibrage : rows = EquilibrageSession.categories().
    Espace active / désactive la catégorie choisie ; Entrée rend la liste des clés désactivées, Échap None (choix
    inchangé). msg : remarque affichée en bas (deck sans fiche...)."""
    pt = _pt()
    off = {r["cle"] for r in rows if not r["actif"]}
    st = {"i": 0, "result": None}

    def rng(lo, hi):
        if lo is None and hi is None:
            return "sans fourchette"
        if lo is None:
            return f"≤{hi}"
        return f"{lo}-{hi}" if hi is not None else f"≥{lo}"

    def text():
        out = []
        for i, r in enumerate(rows):
            line = f"  [{' ' if r['cle'] in off else 'x'}] {LABELS[r['cle']]:<16} {r['n']:>3}   ({rng(r['min'], r['max'])})\n"
            out.append(("reverse" if i == st["i"] else "", line))
        return out

    def header():
        return [("bold", f"Catégories de l'équilibrage{' · ' + deck if deck else ''}\n\n")]

    def footer():
        out = [
            (
                "",
                (
                    "↑↓ naviguer  Espace prise en compte oui/non (une catégorie décochée : ni ajout ni retrait pour elle)  "
                    "Entrée valider et passer aux suggestions  Échap garder le choix actuel"
                ),
            )
        ]
        return out + ([("fg:ansired", "\n" + msg)] if msg else [])

    kb = pt.KeyBindings()

    @kb.add("up")
    def _(_e):
        st["i"] = max(0, st["i"] - 1)

    @kb.add("down")
    def _(_e):
        st["i"] = min(len(rows) - 1, st["i"] + 1)

    @kb.add("space")
    def _(_e):
        off.symmetric_difference_update({rows[st["i"]]["cle"]})

    @kb.add("enter")
    def _(e):
        st["result"] = sorted(off)
        e.app.exit()

    @kb.add("escape")
    @kb.add("c-c")
    def _(e):
        e.app.exit()

    _run(text, footer, kb, pt_input, pt_output, header)
    return st["result"]


def choose_deck(rows, core, on_core, pt_input=None, pt_output=None, open_url=None, curve=None, count=None, deck=""):
    """Écran 2, tout le deck par catégorie : noms marqués pour retrait (Entrée) ; None si Échap.
    rows : [(catégorie, {"name", "cats", "rank"})], une ligne par catégorie où la carte compte ; la marquer
    la marque partout. core : noms du cœur protégé (touche c de l'écran 1). Touches : ↑ ↓, Espace marquer
    (carte du cœur : la sort seulement du cœur, sans la retirer du deck), c protéger / déprotéger
    (on_core(nom, protégée), écrit aussitôt), → Scryfall, Entrée, Échap. count : (cartes du deck, taille visée),
    affiché en tête avec ce qui reste à retirer. deck : nom du deck, dans le titre."""
    if not rows:
        return []
    pt = _pt()
    from vues.notes import scry_url

    open_url = open_url or open_keep_focus
    core = {n.lower() for n in core}
    marked, st = set(), {"i": 0, "msg": "", "result": None}

    def shown(p):
        return dict(p, name=p["name"] + (" (cœur)" if p["name"].lower() in core else ""))

    def text():
        cols = pt.get_app().output.get_size().columns
        name_max = max(len(shown(p)["name"]) for _, p in rows)
        roles_max = max(len(_roles(p)) for _, p in rows)
        out = []
        section = None
        for i, (k, p) in enumerate(rows):
            if k != section:
                section = k
                out.append(("bold", f"\n{LABELS[k]}\n"))
            if i == st["i"]:
                out.append(("[SetCursorPosition]", ""))  # défilement, comme dans choose
            out.append(
                ("reverse" if i == st["i"] else "", _row_line(shown(p), p["name"] in marked, cols, name_max, roles_max))
            )
        return out

    def footer():
        out = [
            (
                "",
                (
                    "↑↓ naviguer  Espace retirer  c cœur oui/non  → Scryfall  "
                    "Entrée suivant (suggestions si des cartes sont retirées, sinon fin)  "
                    "Échap sortir en gardant les choix validés"
                ),
            )
        ]
        if st["msg"]:
            out.append(("fg:ansired", "\n" + st["msg"]))
        return out

    kb = pt.KeyBindings()

    @kb.add("up")
    def _(_e):
        st["i"] = max(0, st["i"] - 1)

    @kb.add("down")
    def _(_e):
        st["i"] = min(len(rows) - 1, st["i"] + 1)

    def toggle_core(name):
        on = name.lower() not in core
        on_core(name, on)
        core.symmetric_difference_update({name.lower()})
        st["msg"] = f"{name} : " + (
            "cœur du deck, plus jamais proposée au retrait." if on else "n'est plus protégée (cœur du deck)."
        )

    @kb.add("space")
    def _(_e):
        name = rows[st["i"]][1]["name"]
        if name.lower() in core:
            # retirer une carte du cœur la rend seulement proposable au retrait : le bilan suivant décide
            toggle_core(name)
        else:
            marked.symmetric_difference_update({name})

    @kb.add("right")
    def _(_e):
        open_url(scry_url({"name": rows[st["i"]][1]["name"]}))

    @kb.add("c")
    def _(_e):
        toggle_core(rows[st["i"]][1]["name"])

    @kb.add("enter")
    def _(e):
        st["result"] = list(dict.fromkeys(p["name"] for _, p in rows if p["name"] in marked))
        e.app.exit()

    @kb.add("escape")
    @kb.add("c-c")
    def _(e):
        e.app.exit()

    def header():
        names = {p["name"] for _, p in rows}
        out = [
            (
                "bold",
                f"Deck complet{' · ' + deck if deck else ''} : {len(names)} cartes (hors terrains), {len(marked)} à retirer"
                + (f" · deck {count[0] - len(marked)} / {count[1]}" if count else "")
                + "\n",
            )
        ]
        if curve:
            after = list(curve["deck"])
            for x in marked:
                after.remove(curve["mv"][x])
            out += [("", "\n")] + curve_lines(curve["deck"], after)
        return out

    _run(text, footer, kb, pt_input, pt_output, header)
    return st["result"]
