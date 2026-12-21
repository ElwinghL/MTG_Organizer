"""Entrées des petits outils du menu : cartes personnalisées (custom/) et préférences de sets (config/sets_config.json).
Lisent et écrivent les fichiers ; les modèles (cartes_custom, sets_config) ne font que calculer."""
import argparse
import sys

import sets_config as sc
from cartes_custom import COLORS
from controleurs import config, donnees


def cartes_custom(argv=()):
    """Entrée « Cartes personnalisées » du lanceur : liste et vérifie custom/ (aucune option)."""
    folder = donnees.ROOT / donnees.CUSTOM_DIRNAME
    cards, errors = donnees.load_custom_cards(folder)
    print(f"Dossier : {folder}")
    if not folder.is_dir():
        print("Le dossier custom/ n'existe pas : crée-le et ajoutes-y tes cartes (.txt).")
        return 1
    for info in cards.values():
        ident = "".join(c for c in COLORS if c in info["identity"]) or "incolore"
        print(f"  {info['name']:<24} {info['cost']:<14} MV {info['cmc']}  {ident:<6} {info['type']}")
    for e in errors:
        print(f"  ERREUR  {e}")
    print(f"{len(cards)} carte(s) personnalisée(s), {len(errors)} erreur(s).")
    return 1 if errors else 0


def known_set_codes():
    """Codes de set de l'index Scryfall partagé, sans le construire (une édition de sets ne doit pas lancer
    l'indexation). Index absent ou périmé : None, après une ligne qui dit que les codes ne sont pas vérifiés."""
    index = donnees.get_shared_index(lecture_seule=True)
    if index is None:
        print("Codes non vérifiés : index Scryfall absent ou périmé (lanceur.py scryfall).")
        return None
    return {p["set"] for ci in index[0].values() for p in ci["prints"]}


def show(cfg):
    print(f"Fichier : {config.CONFIG_FILE}"
          f"{'' if config.CONFIG_FILE.exists() else '  (pas encore créé : valeurs par défaut)'}")
    print("Favoris (priorité décroissante) : " + (", ".join(s.upper() for s in cfg["favoris"]) or "—"))
    print("Interdits (dernier recours)     : " + (", ".join(s.upper() for s in cfg["interdits"]) or "—"))
    print("Bannis (dernier recours absolu)  : " + (", ".join(s.upper() for s in cfg["bannis"]) or "—"))
    print(f"Set des terrains de base        : {cfg['terrains'].upper()}")


def sets_parser():
    """Parseur de l'entrée « sets » ; les anciens mots (list, reset, add, remove, au pluriel...) restent acceptés."""
    ap = argparse.ArgumentParser(prog="lanceur.py sets", description=sc.__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", metavar="COMMANDE", required=True)
    sub.add_parser("liste", aliases=["list"], help="affiche la configuration")
    sub.add_parser("reinitialiser", aliases=["reset"], help="remet les listes de sets et le set des terrains aux défauts")
    t = sub.add_parser("terrains", aliases=["terrain"], help="set imposé pour les terrains de base")
    t.add_argument("code", metavar="CODE")
    for nom, pluriel, aide in (("favori", "favoris", "sets privilégiés (le premier gagne)"),
                               ("interdit", "interdits", "sets déconseillés (dernier recours)"),
                               ("banni", "bannis", "sets en dernier recours absolu")):
        p = sub.add_parser(nom, aliases=[pluriel], help=aide)
        p.set_defaults(cle=pluriel)
        p.add_argument("action", choices=("ajouter", "retirer", "add", "remove"))
        p.add_argument("codes", nargs="+", metavar="CODE")
        p.add_argument("--position", type=int, metavar="N", help="avec ajouter : rang dans la liste (1 = premier)")
    return ap


def sets(argv=None):
    """Entrée « sets » : éditeur de config/sets_config.json (favoris, interdits, bannis, terrains)."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] == "aide":
        print(sc.__doc__)
        return 0
    a = sets_parser().parse_args([w.lower() for w in argv[:2]] + argv[2:])   # commande et action, sans casse
    cfg = config.load_config()
    if a.cmd in ("liste", "list"):
        show(cfg)
    elif a.cmd in ("reinitialiser", "reset"):
        config.save_config(sc.reinitialiser(cfg))
        print("Configuration réinitialisée.")
        show(config.load_config())
    elif a.cmd in ("terrains", "terrain"):
        cfg["terrains"] = a.code.strip().lower()
        config.save_config(cfg)
        print(f"Set des terrains de base : {cfg['terrains'].upper()}")
    else:
        codes = sc.normalise_codes(a.codes)
        if not codes:
            print("Aucun code de set donné.")
            return 1
        if a.action in ("ajouter", "add"):
            known = known_set_codes()
            cfg, retraits = sc.ajouter_sets(cfg, a.cle, codes, a.position)
            for c in codes:
                if known is not None and c not in known:
                    print(f"⚠ « {c} » n'existe pas dans le cache Scryfall (ajouté quand même).")
                for k in retraits[c]:
                    print(f"  {c.upper()} retiré de la liste « {k} ».")
                print(f"  {c.upper()} ajouté aux {a.cle}.")
        else:
            cfg, retires = sc.retirer_sets(cfg, a.cle, codes)
            for c in codes:
                print(f"  {c.upper()} retiré des {a.cle}." if c in retires else f"  {c.upper()} n'était pas dans les {a.cle}.")
        config.save_config(cfg)
        print()
        show(cfg)
    return 0
