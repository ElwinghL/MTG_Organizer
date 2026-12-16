#!/usr/bin/env python3
"""
tts.py — prépare l'import d'un deck dans Tabletop Simulator, une étape à la fois :

  1. la liste du deck (commandant, deck, sideboard, jetons) est copiée dans le presse-papier :
     colle-la dans l'importeur ;
  2. Entrée : l'URL du dos de carte est copiée ;
  3. Entrée : s'il y en a un, la commande « playmat URL » est copiée : colle-la dans le chat TTS.

La liste est la même que dans la section « Tabletop Simulator » de la note du deck (vault_obsidian.py) ;
le dos et le playmat viennent de config/tts.json (entrée du deck, sinon de son identité de couleur).

Utilisation :
    python3 src/tts.py                       choisit le deck dans decklist/
    python3 src/tts.py Kenrith               nom (ou début de nom) d'un deck de decklist/, ou chemin
    python3 src/tts.py Kenrith --commander "Kenrith, the Returned King"
    python3 src/tts.py Kenrith --no-clipboard    affiche au lieu de copier
"""
import argparse
import contextlib
import io
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import vault_obsidian as vo  # noqa: E402

def choose_deck(files):
    if not files:
        sys.exit("Aucun deck dans decklist/.")
    for i, p in enumerate(files, 1):
        print(f"  {i:>2}. {p.stem}")
    while True:
        rep = input("Numéro du deck : ").strip()
        if rep.isdigit() and 1 <= int(rep) <= len(files):
            return files[int(rep) - 1]
        print(f"Entre un numéro entre 1 et {len(files)}.")


def steps(deck_file, explicit_commander=None):
    """[(libellé, texte à copier)] : liste, dos, puis playmat s'il existe."""
    import scryfall_bulk as sb
    with contextlib.redirect_stdout(io.StringIO()):          # messages d'index : inutiles ici
        oracle, alias = sb.get_shared_index()
        links, prints = sb.get_token_index()
    find = lambda n: vo.lookup(oracle, alias, n)
    vo.ARGS = argparse.Namespace(vault=str(vo.ROOT / "vault"))   # lu par load_history
    stem = deck_file.stem
    commander, ccard = vo.deck_commander(stem, explicit_commander, vo.last_manabase_cmd(deck_file),
                                         oracle, find)
    cards, side = vo.parse_deck(deck_file), vo.parse_deck(deck_file, side=True)
    tokens = vo.deck_tokens(cards + side + [(1, commander, None, None)] * bool(commander), find, links, prints,
                            forced=vo.load_config().get("jetons"))
    lines, custom = vo.tts_list(commander, cards, find, side, tokens, stem)
    identity = ("".join(c for c in "WUBRG" if c in ccard["identity"]) or "C") if ccard else None
    urls = vo.tts_urls(identity, stem, vo.ROOT / "config")
    label = f"Liste de {stem} ({'commandant : ' + commander if commander else 'commandant inconnu'})"
    if custom:
        label += f" ; cartes maison à ajouter à la main : {', '.join(custom)}"
    out = [(label, "\n".join(lines) + "\n")]
    out.append(("Dos de carte", urls["dos"]) if urls.get("dos")
               else ("Dos de carte : aucune URL dans config/tts.json pour ce deck ni pour l'identité "
                     f"« {identity or '?'} »", None))
    if urls.get("playmat"):
        out.append(("Playmat (commande à coller dans le chat TTS)", f"playmat {urls['playmat']}"))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck", nargs="?", help="nom (ou début de nom) d'un deck de decklist/, ou chemin")
    ap.add_argument("--commander", help="commandant (sinon déduit de l'historique ou du rapport de manabase)")
    ap.add_argument("--no-clipboard", action="store_true", help="affiche chaque étape au lieu de la copier")
    a = ap.parse_args(argv)
    import scryfall_bulk as sb
    try:
        deck_file = sb.find_deck(a.deck) if a.deck else choose_deck(sb.deck_files())
    except ValueError as e:
        sys.exit(str(e))

    from homogeneise_sets import copy_to_clipboard
    todo = steps(deck_file, a.commander)
    for i, (label, text) in enumerate(todo):
        if i:
            try:
                input("\nEntrée pour l'étape suivante (Ctrl+C pour arrêter)... ")
            except (EOFError, KeyboardInterrupt):
                print()
                return 0
        if text is None:
            print(label)
        elif a.no_clipboard:
            print(f"{label} :\n{text}")
        else:
            how = copy_to_clipboard(text)
            print(f"{label} : copié dans le presse-papier ({how})." if how
                  else f"{label} : copie impossible (aucun outil de presse-papier), le voici :\n{text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
