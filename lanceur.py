#!/usr/bin/env python3
"""
lanceur.py — seule entrée du programme : l'atelier en terminal, ou une entrée lancée sans écran.

    python3 lanceur.py                                   atelier
    python3 lanceur.py <entrée> [options]                sans écran (entrées : controleurs/entrees.py)
    python3 lanceur.py chaine originaux/MonDeck.txt --no-clipboard
    python3 lanceur.py relance --dry

Atelier : accueil (decks de decklist/ et originaux/, puis Outils), fiche de chaque deck (commandant, buts,
options, actions : chaîne, manabase, équilibrage, validation, TTS), menu Outils (outils sans deck, chacun avec
son formulaire : options lues dans son parseur, aide à droite, autocomplétion). Logique : atelier.py ; écrans :
vues/atelier.py ; fichiers : controleurs/atelier.py.

Ne tourne que dans le venv du projet (.venv, créé par installer.sh / installer.ps1) : lancé avec un autre
Python, le lanceur se relance dans .venv ; sans .venv, ou s'il y manque un paquet, il renvoie vers le script
d'installation. Les noms de commandants viennent du cache Scryfall :
lance d'abord l'outil « Données Scryfall » (lanceur.py scryfall) si besoin.
"""

import contextlib
import io
import os
import re
import shlex
import subprocess
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Les scripts sont dans <racine>/src (sinon, à côté du lanceur).
HERE = ROOT / "src" if (ROOT / "src").is_dir() else ROOT
sys.path.insert(0, str(HERE))  # scryfall_bulk, equilibrage... importés par le menu
from atelier import commander_completions, option_values, options_du_parseur

# ---------------------------------------------------------------------------
# Entrées du menu ; leurs options et leurs aides sont lues dans le parseur argparse de chaque entrée
# (controleurs/entrees.py PARSEURS), voir options()
# ---------------------------------------------------------------------------
SCRIPTS = [
    {
        "entree": "vault",
        "label": "Vault Obsidian",
        "desc": "Vault Obsidian (vault/) de tous les decks : --scan documente chaque deck de decklist/, --reset "
        "repart d'un vault vide ; un deck seul se documente depuis sa fiche (touche v). Tape aussi un "
        "nom de deck dans les options.",
    },
    {
        "entree": "relance",
        "label": "Relancer tous les decks",
        "desc": "Rejoue la chaîne complète (manabase -> équilibrage -> impressions -> vault) sur tous les decks de decklist/, "
        "avec les options de leur fiche (config/decks.json), plusieurs decks à la fois et sans écrans "
        "(--interactif : un par un, avec les écrans ; --impressions : impressions seules).",
    },
    {
        "entree": "cartes-custom",
        "label": "Cartes personnalisées",
        "desc": "Liste et vérifie les cartes du dossier custom/ (un .txt par carte). "
        "Elles sont ajoutées automatiquement à l'index : utilisables comme "
        "commandant ou dans une decklist.",
    },
    {
        "entree": "sets",
        "label": "Sets favoris / interdits",
        "desc": "Ajoute ou retire des sets en favoris (privilégiés) ou interdits "
        "(dernier recours) pour l'homogénéisation. Tab complète les "
        "commandes et les codes de set.",
    },
    {
        "entree": "fiches",
        "label": "Fiches de deck (migration)",
        "desc": "Crée une fois config/decks.json : la fiche de chaque deck (commandant, buts, options) d'après "
        "les options mémorisées par l'ancien menu ; --dry affiche sans écrire. Une fiche existante reste.",
    },
    {
        "entree": "apercu",
        "label": "Aperçu des impressions",
        "desc": "Page locale (serveur, Ctrl+C pour arrêter) : les cartes d'un deck de decklist/ dans leur "
        "impression actuelle (choisie / forcée / préférée / algo). Clic sur une carte : ses autres "
        "impressions, « Choisir » (tous les decks, ligne réécrite tout de suite), et l'état de chaque set "
        "(★ favori, ⛔ banni...). Mode « Jetons (tous les decks) » : forcer une impression de jeton "
        "ou laisser l'algo. Tape le nom du deck dans les options (sinon le premier).",
    },
    {
        "entree": "scryfall",
        "label": "Données Scryfall",
        "desc": "Télécharge / met à jour le fichier Scryfall (sous-dossier "
        "scryfall_data/) puis prépare l'index partagé utilisé par tous "
        "les autres scripts (autocomplétion comprise).",
    },
]


