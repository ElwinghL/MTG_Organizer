"""Notes de la documentation du projet (README, couverture des tests, qualité du code) pour le dossier Projet/ du
vault. Écrites par la CI dans la branche doc (entrée « doc »), recopiées en entier dans vault/Projet/ par l'entrée
vault : une note modifiée à la main y est perdue à la recopie suivante, d'où l'avertissement en tête de chacune."""

from collections.abc import Collection, Iterable

DOSSIER = "Projet"


def avertissement(commit: str, date: str) -> str:
    """Ligne mise en tête de chaque note générée : relevé daté, à ne pas modifier."""
    return (
        f"> [!warning] Note générée par la CI (commit {commit[:7]}, {date}) : réécrite en entier à chaque "
        "recopie dans le vault, ne pas la modifier à la main."
    )


def lien_module(m: str, modules: Collection[str], *, table: bool = False) -> str:
    """Lien vers la note de code du module ; un fichier sans note (tests) reste en texte."""
    if m not in modules:
        return f"`{m}`"
    sep = "\\|" if table else "|"  # dans un tableau, le | du lien est échappé
    return f"[[{DOSSIER}/Code/{m}{sep}{m}]]"


def _tete(tags: Iterable[str], commit: str, date: str, titre: str) -> list[str]:
    return [
        "---",
        f"tags: [{', '.join(tags)}]",
        f'commit: "{commit}"',
        f"date: {date}",
        "---",
        "",
        avertissement(commit, date),
        "",
        f"# {titre}",
        "",
    ]


def note_readme(texte: str, commit: str, date: str) -> str:
    """Note README du projet : le README (texte) tel quel, sous les propriétés et l'avertissement daté."""
    return "\n".join(_tete(["code", "readme"], commit, date, "README du projet")) + "\n" + texte


def note_couverture(
    total: float, modules: Iterable[tuple[str, float, int]], notes: Collection[str], commit: str, date: str
) -> str:
    """Note Couverture : taux global et tableau par module, le moins couvert d'abord. total : taux global (%) ;
    modules : [(module ou fichier, taux %, lignes non couvertes)] ; notes : modules qui ont une note de code (les
    autres, __init__.py compris, restent en texte) ; commit et date : avertissement en tête."""
    L = _tete(["code", "couverture"], commit, date, "Couverture des tests")
    L += [
        f"Total : **{total:.0f} %** (lignes et branches).",
        "",
        "| Module | Couverture | Lignes non couvertes |",
        "|---|---|---|",
    ]
    L += [
        f"| {lien_module(m, notes, table=True)} | {p:.0f} % | {n} |" for m, p, n in sorted(modules, key=lambda x: x[1])
    ]
    return "\n".join(L + [""])


def note_qualite(
    avertissements: list[tuple[str, int, str, str]], modules: Collection[str], commit: str, date: str
) -> str:
    """Note Qualite : avertissements de ruff check en tableau, triés par fichier. avertissements : [(module ou
    fichier, ligne, règle, message)] ; modules : ceux qui ont une note de code (les autres restent en texte)."""
    L = _tete(["code", "qualite"], commit, date, "Qualité du code (ruff)")
    if not avertissements:
        return "\n".join(L + ["Aucun avertissement de `ruff check`.", ""])
    L += [
        f"{len(avertissements)} avertissement(s) de `ruff check`.",
        "",
        "| Fichier | Ligne | Règle | Message |",
        "|---|---|---|---|",
    ]
    for m, ligne, regle, msg in sorted(avertissements):
        cellule = msg.replace("|", "\\|")
        L.append(f"| {lien_module(m, modules, table=True)} | {ligne} | {regle} | {cellule} |")
    return "\n".join(L + [""])
