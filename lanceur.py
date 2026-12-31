#!/usr/bin/env python3
"""lanceur.py — seule entrée du programme : l'atelier en terminal, ou une entrée lancée sans écran.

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

import functools
import os
import re
import shlex
import subprocess
import sys
from collections.abc import Callable, Iterable, Iterator, Sequence
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import TYPE_CHECKING, Any

ROOT = Path(__file__).resolve().parent
# Les scripts sont dans <racine>/src (sinon, à côté du lanceur).
HERE = ROOT / "src" if (ROOT / "src").is_dir() else ROOT
sys.path.insert(0, str(HERE))  # scryfall_bulk, equilibrage... importés par le menu
import atelier as at
import generation as gen
from atelier import commander_completions, option_values
from controleurs import atelier as ca
from controleurs import config, deck
from controleurs.entrees import ENTREES, PARSEURS
from vues import atelier as va
from vues import messages as vm
from vues.atelier import espace

if TYPE_CHECKING:
    from prompt_toolkit.application import Application
    from prompt_toolkit.completion import CompleteEvent, Completion
    from prompt_toolkit.document import Document
    from prompt_toolkit.input import Input
    from prompt_toolkit.key_binding import KeyBindings, KeyPressEvent
    from prompt_toolkit.layout import FloatContainer, Window
    from prompt_toolkit.mouse_events import MouseEvent
    from prompt_toolkit.output import Output
    from prompt_toolkit.widgets import TextArea

# alias : évalués seulement par mypy, prompt_toolkit manque hors venv du lanceur
type Appli = Application[Any]
type Clavier = KeyBindings
type Evenement = KeyPressEvent
type Fenetre = Window
type Flottants = FloatContainer
type Champ = TextArea
type Doc = Document
type EvenementCompletion = CompleteEvent
type Propositions = Iterator[Completion]
type EvenementSouris = MouseEvent
type Entree = Input
type Sortie = Output
type Carte = dict[str, Any]
type Find = Callable[[str], Carte | None]
# (style, texte) : texte mis en forme de prompt_toolkit
type Fragments = list[tuple[str, str]]
# (option, argument, description, répétable), lue dans le parseur d'une entrée
type Option = tuple[str, str, str, bool]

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
        "entree": "web",
        "label": "Atelier dans le navigateur",
        "desc": "Page locale (serveur, Ctrl+C pour arrêter) : la liste des decks de decklist/ et de originaux/, "
        "avec leur état (en cours ou prêt) et leur dernier passage, un nouveau deck, et la fiche de chaque deck "
        "(commandant, buts, options : enregistrés dans config/decks.json comme dans l'atelier).",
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


def split_args(text: str) -> list[str]:
    """Arguments d'une ligne d'options tapée : découpage shell, mot par mot si les guillemets sont mal fermés ; guillemets extérieurs retirés."""
    try:
        parts = shlex.split(text, posix=(os.name != "nt"))
    except ValueError:
        parts = text.split()
    return [p[1:-1] if len(p) >= 2 and p[0] == p[-1] and p[0] in "\"'" else p for p in parts]


_OPTIONS: dict[str, list[Option]] = {}


def options(script: dict[str, str]) -> list[Option]:
    """Options affichées et complétées pour une entrée, lues dans son parseur (controleurs/entrees.py PARSEURS) :
    une seule source pour l'aide de l'atelier et celle de --help ; script : {"entree": nom}. La chaîne passe ses
    options à la manabase : elle montre celles de la manabase (avec leur aide), puis les siennes."""
    e = script["entree"]
    if e not in _OPTIONS:
        # l'atelier ajoute --interactif lui-même à la chaîne et à la manabase : inutile de le proposer
        sauf = ("--interactif",) if e in ("chaine", "manabase") else ()
        fabriques = [PARSEURS["manabase"], PARSEURS["chaine"]] if e == "chaine" else [PARSEURS[e]]
        _OPTIONS[e] = at.options_des_parseurs([f() for f in fabriques if f], sauf)
    return _OPTIONS[e]


def build_command(script: dict[str, str], args_text: str) -> list[str]:
    """[entrée, options...] d'un outil : lancée par controleurs/entrees.py dans ce processus."""
    return [script["entree"], *split_args(args_text)]


