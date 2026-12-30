"""Notes Projet/Code/ du vault, écrites d'après l'analyse du source (doc_code) : une note par module, avec une
section par fonction, classe et méthode (signature, lien vers la ligne du source, docstring complète, où elle est
utilisée), et l'index des modules. Texte seulement : le contrôleur (controleurs/vault.code_notes) lit les fichiers."""

import re
from dataclasses import dataclass, field

import doc_projet as dp
import vault_obsidian as vo
from doc_code import Definition, Module


@dataclass
class Contexte:
    """Ce que les notes montrent en plus de l'analyse d'un module. chemins : {module : fichier relatif à la racine} ;
    utilisations et importateurs : doc_code ; tests : {module : fichiers de tests qui l'importent} ; refs :
    controleurs/vault.card_refs ; tete : lignes sous les propriétés (avertissement de la CI) ; depot et commit :
    adresse du dépôt et commit documenté, pour les liens vers les lignes du source (sans dépôt : ligne en texte)."""

    modules: dict[str, Module]
    chemins: dict[str, str]
    utilisations: dict[tuple[str, str], list[tuple[str, str]]] = field(default_factory=dict)
    importateurs: dict[str, list[str]] = field(default_factory=dict)
    tests: dict[str, list[str]] = field(default_factory=dict)
    refs: dict[str, list[tuple[int, str, str]]] = field(default_factory=dict)
    tete: list[str] = field(default_factory=list)
    depot: str | None = None
    commit: str | None = None


def _ligne(ctx: Contexte, m: str, ligne: int) -> str:
    rel = ctx.chemins[m]
    if ctx.depot and ctx.commit:
        return f"[{rel}:{ligne}]({ctx.depot}/blob/{ctx.commit}/{rel}#L{ligne})"
    return f"`{rel}:{ligne}`"


def _utilisateur(m: str, qui: str) -> str:
    """Lien vers la section de l'utilisateur, ou vers la note de son module pour une référence au niveau du module."""
    if not qui:
        return f"[[{dp.DOSSIER}/Code/{m}|{m}]] (niveau du module)"
    return f"[[{dp.DOSSIER}/Code/{m}#{qui}|{m}.{qui}]]"


def _section(d: Definition, m: str, ctx: Contexte, niveau: str) -> list[str]:
    """Section d'une définition : signature, ligne du source, docstring, utilisations ; méthodes d'une classe."""
    L = [f"{niveau} {d.nom}", "", "```python", d.signature, "```", "", f"Ligne : {_ligne(ctx, m, d.ligne)}", ""]
    # bloc de texte : un [[...]] de la docstring ne crée pas de lien
    L += ["```text", d.doc, "```", ""] if d.doc else ["_Pas de docstring._", ""]
    qui = ctx.utilisations.get((m, d.nom), [])
    if qui:
        L += ["**Utilisée par** : " + ", ".join(_utilisateur(m2, q) for m2, q in qui), ""]
    else:
        L += ["_Aucune utilisation relevée dans le projet._", ""]
    for meth in d.methodes:
        L += _section(meth, m, ctx, niveau + "#")
    return L


def note_module(m: str, ctx: Contexte) -> str:
    """Texte de la note Projet/Code/<m>.md."""
    mod, rel = ctx.modules[m], ctx.chemins[m]
    L = [
        "---",
        "tags: [code, module]",
        f'fichier: "{rel}"',
        "---",
        "",
        *ctx.tete,
        f"# {m}",
        "",
        f"`{rel}`",
        "",
        f"Voir aussi : [[{dp.DOSSIER}/Couverture|couverture des tests]], [[{dp.DOSSIER}/Qualite|qualité du code]]",
        "",
        "```text",
        mod.doc or "(pas de docstring)",
        "```",
        "",
    ]
    if mod.imports:
        L += ["## Utilise", ""] + [f"- {dp.lien_module(d, ctx.modules)}" for d in sorted(mod.imports)] + [""]
    if ctx.importateurs.get(m):
        L += ["## Utilisé par", ""] + [f"- {dp.lien_module(d, ctx.modules)}" for d in ctx.importateurs[m]] + [""]
    publiques = [d for d in mod.definitions if not d.interne]
    internes = [d for d in mod.definitions if d.interne]
    if mod.definitions:
        # les références suivies sont celles que doc_code.utilisations lit : le lecteur doit savoir ce qui manque
        L += [
            (
                "_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une "
                "méthode appelée sur un autre objet que self n'est pas suivie._"
            ),
            "",
        ]
    for titre, sorte in (("Fonctions", "fonction"), ("Classes", "classe")):
        defs = [d for d in publiques if d.sorte == sorte]
        if defs:
            L += [f"## {titre}", ""]
            for d in defs:
                L += _section(d, m, ctx, "###")
    if m in ctx.tests:
        L += ["## Tests", ""] + [f"- `tests/{t}`" for t in sorted(ctx.tests[m])] + [""]
    if m in ctx.refs:  # un titre par carte : cible des liens [[Code/<module>#<carte>]] des notes de carte
        L += ["## Cartes particulières", ""]
        for n, where in sorted(vo.refs_by_card({m: ctx.refs[m]}).items()):
            L += [f"### {n}", "", f"[[Cartes/{n}|{n}]]", ""]
            L += [f"- ligne {ln}" + (f" : {why}" if why else "") for _m, ln, why in where] + [""]
    if internes:
        L += ["## Fonctions internes", ""]
        for d in internes:
            L += _section(d, m, ctx, "###")
    return "\n".join(L)


def _documentees(mod: Module) -> tuple[int, int]:
    """(définitions publiques avec docstring, définitions publiques), méthodes des classes publiques comprises."""
    defs = [d for d in mod.definitions if not d.interne]
    defs += [x for d in defs for x in d.methodes if not x.interne]
    return sum(1 for d in defs if d.doc), len(defs)


def index(ctx: Contexte) -> str:
    """Texte de la note Index du code : rôle de chaque module (première ligne de sa docstring) et docstrings
    présentes sur les définitions publiques."""
    L = [
        "---",
        "tags: [code, index]",
        "---",
        "",
        *ctx.tete,
        "# Code du projet",
        "",
        "| Module | Rôle | Docstrings |",
        "|---|---|---|",
    ]
    for m, mod in ctx.modules.items():
        first = mod.doc.strip().split("\n")[0]
        nom = ctx.chemins[m].rsplit("/", 1)[-1]
        first = re.sub(rf"^{re.escape(nom)}\s*\S\s*", "", first)  # « tts.py — prépare... » -> « prépare... »
        faites, toutes = _documentees(mod)
        L.append(f"| {dp.lien_module(m, ctx.modules, table=True)} | {first} | {faites}/{toutes} |")
    return "\n".join([*L, ""])
