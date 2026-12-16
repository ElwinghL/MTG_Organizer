#!/usr/bin/env python3
"""
maj_claude_md.py — met à jour CLAUDE.md à partir de ses deux sources :

  1. vendor/claude-token-efficient/CLAUDE.md  (sous-module git, règles génériques, MIT)
  2. .claude/regles_projet.md                 (règles propres au projet, à modifier à la main)

Étapes : met le sous-module à jour depuis GitHub, recompose CLAUDE.md (1 puis 2), affiche les
différences avec le CLAUDE.md actuel, et n'écrit qu'après confirmation : un changement en amont
devient une consigne pour Claude, il doit donc être relu.

Utilisation :
    python3 src/maj_claude_md.py            met à jour le sous-module, montre le diff, demande
    python3 src/maj_claude_md.py --hors-ligne   sans mise à jour du sous-module
    python3 src/maj_claude_md.py --oui      écrit sans demander (après relecture du diff)

Ensuite : commiter CLAUDE.md et le pointeur du sous-module (git add CLAUDE.md vendor/claude-token-efficient).
"""
import argparse
import difflib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUBMODULE = "vendor/claude-token-efficient"
AMONT = ROOT / SUBMODULE / "CLAUDE.md"
REGLES = ROOT / ".claude" / "regles_projet.md"
CIBLE = ROOT / "CLAUDE.md"
ENTETE = ("<!-- Généré par src/maj_claude_md.py depuis vendor/claude-token-efficient/CLAUDE.md et "
          ".claude/regles_projet.md : modifier ces sources, pas ce fichier. -->\n\n")


def compose(amont, regles):
    """CLAUDE.md = en-tête + règles génériques + règles du projet, séparées par une ligne vide."""
    parts = [p.strip("\n") for p in (amont, regles) if p.strip()]
    return ENTETE + "\n\n".join(parts) + "\n"


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hors-ligne", action="store_true", help="ne met pas le sous-module à jour")
    ap.add_argument("--oui", action="store_true", help="écrit sans confirmation")
    a = ap.parse_args(argv)

    avant = git("-C", SUBMODULE, "rev-parse", "--short", "HEAD").stdout.strip()
    if not a.hors_ligne:
        r = git("submodule", "update", "--init", "--remote", SUBMODULE)
        if r.returncode != 0:
            print(f"Mise à jour du sous-module impossible :\n{r.stderr.strip()}")
            return 1
    apres = git("-C", SUBMODULE, "rev-parse", "--short", "HEAD").stdout.strip()
    print(f"Sous-module {SUBMODULE} : {avant or '?'} -> {apres or '?'}")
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
    print("CLAUDE.md écrit. Pense à commiter CLAUDE.md et le pointeur du sous-module.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
