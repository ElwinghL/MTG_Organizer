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

Dépend de prompt_toolkit : s'il manque, le lanceur crée un venv local (.venv à la
racine), l'y installe et se relance dedans (plus de pip système nécessaire). Les noms de commandants viennent du cache Scryfall :
lance d'abord l'entrée « Données Scryfall » (lanceur.py scryfall) si besoin.
"""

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
_OLD_STATE_FILE = Path.home() / ".mtg_lanceur.json"    # ancien emplacement (migré au 1er lancement)

# ---------------------------------------------------------------------------
# Description des scripts et de leurs options
# (option, argument, description, répétable)
# ---------------------------------------------------------------------------
# Options de manabase.py, reprises par la chaîne complète (qui les lui passe)
MANA_OPTIONS = [
    ("--commander", "NOM", "Commandant : fixe l'identité couleur", False),
    ("--taille", "N", "Taille cible du deck sans commandant (défaut 99 ; terrains et sources s'adaptent)", False),
    ("--gate", "", "Maximise les Gates (guildgates...)", False),
    ("--cave", "", "Maximise les Caves", False),
    ("--lair", "", "Maximise les Lairs (trilands à rebond)", False),
    ("--desert", "", "Maximise les Deserts", False),
    ("--planet", "", "Maximise les Planets", False),
    ("--town", "", "Maximise les Towns", False),
    ("--landfall", "", "Force la synergie landfall (fetchlands, karoos)", False),
    ("--perte-vie", "", "Force la synergie perte de PV (shocks, pain, fetchs)", False),
    ("--gain-vie", "", "Force la synergie gain de PV", False),
    ("--no-auto", "", "Désactive la détection automatique des synergies", False),
    ("--tribal", "TYPE", "Autorise les terrains d'un type de créature", True),
    ("--no-tribal", "", "Force la non-tribalisation : exclut/retire tous les terrains tribaux", False),
    ("--sans-basiques", "", "Aucun terrain de base (exclut aussi Evolving Wilds & co) ; favorise duals/triomes/shocks pour le ramp par type. Auto si le ramp cherche par type", False),
    ("--sans-degats", "", "Exclut les terrains qui infligent des dégâts / font perdre de la vie (painlands, Horizon lands, Ancient Tomb, City of Brass…)", False),
    ("--bilands-engages", "[PRIX]", "Remplace les bi-lands chers qui entrent non engagés (≥ PRIX $, défaut 10) par des versions engagées / moins chères", False),
    ("--biland", "NOM...", "Impose ces terrains (toujours dans le deck, même avec --bilands-engages)", False),
    ("--avec-basiques", "", "Empêche le mode sans basiques automatique", False),
    ("--libre", "", "Ne verrouille aucun terrain (sauf basiques, Temple of the False God, Reliquary Tower)", False),
    ("--mot-cle", "MOT", "Type / mot-clé non tribal à favoriser (instant, sorcery, prepared...)", True),
    ("--allow-game-changers", "", "Autorise les Game Changers", False),
    ("--sans-dependance-types", "", "Exclut les terrains dépendant des types de base", False),
    ("--sims", "N", "Parties simulées (défaut 5000, 0 = aucune)", False),
    ("--iterations", "N", "Itérations du recuit simulé (défaut 10000)", False),
    ("--restarts", "N", "Essais indépendants, en parallèle (défaut 8)", False),
    ("--seed", "N", "Graine aléatoire", False),
    ("--bonus-multi", "X", "Bonus par couleur supplémentaire d'un terrain (défaut 0.100)", False),
    ("--refresh", "", "Retélécharge les données Scryfall et MTGJSON", False),
]

SCRIPTS = [
    {
        "entree": "chaine",
        "label": "Chaîne complète",
        "desc": "Mana base (terrains à cocher), équilibrage (retraits / ajouts à cocher), manabase refaite si "
                "l'équilibrage a changé des cartes, harmonisation des impressions, vault, et copie de la liste "
                "dans le presse-papier.",
        "deck": True,
        "options": MANA_OPTIONS + [
            ("--favoriser-type", "TYPE", "Équilibrage : favorise ce type dans les ajouts (creature, instant, sorcery, artifact, enchantment, planeswalker, battle ; cumulable, le 1er donné en priorité ; sans effet sur les terrains : ce n'est pas un --mot-cle)", True),
            ("--cout-min", "N", "Équilibrage : valeur de mana minimale des ajouts proposés (tous, ramp compris)", False),
            ("--cout-max", "N", "Équilibrage : valeur de mana maximale des ajouts proposés", False),
            ("--sans-equilibrage", "", "Saute l'équilibrage (comptes par fonction, retraits / ajouts à cocher)", False),
            ("--no-homogeneise", "", "Ne lance pas l'homogénéisation ensuite", False),
            ("--no-vault", "", "Ne met pas à jour le vault Obsidian en fin de chaîne", False),
            ("--no-clipboard", "", "Pas de copie dans le presse-papier", False),
        ],
    },
    {
        "entree": "manabase",
        "label": "Mana base",
        "desc": "Optimise les terrains du deck seulement (changements à cocher) : "
                "écrit rapports/<deck>.manabase_proposee.txt, sans équilibrage ; à la fin, « Valider ce deck ? » "
                "l'écrit dans decklist/ (impressions, vault).",
        "deck": True,
        "deck_dir": ("originaux", "decklist"),   # decklist/ : revoir les terrains d'une liste déjà finale
        "options": MANA_OPTIONS,
    },
    {
        "entree": "equilibrage",
        "label": "Équilibrage du deck",
        "desc": "Compte les cartes d'un deck de decklist/ par fonction (ramp, pioche, removal, balayages, "
                "thème, cœur) et écrit rapports/<deck>.equilibrage.txt avec les retraits / ajouts proposés. "
                "Avec --interactif, liste à cocher ; la liste modifiée est écrite dans rapports/ ; à la fin, « Valider ce deck ? » l'écrit dans decklist/ (impressions, vault).",
        "deck": True,
        "deck_dir": ("decklist", "originaux"),   # originaux/ : équilibrer avant la manabase
        "options": [
            ("--commander", "NOM", "Commandant : identité de couleur, pioche du commandant (sinon déduite des cartes)", False),
            ("--tribal", "TYPE", "Thème : cartes qui renforcent ce type de créature (Utilitaire)", True),
            ("--landfall", "", "Thème : landfall, terrains en plus par tour, terrains depuis le cimetière", False),
            ("--gain-vie", "", "Thème : gain de PV", False),
            ("--perte-vie", "", "Thème : perte de PV", False),
            ("--mot-cle", "MOT", "Thème : cartes dont le texte cite ce mot", True),
            ("--favoriser-type", "TYPE", "Favorise ce type dans les ajouts (cumulable, le 1er donné en priorité ; ce n'est pas un --mot-cle : sans effet sur le thème)", True),
            ("--cout-min", "N", "Valeur de mana minimale des ajouts proposés (tous, ramp compris)", False),
            ("--cout-max", "N", "Valeur de mana maximale des ajouts proposés", False),
            ("--taille", "N", "Taille du deck sans commandant (défaut 99)", False),
            ("--no-clipboard", "", "Ne copie pas la liste finale dans le presse-papier", False),
            ("--interactif", "", "Retraits / ajouts à cocher ; la liste modifiée va dans rapports/<deck>.equilibrage_propose.txt (decklist/ seulement si tu valides à la fin)", False),
        ],
    },
    {
        "entree": "homogeneise",
        "label": "Homogénéiser les sets",
        "desc": "Minimise le nombre de sets différents dans la liste, "
                "basiques SOS, foils évités ; copie le résultat.",
        "deck": True,
        "deck_dir": ("decklist", "originaux"),   # seule, refait les impressions d'une liste finale
        "options": [
            ("--refresh", "", "Retélécharge les données Scryfall et MTGJSON", False),
            ("--no-clipboard", "", "Pas de copie dans le presse-papier", False),
            ("--no-vault", "", "Ne met pas à jour le vault Obsidian ensuite", False),
            ("--sortie", "DOSSIER", "Dossier de la liste à jour (défaut : decklist/)", False),
            ("--nom", "FICHIER", "Nom du fichier de sortie (défaut : celui de départ)", False),
            ("--illustration", "MOT", "Privilégie les illustrations au motif Scryfall art:MOT (ex. cat) ; "
             "rapport d'arbitrage rapports/<deck>.illustration.txt", False),
        ],
    },
    {
        "entree": "vault",
        "label": "Vault Obsidian",
        "desc": "Documente le deck dans le vault Obsidian (vault/) : options utilisées, "
                "liste par type avec liens Scryfall (rulings) et EDHREC, rapport de manabase.",
        "deck": True,
        "deck_dir": "decklist",                  # la note documente la liste finale, pas l'export brut
        "options": [
            ("--reset", "", "Efface tout le vault généré (Decks, Cartes, Mots-cles, Types, Types-creatures, Code) et le reconstruit de zéro depuis decklist/ (confirmation demandée)", False),
            ("--oui", "", "Avec --reset : sans confirmation", False),
            ("--reset-historique", "", "Avec --reset : efface aussi l'historique des options", False),
            ("--scan", "DOSSIER", "Traite TOUS les .txt de decklist/ (ou DOSSIER) sans rien refaire; le champ deck accepte aussi decklist/*.txt", False),
            ("--cartes", "", "Une note par carte (graphe Obsidian, decks qui l'utilisent)", False),
            ("--rulings", "", "Télécharge les rulings Scryfall dans les notes de cartes (avec --cartes)", False),
            ("--commander", "NOM", "Commandant (sinon déduit de l'historique)", False),
            ("--moxfield", "URL", "Associe ce deck à son lien Moxfield (config/moxfield.json), affiché dans la note et proposé à l'importeur TTS", False),
            ("--vault", "DOSSIER", "Dossier du vault (défaut : vault/)", False),
        ],
    },
    {
        "entree": "tts",
        "label": "Import Tabletop Simulator",
        "desc": "Choisit un deck de decklist/ (ou tape son nom dans les options), puis copie une étape "
                "à chaque Entrée : l'URL du dos de carte, la liste pour l'importeur TTS (commandant, deck, "
                "sideboard, jetons), puis la commande playmat (config/tts.json).",
        "deck": False,
        "options": [
            ("--commander", "NOM", "Commandant (sinon déduit de l'historique ou du rapport de manabase)", False),
            ("--no-clipboard", "", "Affiche chaque étape au lieu de la copier", False),
        ],
    },
    {
        "entree": "relance",
        "label": "Relancer tous les decks",
        "desc": "Rejoue la chaîne complète (manabase -> équilibrage -> impressions -> vault) sur tous les decks de decklist/, "
                "avec les options de leur dernier lancement (historique).",
        "deck": False,
        "options": [
            ("--dry", "", "Affiche ce qui serait relancé (decks et options) sans rien exécuter", False),
            ("--seulement", "NOM...", "Seulement les decks dont le nom contient ce texte", False),
            ("--sauf", "NOM...", "Tous sauf ceux dont le nom contient ce texte", False),
            ("--opts", "\"OPTIONS\"", "Options ajoutées à tous les decks, ex. \"--sans-degats\"", False),
            ("--stop", "", "S'arrête au premier échec (sinon continue et récapitule)", False),
        ],
    },
    {
        "entree": "cartes-custom",
        "label": "Cartes personnalisées",
        "desc": "Liste et vérifie les cartes du dossier custom/ (un .txt par carte). "
                "Elles sont ajoutées automatiquement à l'index : utilisables comme "
                "commandant ou dans une decklist.",
        "deck": False,
        "options": [],
    },
    {
        "entree": "sets",
        "label": "Sets favoris / interdits",
        "desc": "Ajoute ou retire des sets en favoris (privilégiés) ou interdits "
                "(dernier recours) pour l'homogénéisation. Tab complète les "
                "commandes et les codes de set.",
        "deck": False,
        "options": [
            ("liste", "", "Affiche la configuration actuelle", False),
            ("favori ajouter", "CODE... [--position N]", "Ajoute des sets favoris (1er = prioritaire)", False),
            ("favori retirer", "CODE...", "Retire des sets des favoris", False),
            ("interdit ajouter", "CODE...", "Ajoute des sets déconseillés (dernier recours)", False),
            ("interdit retirer", "CODE...", "Retire des sets des déconseillés", False),
            ("banni ajouter", "CODE...", "Bannit des sets (dernier recours absolu)", False),
            ("banni retirer", "CODE...", "Retire des sets des bannis", False),
            ("terrains", "CODE", "Set imposé pour les terrains de base", False),
            ("reinitialiser", "", "Remet les valeurs par défaut", False),
        ],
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
        "options": [
            ("--port", "N", "Port du serveur local (défaut 8765)", False),
            ("--refresh", "", "Retélécharge les données Scryfall et MTGJSON", False),
        ],
    },
    {
        "entree": "scryfall",
        "label": "Données Scryfall",
        "desc": "Télécharge / met à jour le fichier Scryfall (sous-dossier "
                "scryfall_data/) puis prépare l'index partagé utilisé par tous "
                "les autres scripts (autocomplétion comprise).",
        "deck": False,
        "options": [
            ("--info", "", "Affiche l'emplacement et l'âge du cache", False),
            ("--diagnostic", "", "Vérifie que l'API Scryfall répond et que son format n'a pas changé (rien n'est téléchargé)", False),
            ("--refresh", "", "Retélécharge seulement si Scryfall ou MTGJSON a une version plus récente", False),
            ("--force", "", "Retélécharge sans condition", False),
            ("--sans-index", "", "Ne prépare pas l'index partagé (téléchargement seul)", False),
        ],
    },
]


# ---------------------------------------------------------------------------
# Données pour l'autocomplétion (cache Scryfall)
# ---------------------------------------------------------------------------

def load_card_data():
    """Renvoie (noms de commandants, types de créature, codes de set, mots-clés Scryfall).
    Vides si pas de cache."""
    try:
        from controleurs.donnees import CACHE_FILE, get_shared_index
        if not CACHE_FILE.exists():
            return [], [], [], []
        with contextlib.redirect_stdout(io.StringIO()):
            oracle, _alias = get_shared_index()
    except Exception:
        return [], [], [], []
    names, ctypes, sets, kws = set(), set(), set(), set()
    for ci in oracle.values():
        t = ci["type"]
        if "Legendary" in t and ("Creature" in t or "Planeswalker" in t
                                 or "can be your commander" in ci["text"]):
            names.add(ci["name"].split(" // ")[0])
        elif "can be your commander" in ci["text"]:
            names.add(ci["name"].split(" // ")[0])
        if "Creature" in t and "—" in t:
            ctypes.update(w for w in t.split("—", 1)[1].split() if w.isalpha())
        sets.update(p["set"] for p in ci["prints"])
        kws.update(k.lower() for k in ci.get("kw", ()))
    return sorted(names), sorted(ctypes), sorted(sets), sorted(kws)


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
    for p in (STATE_FILE, _OLD_STATE_FILE):
        try:
            return migrate_memo(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            continue
    return {}


# Options de chaîne que la manabase n'accepte plus depuis la chaîne (valeur : nombre d'arguments)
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
    try:
        data = {k: v for k, v in state.items() if not k.startswith("_")}
        STATE_FILE.parent.mkdir(exist_ok=True)
        STATE_FILE.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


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


def _has_pt(python):
    try:
        return subprocess.run([str(python), "-c", "import prompt_toolkit"],
                              capture_output=True).returncode == 0
    except OSError:
        return False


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


# pyflakes : vérification du code (noms non définis, imports inutiles), pour le développement
VENV_PACKAGES = ["prompt_toolkit", "pyflakes"]


def ensure_prompt_toolkit():
    """S'assure que prompt_toolkit est utilisable ; sinon crée un venv local
    (<racine>/.venv), y installe prompt_toolkit et relance le lanceur dedans."""
    vpy = venv_python()
    # Un venv déjà prêt est toujours préféré.
    if not in_venv() and vpy.exists() and _has_pt(vpy):
        _reexec(vpy)
    if not os.environ.get("LANCEUR_FORCE_VENV"):
        try:
            import prompt_toolkit  # noqa: F401
            return True
        except ImportError:
            pass
    print("Le lanceur a besoin de prompt_toolkit.")
    print(f"Il sera installé dans un environnement virtuel local : {VENV}")
    try:
        if input("Créer ce venv maintenant ? [O/n] ").strip().lower() not in (
                "", "o", "oui", "y", "yes"):
            return False
    except (EOFError, KeyboardInterrupt):
        return False
    if not vpy.exists():
        res = subprocess.run([sys.executable, "-m", "venv", str(VENV)])
        if res.returncode != 0 or not vpy.exists():
            print("\nCréation du venv impossible (le module venv manque probablement).")
            print("Sur Debian / Ubuntu :  sudo apt install python3-venv")
            print("Alternative sans venv :  sudo apt install python3-prompt-toolkit")
            return False
    for cmd in ([str(vpy), "-m", "pip", "install", *VENV_PACKAGES],
                [str(vpy), "-m", "ensurepip", "--upgrade"]):
        res = subprocess.run(cmd)
        if cmd[2] == "pip" and res.returncode == 0:
            break
        if cmd[2] == "ensurepip" and res.returncode == 0:
            res = subprocess.run([str(vpy), "-m", "pip", "install", *VENV_PACKAGES])
    if not _has_pt(vpy):
        print("Installation de prompt_toolkit impossible dans le venv.")
        return False
    print("\nvenv prêt, relance du lanceur...\n")
    _reexec(vpy)
    return True


def run_menu(state, names, ctypes, sets=None, pt_input=None, pt_output=None, keywords=()):
    """Affiche le menu. Renvoie la commande à lancer (liste) ou None si on quitte.
    Met à jour `state` (script, deck, args)."""
    from prompt_toolkit import Application
    from prompt_toolkit.completion import Completer, Completion
    from prompt_toolkit.filters import Condition, has_focus
    from prompt_toolkit.formatted_text import FormattedText
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.layout import (ConditionalContainer, Dimension, FloatContainer, Float, HSplit,
                                       Layout, VSplit, Window)
    from prompt_toolkit.layout.controls import FormattedTextControl
    from prompt_toolkit.data_structures import Point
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
    value_lists = {"--tribal": ctypes, "--favoriser-type": CARD_TYPES,
                   "--mot-cle": sorted(set(CARD_TYPES) | set(keywords))}

    class ArgsCompleter(Completer):
        def get_completions(self, document, complete_event):
            before = document.text_before_cursor
            if cur()["entree"] == "sets":
                yield from sets_config_completions(before)
                return
            m = re.search(r"--commander\s+(\"?)([^\"]*)$", before)
            if m and cur()["entree"] in ("chaine", "manabase", "equilibrage"):
                raw = m.group(0).split(None, 1)[1] if len(m.group(0).split(None, 1)) > 1 else ""
                words = m.group(2).lower().split()
                hits = [n for n in names if all(w in n.lower() for w in words)]
                hits.sort(key=lambda n: (not n.lower().startswith(m.group(2).lower()), n))
                for n in hits[:60]:
                    yield Completion(f'"{n}"', start_position=-len(raw),
                                     display=n)
                return
            vals = (option_values(before, value_lists)
                    if cur()["entree"] in ("chaine", "manabase", "equilibrage") else None)
            if vals:
                raw, hits = vals
                for v in hits:
                    yield Completion(f'"{v}"' if " " in v else v, start_position=-len(raw), display=v)
                return
            word = re.search(r"(\S*)$", before).group(1)
            if word and not word.startswith("-"):
                return
            used = [t for t in split_args(before) if t.startswith("--")]
            for opt, arg, desc, rep in cur()["options"]:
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
                frags.append(("class:sel", f" ▶ {s['label']:<24}{s['file']:<22}\n"))
            else:
                frags.append(("", f"   {s['label']:<24}{s['file']:<22}\n"))
        return FormattedText(frags)

    script_list = Window(FormattedTextControl(script_list_text, focusable=True,
                                              show_cursor=False),
                         height=len(SCRIPTS), style="class:list")

    def help_text():
        s = cur()
        used = {t for t in split_args(args_box.text) if t.startswith("--")}
        frags = [("class:h1", f" {s['label']} — {s['file']}\n"),
                 ("", f" {s['desc']}\n\n"),
                 ("class:h2", " Options\n")]
        for opt, arg, desc, rep in s["options"]:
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

    focus_order = [script_list, deck_box, args_box]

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
    if argv and not argv[0].startswith("-"):
        # sans menu : lanceur.py <entrée> [options] (prompt_toolkit seulement pour les écrans --interactif)
        from controleurs.entrees import ENTREES
        if argv[0] not in ENTREES:
            sys.exit(f"Entrée inconnue : {argv[0]} (entrées : {', '.join(ENTREES)})")
        if "--interactif" in argv and not ensure_prompt_toolkit():
            sys.exit(1)
        # pas d'historique ici (comme un script lancé seul avant) : la relance historise elle-même chaque deck
        sys.exit(run_entry(argv))
    if not ensure_prompt_toolkit():
        sys.exit(1)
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
