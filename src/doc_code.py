"""Documentation du code lue dans le source (ast) : pour chaque module, sa docstring, les modules du projet qu'il
importe, ses fonctions et classes de premier niveau (signature, docstring complète, méthodes), et qui les utilise
dans le projet. Sans fichier : le contrôleur (controleurs/vault.code_notes) lit les sources, la vue
(vues/doc_code) écrit les notes."""

import ast
import textwrap
from dataclasses import dataclass, field

_DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


@dataclass
class Definition:
    """Fonction, classe ou méthode de premier niveau : nom (Classe.methode pour une méthode), sorte, ligne,
    signature telle qu'écrite (décorateurs compris), docstring complète ("" sans docstring), interne (nom en _),
    méthodes d'une classe."""

    nom: str
    sorte: str
    ligne: int
    signature: str
    doc: str
    interne: bool
    methodes: list["Definition"] = field(default_factory=list)


@dataclass
class Module:
    """Un module analysé : docstring, modules du projet importés, définitions de premier niveau."""

    nom: str
    doc: str
    imports: set[str]
    definitions: list[Definition]


def imports(tree: ast.Module) -> set[str]:
    """Noms de modules importés, imports locaux aux fonctions compris ; « from controleurs import vault » donne
    controleurs et controleurs.vault (le nom importé peut être un module). Sert aussi aux fichiers de tests."""
    out: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            out |= {n.module} | {f"{n.module}.{a.name}" for a in n.names}
    return out


def _signature(n: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef, lignes: list[str]) -> str:
    """Signature telle qu'écrite dans le source : décorateurs, puis la ligne def ou class (plusieurs lignes si elle
    est coupée), sans les deux-points. Corps sur la même ligne (def f(): pass) : reconstruite par ast.unparse."""
    debut = n.decorator_list[0].lineno if n.decorator_list else n.lineno
    corps = n.body[0]
    # le corps commence à son premier décorateur (méthode décorée en tête de classe)
    fin = corps.decorator_list[0].lineno if isinstance(corps, _DEFS) and corps.decorator_list else corps.lineno
    if fin > n.lineno:
        return textwrap.dedent("\n".join(lignes[debut - 1 : fin - 1])).rstrip().removesuffix(":")
    deco = [f"@{ast.unparse(d)}" for d in n.decorator_list]
    if isinstance(n, ast.ClassDef):
        bases = [ast.unparse(b) for b in n.bases] + [ast.unparse(k) for k in n.keywords]
        tete = f"class {n.name}" + (f"({', '.join(bases)})" if bases else "")
    else:
        mot = "async def" if isinstance(n, ast.AsyncFunctionDef) else "def"
        tete = f"{mot} {n.name}({ast.unparse(n.args)})" + (f" -> {ast.unparse(n.returns)}" if n.returns else "")
    return "\n".join([*deco, tete])


