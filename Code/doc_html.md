---
tags: [code, module]
fichier: "src/doc_html.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# doc_html

`src/doc_html.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Version HTML de la doc du projet : lit le Markdown des notes de la CI (README, Code/, Couverture, Qualite) et
rend, pour chaque page, des données JSON (blocs et texte en ligne) que la page statique src/vues/web/doc/ affiche.
Seul le sous-ensemble de Markdown de ces notes est lu : titres, paragraphes, listes imbriquées, blocs de code,
tableaux, callouts, `code`, **gras**, _italique_, liens, images et liens Obsidian [[...]]. Les liens sont résolus
ici : une note ou une ancre inconnue arrête la génération (lien cassé dans la doc).
```

## Utilisé par

- [[Projet/Code/controleurs.doc|controleurs.doc]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### page

```python
def page(note: str) -> str
```

Ligne : [src/doc_html.py:30](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_html.py#L30)

```text
Chemin de la page HTML d'une note (« Code/x.md » -> « Code/x.html ») ; le README devient index.html.
```

**Utilisée par** : [[Projet/Code/doc_html#_Page._href|doc_html._Page._href]], [[Projet/Code/doc_html#site|doc_html.site]]

### ancre

```python
def ancre(texte: str) -> str
```

Ligne : [src/doc_html.py:35](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_html.py#L35)

```text
Identifiant d'un titre, comme GitHub : minuscules, ponctuation retirée, espaces changés en tirets.
```

**Utilisée par** : [[Projet/Code/doc_html#_Page._wiki|doc_html._Page._wiki]], [[Projet/Code/doc_html#_Page._titre|doc_html._Page._titre]]

### texte_brut

```python
def texte_brut(contenu: list[Noeud]) -> str
```

Ligne : [src/doc_html.py:40](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_html.py#L40)

```text
Texte d'une suite d'éléments en ligne, sans mise en forme (titres des pages, ancres).
```

**Utilisée par** : [[Projet/Code/doc_html#_Page._lien|doc_html._Page._lien]], [[Projet/Code/doc_html#_Page._titre|doc_html._Page._titre]], [[Projet/Code/doc_html#site|doc_html.site]]

### site

```python
def site(notes: Mapping[str, str], blob: str | None = None) -> dict[str, Noeud]
```

Ligne : [src/doc_html.py:247](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_html.py#L247)

```text
{page HTML : données} de toute la doc ; notes : {note (« Code/x.md ») : texte Markdown} ; blob : début des
liens vers les fichiers du dépôt ({depot}/blob/{commit}), None pour les laisser en texte. Chaque donnée a le
titre de la page, son chemin depuis la racine du site, le chemin vers cette racine, les blocs et la liste des pages (navigation). ValueError
si un lien vise une note ou une ancre absente.
```

**Utilisée par** : [[Projet/Code/controleurs.doc#ecrire_html|controleurs.doc.ecrire_html]]

## Tests

- `tests/test_doc_html.py`

## Fonctions internes

### _Page

```python
class _Page
```

Ligne : [src/doc_html.py:45](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_html.py#L45)

```text
Lecture d'une note : ses blocs, puis les ancres qu'elle définit et les liens à vérifier.
```

**Utilisée par** : [[Projet/Code/doc_html#site|doc_html.site]]

#### _Page.__init__

```python
def __init__(self, note: str, notes: Mapping[str, str], blob: str | None) -> None
```

Ligne : [src/doc_html.py:48](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_html.py#L48)

```text
notes : {note : texte} de toute la doc ; blob : début des liens vers le dépôt (fichiers cités en relatif).
```

_Aucune utilisation relevée dans le projet._

#### _Page._href

```python
def _href(self, cible: str, ancre_: str) -> str
```

Ligne : [src/doc_html.py:55](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_html.py#L55)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/doc_html#_Page._wiki|doc_html._Page._wiki]], [[Projet/Code/doc_html#_Page._lien|doc_html._Page._lien]]

#### _Page._wiki

```python
def _wiki(self, lien: str) -> Noeud
```

Ligne : [src/doc_html.py:62](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_html.py#L62)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/doc_html#_Page.en_ligne|doc_html._Page.en_ligne]]

#### _Page._lien

```python
def _lien(self, href: str, texte: str) -> Noeud
```

Ligne : [src/doc_html.py:75](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_html.py#L75)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/doc_html#_Page.en_ligne|doc_html._Page.en_ligne]]

#### _Page.en_ligne

```python
def en_ligne(self, texte: str) -> list[Noeud]
```

Ligne : [src/doc_html.py:85](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_html.py#L85)

```text
Éléments en ligne d'un texte ; le code est lu d'abord : ce qu'il contient reste du texte.
```

**Utilisée par** : [[Projet/Code/doc_html#_Page._lien|doc_html._Page._lien]], [[Projet/Code/doc_html#_Page._titre|doc_html._Page._titre]], [[Projet/Code/doc_html#_Page._cellules|doc_html._Page._cellules]], [[Projet/Code/doc_html#_Page.blocs|doc_html._Page.blocs]]

#### _Page._titre

```python
def _titre(self, niveau: int, texte: str) -> Noeud
```

Ligne : [src/doc_html.py:110](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_html.py#L110)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/doc_html#_Page.blocs|doc_html._Page.blocs]]

#### _Page._cellules

```python
def _cellules(self, ligne: str) -> list[list[Noeud]]:
    # | de séparation : hors du code et sauf \| (alias d'un lien [[...]] dans un tableau, gardé en |)
```

Ligne : [src/doc_html.py:119](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_html.py#L119)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/doc_html#_Page.blocs|doc_html._Page.blocs]]

#### _Page.blocs

```python
def blocs(self, lignes: list[str]) -> list[Noeud]
```

Ligne : [src/doc_html.py:141](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_html.py#L141)

```text
Blocs d'une suite de lignes (une note, le contenu d'un élément de liste ou d'un callout).
```

**Utilisée par** : [[Projet/Code/doc_html#_Page._liste|doc_html._Page._liste]]

#### _Page._liste

```python
def _liste(self, lignes: list[str], i: int, m: re.Match[str], out: list[Noeud]) -> int
```

Ligne : [src/doc_html.py:212](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_html.py#L212)

```text
Lit la liste qui commence à la ligne i (m : son premier élément) et l'ajoute à out ; rend l'indice de la
ligne qui la suit.
```

**Utilisée par** : [[Projet/Code/doc_html#_Page.blocs|doc_html._Page.blocs]]

### _sans_entete

```python
def _sans_entete(texte: str) -> list[str]
```

Ligne : [src/doc_html.py:237](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_html.py#L237)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/doc_html#site|doc_html.site]]

### _ordre

```python
def _ordre(note: str) -> tuple[int, str]:
    # navigation : README, puis les notes du projet, l'index du code, les modules
```

Ligne : [src/doc_html.py:276](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/doc_html.py#L276)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/doc_html#site|doc_html.site]]