# ---------------------------------------------------------------------------
# Données pour l'autocomplétion (cache Scryfall)
# ---------------------------------------------------------------------------


def load_card_data():
    """Renvoie ({nom : carte} des commandants possibles et des Backgrounds, types de créature, codes de set,
    mots-clés Scryfall). Vides si pas de cache."""
    try:
        from controleurs.donnees import CACHE_FILE, get_shared_index

        if not CACHE_FILE.exists():
            return {}, [], [], []
        with contextlib.redirect_stdout(io.StringIO()):
            oracle, _alias = get_shared_index()
    # bulk illisible (gzip tronqué : EOFError, corrompu : zlib.error) : l'atelier démarre sans complétion
    except (OSError, ValueError, EOFError, zlib.error):
        return {}, [], [], []
    names, ctypes, sets, kws = {}, set(), set(), set()
    for ci in oracle.values():
        t = ci["type"]
        if (
            "Legendary" in t and ("Creature" in t or "Planeswalker" in t or "Background" in t)
        ) or "can be your commander" in ci["text"]:
            names[ci["name"].split(" // ")[0]] = ci
        if "Creature" in t and "—" in t:
            ctypes.update(w for w in t.split("—", 1)[1].split() if w.isalpha())
        sets.update(p["set"] for p in ci["prints"])
        kws.update(k.lower() for k in ci.get("kw", ()))
    return dict(sorted(names.items())), sorted(ctypes), sorted(sets), sorted(kws)


def split_args(text):
    try:
        parts = shlex.split(text, posix=(os.name != "nt"))
    except ValueError:
        parts = text.split()
    return [p[1:-1] if len(p) >= 2 and p[0] == p[-1] and p[0] in "\"'" else p for p in parts]


_OPTIONS = {}


def options(script):
    """Options affichées et complétées pour une entrée, lues dans son parseur (controleurs/entrees.py PARSEURS) :
    une seule source pour l'aide de l'atelier et celle de --help ; script : {"entree": nom}. La chaîne passe ses
    options à la manabase : elle montre celles de la manabase (avec leur aide), puis les siennes."""
    e = script["entree"]
    if e not in _OPTIONS:
        from controleurs.entrees import PARSEURS

        # l'atelier ajoute --interactif lui-même à la chaîne et à la manabase : inutile de le proposer
        sauf = ("--interactif",) if e in ("chaine", "manabase") else ()
        fabriques = [PARSEURS["manabase"], PARSEURS["chaine"]] if e == "chaine" else [PARSEURS[e]]
        vues, out = set(), []
        for f in filter(None, fabriques):
            for o in options_du_parseur(f(), sauf=sauf):
                if o[0] not in vues:
                    vues.add(o[0])
                    out.append(o)
        _OPTIONS[e] = out
    return _OPTIONS[e]


def build_command(script, args_text):
    """[entrée, options...] d'un outil : lancée par controleurs/entrees.py dans ce processus."""
    return [script["entree"], *split_args(args_text)]


def preview(cmd):
    parts = cmd
    return "lanceur.py " + " ".join(shlex.quote(p) if re.search(r"[\s\"']", p) else p for p in parts)


# ---------------------------------------------------------------------------
# Interface
# ---------------------------------------------------------------------------

VENV = ROOT / ".venv"


def venv_python():
    return VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def _reexec(python):
    """Relance le lanceur avec l'interpréteur du venv."""
    args = [str(python), str(Path(__file__).resolve())] + sys.argv[1:]
    if os.name == "nt":
        sys.exit(subprocess.run(args, check=False).returncode)
    os.execv(str(python), args)


