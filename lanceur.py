#!/usr/bin/env python3
"""
lanceur.py — seule entrée du programme : menu interactif en terminal, ou une entrée lancée sans menu.

    python3 lanceur.py                                   menu
    python3 lanceur.py <entrée> [options]                sans menu (entrées : controleurs/entrees.py)
    python3 lanceur.py chaine originaux/MonDeck.txt --no-clipboard
    python3 lanceur.py relance --dry

Écran en deux colonnes :
  à gauche   1. le script (↑ ↓)
             2. le fichier texte du deck, seulement pour les scripts qui en prennent un
                (Tab : les .txt de originaux/, ou de decklist/ pour l'équilibrage)
             3. les options (autocomplétion : options, noms de commandants,
                types de créature pour --tribal, codes de set)
  à droite   l'aide du script choisi : toutes ses options, celles déjà saisies
             sont cochées, plus la commande qui sera lancée.

Touches : PgUp/PgDn (ou Ctrl+Haut/Bas, ou molette) = défiler l'aide à droite ·
Entrée = champ suivant (dans les options : lancer) · Maj+Tab = champ
précédent · Tab = autocomplétion · F5 = lancer tout de suite · Échap / Ctrl+C = quitter.
Au retour d'un script, on revient au menu avec les mêmes saisies.

Ne tourne que dans le venv du projet (.venv, créé par installer.sh / installer.ps1) : lancé avec un autre
Python, le lanceur se relance dans .venv ; sans .venv, ou s'il y manque un paquet, il renvoie vers le script
d'installation. Les noms de commandants viennent du cache Scryfall :
lance d'abord l'entrée « Données Scryfall » (lanceur.py scryfall) si besoin.
"""

import argparse
import contextlib
import io
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Les scripts sont dans <racine>/src (sinon, à côté du lanceur).
HERE = ROOT / "src" if (ROOT / "src").is_dir() else ROOT
sys.path.insert(0, str(HERE))      # scryfall_bulk, equilibrage... importés par le menu
STATE_FILE = ROOT / "config" / "lanceur.json"          # options mémorisées du lanceur

