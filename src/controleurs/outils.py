"""Entrées des petits outils du menu : cartes personnalisées (custom/), préférences de sets (config/sets_config.json)
et migration des fiches de deck (config/decks.json).
Lisent et écrivent les fichiers ; les modèles (cartes_custom, sets_config) ne font que calculer."""

import argparse
import contextlib
import io
import shlex
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any, cast

import fiche
import sets_config as sc
import vault_obsidian as vo
import vues.messages as vm
from cartes_custom import COLORS
from controleurs import config, deck, donnees, vault


def cartes_custom(_argv: Sequence[str] = ()) -> int:
    """Entrée « Cartes personnalisées » du lanceur : liste et vérifie custom/ (aucune option)."""
    folder = donnees.ROOT / donnees.CUSTOM_DIRNAME
    cards, errors = donnees.load_custom_cards(folder)
    vm.ecrire(f"Dossier : {folder}")
    if not folder.is_dir():
        vm.ecrire("Le dossier custom/ n'existe pas : crée-le et ajoutes-y tes cartes (.txt).")
        return 1
    for info in cards.values():
        ident = "".join(c for c in COLORS if c in info["identity"]) or "incolore"
        vm.ecrire(f"  {info['name']:<24} {info['cost']:<14} MV {info['cmc']}  {ident:<6} {info['type']}")
    for e in errors:
        vm.ecrire(f"  ERREUR  {e}")
    vm.ecrire(f"{len(cards)} carte(s) personnalisée(s), {len(errors)} erreur(s).")
    return 1 if errors else 0


def known_set_codes() -> set[str] | None:
    """Codes de set de l'index Scryfall partagé, sans le construire (une édition de sets ne doit pas lancer
    l'indexation). Index absent ou périmé : None, après une ligne qui dit que les codes ne sont pas vérifiés.
    Index Scryfall seul, lu sans message : les cartes maison et le complément n'ont pas de set."""
    # données écrites par save_index sous la même signature
    index = cast("donnees.Index | None", donnees.load_index("shared", donnees.shared_signature(), lecture_seule=True))
    if index is None:
        vm.ecrire("Codes non vérifiés : index Scryfall absent ou périmé (lanceur.py scryfall).")
        return None
    return {p["set"] for ci in index[0].values() for p in ci["prints"]}


def show(cfg: dict[str, Any]) -> None:
    """Affiche les réglages de sets (favoris, interdits, bannis, set des terrains de base)."""
    vm.ecrire(
        f"Fichier : {config.CONFIG_FILE}"
        f"{'' if config.CONFIG_FILE.exists() else '  (pas encore créé : valeurs par défaut)'}"
    )
    vm.ecrire("Favoris (priorité décroissante) : " + (", ".join(s.upper() for s in cfg["favoris"]) or "—"))
    vm.ecrire("Interdits (dernier recours)     : " + (", ".join(s.upper() for s in cfg["interdits"]) or "—"))
    vm.ecrire("Bannis (dernier recours absolu)  : " + (", ".join(s.upper() for s in cfg["bannis"]) or "—"))
    vm.ecrire(f"Set des terrains de base        : {cfg['terrains'].upper()}")