def preview(cmd: Sequence[str]) -> str:
    """Ligne de commande affichée pour cmd (lanceur.py puis les arguments, entre guillemets s'il le faut)."""
    parts = cmd
    return "lanceur.py " + " ".join(shlex.quote(p) if re.search(r"[\s\"']", p) else p for p in parts)


# ---------------------------------------------------------------------------
# Interface
# ---------------------------------------------------------------------------

VENV = ROOT / ".venv"


def venv_python() -> Path:
    """Interpréteur Python du venv du projet (Windows ou autre système)."""
    return VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def _reexec(python: Path) -> None:
    """Relance le lanceur avec l'interpréteur du venv."""
    args = [str(python), str(Path(__file__).resolve())] + sys.argv[1:]
    if os.name == "nt":
        sys.exit(subprocess.run(args, check=False).returncode)
    os.execv(str(python), args)


def in_venv() -> bool:
    """Vrai si ce processus tourne dans le venv du projet."""
    try:
        return Path(sys.prefix).resolve() == VENV.resolve()
    except OSError:
        return False


REQUIREMENTS = ROOT / "requirements.txt"


def paquets_manquants(fichier: Path = REQUIREMENTS) -> list[str]:
    """Paquets de requirements.txt absents de l'interpréteur courant (nom de distribution, pas de module)."""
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


def verifier_installation() -> bool:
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
        vm.erreur(
            f"Le projet se lance dans son environnement virtuel (.venv), absent.\n"
            f"Crée-le depuis la racine du dépôt : {installer}\npuis lance : {python} lanceur.py"
        )
        return False
    manque = paquets_manquants()
    if not manque:
        return True
    vm.erreur(
        f"Paquets manquants : {', '.join(manque)}.\nInstalle-les depuis la racine du dépôt : {installer}\n"
        f"puis lance : {python} lanceur.py"
    )
    return False


# outil sets : premier mot (commande) et listes de sets à compléter, avec leur clé dans sets_config.json
SETS_COMMANDES = [
    ("liste", "affiche la configuration"),
    ("favori", "sets privilégiés"),
    ("interdit", "sets déconseillés (dernier recours)"),
    ("banni", "sets en dernier recours absolu"),
    ("terrains", "set des terrains de base"),
    ("reinitialiser", "valeurs par défaut"),
]
SETS_LISTES = {"favori": "favoris", "interdit": "interdits", "banni": "bannis"}


def completions_sets(before: str, set_codes: Iterable[str]) -> tuple[str, list[tuple[str, str]]]:
    """(mot en cours, [(texte, aide)]) de l'outil sets : commande, puis ajouter / retirer, puis codes de set
    (ceux de la liste pour retirer, lus dans config/sets_config.json)."""
    toks = before.split()
    trailing = before.endswith(" ") or not toks
    done = toks if trailing else toks[:-1]
    word = "" if trailing else toks[-1]
    if not done:
        cands = SETS_COMMANDES
    elif done[0] in SETS_LISTES and len(done) == 1:
        cands = [("ajouter", ""), ("retirer", "")]
    elif done[0] in SETS_LISTES and done[1] == "retirer":
        try:
            actuels = config.load_config()[SETS_LISTES[done[0]]]
        except SystemExit:  # sets_config.json invalide : pas de complétion
            actuels = []
        cands = [(c, "actuellement") for c in actuels if c not in done[2:]]
    elif done[0] in SETS_LISTES:
        cands = [(c, "") for c in set_codes if c not in done[2:]]
        cands.append(("--position", "rang dans la liste (1 = premier)"))
    elif done[0] == "terrains" and len(done) == 1:
        cands = [(c, "") for c in set_codes]
    else:
        cands = []
    return word, [(c, meta) for c, meta in cands if c.lower().startswith(word.lower())]