def in_venv():
    try:
        return Path(sys.prefix).resolve() == VENV.resolve()
    except OSError:
        return False


REQUIREMENTS = ROOT / "requirements.txt"


def paquets_manquants(fichier=REQUIREMENTS):
    """Paquets de requirements.txt absents de l'interpréteur courant (nom de distribution, pas de module)."""
    from importlib.metadata import PackageNotFoundError, version

    out = []
    for ligne in Path(fichier).read_text(encoding="utf-8").splitlines():
        nom = re.split(r"[<>=!~ ;\[]", ligne.split("#")[0].strip(), maxsplit=1)[0]
        if not nom or nom.startswith("-"):  # vide, commentaire, ou option (-r fichier, -e .)
            continue
        try:
            version(nom)
        except PackageNotFoundError:
            out.append(nom)
    return out


def verifier_installation():
    """Le projet ne tourne que dans son venv (.venv, créé par installer.sh / installer.ps1) : hors du venv, s'y
    relance ; venv absent, ou paquet de requirements.txt manquant : renvoie vers le script d'installation.
    Renvoie True si tout est là."""
    if os.name == "nt":
        installer, python = "powershell -ExecutionPolicy Bypass -File installer.ps1", r".venv\Scripts\python.exe"
    else:
        installer, python = "sh installer.sh", ".venv/bin/python"
    if not in_venv():
        if venv_python().exists():
            _reexec(venv_python())
        print(
            f"Le projet se lance dans son environnement virtuel (.venv), absent.\n"
            f"Crée-le depuis la racine du dépôt : {installer}\npuis lance : {python} lanceur.py",
            file=sys.stderr,
        )
        return False
    manque = paquets_manquants()
    if not manque:
        return True
    print(
        f"Paquets manquants : {', '.join(manque)}.\nInstalle-les depuis la racine du dépôt : {installer}\n"
        f"puis lance : {python} lanceur.py",
        file=sys.stderr,
    )
    return False


