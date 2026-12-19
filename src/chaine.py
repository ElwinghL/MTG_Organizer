#!/usr/bin/env python3
"""chaine.py — enchaîne toutes les étapes sur un deck :

  manabase.py (terrains) -> équilibrage (equilibrage.py) -> si l'équilibrage a changé ce que la manabase lit
  de la courbe (terrains conseillés, ou ±1 source visée d'une couleur), manabase.py relancée sur la liste
  équilibrée (ou si elle a plus de cartes que la taille visée, même après Échap) -> homogénéisation des impressions (homogeneise_sets.py)
  -> vault Obsidian (lancé par homogeneise_sets.py) -> decklist finale copiée dans le presse-papier.

Utilisation :
    python3 src/chaine.py originaux/MonDeck.txt --commander "Nom" [options de manabase.py] [options ci-dessous]

Toute option inconnue ici est passée à manabase.py (--gate, --sans-degats, --biland...).
Options de la chaîne :
    --interactif        écrans à cocher : terrains (manabase, à chaque passage), puis équilibrage
                        (ajouté par le lanceur) ; sans lui, terrains appliqués d'office et rapport
                        d'équilibrage seulement
    --sans-equilibrage  saute l'équilibrage
    --no-homogeneise    s'arrête après la manabase et l'équilibrage (ni impressions, ni vault, ni copie)
    --no-vault          ne met pas à jour le vault Obsidian
    --no-clipboard      pas de copie dans le presse-papier
Options partagées avec manabase.py (aussi lues par l'équilibrage) :
    --commander NOM, --taille N, --tribal TYPE, --landfall, --gain-vie, --perte-vie, --mot-cle MOT
Équilibrage seulement :
    --favoriser-type TYPE  type de carte favorisé dans les ajouts (creature, instant, sorcery, artifact,
                        enchantment, planeswalker, battle ; répétable, le premier donné est le plus
                        favorisé) ; ne vaut pas --mot-cle : sans effet sur les terrains ni sur le thème
    --cout-min N / --cout-max N  valeur de mana min / max des ajouts proposés (tous, ramp compris)
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from controleurs import ecrans  # noqa: E402
import equilibrage  # noqa: E402
from manabase import default_size, find_card, list_needs, needs_change, parse_deck  # noqa: E402
from scryfall_bulk import get_shared_index, reports_dir  # noqa: E402


def parser():
    # allow_abbrev=False : une option de manabase (--sans-degats...) ne doit jamais passer pour l'abréviation
    # d'une option d'ici (--sans-equilibrage)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 allow_abbrev=False)
    ap.add_argument("deck")
    ap.add_argument("--interactif", action="store_true")
    ap.add_argument("--sans-equilibrage", action="store_true")
    ap.add_argument("--no-homogeneise", action="store_true")
    ap.add_argument("--no-vault", action="store_true")
    ap.add_argument("--no-clipboard", action="store_true")
    ap.add_argument("--commander")
    ap.add_argument("--taille", type=int)
    ap.add_argument("--tribal", action="append", default=[], metavar="TYPE")
    ap.add_argument("--landfall", action="store_true")
    ap.add_argument("--gain-vie", action="store_true")
    ap.add_argument("--perte-vie", action="store_true")
    ap.add_argument("--mot-cle", action="append", default=[], metavar="MOT")
    ap.add_argument("--favoriser-type", action="append", default=[], choices=equilibrage.CARD_TYPES)
    ap.add_argument("--cout-min", type=int, metavar="N")
    ap.add_argument("--cout-max", type=int, metavar="N")
    return ap


def manabase_args(a, rest):
    """Options passées à manabase.py : les partagées, puis toutes celles que la chaîne ne connaît pas."""
    out = (["--commander", a.commander] if a.commander else []) + (["--taille", str(a.taille)] if a.taille else [])
    out += [x for t in a.tribal for x in ("--tribal", t)] + [x for m in a.mot_cle for x in ("--mot-cle", m)]
    out += [f for f, on in (("--landfall", a.landfall), ("--gain-vie", a.gain_vie), ("--perte-vie", a.perte_vie)) if on]
    return out + rest + (["--interactif"] if a.interactif else [])


def deck_count(path, cmd, cards, alias):
    """Cartes de la liste, commandant exclu."""
    named = [e for e in parse_deck(path) if e["name"]]
    n = sum(e["qty"] for e in named)
    if cmd is not None and any(find_card(cards, alias, e["name"]) is cmd for e in named):
        n -= 1
    return n


def deck_size(path, cmd, cards, alias):
    """Taille visée, comme manabase.py : 99, ou la taille de la liste (sans commandant) à partir de 150."""
    return default_size(deck_count(path, cmd, cards, alias))


def step(cmd):
    rc = subprocess.run(cmd).returncode
    if rc != 0:
        sys.exit(f"{Path(cmd[1]).name} a échoué (code {rc}) : chaîne arrêtée.")


def main(argv=None):
    a, rest = parser().parse_known_args(argv)
    deck = Path(a.deck).resolve()
    if not deck.exists():
        sys.exit(f"Fichier introuvable : {deck}")
    mana = [sys.executable, str(HERE / "manabase.py"), "--chaine"]     # la chaîne valide elle-même
    fwd = manabase_args(a, rest)
    step(mana + [str(deck), *fwd])
    prop = reports_dir() / f"{deck.stem}.manabase_proposee.txt"
    oracle, alias = get_shared_index()
    cards = dict(oracle)                       # comme manabase.py : face avant des cartes doubles
    for ci in oracle.values():
        if " // " in ci["name"]:
            cards.setdefault(ci["name"].split(" // ")[0].lower(), ci)
    cmd = find_card(cards, alias, a.commander) if a.commander else None
    if a.commander and cmd is None:
        sys.exit(f"Commandant introuvable : {a.commander}")
    if not a.sans_equilibrage:
        print("\nÉquilibrage du deck ...\n", flush=True)
        target = a.taille or deck_size(prop, cmd, cards, alias)
        new = ecrans.equilibrage(prop, deck.stem, cmd, cards, alias, a, target, a.interactif, reports_dir())
        # Échap dans l'équilibrage avec des cartes en trop : la manabase (écran des terrains, case « Garder ces
        # terrains ») est seule à proposer des retraits de terrains ; une liste trop courte reste à combler
        n = deck_count(new or prop, cmd, cards, alias)
        over = [f"{n} cartes pour {target}"] if n > target else []
        if new is not None or over:
            # sorts changés : terrains refaits (écran compris), une seule fois, et seulement si ce que la manabase
            # lit de la courbe a changé ; sinon la liste équilibrée devient la liste de référence telle quelle
            avant, apres = (list_needs(x, cmd, cards, alias, target) for x in (prop, new or prop))
            why = (needs_change(avant, apres) if new is not None else []) + over
            if why:
                print(f"\nCourbe changée ou deck trop long ({' ; '.join(why)}) : relance de la manabase sur "
                      f"{(new or prop).name} ...\n", flush=True)
                step(mana + [str(new or prop), *fwd, "--nom", deck.name])
            else:
                print(f"\nCourbe presque inchangée (MV moyenne {avant['avg_mv']:.2f} → {apres['avg_mv']:.2f}, "
                      f"{apres['terrains']} terrains conseillés) : manabase gardée.\n", flush=True)
                prop.write_text(new.read_text(encoding="utf-8"), encoding="utf-8")
    if a.no_homogeneise:
        print("Les cartes ajoutées n'ont pas de set : lance homogeneise_sets.py pour harmoniser les impressions.")
        return 0
    print(f"\nHomogénéisation des impressions ({prop.name}) ...\n", flush=True)
    step([sys.executable, str(HERE / "homogeneise_sets.py"), str(prop), "--nom", deck.name]
         + (["--commandant", cmd["name"]] if cmd else [])
         + (["--no-clipboard"] if a.no_clipboard else []) + (["--no-vault"] if a.no_vault else []))
    return 0


if __name__ == "__main__":
    sys.exit(main())