def completions_outil(
    script: dict[str, str],
    before: str,
    names: dict[str, Carte],
    value_lists: dict[str, list[str]],
    set_codes: Iterable[str],
) -> list[dict[str, Any]]:
    """Complétions du champ d'options d'un outil, en arguments de Completion : outil sets, commandant après
    --commander, valeurs de l'option en cours, sinon options de l'outil pas encore données (répétables comprises)."""
    if script["entree"] == "sets":
        word, cands = completions_sets(before, set_codes)
        return [{"text": c, "start_position": -len(word), "display_meta": meta} for c, meta in cands]
    m = re.search(r"--commander\s+(\"?)([^\"]*)$", before)
    if m:
        raw = m.group(0).split(None, 1)[1] if len(m.group(0).split(None, 1)) > 1 else ""
        return [
            {"text": text, "start_position": -len(raw), "display": shown}
            for text, shown in commander_completions(m.group(2), names)
        ]
    vals = option_values(before, value_lists)
    if vals:
        raw, hits = vals
        return [{"text": text, "start_position": -len(raw), "display": v} for text, v in hits]
    # \S*$ trouve toujours (vide au besoin) : le "" ne sert qu'à mypy
    word = m.group(1) if (m := re.search(r"(\S*)$", before)) else ""
    if word and not word.startswith("-"):
        return []
    used = [t for t in split_args(before) if t.startswith("--")]
    return [
        {"text": opt, "start_position": -len(word), "display_meta": (arg + "  " if arg else "") + desc}
        for opt, arg, desc, rep in options(script)
        if opt.startswith(word) and (rep or opt not in used)
    ]


def aide_outil(s: dict[str, str], args_text: str) -> Fragments:
    """Colonne de droite du menu Outils : description de l'outil, ses options (✔ celles données), la commande."""
    used = {t for t in split_args(args_text) if t.startswith("--")}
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
    frags.append(("class:cmd", " " + preview(build_command(s, args_text)) + "\n"))
    return frags


class _Defilement:
    """Défilement de l'aide (PgUp/PgDn, Ctrl+Haut/Bas, molette) : y, ligne à garder visible (curseur virtuel du
    contrôle) ; n, lignes de l'aide au dernier affichage."""

    def __init__(self) -> None:
        self.y, self.n = 0, 1

    def compter(self, frags: Fragments) -> Fragments:
        self.n = max(1, sum(t.count("\n") for _, t in frags))
        self.y = min(max(self.y, 0), self.n - 1)
        return frags

    def bouger(self, delta: int) -> None:
        self.y = min(max(self.y + delta, 0), self.n - 1)


def liste_outils(i: int) -> Fragments:
    """Liste des outils du menu Outils, l'outil i choisi."""
    return [
        ("class:sel", f" ▶ {s['label']:<28}{s['entree']:<16}\n")
        if k == i
        else ("", f"   {s['label']:<28}{s['entree']:<16}\n")
        for k, s in enumerate(SCRIPTS)
    ]


def _mise_en_page(script_list: Fenetre, args_box: Champ, help_win: Fenetre) -> Flottants:
    """Menu Outils : outil et options à gauche, aide à droite, touches en bas, menu de complétion au curseur."""
    from prompt_toolkit.formatted_text import FormattedText
    from prompt_toolkit.layout import Dimension, Float, FloatContainer, HSplit, VSplit, Window
    from prompt_toolkit.layout.controls import FormattedTextControl
    from prompt_toolkit.layout.menus import CompletionsMenu
    from prompt_toolkit.widgets import Frame

    def label(text: str) -> Fenetre:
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
    return FloatContainer(
        content=HSplit([body, footer]),
        floats=[Float(xcursor=True, ycursor=True, content=CompletionsMenu(max_height=10, scroll_offset=1))],
    )