def sets_parser() -> argparse.ArgumentParser:
    """Parseur de l'entrée « sets » (son aide est aussi celle du menu du lanceur) ; les anciens mots (list, reset,
    add, remove, au pluriel...) restent acceptés."""
    ap = argparse.ArgumentParser(
        prog="lanceur.py sets", description=sc.__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = ap.add_subparsers(dest="cmd", metavar="COMMANDE", required=True)
    sub.add_parser("liste", aliases=["list"], help="Affiche la configuration actuelle")
    for nom, pluriel, aide, ajout, retrait in (
        (
            "favori",
            "favoris",
            "sets privilégiés (le premier gagne)",
            "Ajoute des sets favoris (1er = prioritaire)",
            "Retire des sets des favoris",
        ),
        (
            "interdit",
            "interdits",
            "sets déconseillés (dernier recours)",
            "Ajoute des sets déconseillés (dernier recours)",
            "Retire des sets des déconseillés",
        ),
        (
            "banni",
            "bannis",
            "sets en dernier recours absolu",
            "Bannit des sets (dernier recours absolu)",
            "Retire des sets des bannis",
        ),
    ):
        p = sub.add_parser(nom, aliases=[pluriel], help=aide)
        p.set_defaults(cle=pluriel)
        actions = p.add_subparsers(dest="action", metavar="ACTION", required=True)
        a = actions.add_parser("ajouter", aliases=["add"], help=ajout)
        a.add_argument("codes", nargs="+", metavar="CODE")
        a.add_argument("--position", type=int, metavar="N", help="rang dans la liste (1 = premier)")
        actions.add_parser("retirer", aliases=["remove"], help=retrait).add_argument("codes", nargs="+", metavar="CODE")
    t = sub.add_parser("terrains", aliases=["terrain"], help="Set imposé pour les terrains de base")
    t.add_argument("code", metavar="CODE")
    sub.add_parser("reinitialiser", aliases=["reset"], help="Remet les valeurs par défaut")
    return ap


def sets(argv: list[str] | None = None) -> int:
    """Entrée « sets » : éditeur de config/sets_config.json (favoris, interdits, bannis, terrains)."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] == "aide":
        vm.ecrire(sc.__doc__)
        return 0
    a = sets_parser().parse_args([w.lower() for w in argv[:2]] + argv[2:])  # commande et action, sans casse
    cfg = config.load_config()
    if a.cmd in ("liste", "list"):
        show(cfg)
    elif a.cmd in ("reinitialiser", "reset"):
        config.save_config(sc.reinitialiser(cfg))
        vm.ecrire("Configuration réinitialisée.")
        show(config.load_config())
    elif a.cmd in ("terrains", "terrain"):
        cfg["terrains"] = a.code.strip().lower()
        config.save_config(cfg)
        vm.ecrire(f"Set des terrains de base : {cfg['terrains'].upper()}")
    else:
        codes = sc.normalise_codes(a.codes)
        if not codes:
            vm.ecrire("Aucun code de set donné.")
            return 1
        if a.action in ("ajouter", "add"):
            known = known_set_codes()
            cfg, retraits = sc.ajouter_sets(cfg, a.cle, codes, a.position)
            for c in codes:
                if known is not None and c not in known:
                    vm.ecrire(f"⚠ « {c} » n'existe pas dans le cache Scryfall (ajouté quand même).")
                for k in retraits[c]:
                    vm.ecrire(f"  {c.upper()} retiré de la liste « {k} ».")
                vm.ecrire(f"  {c.upper()} ajouté aux {a.cle}.")
        else:
            cfg, retires = sc.retirer_sets(cfg, a.cle, codes)
            for c in codes:
                vm.ecrire(
                    f"  {c.upper()} retiré des {a.cle}."
                    if c in retires
                    else f"  {c.upper()} n'était pas dans les {a.cle}."
                )
        config.save_config(cfg)
        vm.ecrire()
        show(cfg)
    return 0


def fiches_parser() -> argparse.ArgumentParser:
    """Options de l'entrée fiches."""
    ap = argparse.ArgumentParser(
        prog="lanceur.py fiches",
        description="Crée la fiche (config/decks.json) de chaque deck de decklist/ qui n'en a pas encore, d'après "
        "les options de la chaîne mémorisées par le menu (config/lanceur.json), sinon le dernier "
        "lancement de l'historique ; commandant complété depuis l'index (sinon rapports/ ou "
        "config/commandants.json). Une fiche existante n'est jamais remplacée.",
    )
    ap.add_argument("--dry", action="store_true", help="Affiche les fiches sans rien écrire")
    return ap


def options_retenues(deck_file: Path, memo: dict[str, Any], hist: list[dict[str, Any]]) -> list[str]:
    """argv de la chaîne retenu pour ce deck : mémoire du menu (entrée chaine), sinon historique, sinon rien."""
    ligne = memo.get(deck_file.name, {}).get("chaine")
    if ligne is not None:
        return shlex.split(ligne)
    return deck.last_manabase(hist, deck_file) or []


def fiches(argv: list[str] | None = None) -> int:
    """Entrée « fiches » : migration, une fois, vers config/decks.json (voir fiches_parser)."""
    a = fiches_parser().parse_args(list(sys.argv[1:] if argv is None else argv))
    decks = config.load_decks()
    memo = config.memo_decks()
    hist = deck.load_history()
    with contextlib.redirect_stdout(io.StringIO()):  # messages d'index : inutiles ici
        oracle, alias = donnees.get_shared_index()
    find = lambda n: vo.lookup(oracle, alias, n)
    nouvelles: dict[str, dict[str, Any]] = {}
    erreurs = 0
    for deck_file in sorted((config.ROOT / "decklist").glob("*.txt")):
        if deck_file.stem in decks:
            continue
        f = fiche.depuis_argv(options_retenues(deck_file, memo, hist))
        noms, cartes = vault.deck_commander(deck_file.stem, " ; ".join(f["commandant"]) or None, None, oracle, find)
        # nom Scryfall exact (casse comprise) quand tout est trouvé ; sinon valider dit lequel manque
        f["commandant"] = [c["name"] for c in cartes] if len(cartes) == len(noms) else noms
        try:
            fiche.valider(f, find)
        except ValueError as e:
            vm.ecrire(f"  {deck_file.stem} : fiche refusée ({e})")
            erreurs += 1
            continue
        nouvelles[deck_file.stem] = f
        vm.ecrire(f"  {deck_file.stem} : {shlex.join(fiche.options(f))}")
    if nouvelles and not a.dry:
        config.save_decks({**decks, **nouvelles})
    vm.ecrire(
        f"{len(nouvelles)} fiche(s) {'à créer' if a.dry else 'créée(s)'} dans {config.DECKS_FILE}, "
        f"{len(decks)} déjà présente(s), {erreurs} refusée(s)."
    )
    return 1 if erreurs else 0