def _definition(
    n: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef, lignes: list[str], classe: str = ""
) -> Definition:
    nom = f"{classe}.{n.name}" if classe else n.name
    d = Definition(
        nom=nom,
        sorte="classe" if isinstance(n, ast.ClassDef) else "méthode" if classe else "fonction",
        ligne=n.lineno,
        signature=_signature(n, lignes),
        doc=ast.get_docstring(n) or "",
        interne=n.name.startswith("_") and not (n.name.startswith("__") and n.name.endswith("__")),
    )
    if isinstance(n, ast.ClassDef):
        d.methodes = [
            _definition(m, lignes, n.name) for m in n.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
    return d


def analyse(sources: dict[str, str]) -> dict[str, Module]:
    """{module: Module} des sources ({module: texte}) ; seuls les imports vers un autre module de sources comptent."""
    trees = {m: ast.parse(t) for m, t in sources.items()}
    return {
        m: Module(
            nom=m,
            doc=ast.get_docstring(tree) or "",
            imports=(imports(tree) & trees.keys()) - {m},
            definitions=[_definition(n, sources[m].splitlines()) for n in tree.body if isinstance(n, _DEFS)],
        )
        for m, tree in trees.items()
    }


def _noms_visibles(m: str, tree: ast.Module, modules: dict[str, Module]) -> dict[str, tuple[str, str | None]]:
    """Ce que désigne chaque nom du module : (module, définition) pour une fonction ou une classe, (module, None)
    pour un module importé. Les imports d'abord, les définitions du module ensuite (elles les masquent)."""
    defs = {m2: {d.nom for d in mod.definitions} for m2, mod in modules.items()}
    vus: dict[str, tuple[str, str | None]] = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                # « import a.b » sans alias lie a, pas a.b : seul l'alias désigne le sous-module
                if a.name in modules and (a.asname or "." not in a.name):
                    vus[a.asname or a.name] = (a.name, None)
        elif isinstance(n, ast.ImportFrom) and n.module:
            for a in n.names:
                nom = a.asname or a.name
                if f"{n.module}.{a.name}" in modules:
                    vus[nom] = (f"{n.module}.{a.name}", None)
                elif a.name in defs.get(n.module, ()):
                    vus[nom] = (n.module, a.name)
    for d in modules[m].definitions:
        vus[d.nom] = (m, d.nom)
    return vus


class _Parcours:
    """Relevé des utilisations d'un module : vus, ce que désigne chaque nom (_noms_visibles) ; out, le relevé
    commun à tous les modules."""

    def __init__(self, m: str, vus: dict[str, tuple[str, str | None]], modules: dict[str, Module], out: dict) -> None:
        self.m, self.vus, self.modules, self.out = m, vus, modules, out

    def cible(self, n: ast.expr, classe: str) -> tuple[str, str] | None:
        """(module, définition) désignée par un nom (f), un attribut de module (m.f) ou self.methode, sinon None."""
        if isinstance(n, ast.Name) and n.id in self.vus:
            mod, d = self.vus[n.id]
            return None if d is None else (mod, d)
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
            base = n.value.id
            if base == "self" and classe:
                return self.m, f"{classe}.{n.attr}"
            if base in self.vus and self.vus[base][1] is None:
                mod = self.vus[base][0]
                if any(d.nom == n.attr for d in self.modules[mod].definitions):
                    return mod, n.attr
        return None

    def noter(self, cible: tuple[str, str], qui: str) -> None:
        if cible == (self.m, qui):  # récursion : pas une utilisation
            return
        liste = self.out.setdefault(cible, [])
        if (self.m, qui) not in liste:
            liste.append((self.m, qui))

    def module(self, tree: ast.Module) -> None:
        """Niveau du module, puis chaque définition de premier niveau et chaque méthode."""
        for n in tree.body:
            if isinstance(n, ast.ClassDef):
                for sous in n.body:
                    if isinstance(sous, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        self.parcourir(sous, f"{n.name}.{sous.name}", n.name)
                    else:  # attributs de classe : utilisés par la classe
                        self.parcourir(sous, n.name, n.name)
                for x in [*n.decorator_list, *n.bases, *n.keywords]:
                    self.parcourir(x, "", "", seul=True)
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.parcourir(n, n.name, "")
            else:
                self.parcourir(n, "", "", seul=True)

    def parcourir(self, noeud: ast.AST, qui: str, classe: str, *, seul: bool = False) -> None:
        """Références sous noeud (et noeud lui-même si seul) ; qui : utilisateur, "" au niveau du module."""
        for n in [noeud, *ast.iter_child_nodes(noeud)] if seul else ast.iter_child_nodes(noeud):
            if isinstance(n, (ast.Name, ast.Attribute)) and isinstance(n.ctx, ast.Load):
                c = self.cible(n, classe)
                if c is not None:
                    self.noter(c, qui)
                    continue  # m.f : m seul n'est pas une autre utilisation
            if n is not noeud:
                self.parcourir(n, qui, classe)


def utilisations(sources: dict[str, str], modules: dict[str, Module]) -> dict[tuple[str, str], list[tuple[str, str]]]:
    """{(module, définition) : [(module, utilisateur)]} : où chaque fonction, classe ou méthode est désignée
    (appelée, ou passée en valeur : rappel, table d'entrées). Utilisateur : la définition de premier niveau ou la
    méthode qui contient la référence, "" au niveau du module. Suivis : f (même module ou from m import f), m.f et
    alias.f (import m as alias, from paquet import m), self.methode dans une classe. Une méthode appelée sur un autre
    objet (session.submit) n'est pas suivie : le type de l'objet n'est pas lu."""
    out: dict[tuple[str, str], list[tuple[str, str]]] = {}
    for m, texte in sources.items():
        tree = ast.parse(texte)
        _Parcours(m, _noms_visibles(m, tree, modules), modules, out).module(tree)
    return out


def importateurs(modules: dict[str, Module]) -> dict[str, list[str]]:
    """{module : modules du projet qui l'importent}, triés."""
    out: dict[str, list[str]] = {}
    for m, mod in sorted(modules.items()):
        for i in mod.imports:
            out.setdefault(i, []).append(m)
    return out