# ---------------------------------------------------------------------------
# Entrées du menu ; leurs options et leurs aides sont lues dans le parseur argparse de chaque entrée
# (controleurs/entrees.py PARSEURS), voir options()
# ---------------------------------------------------------------------------
SCRIPTS = [
    {
        "entree": "chaine",
        "label": "Chaîne complète",
        "desc": "Mana base (terrains à cocher), équilibrage (retraits / ajouts à cocher), manabase refaite si "
                "l'équilibrage a changé des cartes, harmonisation des impressions, vault, et copie de la liste "
                "dans le presse-papier.",
        "deck": True,
    },
    {
        "entree": "manabase",
        "label": "Mana base",
        "desc": "Optimise les terrains du deck seulement (changements à cocher) : "
                "écrit rapports/<deck>.manabase_proposee.txt, sans équilibrage ; à la fin, « Valider ce deck ? » "
                "l'écrit dans decklist/ (impressions, vault).",
        "deck": True,
        "deck_dir": ("originaux", "decklist"),   # decklist/ : revoir les terrains d'une liste déjà finale
    },
    {
        "entree": "equilibrage",
        "label": "Équilibrage du deck",
        "desc": "Compte les cartes d'un deck de decklist/ par fonction (ramp, pioche, removal, balayages, "
                "thème, cœur) et écrit rapports/<deck>.equilibrage.txt avec les retraits / ajouts proposés. "
                "Avec --interactif, liste à cocher ; la liste modifiée est écrite dans rapports/ ; à la fin, « Valider ce deck ? » l'écrit dans decklist/ (impressions, vault).",
        "deck": True,
        "deck_dir": ("decklist", "originaux"),   # originaux/ : équilibrer avant la manabase
    },
    {
        "entree": "homogeneise",
        "label": "Homogénéiser les sets",
        "desc": "Minimise le nombre de sets différents dans la liste, "
                "basiques SOS, foils évités ; copie le résultat.",
        "deck": True,
        "deck_dir": ("decklist", "originaux"),   # seule, refait les impressions d'une liste finale
    },
    {
        "entree": "vault",
        "label": "Vault Obsidian",
        "desc": "Documente le deck dans le vault Obsidian (vault/) : options utilisées, "
                "liste par type avec liens Scryfall (rulings) et EDHREC, rapport de manabase.",
        "deck": True,
        "deck_dir": "decklist",                  # la note documente la liste finale, pas l'export brut
    },
    {
        "entree": "tts",
        "label": "Import Tabletop Simulator",
        "desc": "Choisit un deck de decklist/ (ou tape son nom dans les options), puis copie une étape "
                "à chaque Entrée : l'URL du dos de carte, la liste pour l'importeur TTS (commandant, deck, "
                "sideboard, jetons), puis la commande playmat (config/tts.json).",
        "deck": False,
    },
    {
        "entree": "relance",
        "label": "Relancer tous les decks",
        "desc": "Rejoue la chaîne complète (manabase -> équilibrage -> impressions -> vault) sur tous les decks de decklist/, "
                "avec les options de leur dernier lancement (historique).",
        "deck": False,
    },
    {
        "entree": "cartes-custom",
        "label": "Cartes personnalisées",
        "desc": "Liste et vérifie les cartes du dossier custom/ (un .txt par carte). "
                "Elles sont ajoutées automatiquement à l'index : utilisables comme "
                "commandant ou dans une decklist.",
        "deck": False,
    },
    {
        "entree": "sets",
        "label": "Sets favoris / interdits",
        "desc": "Ajoute ou retire des sets en favoris (privilégiés) ou interdits "
                "(dernier recours) pour l'homogénéisation. Tab complète les "
                "commandes et les codes de set.",
        "deck": False,
    },
    {
        "entree": "fiches",
        "label": "Fiches de deck (migration)",
        "desc": "Crée une fois config/decks.json : la fiche de chaque deck (commandant, buts, options) d'après "
                "les options mémorisées par ce menu ; --dry affiche sans écrire. Une fiche existante reste.",
        "deck": False,
    },
    {
        "entree": "apercu",
        "label": "Aperçu des impressions",
        "desc": "Page locale (serveur, Ctrl+C pour arrêter) : les cartes d'un deck de decklist/ dans leur "
                "impression actuelle (choisie / forcée / préférée / algo). Clic sur une carte : ses autres "
                "impressions, « Choisir » (tous les decks, ligne réécrite tout de suite), et l'état de chaque set "
                "(★ favori, ⛔ banni...). Mode « Jetons (tous les decks) » : forcer une impression de jeton "
                "ou laisser l'algo. Tape le nom du deck dans les options (sinon le premier).",
        "deck": False,
    },
    {
        "entree": "scryfall",
        "label": "Données Scryfall",
        "desc": "Télécharge / met à jour le fichier Scryfall (sous-dossier "
                "scryfall_data/) puis prépare l'index partagé utilisé par tous "
                "les autres scripts (autocomplétion comprise).",
        "deck": False,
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
    except Exception:
        return {}, [], [], []
    names, ctypes, sets, kws = {}, set(), set(), set()
    for ci in oracle.values():
        t = ci["type"]
        if (("Legendary" in t and ("Creature" in t or "Planeswalker" in t or "Background" in t))
                or "can be your commander" in ci["text"]):
            names[ci["name"].split(" // ")[0]] = ci
        if "Creature" in t and "—" in t:
            ctypes.update(w for w in t.split("—", 1)[1].split() if w.isalpha())
        sets.update(p["set"] for p in ci["prints"])
        kws.update(k.lower() for k in ci.get("kw", ()))
    return dict(sorted(names.items())), sorted(ctypes), sorted(sets), sorted(kws)


def commander_completions(text, cards):
    """[(texte inséré, texte affiché)] après --commander « text » ; cards : load_card_data()[0]. Un Background
    n'est proposé qu'en second ; « A ; » seulement après un A qui permet un second commandant, puis les seuls
    seconds permis avec A (décision de l'utilisateur)."""
    import regles_speciales as rs
    first, sep, rest = text.partition(";")
    key = rest if sep else text
    words = key.lower().split()
    if sep:
        a = cards.get(first.strip())
        if a is None or not rs.allows_second(a):
            return []
        hits = [n for n, c in cards.items() if n != first.strip() and all(w in n.lower() for w in words)
                and rs.pair_problem(a, c) is None]
    else:
        hits = [n for n, c in cards.items() if "Background" not in c["type"] and all(w in n.lower() for w in words)]
    hits.sort(key=lambda n: (not n.lower().startswith(key.strip().lower()), n))
    out = []
    for n in hits[:60]:
        if sep:
            out.append((f'"{first.strip()} ; {n}"', n))
        else:
            out.append((f'"{n}"', n))
            if rs.allows_second(cards[n]):
                out.append((f'"{n} ; ', f"{n} ; (second commandant)"))
    return out


def option_values(before, lists):
    """(texte à remplacer, valeurs proposées) quand le curseur suit une option à valeurs
    (--tribal, --mot-cle...) de `lists` ; None sinon."""
    m = re.search(r"(--[\w-]+)\s+(\"?)([^\"\s]*)$", before)
    if not m or m.group(1) not in lists:
        return None
    return m.group(2) + m.group(3), [v for v in lists[m.group(1)] if v.lower().startswith(m.group(3).lower())]


def split_args(text):
    try:
        parts = shlex.split(text, posix=(os.name != "nt"))
    except ValueError:
        parts = text.split()
    return [p[1:-1] if len(p) >= 2 and p[0] == p[-1] and p[0] in "\"'" else p
            for p in parts]


SOURCE_DIR = "originaux"       # decks d'origine (exports Moxfield avant modification) : dossier par défaut


def root_txt_files(folder=SOURCE_DIR):
    """Fichiers .txt d'un dossier de la racine (originaux/ par défaut), chemins relatifs, triés."""
    try:
        return sorted(f"{folder}/{p.name}" for p in (ROOT / folder).glob("*.txt") if p.is_file())
    except OSError:
        return []


def deck_dirs(script):
    """Dossiers où chercher le deck du script : "deck_dir" (un nom ou un tuple), originaux/ par défaut."""
    d = script.get("deck_dir", SOURCE_DIR)
    return (d,) if isinstance(d, str) else d


def deck_arg(name):
    """Chemin à proposer : relatif si on est dans la racine, sinon absolu."""
    return name if Path.cwd().resolve() == ROOT.resolve() else str(ROOT / name)


def load_state():
    try:
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        if not isinstance(state, dict):
            raise ValueError("objet JSON attendu")
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:  # options mémorisées perdues, mais le menu reste utilisable : avertir
        print(f"Avertissement : état du lanceur illisible, options mémorisées ignorées ({STATE_FILE} : {e}).",
              file=sys.stderr, flush=True)
        return {}
    return migrate_memo(state)


# Options de chaîne que la manabase n'accepte plus depuis la chaîne (valeur : nombre d'arguments)
# Écrit à la main, pas lu dans les parseurs : migrate_memo convertit des options mémorisées avant la refonte, il
# doit donc décrire les options d'alors, même si les parseurs changent depuis
CHAIN_ONLY = {"--favoriser-type": 1, "--cout-min": 1, "--cout-max": 1, "--sans-equilibrage": 0,
              "--no-homogeneise": 0, "--no-vault": 0, "--no-clipboard": 0, "--homogeneise": 0}
# options mémorisées avant la refonte : rangées sous le nom du script, désormais sous le nom de l'entrée
FILE_TO_ENTRY = {"chaine.py": "chaine", "manabase.py": "manabase", "equilibrage.py": "equilibrage",
                 "homogeneise_sets.py": "homogeneise", "vault_obsidian.py": "vault", "tts.py": "tts",
                 "relance_tous.py": "relance", "cartes_custom.py": "cartes-custom", "sets_config.py": "sets",
                 "apercu_prints.py": "apercu", "scryfall_bulk.py": "scryfall"}


def migrate_memo(state):
    """Clés des scripts renommées en entrées ; et, avant la chaîne, l'entrée « Mana base » la portait : ses options
    mémorisées deviennent celles de la chaîne complète (si elle n'en a pas), et la manabase perd celles qu'elle
    refuserait."""
    for memo in state.get("memo_decks", {}).values():
        for f, e in FILE_TO_ENTRY.items():
            if f in memo:
                old = memo.pop(f)
                memo.setdefault(e, old)
        old = memo.get("manabase")
        if old is None:
            continue
        memo.setdefault("chaine", old)
        toks, kept, i = split_args(old), [], 0
        while i < len(toks):
            if toks[i] in CHAIN_ONLY:
                i += 1 + CHAIN_ONLY[toks[i]]
                continue
            kept.append(toks[i])
            i += 1
        memo["manabase"] = shlex.join(kept)
    return state


def save_state(state):
    data = {k: v for k, v in state.items() if not k.startswith("_")}
    from controleurs.donnees import ecrire_texte
    try:
        ecrire_texte(STATE_FILE, json.dumps(data, ensure_ascii=False))
    except OSError as e:     # options mémorisées perdues, mais le menu reste utilisable : avertir sans arrêter
        print(f"Avertissement : état du lanceur non enregistré ({STATE_FILE} : {e}).", file=sys.stderr, flush=True)


def _arg(a):
    """Argument d'une option tel que l'affiche l'aide : « N », « [PRIX] », « NOM... »."""
    if a.nargs == 0:
        return ""
    mv = a.metavar or a.dest.upper()
    return {"?": f"[{mv}]", "+": f"{mv}...", "*": f"[{mv}...]"}.get(a.nargs, mv)


def _options_du_parseur(ap, prefixe="", sauf=()):
    """(option, argument, description, répétable) de chaque option visible. Une sous-commande sans sous-commandes
    devient une ligne (« favori ajouter », « CODE... [--position N] ») ; les autres sont parcourues."""
    out = []
    for a in ap._actions:
        if isinstance(a, argparse._SubParsersAction):
            for choix in a._choices_actions:
                sous = a.choices[choix.dest]
                nom = prefixe + choix.dest
                if any(isinstance(x, argparse._SubParsersAction) for x in sous._actions):
                    out += _options_du_parseur(sous, nom + " ")
                    continue
                params = [_arg(x) if not x.option_strings else f"[{x.option_strings[-1]} {_arg(x)}]".replace(" ]", "]")
                          for x in sous._actions
                          if x.help != argparse.SUPPRESS and "-h" not in x.option_strings]
                out.append((nom, " ".join(params), choix.help or "", False))
            continue
        if not a.option_strings or a.help == argparse.SUPPRESS:
            continue
        opt = next((o for o in a.option_strings if o.startswith("--")), a.option_strings[0])    # --libre, pas --no-lock
        if opt in ("-h", "--help") or opt in sauf:
            continue
        out.append((opt, _arg(a), a.help or "", isinstance(a, (argparse._AppendAction, argparse._ExtendAction))))
    return out


_OPTIONS = {}


def options(script):
    """Options affichées et complétées pour une entrée, lues dans son parseur (controleurs/entrees.py PARSEURS) :
    une seule source pour l'aide du menu et celle de --help. La chaîne passe ses options à la manabase : elle montre
    celles de la manabase (avec leur aide), puis les siennes."""
    e = script["entree"]
    if e not in _OPTIONS:
        from controleurs.entrees import PARSEURS
        # build_command ajoute --interactif lui-même à la chaîne et à la manabase : inutile de le proposer
        sauf = ("--interactif",) if e in ("chaine", "manabase") else ()
        fabriques = [PARSEURS["manabase"], PARSEURS["chaine"]] if e == "chaine" else [PARSEURS[e]]
        vues, out = set(), []
        for f in filter(None, fabriques):
            for o in _options_du_parseur(f(), sauf=sauf):
                if o[0] not in vues:
                    vues.add(o[0])
                    out.append(o)
        _OPTIONS[e] = out
    return _OPTIONS[e]


def build_command(script, deck, args_text):
    """[entrée, deck, options...] : lancée par controleurs/entrees.py dans ce processus."""
    cmd = [script["entree"]]
    if script["deck"] and deck.strip():
        cmd.append(deck.strip().strip("\"'"))
    cmd += split_args(args_text)
    if script["entree"] in ("chaine", "manabase") and "--interactif" not in cmd:
        cmd.append("--interactif")      # depuis le lanceur : terrains (et équilibrage) à cocher
    return cmd


def preview(cmd):
    parts = cmd
    return "lanceur.py " + " ".join(shlex.quote(p) if re.search(r"[\s\"']", p) else p
                                 for p in parts)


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
        sys.exit(subprocess.run(args).returncode)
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
        if not nom or nom.startswith("-"):       # vide, commentaire, ou option (-r fichier, -e .)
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
        print(f"Le projet se lance dans son environnement virtuel (.venv), absent.\n"
              f"Crée-le depuis la racine du dépôt : {installer}\npuis lance : {python} lanceur.py", file=sys.stderr)
        return False
    manque = paquets_manquants()
    if not manque:
        return True
    print(f"Paquets manquants : {', '.join(manque)}.\nInstalle-les depuis la racine du dépôt : {installer}\n"
          f"puis lance : {python} lanceur.py", file=sys.stderr)
    return False


def run_menu(state, names, ctypes, sets=None, pt_input=None, pt_output=None, keywords=()):
    """Affiche le menu. Renvoie la commande à lancer (liste) ou None si on quitte.
    Met à jour `state` (script, deck, args)."""
    from prompt_toolkit import Application
    from prompt_toolkit.completion import Completer, Completion
    from prompt_toolkit.data_structures import Point
    from prompt_toolkit.filters import Condition, has_focus
    from prompt_toolkit.formatted_text import FormattedText
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.layout import (
        ConditionalContainer,
        Dimension,
        Float,
        FloatContainer,
        HSplit,
        Layout,
        VSplit,
        Window,
    )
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
            cands = [("liste", "affiche la configuration"), ("favori", "sets privilégiés"),
                     ("interdit", "sets déconseillés (dernier recours)"),
                     ("banni", "sets en dernier recours absolu"),
                     ("terrains", "set des terrains de base"),
                     ("reinitialiser", "valeurs par défaut")]
        elif done[0] in ("favori", "interdit", "banni") and len(done) == 1:
            cands = [("ajouter", ""), ("retirer", "")]
        elif done[0] in ("favori", "interdit", "banni"):
            if done[1] == "retirer":
                from controleurs.config import load_config
                key = {"favori": "favoris", "interdit": "interdits", "banni": "bannis"}[done[0]]
                try:
                    cur = load_config()[key]
                except SystemExit:         # sets_config.json invalide : pas de complétion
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

    from equilibrage import CARD_TYPES
    from styles import STYLES
    value_lists = {"--tribal": ctypes, "--favoriser-type": CARD_TYPES,
                   "--mot-cle": sorted(set(CARD_TYPES) | set(keywords)), "--style": list(STYLES)}

    class ArgsCompleter(Completer):
        def get_completions(self, document, complete_event):
            before = document.text_before_cursor
            if cur()["entree"] == "sets":
                yield from sets_config_completions(before)
                return
            m = re.search(r"--commander\s+(\"?)([^\"]*)$", before)
            if m and cur()["entree"] in ("chaine", "manabase", "equilibrage"):
                raw = m.group(0).split(None, 1)[1] if len(m.group(0).split(None, 1)) > 1 else ""
                for text, shown in commander_completions(m.group(2), names):
                    yield Completion(text, start_position=-len(raw), display=shown)
                return
            vals = (option_values(before, value_lists)
                    if cur()["entree"] in ("chaine", "manabase", "equilibrage") else None)
            if vals:
                raw, hits = vals
                # libellé français du style à côté de son nom anglais
                style = re.search(r'--style\s+"?[^"\s]*$', before)
                for v in hits:
                    yield Completion(f'"{v}"' if " " in v else v, start_position=-len(raw), display=v,
                                     display_meta=STYLES[v][0] if style else "")
                return
            word = re.search(r"(\S*)$", before).group(1)
            if word and not word.startswith("-"):
                return
            used = [t for t in split_args(before) if t.startswith("--")]
            for opt, arg, desc, rep in options(cur()):
                if opt.startswith(word) and (rep or opt not in used):
                    yield Completion(opt, start_position=-len(word),
                                     display_meta=(arg + "  " if arg else "") + desc)

    class DeckCompleter(Completer):
        """Propose uniquement les .txt des dossiers du script (deck_dirs : originaux/ par défaut) :
        aucun parcours de l'arborescence."""
        def get_completions(self, document, complete_event):
            typed = document.text_before_cursor
            for folder in deck_dirs(cur()):
                for name in root_txt_files(folder):
                    if typed.lower() in name.lower():
                        yield Completion(deck_arg(name), start_position=-len(typed),
                                         display=name, display_meta=f"{folder}/")

    # --- Widgets ------------------------------------------------------------
    # wrap_lines=False : sinon le texte qui remplit le cadre passe sur une 2e ligne invisible, le
    # curseur n'a plus de position et le menu de complétion s'ouvre en haut à gauche du terminal.
    deck_box = TextArea(text=state.get("deck", ""), height=1, multiline=False, wrap_lines=False,
                        completer=DeckCompleter(), complete_while_typing=True,
                        prompt="  ", style="class:input")
    args_box = TextArea(text=state.get("args", ""), height=1, multiline=False, wrap_lines=False,
                        completer=ArgsCompleter(), complete_while_typing=True,
                        prompt="  ", style="class:input")

    # --- Mémoire des options (F2) : par FICHIER SOURCE (decklist), puis par script ---
    # state["memo_decks"] = {nom_du_fichier: {script: options}} ; state["last_deck"] = dernier fichier.
    def remembering():
        return bool(state.get("memoriser"))

    def deck_key():
        txt = deck_box.text.strip()
        return Path(txt).name if txt else ""

    def memo_save():
        if not remembering():
            return
        key = deck_key() if cur()["deck"] else "(sans fichier)"
        if cur()["deck"] and key:
            state["last_deck"] = deck_box.text
        if key:
            state.setdefault("memo_decks", {}).setdefault(key, {})[cur()["entree"]] = args_box.text

    def memo_load_args():
        key = deck_key() if cur()["deck"] else "(sans fichier)"
        args_box.text = state.get("memo_decks", {}).get(key, {}).get(cur()["entree"], "")
        args_box.buffer.cursor_position = len(args_box.text)
        auto.update({"key": deck_key(), "args": args_box.text})

    def memo_load():
        if remembering():
            deck_box.text = state.get("last_deck", "") if cur()["deck"] else ""
            deck_box.buffer.cursor_position = len(deck_box.text)
            memo_load_args()

    auto = {"key": None, "args": ""}      # dernier fichier dont on a chargé les options

    def on_deck_changed(_buf):
        # changement de fichier source : on charge ses options mémorisées ; les options
        # héritées d'un autre fichier (non modifiées à la main) sont effacées
        if not (remembering() and cur()["deck"]):
            return
        key = deck_key()
        if key == auto["key"]:
            return
        untouched = args_box.text == auto["args"] or not args_box.text.strip()
        saved = state.get("memo_decks", {}).get(key, {}).get(cur()["entree"])
        if saved is not None:
            if untouched:
                args_box.text = saved
        elif untouched:
            args_box.text = ""
        args_box.buffer.cursor_position = len(args_box.text)
        auto["key"], auto["args"] = key, args_box.text

    deck_box.buffer.on_text_changed += on_deck_changed

    memo_load()
    auto.update({"key": deck_key(), "args": args_box.text})

    def script_list_text():
        frags = []
        for i, s in enumerate(SCRIPTS):
            if i == sel["i"]:
                frags.append(("class:sel", f" ▶ {s['label']:<24}{s['entree']:<22}\n"))
            else:
                frags.append(("", f"   {s['label']:<24}{s['entree']:<22}\n"))
        return FormattedText(frags)

    script_list = Window(FormattedTextControl(script_list_text, focusable=True,
                                              show_cursor=False),
                         height=len(SCRIPTS), style="class:list")

    def help_text():
        s = cur()
        used = {t for t in split_args(args_box.text) if t.startswith("--")}
        frags = [("class:h1", f" {s['label']} — {s['entree']}\n"),
                 ("", f" {s['desc']}\n\n"),
                 ("class:h2", " Options\n")]
        for opt, arg, desc, _rep in options(s):
            on = opt in used
            frags.append(("class:on" if on else "", f" {'✔' if on else ' '} "))
            frags.append(("class:opt", f"{opt}{(' ' + arg) if arg else ''}\n"))
            frags.append(("class:desc", f"     {desc}\n"))
        if s["deck"]:
            folders = deck_dirs(s)
            txts = [n for f in folders for n in root_txt_files(f)]
            frags.append(("", "\n"))
            frags.append(("class:h2", (" Decks d'origine : dossier originaux/" if folders == (SOURCE_DIR,)
                                       else " Decks : " + ", ".join(f"{f}/" for f in folders))
                          + " (Tab dans le champ 2)\n"))
            if not txts:
                frags.append(("class:desc", "     (aucun)\n"))
            chosen = deck_box.text.strip().strip("\"'")
            for name in txts:
                on = chosen in (name, str(ROOT / name))
                frags.append(("class:on" if on else "class:opt",
                              f" {'✔' if on else ' '} {name}\n"))
        frags.append(("", "\n"))
        frags.append(("class:h2", " Commande\n"))
        cmd = build_command(s, deck_box.text, args_box.text)
        frags.append(("class:cmd", " " + preview(cmd) + "\n"))
        if s["deck"] and not deck_box.text.strip() and not scan_mode(s):
            frags.append(("class:warn", "\n ⚠ choisis d'abord le fichier du deck\n"))
        if s["entree"] in ("chaine", "manabase") and not names:
            frags.append(("class:warn",
                          "\n ⚠ pas de cache Scryfall : lance « Données Scryfall » une fois "
                          "pour l'autocomplétion des commandants.\n"))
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
        HelpControl(help_text_counted, show_cursor=False,
                    get_cursor_position=lambda: Point(0, scroll["y"])),
        wrap_lines=True)

    def label(text):
        return Window(FormattedTextControl(FormattedText([("class:label", text)])),
                      height=1)

    uses_deck = Condition(lambda: cur()["deck"])
    options_label = Window(FormattedTextControl(lambda: FormattedText([
        ("class:label", f" {3 if cur()['deck'] else 2}. Options  (Tab = autocomplétion)")])), height=1)

    def toggle_memo():
        if remembering():
            memo_save()
            state["memoriser"] = False
        else:
            state["memoriser"] = True
            memo_save()          # ce qui est saisi maintenant devient la mémoire du fichier

    def memo_click(mouse_event):
        from prompt_toolkit.mouse_events import MouseEventType
        if mouse_event.event_type == MouseEventType.MOUSE_UP:
            toggle_memo()

    memo_toggle = Window(FormattedTextControl(lambda: FormattedText([
        ("class:on" if remembering() else "class:opt",
         f" {'☑' if remembering() else '☐'} Se souvenir des options de chaque fichier (F2)",
         memo_click)])), height=1)

    left = HSplit([
        label(" 1. Script  (↑ ↓)"),
        Frame(script_list),
        ConditionalContainer(HSplit([label(" 2. Fichier texte du deck"), Frame(deck_box)]),
                             filter=uses_deck),
        options_label,
        Frame(args_box),
        memo_toggle,
        Window(height=Dimension(weight=1)),
    ], width=Dimension(weight=5))
    right = Frame(help_win, title="Commandes disponibles", width=Dimension(weight=6))
    footer = Window(FormattedTextControl(FormattedText([
        ("class:foot", " Entrée = suivant / lancer · Maj+Tab = précédent · Tab = complétion"
                       " · PgUp/PgDn ou molette = défiler l'aide · F2 = mémoriser · F5 = lancer · Échap = quitter ")])), height=1)
    body = VSplit([left, right])
    root = FloatContainer(
        content=HSplit([body, footer]),
        floats=[Float(xcursor=True, ycursor=True,
                      content=CompletionsMenu(max_height=10, scroll_offset=1))])

    def focus_next(app, step):
        cur_ctrl = app.layout.current_window
        order = [script_list, deck_box.window, args_box.window]
        i = order.index(cur_ctrl) if cur_ctrl in order else 0
        j = (i + step) % len(order)
        if not cur()["deck"] and order[j] is deck_box.window:
            j = (j + step) % len(order)
        app.layout.focus(order[j])

    kb = KeyBindings()

    def scan_mode(s):
        """Le vault avec --scan traite tous les .txt : pas besoin de fichier de deck."""
        return s["entree"] == "vault" and ("--scan" in args_box.text or "--reset" in args_box.text)

    def launch(event):
        s = cur()
        if s["deck"] and not deck_box.text.strip() and not scan_mode(s):
            event.app.layout.focus(deck_box)
            return
        state.update({"script": sel["i"], "deck": deck_box.text, "args": args_box.text})
        memo_save()
        result["cmd"] = build_command(s, deck_box.text, args_box.text)
        event.app.exit()

    @kb.add("f5")
    def _(event):
        launch(event)

    @kb.add("f2")
    def _(event):
        toggle_memo()

    @kb.add("escape", eager=True)
    @kb.add("c-c")
    @kb.add("c-q")
    def _(event):
        state.update({"script": sel["i"], "deck": deck_box.text, "args": args_box.text})
        memo_save()
        event.app.exit()

    @kb.add("up", filter=has_focus(script_list))
    def _(event):
        memo_save()
        sel["i"] = (sel["i"] - 1) % len(SCRIPTS)
        memo_load()

    @kb.add("down", filter=has_focus(script_list))
    def _(event):
        memo_save()
        sel["i"] = (sel["i"] + 1) % len(SCRIPTS)
        memo_load()

    @kb.add("enter", filter=has_focus(script_list))
    def _(event):
        focus_next(event.app, 1)

    @kb.add("enter", filter=has_focus(deck_box))
    def _(event):
        buf = deck_box.buffer
        if buf.complete_state and buf.complete_state.current_completion:
            buf.complete_state = None       # valide la complétion choisie
            return
        focus_next(event.app, 1)

    @kb.add("enter", filter=has_focus(args_box))
    def _(event):
        buf = args_box.buffer
        if buf.complete_state and buf.complete_state.current_completion:
            buf.complete_state = None       # valide la complétion choisie
            return
        launch(event)

    def scroll_help(delta):
        scroll["y"] = min(max(scroll["y"] + delta, 0), scroll["n"] - 1)

    @kb.add("pagedown")
    @kb.add("c-down")
    def _(event):
        scroll_help(8)

    @kb.add("pageup")
    @kb.add("c-up")
    def _(event):
        scroll_help(-8)

    @kb.add("s-tab")
    def _(event):
        focus_next(event.app, -1)

    def complete_or_next(buf, event):
        if buf.complete_state:
            buf.complete_next()
        else:
            buf.start_completion(select_first=True)

    @kb.add("tab", filter=has_focus(deck_box))
    def _(event):
        complete_or_next(deck_box.buffer, event)

    @kb.add("tab", filter=has_focus(args_box))
    def _(event):
        complete_or_next(args_box.buffer, event)

    @kb.add("tab", filter=has_focus(script_list))
    def _(event):
        focus_next(event.app, 1)

    style = Style.from_dict({
        "label": "bold ansicyan", "sel": "reverse bold", "h1": "bold ansimagenta",
        "h2": "bold ansicyan", "opt": "ansigreen", "desc": "ansibrightblack",
        "on": "bold ansigreen", "cmd": "ansiyellow", "warn": "ansired",
        "foot": "reverse", "input": "", "frame.border": "ansibrightblack",
    })
    app = Application(layout=Layout(root, focused_element=script_list), key_bindings=kb,
                      style=style, full_screen=True, mouse_support=True,
                      input=pt_input, output=pt_output)
    app.run()
    state["_help_scroll"] = scroll["y"]
    return result["cmd"]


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
    if not verifier_installation():          # menu ou entrée seule : toujours dans le venv du projet
        sys.exit(1)
    if argv and not argv[0].startswith("-"):
        # sans menu : lanceur.py <entrée> [options]
        from controleurs.entrees import ENTREES
        if argv[0] not in ENTREES:
            sys.exit(f"Entrée inconnue : {argv[0]} (entrées : {', '.join(ENTREES)})")
        # pas d'historique ici (comme un script lancé seul avant) : la relance historise elle-même chaque deck
        sys.exit(run_entry(argv))
    state = load_state()
    state.pop("deck", None)      # champs toujours vides au démarrage
    state.pop("args", None)
    while True:
        print("Chargement de l'autocomplétion (noms de cartes)...", flush=True)
        names, ctypes, sets, kws = load_card_data()
        cmd = run_menu(state, names, ctypes, sets, keywords=kws)
        save_state(state)
        if cmd is None:
            break
        state.pop("deck", None)  # entrées vidées entre deux exécutions
        state.pop("args", None)
        save_state(state)
        print("\n$ " + preview(cmd) + "\n", flush=True)
        from controleurs import deck
        deck.log(cmd)
        run_entry(cmd)
        try:
            rep = input("\nEntrée = retour au menu, q = quitter : ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            break
        if rep in ("q", "quit", "quitter"):
            break


if __name__ == "__main__":
    main()
