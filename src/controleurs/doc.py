"""Entrée « doc » : écrit la documentation du projet (README, notes du code, couverture des tests, qualité du code)
dans un dossier. La CI la lance après chaque push dans main et publie ce dossier dans la branche doc ; l'entrée
vault le recopie dans vault/Projet/. Lit le source et les rapports JSON de coverage et de ruff : ni index Scryfall
ni données de l'utilisateur."""

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import doc_projet as dp
import vues.messages as vm
from controleurs import vault as cv
from controleurs.donnees import ROOT


def parser() -> argparse.ArgumentParser:
    """Options de l'entrée doc (lancée par la CI)."""
    ap = argparse.ArgumentParser(prog="lanceur.py doc", description=__doc__)
    ap.add_argument("--sortie", required=True, metavar="DOSSIER", help="Dossier écrit (absent ou vide)")
    ap.add_argument("--coverage", required=True, metavar="JSON", help="Rapport de « coverage json »")
    ap.add_argument("--ruff", required=True, metavar="JSON", help="Rapport de « ruff check --output-format json »")
    ap.add_argument("--commit", required=True, metavar="SHA", help="Commit documenté")
    ap.add_argument("--date", default=dt.date.today().isoformat(), help="Date du relevé (défaut : aujourd'hui)")
    ap.add_argument(
        "--depot",
        metavar="URL",
        help="Adresse du dépôt (la CI passe $GITHUB_SERVER_URL/$GITHUB_REPOSITORY) : liens vers les lignes du source "
        "au commit documenté ; sans elle, les lignes restent en texte",
    )
    return ap


def main(argv: list[str] | None = None) -> None:
    """Entrée doc : écrit dans --sortie les notes du projet et du code (README, couverture, qualité, Code/)."""
    args = parser().parse_args(argv)
    out = Path(args.sortie)
    if out.exists() and any(out.iterdir()):  # la branche doc est réécrite en entier : rien d'ancien ne doit s'y glisser
        sys.exit(f"{out} n'est pas vide : la doc s'écrit dans un dossier absent ou vide.")
    cov = json.loads(Path(args.coverage).read_text(encoding="utf-8"))
    ruff = json.loads(Path(args.ruff).read_text(encoding="utf-8"))
    tete = [dp.avertissement(args.commit, args.date), ""]
    code = cv.code_notes(
        cv.code_files(), sorted((ROOT / "tests").glob("test_*.py")), tete, depot=args.depot, commit=args.commit
    )

    def nom(
        f: str,
    ) -> str:  # coverage donne des chemins relatifs, ruff des absolus ; un fichier sans note (tests) : son chemin
        m = cv.module_name(ROOT / f)
        return m if m in code else (ROOT / f).relative_to(ROOT).as_posix()

    couverture = [
        (nom(f), s["summary"]["percent_covered"], s["summary"]["missing_lines"]) for f, s in cov["files"].items()
    ]
    avertissements = [(nom(a["filename"]), a["location"]["row"], a["code"], a["message"]) for a in ruff]
    notes = {
        "README.md": dp.note_readme((ROOT / "README.md").read_text(encoding="utf-8"), args.commit, args.date),
        "Couverture.md": dp.note_couverture(cov["totals"]["percent_covered"], couverture, args.commit, args.date),
        "Qualite.md": dp.note_qualite(avertissements, code, args.commit, args.date),
        **{f"Code/{m}.md": txt for m, txt in code.items()},
    }
    for rel, txt in notes.items():
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / rel).write_text(txt, encoding="utf-8")
    vm.ecrire(f"{len(notes)} note(s) de documentation dans {out}")
