---
tags: [code, module]
fichier: "src/generation.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# generation

`src/generation.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
generation.py — deck généré à partir de zéro : un commandant, une mécanique décrite en texte libre (français ou
anglais) et quelques cartes essentielles donnent une fiche (buts : tribal, mot-cle, style) et un cœur de cartes
choisies par synergie, complété jusqu'aux places des sorts par les ajouts de l'équilibrage ; la chaîne (manabase,
équilibrage) pose ensuite les terrains. Modèle pur : le contrôleur écrit la liste et la fiche après validation du
joueur.
```

## Utilise

- [[Projet/Code/atelier|atelier]]
- [[Projet/Code/equilibrage|equilibrage]]
- [[Projet/Code/manabase|manabase]]
- [[Projet/Code/styles|styles]]

## Utilisé par

- [[Projet/Code/controleurs.atelier|controleurs.atelier]]
- [[Projet/Code/controleurs.web|controleurs.web]]
- [[Projet/Code/lanceur|lanceur]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### mots_du_texte

```python
def mots_du_texte(
    texte: str, ctypes: Iterable[str], keywords: Iterable[str], types_fr: dict[str, str] | None = None
) -> list[But]
```

Ligne : [src/generation.py:233](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/generation.py#L233)

```text
Buts proposés pour la mécanique décrite (dans l'ordre du texte, sans doublon) : expressions les plus longues
d'abord ; un mot inconnu est ignoré, le joueur ajoute ce qui manque. ctypes : types de créature de l'index ;
keywords : mots-clés officiels (champ « kw » de l'oracle) ; types_fr : {type français : anglais}
(mtgjson.types_fr).
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#generer|controleurs.atelier.generer]]

### cartes_essentielles

```python
def cartes_essentielles(noms: Iterable[str], find: Callable[[str], Carte | None], identity: set[str]) -> list[Carte]
```

Ligne : [src/generation.py:257](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/generation.py#L257)

```text
Cartes de l'index pour les noms donnés, sans doublon ; ValueError (raison) pour un nom introuvable, une carte
non légale en Commander ou hors de l'identité du commandant.
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#generer|controleurs.atelier.generer]]

### coeur

```python
def coeur(
    ctx: object,
    essentielles: Iterable[Carte],
    n: int,
    find: Callable[[str], Carte | None],
    synergie: Callable[[Any, list[tuple[int, Carte | None]]], list[Carte]] = at.synergie,
) -> list[Carte]
```

Ligne : [src/generation.py:274](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/generation.py#L274)

```text
Les n cartes proposées en plus des essentielles : la meilleure suggestion par synergie (atelier.synergie,
sans terrain) rejoint la liste, puis la synergie est recalculée, comme l'ajout de cartes de l'atelier. Moins de
n cartes si la synergie n'en propose plus.
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#generer|controleurs.atelier.generer]]

### complement

```python
def complement(
    cartes: Sequence[Carte],
    cmds: Sequence[Carte],
    oracle: dict[str, Carte],
    alias: dict[str, str],
    opts: argparse.Namespace,
    prefs: dict[str, Any],
    stem: str,
    taille: int = 99,
) -> list[Carte]
```

Ligne : [src/generation.py:298](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/generation.py#L298)

```text
Sorts qui complètent cartes (essentielles et cœur) jusqu'à taille moins les terrains conseillés : les ajouts
de l'équilibrage (synergie, puis catégories à combler), sans dépasser le maximum d'une catégorie (bilan de
l'équilibrage) ; moins de places remplies si les ajouts ne suffisent pas. Sans complément, la manabase
comblerait la liste courte avec des terrains (79 pour Karador : la synergie landfall lève son plafond).
opts : options de l'équilibrage.
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#generer|controleurs.atelier.generer]]

### lignes

```python
def lignes(cartes: Iterable[Carte]) -> list[str]
```

Ligne : [src/generation.py:335](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/generation.py#L335)

```text
Lignes de la liste du deck (une carte par ligne, au format de l'ajout de cartes de l'atelier).
```

**Utilisée par** : [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]], [[Projet/Code/generation#complement|generation.complement]], [[Projet/Code/lanceur#nouveau_deck|lanceur.nouveau_deck]]

## Tests

- `tests/test_generation.py`

## Fonctions internes

### _tribal

```python
def _tribal(t: str) -> But
```

Ligne : [src/generation.py:28](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/generation.py#L28)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/generation|generation]] (niveau du module), [[Projet/Code/generation#_table|generation._table]]

### _style

```python
def _style(s: str) -> But
```

Ligne : [src/generation.py:32](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/generation.py#L32)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/generation|generation]] (niveau du module), [[Projet/Code/generation#_table|generation._table]]

### _mot_cle

```python
def _mot_cle(k: str) -> But
```

Ligne : [src/generation.py:36](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/generation.py#L36)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/generation|generation]] (niveau du module), [[Projet/Code/generation#_table|generation._table]]

### _cle

```python
def _cle(texte: str) -> tuple[str, ...]
```

Ligne : [src/generation.py:208](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/generation.py#L208)

```text
Mots sans casse ni accents, pluriel en -s ou -x retiré (à partir de 5 lettres : « ours » reste « ours »).
```

**Utilisée par** : [[Projet/Code/generation#_table|generation._table]], [[Projet/Code/generation#mots_du_texte|generation.mots_du_texte]]

### _table

```python
def _table(
    ctypes: Iterable[str], keywords: Iterable[str], types_fr: dict[str, str] | None = None
) -> dict[tuple[str, ...], But]
```

Ligne : [src/generation.py:215](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/generation.py#L215)

```text
{mots : but} : les types français de l'index d'abord, puis ses noms anglais, MOTS ensuite (il l'emporte sur
un même mot).
```

**Utilisée par** : [[Projet/Code/generation#mots_du_texte|generation.mots_du_texte]]
