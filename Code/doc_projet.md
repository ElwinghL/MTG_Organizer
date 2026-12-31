---
tags: [code, module]
fichier: "src/doc_projet.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# doc_projet

`src/doc_projet.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Notes de la documentation du projet (README, couverture des tests, qualité du code) pour le dossier Projet/ du
vault. Écrites par la CI dans la branche doc (entrée « doc »), recopiées en entier dans vault/Projet/ par l'entrée
vault : une note modifiée à la main y est perdue à la recopie suivante, d'où l'avertissement en tête de chacune.
```

## Utilisé par

- [[Projet/Code/controleurs.doc|controleurs.doc]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/vues.doc_code|vues.doc_code]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### avertissement

```python
def avertissement(commit: str, date: str) -> str
```

Ligne : [src/doc_projet.py:10](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_projet.py#L10)

```text
Ligne mise en tête de chaque note générée : relevé daté, à ne pas modifier.
```

**Utilisée par** : [[Projet/Code/controleurs.doc#main|controleurs.doc.main]], [[Projet/Code/doc_projet#_tete|doc_projet._tete]]

### lien_module

```python
def lien_module(m: str, modules: Collection[str], *, table: bool = False) -> str
```

Ligne : [src/doc_projet.py:18](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_projet.py#L18)

```text
Lien vers la note de code du module ; un fichier sans note (tests) reste en texte.
```

**Utilisée par** : [[Projet/Code/doc_projet#note_couverture|doc_projet.note_couverture]], [[Projet/Code/doc_projet#note_qualite|doc_projet.note_qualite]], [[Projet/Code/vues.doc_code#note_module|vues.doc_code.note_module]], [[Projet/Code/vues.doc_code#index|vues.doc_code.index]]

### note_readme

```python
def note_readme(texte: str, commit: str, date: str) -> str
```

Ligne : [src/doc_projet.py:41](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_projet.py#L41)

```text
Note README du projet : le README (texte) tel quel, sous les propriétés et l'avertissement daté.
```

**Utilisée par** : [[Projet/Code/controleurs.doc#main|controleurs.doc.main]]

### note_couverture

```python
def note_couverture(
    total: float, modules: Iterable[tuple[str, float, int]], notes: Collection[str], commit: str, date: str
) -> str
```

Ligne : [src/doc_projet.py:46](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_projet.py#L46)

```text
Note Couverture : taux global et tableau par module, le moins couvert d'abord. total : taux global (%) ;
modules : [(module ou fichier, taux %, lignes non couvertes)] ; notes : modules qui ont une note de code (les
autres, __init__.py compris, restent en texte) ; commit et date : avertissement en tête.
```

**Utilisée par** : [[Projet/Code/controleurs.doc#main|controleurs.doc.main]]

### note_qualite

```python
def note_qualite(
    avertissements: list[tuple[str, int, str, str]], modules: Collection[str], commit: str, date: str
) -> str
```

Ligne : [src/doc_projet.py:65](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_projet.py#L65)

```text
Note Qualite : avertissements de ruff check en tableau, triés par fichier. avertissements : [(module ou
fichier, ligne, règle, message)] ; modules : ceux qui ont une note de code (les autres restent en texte).
```

**Utilisée par** : [[Projet/Code/controleurs.doc#main|controleurs.doc.main]]

## Tests

- `tests/test_doc_projet.py`

## Fonctions internes

### _tete

```python
def _tete(tags: Iterable[str], commit: str, date: str, titre: str) -> list[str]
```

Ligne : [src/doc_projet.py:26](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_projet.py#L26)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/doc_projet#note_readme|doc_projet.note_readme]], [[Projet/Code/doc_projet#note_couverture|doc_projet.note_couverture]], [[Projet/Code/doc_projet#note_qualite|doc_projet.note_qualite]]
