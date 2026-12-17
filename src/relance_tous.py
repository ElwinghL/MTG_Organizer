#!/usr/bin/env python3
"""Relance la chaîne complète (chaine.py : manabase -> équilibrage -> homogeneise_sets -> vault Obsidian)
sur TOUS les decks de decklist/.

Pour chaque deck, reprend les options du dernier lancement de chaine.py (ou de manabase.py, qui portait la
chaîne avant chaine.py) enregistré dans vault/.historique.jsonl (commandant, --gate, --sans-basiques,
--sans-degats...). Un deck sans historique est relancé sans option (le commandant est alors déduit par
manabase.py) et signalé dans le récapitulatif.

  python3 src/relance_tous.py [--seulement NOM...] [--sauf NOM...] [--dry] [--garder-options-vault]
                              [--opts "--sans-degats"] [--continuer]
  --seulement / --sauf   filtre sur le nom du deck (sans .txt, sous-chaîne, insensible à la casse)
  --dry                  affiche les commandes sans rien lancer
  --opts "..."           options ajoutées à TOUS les decks (ex. "--sans-degats")
  --stop                 s'arrête au premier échec (défaut : continue et récapitule)
  --sans-equilibrage     saute l'équilibrage et tous les écrans ; sinon, pour chaque deck, terrains puis
                         retraits / ajouts à cocher (Échap : aucun)
Le presse-papier n'est jamais touché ; l'historique est complété à chaque relance.
"""
import argparse
import datetime
import json
import shlex
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent if HERE.name == "src" else HERE
DROP = {"--no-vault", "--no-homogeneise", "--no-clipboard",      # chaîne complète forcée
        "--interactif", "--sans-equilibrage"}                     # équilibrage : décidé par --sans-equilibrage ici


def load_history():
    p = ROOT / "vault" / ".historique.jsonl"
    out = []
    try:
        for ln in p.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    except OSError:
        pass
    return out


def last_manabase(hist, deck):
    """Options (liste) du dernier lancement de chaine.py ou manabase.py pour ce deck, ou None."""
    for e in reversed(hist):
        cmd = e.get("cmd", [])
        i = next((k for k, a in enumerate(cmd) if a.endswith(("chaine.py", "manabase.py"))), None)
        if i is None or i + 1 >= len(cmd) or cmd[i + 1].startswith("--"):
            continue
        if Path(cmd[i + 1]).name.lower() == deck.name.lower():
            return [a for a in cmd[i + 2:] if a not in DROP]
    return None


def log(cmd):
    try:
        d = ROOT / "vault"
        d.mkdir(exist_ok=True)
        with open(d / ".historique.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"date": datetime.datetime.now().isoformat(timespec="seconds"),
                                "cmd": cmd}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def deck_command(deck, full, sans_equilibrage):
    """Commande chaine.py d'un deck : écrans à cocher sauf avec --sans-equilibrage."""
    return [sys.executable, str(HERE / "chaine.py"), str(deck), *full, "--no-clipboard",
            "--sans-equilibrage" if sans_equilibrage else "--interactif"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seulement", nargs="+", default=[])
    ap.add_argument("--sauf", nargs="+", default=[])
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--opts", default="", help="options ajoutées à tous les decks")
    ap.add_argument("--stop", action="store_true")
    ap.add_argument("--sans-equilibrage", action="store_true", help="saute l'équilibrage (sinon interactif)")
    argv, i = [], 1
    while i < len(sys.argv):                   # --opts "--x" : valeur commençant par -- acceptée
        if sys.argv[i] == "--opts" and i + 1 < len(sys.argv):
            argv.append("--opts=" + sys.argv[i + 1]); i += 2
        else:
            argv.append(sys.argv[i]); i += 1
    a = ap.parse_args(argv)

    decks = sorted(p for p in (ROOT / "decklist").glob("*.txt") if p.is_file())
    if a.seulement:
        decks = [d for d in decks if any(s.lower() in d.stem.lower() for s in a.seulement)]
    if a.sauf:
        decks = [d for d in decks if not any(s.lower() in d.stem.lower() for s in a.sauf)]
    if not decks:
        print("Aucun deck à traiter dans decklist/.")
        return 1
    hist = load_history()
    extra = shlex.split(a.opts)
    plan = []
    for d in decks:
        opts = last_manabase(hist, d)
        plan.append((d, opts, (opts or []) + [x for x in extra if x not in (opts or [])]))
    print(f"{len(plan)} deck(s) à relancer (chaîne complète) :\n")
    for d, opts, full in plan:
        tag = "" if opts is not None else "   [aucun historique : options par défaut]"
        print(f"  • {d.stem:<40} {' '.join(shlex.quote(x) for x in full)}{tag}")
    if a.dry:
        return 0

    res, t0 = [], time.time()
    for n, (d, opts, full) in enumerate(plan, 1):
        cmd = deck_command(d, full, a.sans_equilibrage)
        print(f"\n{'=' * 78}\n[{n}/{len(plan)}] {d.stem}\n$ python3 chaine.py {d.name} {' '.join(shlex.quote(x) for x in full)}\n{'=' * 78}", flush=True)
        log([x for x in cmd if x != "--no-clipboard"])
        t = time.time()
        try:
            rc = subprocess.run(cmd, cwd=str(ROOT)).returncode
        except KeyboardInterrupt:
            print("\nInterrompu.")
            res.append((d.stem, "interrompu", time.time() - t))
            break
        res.append((d.stem, "ok" if rc == 0 else f"ÉCHEC (code {rc})", time.time() - t))
        if rc != 0 and a.stop:
            break

    print(f"\n{'=' * 78}\nRécapitulatif ({time.time() - t0:.0f} s)\n{'=' * 78}")
    for name, st, dt in res:
        print(f"  {'✔' if st == 'ok' else '✘'} {name:<40} {st:<16} {dt:5.0f} s")
    nok = sum(1 for _, s, _ in res if s == "ok")
    print(f"\n{nok}/{len(plan)} deck(s) traité(s) avec succès.")
    return 0 if nok == len(plan) else 1


if __name__ == "__main__":
    sys.exit(main())
