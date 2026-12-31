---
tags: [code, module]
fichier: "src/doc_code.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# doc_code

`src/doc_code.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Documentation du code lue dans le source (ast) : pour chaque module, sa docstring, les modules du projet qu'il
importe, ses fonctions et classes de premier niveau (signature, docstring complète, méthodes), et qui les utilise
dans le projet. Sans fichier : le contrôleur (controleurs/vault.code_notes) lit les sources, la vue
(vues/doc_code) écrit les notes.
```

## Utilisé par

- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/vues.doc_code|vues.doc_code]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### imports

```python
def imports(tree: ast.Module) -> set[str]
```

Ligne : [src/doc_code.py:38](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_code.py#L38)

```text
Noms de modules importés, imports locaux aux fonctions compris ; « from controleurs import vault » donne
controleurs et controleurs.vault (le nom importé peut être un module). Sert aussi aux fichiers de tests.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#code_notes|controleurs.vault.code_notes]], [[Projet/Code/doc_code#analyse|doc_code.analyse]]

### analyse

```python
def analyse(sources: dict[str, str]) -> dict[str, Module]
```

Ligne : [src/doc_code.py:88](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_code.py#L88)

```text
{module: Module} des sources ({module: texte}) ; seuls les imports vers un autre module de sources comptent.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#code_notes|controleurs.vault.code_notes]]

### utilisations

```python
def utilisations(sources: dict[str, str], modules: dict[str, Module]) -> dict[tuple[str, str], list[tuple[str, str]]]
```

Ligne : [src/doc_code.py:182](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_code.py#L182)

```text
{(module, définition) : [(module, utilisateur)]} : où chaque fonction, classe ou méthode est désignée
(appelée, ou passée en valeur : rappel, table d'entrées). Utilisateur : la définition de premier niveau ou la
méthode qui contient la référence, "" au niveau du module. Suivis : f (même module ou from m import f), m.f et
alias.f (import m as alias, from paquet import m), self.methode dans une classe. Une méthode appelée sur un autre
objet (session.submit) n'est pas suivie : le type de l'objet n'est pas lu.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#code_notes|controleurs.vault.code_notes]]

### importateurs

```python
def importateurs(modules: dict[str, Module]) -> dict[str, list[str]]
```

Ligne : [src/doc_code.py:195](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_code.py#L195)

```text
{module : modules du projet qui l'importent}, triés.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#code_notes|controleurs.vault.code_notes]]

## Classes

### Definition

```python
@dataclass
class Definition
```

Ligne : [src/doc_code.py:14](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_code.py#L14)

```text
Fonction, classe ou méthode de premier niveau : nom (Classe.methode pour une méthode), sorte, ligne,
signature telle qu'écrite (décorateurs compris), docstring complète ("" sans docstring), interne (nom en _),
méthodes d'une classe.
```

**Utilisée par** : [[Projet/Code/doc_code#Module|doc_code.Module]], [[Projet/Code/doc_code#_definition|doc_code._definition]], [[Projet/Code/vues.doc_code#_section|vues.doc_code._section]]

### Module

```python
@dataclass
class Module
```

Ligne : [src/doc_code.py:29](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_code.py#L29)

```text
Un module analysé : docstring, modules du projet importés, définitions de premier niveau.
```

**Utilisée par** : [[Projet/Code/doc_code#analyse|doc_code.analyse]], [[Projet/Code/doc_code#_noms_visibles|doc_code._noms_visibles]], [[Projet/Code/doc_code#_Parcours.__init__|doc_code._Parcours.__init__]], [[Projet/Code/doc_code#utilisations|doc_code.utilisations]], [[Projet/Code/doc_code#importateurs|doc_code.importateurs]], [[Projet/Code/vues.doc_code#Contexte|vues.doc_code.Contexte]], [[Projet/Code/vues.doc_code#_documentees|vues.doc_code._documentees]]

## Tests

- `tests/test_doc_code.py`

## Fonctions internes

### _signature

```python
def _signature(n: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef, lignes: list[str]) -> str
```

Ligne : [src/doc_code.py:50](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_code.py#L50)

```text
Signature telle qu'écrite dans le source : décorateurs, puis la ligne def ou class (plusieurs lignes si elle
est coupée), sans les deux-points. Corps sur la même ligne (def f(): pass) : reconstruite par ast.unparse.
```

**Utilisée par** : [[Projet/Code/doc_code#_definition|doc_code._definition]]

### _definition

```python
def _definition(
    n: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef, lignes: list[str], classe: str = ""
) -> Definition
```

Ligne : [src/doc_code.py:69](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_code.py#L69)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/doc_code#analyse|doc_code.analyse]]

### _noms_visibles

```python
def _noms_visibles(m: str, tree: ast.Module, modules: dict[str, Module]) -> dict[str, tuple[str, str | None]]
```

Ligne : [src/doc_code.py:102](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_code.py#L102)

```text
Ce que désigne chaque nom du module : (module, définition) pour une fonction ou une classe, (module, None)
pour un module importé. Les imports d'abord, les définitions du module ensuite (elles les masquent).
```

**Utilisée par** : [[Projet/Code/doc_code#utilisations|doc_code.utilisations]]

### _Parcours

```python
class _Parcours
```

Ligne : [src/doc_code.py:125](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_code.py#L125)

```text
Relevé des utilisations d'un module : vus, ce que désigne chaque nom (_noms_visibles) ; out, le relevé
commun à tous les modules.
```

**Utilisée par** : [[Projet/Code/doc_code#utilisations|doc_code.utilisations]]

#### _Parcours.__init__

```python
def __init__(self, m: str, vus: dict[str, tuple[str, str | None]], modules: dict[str, Module], out: dict) -> None
```

Ligne : [src/doc_code.py:129](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_code.py#L129)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Parcours.cible

```python
def cible(self, n: ast.expr, classe: str) -> tuple[str, str] | None
```

Ligne : [src/doc_code.py:132](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_code.py#L132)

```text
(module, définition) désignée par un nom (f), un attribut de module (m.f) ou self.methode, sinon None.
```

**Utilisée par** : [[Projet/Code/doc_code#_Parcours.parcourir|doc_code._Parcours.parcourir]]

#### _Parcours.noter

```python
def noter(self, cible: tuple[str, str], qui: str) -> None
```

Ligne : [src/doc_code.py:147](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_code.py#L147)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/doc_code#_Parcours.parcourir|doc_code._Parcours.parcourir]]

#### _Parcours.module

```python
def module(self, tree: ast.Module) -> None
```

Ligne : [src/doc_code.py:154](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_code.py#L154)

```text
Niveau du module, puis chaque définition de premier niveau et chaque méthode.
```

_Aucune utilisation relevée dans le projet._

#### _Parcours.parcourir

```python
def parcourir(self, noeud: ast.AST, qui: str, classe: str, *, seul: bool = False) -> None
```

Ligne : [src/doc_code.py:170](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_code.py#L170)

```text
Références sous noeud (et noeud lui-même si seul) ; qui : utilisateur, "" au niveau du module.
```

**Utilisée par** : [[Projet/Code/doc_code#_Parcours.module|doc_code._Parcours.module]]