def run_menu(state, names, ctypes, sets=None, pt_input=None, pt_output=None, keywords=()):
    """Menu Outils de l'atelier : un outil (↑ ↓), ses options, son aide. Renvoie la commande à lancer (liste) ou
    None (Échap : retour à l'accueil). Garde dans `state` l'outil et les options saisies, pour le retour."""
    from prompt_toolkit import Application
    from prompt_toolkit.completion import Completer, Completion
    from prompt_toolkit.data_structures import Point
    from prompt_toolkit.filters import has_focus
    from prompt_toolkit.formatted_text import FormattedText
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.layout import Dimension, Float, FloatContainer, HSplit, Layout, VSplit, Window
    from prompt_toolkit.layout.controls import FormattedTextControl
    from prompt_toolkit.layout.menus import CompletionsMenu
    from prompt_toolkit.mouse_events import MouseEventType
    from prompt_toolkit.styles import Style
    from prompt_toolkit.widgets import Frame, TextArea

    sel = {"i": min(max(int(state.get("script", 0)), 0), len(SCRIPTS) - 1)}
    result = {"cmd": None}

    def cur():
        return SCRIPTS[sel["i"]]

    # --- Autocomplétion ---------------------------------------------------
    set_codes = list(sets or [])

    def sets_config_completions(before):
        toks = before.split()
        trailing = before.endswith(" ") or not toks
        done = toks if trailing else toks[:-1]
        word = "" if trailing else toks[-1]
        if not done:
            cands = [
                ("liste", "affiche la configuration"),
                ("favori", "sets privilégiés"),
                ("interdit", "sets déconseillés (dernier recours)"),
                ("banni", "sets en dernier recours absolu"),
                ("terrains", "set des terrains de base"),
                ("reinitialiser", "valeurs par défaut"),
            ]
        elif done[0] in ("favori", "interdit", "banni") and len(done) == 1:
            cands = [("ajouter", ""), ("retirer", "")]
        elif done[0] in ("favori", "interdit", "banni"):
            if done[1] == "retirer":
                from controleurs.config import load_config

                key = {"favori": "favoris", "interdit": "interdits", "banni": "bannis"}[done[0]]
                try:
                    cur = load_config()[key]
                except SystemExit:  # sets_config.json invalide : pas de complétion
                    cur = []
                cands = [(c, "actuellement") for c in cur if c not in done[2:]]
            else:
                cands = [(c, "") for c in set_codes if c not in done[2:]]
                cands.append(("--position", "rang dans la liste (1 = premier)"))
        elif done[0] == "terrains" and len(done) == 1:
            cands = [(c, "") for c in set_codes]
        else:
            cands = []
        for c, meta in cands:
            if c.lower().startswith(word.lower()):
                yield Completion(c, start_position=-len(word), display_meta=meta)

    value_lists = valeurs_des_options(ctypes, keywords)

    class ArgsCompleter(Completer):
        def get_completions(self, document, _complete_event):
            before = document.text_before_cursor
            if cur()["entree"] == "sets":
                yield from sets_config_completions(before)
                return
            m = re.search(r"--commander\s+(\"?)([^\"]*)$", before)
            if m:
                raw = m.group(0).split(None, 1)[1] if len(m.group(0).split(None, 1)) > 1 else ""
                for text, shown in commander_completions(m.group(2), names):
                    yield Completion(text, start_position=-len(raw), display=shown)
                return
            vals = option_values(before, value_lists)
            if vals:
                raw, hits = vals
                for text, v in hits:
                    yield Completion(text, start_position=-len(raw), display=v)
                return
            word = re.search(r"(\S*)$", before).group(1)
            if word and not word.startswith("-"):
                return
            used = [t for t in split_args(before) if t.startswith("--")]
            for opt, arg, desc, rep in options(cur()):
                if opt.startswith(word) and (rep or opt not in used):
                    yield Completion(opt, start_position=-len(word), display_meta=(arg + "  " if arg else "") + desc)

    # --- Widgets ------------------------------------------------------------
    # wrap_lines=False : sinon le texte qui remplit le cadre passe sur une 2e ligne invisible, le
    # curseur n'a plus de position et le menu de complétion s'ouvre en haut à gauche du terminal.
    args_box = TextArea(
        text=state.get("args", ""),
        height=1,
        multiline=False,
        wrap_lines=False,
        completer=ArgsCompleter(),
        complete_while_typing=True,
        prompt="  ",
        style="class:input",
    )

    def script_list_text():
        frags = []
        for i, s in enumerate(SCRIPTS):
            if i == sel["i"]:
                frags.append(("class:sel", f" ▶ {s['label']:<28}{s['entree']:<16}\n"))
            else:
                frags.append(("", f"   {s['label']:<28}{s['entree']:<16}\n"))
        return FormattedText(frags)

    script_list = Window(
        FormattedTextControl(script_list_text, focusable=True, show_cursor=False),
        height=len(SCRIPTS),
        style="class:list",
    )

    def help_text():
        s = cur()
        used = {t for t in split_args(args_box.text) if t.startswith("--")}
        frags = [
            ("class:h1", f" {s['label']} — {s['entree']}\n"),
            ("", f" {s['desc']}\n\n"),
            ("class:h2", " Options\n"),
        ]
        for opt, arg, desc, _rep in options(s):
            on = opt in used
            frags.append(("class:on" if on else "", f" {'✔' if on else ' '} "))
            frags.append(("class:opt", f"{opt}{(' ' + arg) if arg else ''}\n"))
            frags.append(("class:desc", f"     {desc}\n"))
        frags.append(("", "\n"))
        frags.append(("class:h2", " Commande\n"))
        frags.append(("class:cmd", " " + preview(build_command(s, args_box.text)) + "\n"))
        return FormattedText(frags)

    # Défilement de l'aide (colonne de droite) : PgUp/PgDn, Ctrl+Haut/Bas, molette.
    # Le curseur virtuel du contrôle indique la ligne à garder visible.
    scroll = {"y": 0, "n": 1}

    def help_text_counted():
        ft = help_text()
        scroll["n"] = max(1, sum(t.count("\n") for _, t in ft))
        scroll["y"] = min(max(scroll["y"], 0), scroll["n"] - 1)
        return ft

    def help_mouse(event):
        if event.event_type == MouseEventType.SCROLL_DOWN:
            scroll["y"] = min(scroll["y"] + 3, scroll["n"] - 1)
        elif event.event_type == MouseEventType.SCROLL_UP:
            scroll["y"] = max(scroll["y"] - 3, 0)
        else:
            return NotImplemented
        return None

    class HelpControl(FormattedTextControl):
        def mouse_handler(self, mouse_event):
            return help_mouse(mouse_event)

    help_win = Window(
        HelpControl(help_text_counted, show_cursor=False, get_cursor_position=lambda: Point(0, scroll["y"])),
        wrap_lines=True,
    )

    def label(text):
        return Window(FormattedTextControl(FormattedText([("class:label", text)])), height=1)

    left = HSplit(
        [
            label(" 1. Outil  (↑ ↓)"),
            Frame(script_list),
            label(" 2. Options  (Tab = autocomplétion)"),
            Frame(args_box),
            Window(height=Dimension(weight=1)),
        ],
        width=Dimension(weight=5),
    )
    right = Frame(help_win, title="Aide de l'outil", width=Dimension(weight=6))
    footer = Window(
        FormattedTextControl(
            FormattedText(
                [
                    (
                        "class:foot",
                        (
                            " Entrée = suivant / lancer · Maj+Tab = précédent · Tab = complétion"
                            " · PgUp/PgDn ou molette = défiler l'aide · F5 = lancer · Échap = accueil "
                        ),
                    )
                ]
            )
        ),
        height=1,
    )
    body = VSplit([left, right])
    root = FloatContainer(
        content=HSplit([body, footer]),
        floats=[Float(xcursor=True, ycursor=True, content=CompletionsMenu(max_height=10, scroll_offset=1))],
    )

    def focus_next(app, step):
        order = [script_list, args_box.window]
        cur_ctrl = app.layout.current_window
        i = order.index(cur_ctrl) if cur_ctrl in order else 0
        app.layout.focus(order[(i + step) % len(order)])

    kb = KeyBindings()

    def keep():
        state.update({"script": sel["i"], "args": args_box.text})

    def launch(event):
        keep()
        result["cmd"] = build_command(cur(), args_box.text)
        event.app.exit()

    @kb.add("f5")
    def _(event):
        launch(event)

    @kb.add("escape", eager=True)
    @kb.add("c-c")
    @kb.add("c-q")
    def _(event):
        keep()
        event.app.exit()

    @kb.add("up", filter=has_focus(script_list))
    def _(_event):
        sel["i"] = (sel["i"] - 1) % len(SCRIPTS)
        args_box.text = ""

    @kb.add("down", filter=has_focus(script_list))
    def _(_event):
        sel["i"] = (sel["i"] + 1) % len(SCRIPTS)
        args_box.text = ""

    @kb.add("enter", filter=has_focus(script_list))
    @kb.add("tab", filter=has_focus(script_list))
    def _(event):
        focus_next(event.app, 1)

    @kb.add("enter", filter=has_focus(args_box))
    def _(event):
        buf = args_box.buffer
        if buf.complete_state and buf.complete_state.current_completion:
            buf.complete_state = None  # valide la complétion choisie
            return
        launch(event)

    def scroll_help(delta):
        scroll["y"] = min(max(scroll["y"] + delta, 0), scroll["n"] - 1)

    @kb.add("pagedown")
    @kb.add("c-down")
    def _(_event):
        scroll_help(8)

    @kb.add("pageup")
    @kb.add("c-up")
    def _(_event):
        scroll_help(-8)

    @kb.add("s-tab")
    def _(event):
        focus_next(event.app, -1)

    @kb.add("space", filter=has_focus(args_box))
    def _(_event):
        from vues.atelier import espace

        espace(args_box.buffer)

    @kb.add("tab", filter=has_focus(args_box))
    def _(_event):
        buf = args_box.buffer
        if buf.complete_state:
            buf.complete_next()
        else:
            buf.start_completion(select_first=True)

    style = Style.from_dict(
        {
            "label": "bold ansicyan",
            "sel": "reverse bold",
            "h1": "bold ansimagenta",
            "h2": "bold ansicyan",
            "opt": "ansigreen",
            "desc": "ansibrightblack",
            "on": "bold ansigreen",
            "cmd": "ansiyellow",
            "warn": "ansired",
            "foot": "reverse",
            "input": "",
            "frame.border": "ansibrightblack",
        }
    )
    app = Application(
        layout=Layout(root, focused_element=script_list),
        key_bindings=kb,
        style=style,
        full_screen=True,
        mouse_support=True,
        input=pt_input,
        output=pt_output,
    )
    app.run()
    return result["cmd"]


