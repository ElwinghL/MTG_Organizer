"""tts.py — prépare l'import d'un deck dans Tabletop Simulator, une étape à la fois.

  1. l'URL du dos de carte est copiée dans le presse-papier ;
  2. Entrée : la liste du deck (commandant, deck, sideboard, jetons) est copiée : colle-la dans l'importeur ;
  3. Entrée : s'il y en a un, la commande « playmat URL » est copiée : colle-la dans le chat TTS.

La liste est la même que dans la section « Tabletop Simulator » de la note du deck (vues/notes.py) ;
le dos et le playmat viennent de config/tts.json (entrée du deck, sinon de son identité de couleur).

Utilisation :
    lanceur.py tts                       choisit le deck dans decklist/
    lanceur.py tts Kenrith               nom (ou début de nom) d'un deck de decklist/, ou chemin
    lanceur.py tts Kenrith --commander "Kenrith, the Returned King"
    lanceur.py tts Kenrith --no-clipboard    affiche au lieu de copier
"""

import argparse
import contextlib
import io
import sys
from pathlib import Path

import esthetique as es
import vault_obsidian as vo
import vues.messages as vm
from controleurs import config, donnees, presse_papier
from controleurs import vault as cv
from controleurs.donnees import ROOT


def choose_deck(files: list[Path]) -> Path:
    """Deck choisi par son numéro dans la liste affichée ; quitte s'il n'y a aucun deck."""
    if not files:
        sys.exit("Aucun deck dans decklist/.")
    for i, p in enumerate(files, 1):
        vm.ecrire(f"  {i:>2}. {p.stem}")
    while True:
        rep = input("Numéro du deck : ").strip()
        if rep.isdigit() and 1 <= int(rep) <= len(files):
            return files[int(rep) - 1]
        vm.ecrire(f"Entre un numéro entre 1 et {len(files)}.")


def steps(deck_file: Path, explicit_commander: str | None = None) -> list[tuple[str, str | None]]:
    """[(libellé, texte à copier)] : dos, liste, puis playmat s'il existe."""
    with contextlib.redirect_stdout(io.StringIO()):  # messages d'index : inutiles ici
        oracle, alias = donnees.get_shared_index()
        links, prints = donnees.get_token_index()
    find = lambda n: vo.lookup(oracle, alias, n)
    stem = deck_file.stem
    names, ccards = cv.deck_commander(stem, explicit_commander, cv.last_manabase_cmd(deck_file), oracle, find)
    cards, side = cv.parse_deck(deck_file), cv.parse_deck(deck_file, side=True)
    cfg = config.load_config()
    tokens = vo.deck_tokens(
        cards + side + [(1, n, None, None) for n in names],
        find,
        links,
        prints,
        forced=cfg.get("jetons"),
        regles=es.Regles(cfg["esthetique"]),
    )
    lines, custom = vo.tts_list(names, cards, find, side, tokens, stem, config.load_commanders())
    identity = vo.deck_identity(ccards, []) if ccards else None
    urls = cv.tts_urls(identity, stem, ROOT / "config")
    label = f"Liste de {stem} ({'commandant : ' + ' ; '.join(names) if names else 'commandant inconnu'})"
    if custom:
        label += f" ; cartes maison à ajouter à la main : {', '.join(custom)}"
    out: list[tuple[str, str | None]] = [
        ("Dos de carte", urls["dos"])
        if urls.get("dos")
        else (
            f"Dos de carte : aucune URL dans config/tts.json pour ce deck ni pour l'identité « {identity or '?'} »",
            None,
        )
    ]
    out.append((label, "\n".join(lines) + "\n"))
    if urls.get("playmat"):
        out.append(("Playmat (commande à coller dans le chat TTS)", f"playmat {urls['playmat']}"))
    return out


def parser() -> argparse.ArgumentParser:
    """Options de l'entrée « tts » (leur aide est aussi celle du menu du lanceur)."""
    ap = argparse.ArgumentParser(
        prog="lanceur.py tts", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("deck", nargs="?", help="nom (ou début de nom) d'un deck de decklist/, ou chemin")
    ap.add_argument(
        "--commander", metavar="NOM", help="Commandant (sinon déduit de l'historique ou du rapport de manabase)"
    )
    ap.add_argument("--no-clipboard", action="store_true", help="Affiche chaque étape au lieu de la copier")
    return ap


def main(argv: list[str] | None = None) -> int:
    """Entrée tts : copie le deck étape par étape pour Tabletop Simulator, Entrée entre deux étapes."""
    a = parser().parse_args(argv)
    try:
        deck_file = donnees.find_deck(a.deck) if a.deck else choose_deck(donnees.deck_files())
    except ValueError as e:
        sys.exit(str(e))

    todo = steps(deck_file, a.commander)
    for i, (label, text) in enumerate(todo):
        if i:
            try:
                input("\nEntrée pour l'étape suivante (Ctrl+C pour arrêter)... ")
            except (EOFError, KeyboardInterrupt):
                vm.ecrire()
                return 0
        if text is None:
            vm.ecrire(label)
        elif a.no_clipboard:
            vm.ecrire(f"{label} :\n{text}")
        else:
            how = presse_papier.copier(text)
            vm.ecrire(
                f"{label} : copié dans le presse-papier ({how})."
                if how
                else f"{label} : copie impossible (aucun outil de presse-papier), le voici :\n{text}"
            )
    return 0