MENU_STYLE = {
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


class _Menu:
    """État du menu Outils : outil choisi (i), champ d'options, commande rendue (result) ; state garde l'outil et
    les options saisies pour le retour au menu."""

    def __init__(self, state: dict[str, Any]) -> None:
        self.state = state
        self.result: list[str] | None = None
        self.args_box: Champ  # créé par run_menu, qui a besoin du menu pour sa complétion
        self.i = min(max(int(state.get("script", 0)), 0), len(SCRIPTS) - 1)

    def cur(self) -> dict[str, str]:
        return SCRIPTS[self.i]

    def keep(self) -> None:
        self.state.update({"script": self.i, "args": self.args_box.text})

    def launch(self, event: Evenement) -> None:
        self.keep()
        self.result = build_command(self.cur(), self.args_box.text)
        event.app.exit()

    def quitter(self, event: Evenement) -> None:
        self.keep()
        event.app.exit()

    def changer(self, pas: int) -> None:
        self.i = (self.i + pas) % len(SCRIPTS)
        self.args_box.text = ""


def _focus_suivant(app: Appli, ordre: Sequence[Fenetre], pas: int) -> None:
    """Entrée, Tab, Maj+Tab : zone suivante ou précédente (liste des outils, champ d'options)."""
    i = ordre.index(app.layout.current_window) if app.layout.current_window in ordre else 0
    app.layout.focus(ordre[(i + pas) % len(ordre)])


def _touches_menu(m: _Menu, script_list: Fenetre, defil: _Defilement) -> Clavier:
    """Touches du menu Outils : ↑ ↓ outil, Entrée zone suivante puis lancer, F5 lancer, PgUp/PgDn aide,
    Tab complétion dans le champ, Échap accueil."""
    from prompt_toolkit.filters import has_focus
    from prompt_toolkit.key_binding import KeyBindings

    kb = KeyBindings()
    ordre = [script_list, m.args_box.window]
    dans_liste, dans_champ = has_focus(script_list), has_focus(m.args_box)
    kb.add("f5")(m.launch)
    for t in ("c-q", "c-c"):
        kb.add(t)(m.quitter)
    kb.add("escape", eager=True)(m.quitter)
    kb.add("up", filter=dans_liste)(lambda _e: m.changer(-1))
    kb.add("down", filter=dans_liste)(lambda _e: m.changer(1))
    for t in ("tab", "enter"):
        kb.add(t, filter=dans_liste)(lambda e: _focus_suivant(e.app, ordre, 1))

    @kb.add("enter", filter=dans_champ)
    def _(event: Evenement) -> None:
        if not va.completion_validee(m.args_box.buffer):
            m.launch(event)

    for touches, delta in ((("c-down", "pagedown"), 8), (("c-up", "pageup"), -8)):
        for t in touches:
            kb.add(t)(lambda _e, d=delta: defil.bouger(d))
    kb.add("s-tab")(lambda e: _focus_suivant(e.app, ordre, -1))
    kb.add("space", filter=dans_champ)(lambda _e: espace(m.args_box.buffer))
    kb.add("tab", filter=dans_champ)(lambda _e: va.tab_completion(m.args_box.buffer))
    return kb


def run_menu(
    state: dict[str, Any],
    names: dict[str, Carte],
    ctypes: Iterable[str],
    sets: Iterable[str] | None = None,
    pt_input: Entree | None = None,
    pt_output: Sortie | None = None,
    keywords: Iterable[str] = (),
) -> list[str] | None:
    """Menu Outils de l'atelier : un outil (↑ ↓), ses options, son aide. Renvoie la commande à lancer (liste) ou
    None (Échap : retour à l'accueil). Garde dans `state` l'outil et les options saisies, pour le retour."""
    from prompt_toolkit import Application
    from prompt_toolkit.completion import Completer, Completion
    from prompt_toolkit.data_structures import Point
    from prompt_toolkit.formatted_text import FormattedText
    from prompt_toolkit.layout import Layout, Window
    from prompt_toolkit.layout.controls import FormattedTextControl
    from prompt_toolkit.mouse_events import MouseEventType
    from prompt_toolkit.styles import Style
    from prompt_toolkit.widgets import TextArea

    m = _Menu(state)
    set_codes = list(sets or [])
    value_lists = at.valeurs_des_options(ctypes, keywords)

    class ArgsCompleter(Completer):
        def get_completions(self, document: Doc, _complete_event: EvenementCompletion) -> Propositions:
            for c in completions_outil(m.cur(), document.text_before_cursor, names, value_lists, set_codes):
                yield Completion(**c)

    # wrap_lines=False : sinon le texte qui remplit le cadre passe sur une 2e ligne invisible, le
    # curseur n'a plus de position et le menu de complétion s'ouvre en haut à gauche du terminal.
    m.args_box = TextArea(
        text=state.get("args", ""),
        height=1,
        multiline=False,
        wrap_lines=False,
        completer=ArgsCompleter(),
        complete_while_typing=True,
        prompt="  ",
        style="class:input",
    )
    script_list = Window(
        FormattedTextControl(lambda: FormattedText(liste_outils(m.i)), focusable=True, show_cursor=False),
        height=len(SCRIPTS),
        style="class:list",
    )
    defil = _Defilement()
    molette = {MouseEventType.SCROLL_DOWN: 3, MouseEventType.SCROLL_UP: -3}

    class HelpControl(FormattedTextControl):
        def mouse_handler(self, mouse_event: EvenementSouris) -> object:
            if mouse_event.event_type not in molette:
                return NotImplemented
            defil.bouger(molette[mouse_event.event_type])
            return None

    help_win = Window(
        HelpControl(
            lambda: FormattedText(defil.compter(aide_outil(m.cur(), m.args_box.text))),
            show_cursor=False,
            get_cursor_position=lambda: Point(0, defil.y),
        ),
        wrap_lines=True,
    )
    Application(
        layout=Layout(_mise_en_page(script_list, m.args_box, help_win), focused_element=script_list),
        key_bindings=_touches_menu(m, script_list, defil),
        style=Style.from_dict(MENU_STYLE),
        full_screen=True,
        mouse_support=True,
        input=pt_input,
        output=pt_output,
    ).run()
    return m.result


def run_entry(cmd: list[str]) -> int:
    """Lance une entrée dans ce processus ; un arrêt (sys.exit avec message, Ctrl+C) ou une erreur inattendue
    (diagnostic et trace affichés) revient à l'appelant avec un code au lieu de quitter le lanceur."""
    try:
        # importé ici : une config invalide (sys.exit à l'import) revient au menu au lieu de quitter le lanceur

        code = ENTREES[cmd[0]](cmd[1:])
    except SystemExit as e:
        if isinstance(e.code, str):
            vm.erreur(e.code)
        code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    except KeyboardInterrupt:
        vm.ecrire("\nInterrompu.")
        code = 130
    except Exception as e:
        deck.unexpected_error(f"Entrée « {cmd[0]} »", e)
        code = 1
    return code or 0


def main(argv: list[str] | None = None) -> None:
    """Vérifie l'installation, puis lance l'entrée nommée dans argv, ou l'atelier sans argument."""
    argv = sys.argv[1:] if argv is None else argv
    if not verifier_installation():  # menu ou entrée seule : toujours dans le venv du projet
        sys.exit(1)
    if argv and not argv[0].startswith("-"):
        # sans menu : lanceur.py <entrée> [options]

        if argv[0] not in ENTREES:
            sys.exit(f"Entrée inconnue : {argv[0]} (entrées : {', '.join(ENTREES)})")
        # pas d'historique ici (comme un script lancé seul avant) : la relance historise elle-même chaque deck
        sys.exit(run_entry(argv))
    atelier()


def lancer(cmd: list[str]) -> bool:
    """Lance une entrée depuis l'atelier, l'historise (vault, relance) et attend Entrée. Rend False si on quitte."""
    vm.ecrire("\n$ " + preview(cmd) + "\n")

    deck.log(cmd)
    run_entry(cmd)
    try:
        rep = input("\nEntrée = retour à l'atelier, q = quitter : ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        return False
    return rep not in ("q", "quit", "quitter")


def infos_deck(nom: str, oracle: dict[str, Carte], find: Find, cache: dict[str, list[str]]) -> list[str]:
    """Lignes du résumé d'un deck à l'accueil, calculées une fois par passage sur l'accueil (cache)."""
    if nom not in cache:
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


def atelier() -> None:
    """Accueil (decks, nouveau deck, Outils) puis fiche du deck choisi ; chaque action revient à la fiche, Échap
    remonte."""
    ca.migrer_si_absent()
    vm.ecrire("Chargement de l'index (noms de cartes)...")
    names, ctypes, sets, kws = cartes = ca.load_card_data()
    oracle, alias, find = ca.index()
    aides = ca.aides(cartes)
    outils: dict[str, Any] = {}
    choisi: str | None = None
    while True:
        cache: dict[str, list[str]] = {}
        decks = ca.liste_decks()
        choix = va.accueil(
            at.AccueilSession(decks, choisi), functools.partial(infos_deck, oracle=oracle, find=find, cache=cache)
        )
        if choix is None:
            return
        kind, nom = choix
        if kind == "web":  # l'atelier dans le navigateur ; Ctrl+C l'arrête et revient ici
            if not lancer(["web"]):
                return
            continue
        if kind == "outils":
            cmd = run_menu(outils, names, ctypes, sets, keywords=kws)
            outils.pop("args", None)
            if cmd and not lancer(cmd):
                return
            continue
        ajouter = False
        if kind == "nouveau":
            nom = nouveau_deck([d["nom"] for d in decks], aides, oracle, alias, find)
            ajouter = True  # un deck neuf commence par ses cartes
        if nom is None:  # nouveau deck abandonné (Échap) ; un deck choisi a toujours son nom
            continue
        choisi = nom
        if not fiche_deck(nom, oracle, find, aides, ajouter=ajouter):
            return


def nouveau_deck(
    existants: list[str], aides: dict[str, Any], oracle: dict[str, Carte], alias: dict[str, str], find: Find
) -> str | None:
    """Formulaire du nouveau deck jusqu'à un nom et un commandant acceptés (deck créé, nom rendu) ou Échap (None).
    Mécanique ou cartes essentielles remplies : deck généré (controleurs.atelier.generer), créé seulement si le
    joueur valide la proposition."""
    message = ""
    while True:
        saisie = va.nouveau(aides, message)
        if saisie is None:
            return None
        nom_tape, commandant, mecanique, essentielles = saisie
        try:
            nom, f = at.nouveau_deck(nom_tape, commandant, existants, find)
            lignes: list[str] = []
            if mecanique.strip() or essentielles.strip():
                vm.ecrire("Génération du deck (synergie, puis complément des sorts)...")
                f, cartes = ca.generer(nom, f, mecanique, essentielles, oracle, alias, find, aides)
                if not va.generation(f, cartes):
                    message = "génération annulée : rien n'a été écrit"
                    continue
                lignes = gen.lignes(cartes)
            ca.creer(nom, f, lignes)
        except ValueError as e:
            message = str(e)
        else:
            return nom


def fiche_deck(nom: str, oracle: dict[str, Carte], find: Find, aides: dict[str, Any], *, ajouter: bool = False) -> bool:
    """Fiche du deck et ses actions (ajout de cartes compris) ; rend False si l'utilisateur quitte l'atelier."""
    session = at.FicheSession(nom, ca.fiche(nom, oracle, find), find, lambda f: ca.enregistrer(nom, f))
    while True:
        session.a_valider = ca.chemin(nom, "homogeneise")
        action = at.AJOUT[0] if ajouter else va.fiche(session, ca.resume(nom, find)["mvs"], aides)
        ajouter = False
        if action is None:
            return True
        if action == at.AJOUT[0]:
            vm.ecrire("Préparation de l'ajout de cartes (synergie)...")
            va.ajout(ca.ajout(nom, session.fiche, oracle, find))
            continue
        entree = at.ACTIONS[action][0]
        try:
            parseur = PARSEURS[entree]
            if parseur is None:  # at.ACTIONS ne mène qu'à des entrées qui ont un parseur
                msg = f"action {action} : l'entrée {entree} n'a pas de parseur"
                raise TypeError(msg)
            cmd = at.commande(action, nom, session.fiche, ca.chemin(nom, entree), parseur())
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