def valeurs_des_options(ctypes, keywords):
    """{option : valeurs proposées} pour l'autocomplétion des options (outils et fiche de deck)."""
    from equilibrage import CARD_TYPES
    from styles import STYLES

    return {
        "--tribal": ctypes,
        "--type": CARD_TYPES,
        "--mot-cle": sorted(set(CARD_TYPES) | set(keywords)),
        "--style": list(STYLES),
    }


def run_entry(cmd):
    """Lance une entrée dans ce processus ; un arrêt (sys.exit avec message, Ctrl+C) ou une erreur inattendue
    (diagnostic et trace affichés) revient à l'appelant avec un code au lieu de quitter le lanceur."""
    try:
        # importé ici : une config invalide (sys.exit à l'import) revient au menu au lieu de quitter le lanceur
        from controleurs.entrees import ENTREES

        code = ENTREES[cmd[0]](cmd[1:])
    except SystemExit as e:
        if isinstance(e.code, str):
            print(e.code, file=sys.stderr)
        code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    except KeyboardInterrupt:
        print("\nInterrompu.")
        code = 130
    except Exception as e:
        from controleurs import deck

        deck.unexpected_error(f"Entrée « {cmd[0]} »", e)
        code = 1
    return code or 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not verifier_installation():  # menu ou entrée seule : toujours dans le venv du projet
        sys.exit(1)
    if argv and not argv[0].startswith("-"):
        # sans menu : lanceur.py <entrée> [options]
        from controleurs.entrees import ENTREES

        if argv[0] not in ENTREES:
            sys.exit(f"Entrée inconnue : {argv[0]} (entrées : {', '.join(ENTREES)})")
        # pas d'historique ici (comme un script lancé seul avant) : la relance historise elle-même chaque deck
        sys.exit(run_entry(argv))
    atelier()


