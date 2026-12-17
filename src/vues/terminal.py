"""Vue terminal (prompt_toolkit) : écrans à cocher de l'équilibrage (suggestions, deck complet) et des terrains
(contrôleur : controleurs/ecrans.py). Affichage et touches seulement : la logique est dans EquilibrageSession et LandSession."""
import os
import shutil
import subprocess
import sys
import threading
import time
import webbrowser

from vues.texte import CATEGORIE_LABELS as LABELS, fonctions as _roles


def _fit(text, width):
    return text if len(text) <= width else text[:max(0, width - 1)] + "…"


def _label(p):
    """Nom affiché : précédé de la quantité quand elle est donnée (terrains : « 3 Island »)."""
    return (f"{p['qty']} " if p.get("qty") else "") + p["name"]


def _row_line(p, checked, cols, name_max, roles_max=40):
    """Ligne de l'écran à cocher, à la largeur du terminal (cols) : le nom prend au plus la moitié de la
    place utile, les fonctions le reste, le rang EDHREC est calé à droite ; un texte trop long est coupé."""
    rank = f"#{p['rank']}" if p["rank"] else ""
    avail = cols - 15                            # « [x] », espaces et rang (7 colonnes)
    name_w = min(name_max, max(10, avail // 2))
    roles_w = min(roles_max, max(5, avail - name_w))
    return (f"  [{'x' if checked else ' '}] {_fit(_label(p), name_w):<{name_w}} "
            f"{_fit(_roles(p), roles_w):<{roles_w}} {rank:>7}\n")


def total_after(total, cuts_sel, adds_sel):
    return total - len(cuts_sel) + len(adds_sel)


def _state_line(b):
    parts = []
    for k, v in b.items():
        if v["min"] is None:
            continue
        rng = f"{v['min']}-{v['max']}" if v["max"] is not None else f"≥{v['min']}"
        bad = v["n"] < v["min"] or (v["max"] is not None and v["n"] > v["max"])
        parts.append(f"{LABELS[k]} {v['n']}/{rng}{' ⚠' if bad else ''}")
    return "  ".join(parts)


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
        return subprocess.run(["xdotool", *a], capture_output=True, text=True).stdout.strip()
    win = xdo("getactivewindow") if shutil.which("xdotool") and os.environ.get("DISPLAY") else ""
    if shutil.which("xdg-open"):
        # sorties du navigateur jetées : elles s'imprimeraient par-dessus l'écran plein terminal
        subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
    else:
        webbrowser.open(url)
    if win:
        threading.Thread(target=_give_focus_back, daemon=True,
                         args=(win, lambda: xdo("getactivewindow"), lambda w: xdo("windowactivate", w))).start()


def _pt():
    """Classes prompt_toolkit des écrans ; absent (hors venv du lanceur) : arrêt avec la marche à suivre."""
    try:
        from prompt_toolkit import Application
        from prompt_toolkit.application import get_app
        from prompt_toolkit.key_binding import KeyBindings
        from prompt_toolkit.layout import HSplit, Layout, Window
        from prompt_toolkit.layout.controls import FormattedTextControl
    except ImportError:
        sys.exit("L'écran d'équilibrage a besoin de prompt_toolkit (installé dans le venv du lanceur) : "
                 "lance depuis le lanceur, ou ajoute --sans-equilibrage.")
    return Application, get_app, KeyBindings, Layout, Window, FormattedTextControl, HSplit


def _run(text, footer, kb, pt_input, pt_output):
    """text : liste qui défile ; footer : rappel des touches et message, toujours visibles en bas."""
    Application, _g, _k, Layout, Window, FormattedTextControl, HSplit = _pt()
    # wrap_lines : la ligne d'état (comptes par catégorie) revient à la ligne sur un terminal étroit
    # show_cursor=False : le curseur, placé sur la ligne choisie par [SetCursorPosition], ne sert qu'à faire défiler
    body = Window(FormattedTextControl(text, show_cursor=False), wrap_lines=True)
    foot = Window(FormattedTextControl(footer), wrap_lines=True, dont_extend_height=True)
    Application(layout=Layout(HSplit([body, foot])), key_bindings=kb,
                full_screen=True, input=pt_input, output=pt_output).run()


def choose(b, adds, cuts, total, target, on_ban, pt_input=None, pt_output=None, open_url=None, on_core=None,
           msg="", title="Équilibrage", state=None, imposed=(), on_retire=None, preselect=False, on_exclude=None,
           option=None):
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
    (terrains : accepter plus de terrains que le plafond conseillé)."""
    if not adds and not cuts and not imposed and not option:
        return [], []
    _a, get_app, KeyBindings, *_ = _pt()
    from vault_obsidian import scry_url
    open_url = open_url or open_keep_focus
    rows = ([["option", {"name": option["name"], "desc": "", "rank": None}]] if option else []) \
        + [["cut", p] for p in cuts] + [["add", p] for p in adds] + [["imposed", p] for p in imposed]
    checked = {p["name"] for k, p in rows if k in ("cut", "add")} if preselect else set()
    st = {"i": 0, "msg": msg, "result": None}
    qty = {p["name"]: p.get("qty") or 1 for _, p in rows}

    def selection():
        return ([p["name"] for k, p in rows if k == "cut" and p["name"] in checked],
                [p["name"] for k, p in rows if k == "add" and p["name"] in checked])

    def text():
        cs, ad = selection()
        cols = get_app().output.get_size().columns          # relu à chaque affichage : suit le redimensionnement
        name_max = max((len(_label(p)) for _, p in rows), default=10)
        roles_max = max((len(_roles(p)) for _, p in rows), default=5)
        n = total_after(total, [x for x in cs for _ in range(qty[x])], [x for x in ad for _ in range(qty[x])])
        out = [("bold", f"{title} : {n} / {target}\n"), ("", (_state_line(b) if state is None else state) + "\n")]
        section = None
        for i, (k, p) in enumerate(rows):
            if k != section:
                section = k
                out.append(("bold", {"option": "\nOption\n", "cut": "\nRetirer\n", "add": "\nAjouter\n",
                                     "imposed": "\nImposés (r : retirer de ce deck)\n"}[k]))
            on = option["checked"] if k == "option" else (k == "imposed" or p["name"] in checked)   # imposé : gardé
            line = _row_line(p, on, cols, name_max, roles_max)
            if i == st["i"]:
                out.append(("[SetCursorPosition]", ""))     # la fenêtre défile pour garder la ligne visible
            out.append(("reverse" if i == st["i"] else "", line))
        return out

    def footer():
        out = [("", "↑↓ naviguer  Espace cocher  → Scryfall  b bannir" + ("  c cœur du deck" if on_core else "")
                    + ("  e exclure de ce deck" if on_exclude else "")
                    + ("  r retirer (imposé)" if on_retire else "") + "  Entrée valider  Échap sortir")]
        if st["msg"]:
            out.append(("fg:ansired", "\n" + st["msg"]))
        return out

    kb = KeyBindings()

    @kb.add("up")
    def _(e):
        st["i"] = max(0, st["i"] - 1)

    @kb.add("down")
    def _(e):
        st["i"] = min(len(rows) - 1, st["i"] + 1)

    @kb.add("space")
    def _(e):
        if rows and rows[st["i"]][0] == "imposed":
            st["msg"] = "Terrain imposé : r pour le retirer de ce deck."
        elif rows and rows[st["i"]][0] == "option":
            option["checked"] = not option["checked"]
            st["msg"] = ""
        elif rows:
            checked.symmetric_difference_update({rows[st["i"]][1]["name"]})
            st["msg"] = ""

    @kb.add("right")
    def _(e):
        if rows and rows[st["i"]][0] != "option":
            open_url(scry_url({"name": rows[st["i"]][1]["name"]}))

    @kb.add("b")
    def _(e):
        if not rows or rows[st["i"]][0] == "option":
            return
        name = rows.pop(st["i"])[1]["name"]
        checked.discard(name)
        said = on_ban(name)                # message propre à l'appelant (terrains : banni pour tous les decks)
        st["i"] = min(st["i"], max(0, len(rows) - 1))
        st["msg"] = said or f"{name} : bannie des suggestions de ce deck (config/sets_config.json)."

    if on_core:
        @kb.add("c")
        def _(e):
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
            st["msg"] = f"{p['name']} : cœur du deck, plus jamais proposée au retrait (config/sets_config.json)."

    if on_exclude:
        @kb.add("e")
        def _(e):
            if not rows:
                return
            kind, p = rows[st["i"]]
            if kind != "add":
                st["msg"] = "e : seulement pour un ajout proposé (section Ajouter)."
                return
            rows.pop(st["i"])
            checked.discard(p["name"])
            on_exclude(p["name"])
            st["i"] = min(st["i"], max(0, len(rows) - 1))
            st["msg"] = f"{p['name']} : plus jamais proposé pour ce deck (config/sets_config.json)."

    if on_retire:
        @kb.add("r")
        def _(e):
            if not rows:
                return
            kind, p = rows[st["i"]]
            if kind != "imposed":
                st["msg"] = "r : seulement pour un terrain imposé (section Imposés)."
                return
            rows.pop(st["i"])
            on_retire(p["name"])
            st["i"] = min(st["i"], max(0, len(rows) - 1))
            st["msg"] = f"{p['name']} : retiré de ce deck, plus jamais imposé (config/sets_config.json)."

    @kb.add("enter")
    def _(e):
        st["result"] = selection()     # compte faux : la session applique et repropose de quoi combler
        e.app.exit()

    @kb.add("escape")
    @kb.add("c-c")
    def _(e):
        e.app.exit()

    _run(text, footer, kb, pt_input, pt_output)
    return st["result"]


def choose_deck(rows, core, on_core, pt_input=None, pt_output=None, open_url=None):
    """Écran 2, tout le deck par catégorie : noms marqués pour retrait (Entrée) ; None si Échap.
    rows : [(catégorie, {"name", "cats", "rank"})], une ligne par catégorie où la carte compte ; la marquer
    la marque partout. core : noms du cœur protégé (touche c de l'écran 1). Touches : ↑ ↓, Espace marquer
    (carte du cœur : la sort seulement du cœur, sans la retirer du deck), c protéger / déprotéger
    (on_core(nom, protégée), écrit aussitôt), → Scryfall, Entrée, Échap."""
    if not rows:
        return []
    _a, get_app, KeyBindings, *_ = _pt()
    from vault_obsidian import scry_url
    open_url = open_url or open_keep_focus
    core = {n.lower() for n in core}
    marked, st = set(), {"i": 0, "msg": "", "result": None}

    def shown(p):
        return dict(p, name=p["name"] + (" (cœur)" if p["name"].lower() in core else ""))

    def text():
        cols = get_app().output.get_size().columns
        name_max = max(len(shown(p)["name"]) for _, p in rows)
        roles_max = max(len(_roles(p)) for _, p in rows)
        names = {p["name"] for _, p in rows}
        out = [("bold", f"Deck complet : {len(names)} cartes (hors terrains), {len(marked)} à retirer\n")]
        section = None
        for i, (k, p) in enumerate(rows):
            if k != section:
                section = k
                out.append(("bold", f"\n{LABELS[k]}\n"))
            if i == st["i"]:
                out.append(("[SetCursorPosition]", ""))     # défilement, comme dans choose
            out.append(("reverse" if i == st["i"] else "", _row_line(shown(p), p["name"] in marked, cols,
                                                                     name_max, roles_max)))
        return out

    def footer():
        out = [("", "↑↓ naviguer  Espace retirer  c cœur oui/non  → Scryfall  "
                    "Entrée suivant (suggestions si des cartes sont retirées, sinon fin)  "
                    "Échap sortir en gardant les choix validés")]
        if st["msg"]:
            out.append(("fg:ansired", "\n" + st["msg"]))
        return out

    kb = KeyBindings()

    @kb.add("up")
    def _(e):
        st["i"] = max(0, st["i"] - 1)

    @kb.add("down")
    def _(e):
        st["i"] = min(len(rows) - 1, st["i"] + 1)

    def toggle_core(name):
        on = name.lower() not in core
        on_core(name, on)
        core.symmetric_difference_update({name.lower()})
        st["msg"] = f"{name} : " + ("cœur du deck, plus jamais proposée au retrait." if on
                                    else "n'est plus protégée (cœur du deck).")

    @kb.add("space")
    def _(e):
        name = rows[st["i"]][1]["name"]
        if name.lower() in core:
            # retirer une carte du cœur la rend seulement proposable au retrait : le bilan suivant décide
            toggle_core(name)
        else:
            marked.symmetric_difference_update({name})

    @kb.add("right")
    def _(e):
        open_url(scry_url({"name": rows[st["i"]][1]["name"]}))

    @kb.add("c")
    def _(e):
        toggle_core(rows[st["i"]][1]["name"])

    @kb.add("enter")
    def _(e):
        st["result"] = list(dict.fromkeys(p["name"] for _, p in rows if p["name"] in marked))
        e.app.exit()

    @kb.add("escape")
    @kb.add("c-c")
    def _(e):
        e.app.exit()

    _run(text, footer, kb, pt_input, pt_output)
    return st["result"]
