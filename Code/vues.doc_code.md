---
tags: [code, module]
fichier: "src/vues/doc_code.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# vues.doc_code

`src/vues/doc_code.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Notes Projet/Code/ du vault, écrites d'après l'analyse du source (doc_code) : une note par module, avec une
section par fonction, classe et méthode (signature, lien vers la ligne du source, docstring complète, où elle est
utilisée), et l'index des modules. Texte seulement : le contrôleur (controleurs/vault.code_notes) lit les fichiers.
```

## Utilise

- [[Projet/Code/doc_code|doc_code]]
- [[Projet/Code/doc_projet|doc_projet]]
- [[Projet/Code/vault_obsidian|vault_obsidian]]

## Utilisé par

- [[Projet/Code/controleurs.vault|controleurs.vault]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### note_module

```python
def note_module(m: str, ctx: Contexte) -> str
```

Ligne : [src/vues/doc_code.py:60](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/doc_code.py#L60)

```text
Texte de la note Projet/Code/<m>.md.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#code_notes|controleurs.vault.code_notes]]

### index

```python
def index(ctx: Contexte) -> str
```

Ligne : [src/vues/doc_code.py:123](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/doc_code.py#L123)

```text
Texte de la note Index du code : rôle de chaque module (première ligne de sa docstring) et docstrings
présentes sur les définitions publiques.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#code_notes|controleurs.vault.code_notes]]

## Classes

### Contexte

```python
@dataclass
class Contexte
```

Ligne : [src/vues/doc_code.py:14](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/doc_code.py#L14)

```text
Ce que les notes montrent en plus de l'analyse d'un module. chemins : {module : fichier relatif à la racine} ;
utilisations et importateurs : doc_code ; tests : {module : fichiers de tests qui l'importent} ; refs :
controleurs/vault.card_refs ; tete : lignes sous les propriétés (avertissement de la CI) ; depot et commit :
adresse du dépôt et commit documenté, pour les liens vers les lignes du source (sans dépôt : ligne en texte).
```

**Utilisée par** : [[Projet/Code/controleurs.vault#code_notes|controleurs.vault.code_notes]], [[Projet/Code/vues.doc_code#_ligne|vues.doc_code._ligne]], [[Projet/Code/vues.doc_code#_section|vues.doc_code._section]], [[Projet/Code/vues.doc_code#note_module|vues.doc_code.note_module]], [[Projet/Code/vues.doc_code#index|vues.doc_code.index]]

## Tests

- `tests/test_doc_code.py`

## Fonctions internes

### _ligne

```python
def _ligne(ctx: Contexte, m: str, ligne: int) -> str
```

Ligne : [src/vues/doc_code.py:31](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/doc_code.py#L31)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/vues.doc_code#_section|vues.doc_code._section]]

### _utilisateur

```python
def _utilisateur(m: str, qui: str) -> str
```

Ligne : [src/vues/doc_code.py:38](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/doc_code.py#L38)

```text
Lien vers la section de l'utilisateur, ou vers la note de son module pour une référence au niveau du module.
```

**Utilisée par** : [[Projet/Code/vues.doc_code#_section|vues.doc_code._section]]

### _section

```python
def _section(d: Definition, m: str, ctx: Contexte, niveau: str) -> list[str]
```

Ligne : [src/vues/doc_code.py:45](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/doc_code.py#L45)

```text
Section d'une définition : signature, ligne du source, docstring, utilisations ; méthodes d'une classe.
```

**Utilisée par** : [[Projet/Code/vues.doc_code#note_module|vues.doc_code.note_module]]

### _documentees

```python
def _documentees(mod: Module) -> tuple[int, int]
```

Ligne : [src/vues/doc_code.py:116](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/doc_code.py#L116)

```text
(définitions publiques avec docstring, définitions publiques), méthodes des classes publiques comprises.
```

**Utilisée par** : [[Projet/Code/vues.doc_code#index|vues.doc_code.index]]
