#!/usr/bin/env python3
"""
maj_claude_md.py — met à jour CLAUDE.md à partir de ses deux sources, à modifier à la main :

  1. .claude/regles_generiques.md  (règles génériques, copiées de drona23/claude-token-efficient, MIT)
  2. .claude/regles_projet.md      (règles propres au projet)

Recompose CLAUDE.md (1 puis 2), affiche les différences avec le CLAUDE.md actuel et n'écrit
qu'après confirmation : tout changement devient une consigne pour Claude, il doit donc être relu.

Utilisation :
    python3 .claude/maj_claude_md.py            montre le diff, demande
    python3 .claude/maj_claude_md.py --oui      écrit sans demander (après relecture du diff)
"""
import argparse
import difflib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AMONT = ROOT / ".claude" / "regles_generiques.md"
REGLES = ROOT / ".claude" / "regles_projet.md"
CIBLE = ROOT / "CLAUDE.md"
ENTETE = ("<!-- Généré par .claude/maj_claude_md.py depuis .claude/regles_generiques.md et "
          ".claude/regles_projet.md : modifier ces sources, pas ce fichier. -->\n\n")


def compose(amont, regles):
    """CLAUDE.md = en-tête + règles génériques + règles du projet, séparées par une ligne vide."""
    parts = [p.strip("\n") for p in (amont, regles) if p.strip()]
    return ENTETE + "\n\n".join(parts) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--oui", action="store_true", help="écrit sans confirmation")
    a = ap.parse_args(argv)

    if not AMONT.exists() or not REGLES.exists():
        print(f"Source manquante : {AMONT if not AMONT.exists() else REGLES}")
        return 1
    nouveau = compose(AMONT.read_text(encoding="utf-8"), REGLES.read_text(encoding="utf-8"))
    actuel = CIBLE.read_text(encoding="utf-8") if CIBLE.exists() else ""
    if nouveau == actuel:
        print("CLAUDE.md est déjà à jour.")
        return 0
    sys.stdout.writelines(difflib.unified_diff(actuel.splitlines(True), nouveau.splitlines(True),
                                               "CLAUDE.md (actuel)", "CLAUDE.md (nouveau)"))
    if not a.oui:
        try:
            rep = input("\nÉcrire ce CLAUDE.md ? (o/N) ").strip().lower()
        except EOFError:
            rep = ""
        if rep not in ("o", "oui", "y", "yes"):
            print("Rien n'a été écrit.")
            return 0
    CIBLE.write_text(nouveau, encoding="utf-8")
    print("CLAUDE.md écrit.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