def lancer(cmd):
    """Lance une entrée depuis l'atelier, l'historise (vault, relance) et attend Entrée. Rend False si on quitte."""
    print("\n$ " + preview(cmd) + "\n", flush=True)
    from controleurs import deck

    deck.log(cmd)
    run_entry(cmd)
    try:
        rep = input("\nEntrée = retour à l'atelier, q = quitter : ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        return False
    return rep not in ("q", "quit", "quitter")


def infos_deck(nom, oracle, find, cache):
    """Lignes du résumé d'un deck à l'accueil, calculées une fois par passage sur l'accueil (cache)."""
    if nom not in cache:
        import atelier as at
        from controleurs import atelier as ca

        f = ca.fiche(nom, oracle, find)
        r = ca.resume(nom, find)
        passage = ca.dernier_passage(nom)
        cache[nom] = [
            f"Commandant : {' ; '.join(f['commandant']) or '(inconnu)'}",
            "Buts : " + (" · ".join(at.but_texte(b) for b in f["buts"]) or "(aucun)"),
            f"{r['cartes']} cartes · {r['terrains']} terrains · MV moy. {at.mv_moyenne(r['mvs']):.2f}",
            "Dernier passage : " + (f"{passage[0]} ({passage[1]})" if passage else "jamais"),
        ]
    return cache[nom]


def atelier():
    """Accueil (decks, nouveau deck, Outils) puis fiche du deck choisi ; chaque action revient à la fiche, Échap
    remonte."""
    import atelier as at
    import fiche as fi
    from controleurs import atelier as ca
    from vues import atelier as va

    ca.migrer_si_absent()
    print("Chargement de l'index (noms de cartes)...", flush=True)
    names, ctypes, sets, kws = load_card_data()
    oracle, _alias, find = ca.index()
    # options de la fiche : ni celles d'un seul lancement, ni le commandant ni les buts (champs à part)
    sauf = fi.EXECUTION | {"--commander", *fi.AVEC_NOM.values(), *(f"--{k}" for k in fi.ANCIENS)}
    aides = {
        "commandants": names,
        "types": ctypes,
        "mots": sorted(set(kws)),
        "options": [o for o in options({"entree": "chaine"}) if o[0] not in sauf],
        "valeurs": valeurs_des_options(ctypes, kws),
    }
    outils, choisi = {}, None
    while True:
        cache = {}
        decks = ca.liste_decks()
        choix = va.accueil(
            at.AccueilSession(decks, choisi), lambda nom, cache=cache: infos_deck(nom, oracle, find, cache)
        )
        if choix is None:
            return
        kind, nom = choix
        if kind == "outils":
            cmd = run_menu(outils, names, ctypes, sets, keywords=kws)
            outils.pop("args", None)
            if cmd and not lancer(cmd):
                return
            continue
        ajouter = False
        if kind == "nouveau":
            nom = nouveau_deck([d["nom"] for d in decks], aides, find)
            if nom is None:
                continue
            ajouter = True  # un deck neuf commence par ses cartes
        choisi = nom
        if not fiche_deck(nom, oracle, find, aides, ajouter=ajouter):
            return


def nouveau_deck(existants, aides, find):
    """Formulaire du nouveau deck jusqu'à un nom et un commandant acceptés (deck créé, nom rendu) ou Échap (None)."""
    import atelier as at
    from controleurs import atelier as ca
    from vues import atelier as va

    message = ""
    while True:
        saisie = va.nouveau(aides, message)
        if saisie is None:
            return None
        try:
            nom, f = at.nouveau_deck(*saisie, existants, find)
            ca.creer(nom, f)
        except ValueError as e:
            message = str(e)
        else:
            return nom


def fiche_deck(nom, oracle, find, aides, *, ajouter=False):
    """Fiche du deck et ses actions (ajout de cartes compris) ; rend False si l'utilisateur quitte l'atelier."""
    import atelier as at
    from controleurs import atelier as ca
    from controleurs.entrees import PARSEURS
    from vues import atelier as va

    session = at.FicheSession(nom, ca.fiche(nom, oracle, find), find, lambda f: ca.enregistrer(nom, f))
    while True:
        action = at.AJOUT[0] if ajouter else va.fiche(session, ca.resume(nom, find)["mvs"], aides)
        ajouter = False
        if action is None:
            return True
        if action == at.AJOUT[0]:
            print("Préparation de l'ajout de cartes (synergie)...", flush=True)
            va.ajout(ca.ajout(nom, session.fiche, oracle, find))
            continue
        entree = at.ACTIONS[action][0]
        try:
            cmd = at.commande(action, session.fiche, ca.chemin(nom, entree), PARSEURS[entree]())
        except ValueError as e:
            session.message = str(e)
            continue
        if not lancer(cmd):
            return False
        # l'action a pu écrire la fiche (écran des catégories de l'équilibrage : --sans-categorie) : relue, sinon
        # la commande suivante reprendrait les anciennes options et le prochain changement les effacerait
        session.fiche = ca.fiche(nom, oracle, find)


if __name__ == "__main__":
    main()
