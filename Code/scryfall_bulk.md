---
tags: [code, module]
fichier: "src/scryfall_bulk.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# scryfall_bulk

`src/scryfall_bulk.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
scryfall_bulk.py — modèle de l'index Scryfall : lecteur de ligne de decklist (LINE_RE) et conversion des
impressions du bulk en index (oracle et alias, jetons, images). Rien n'est lu ni téléchargé ici :
controleurs/donnees.py lit le fichier, nourrit ces fonctions et met leur résultat en cache.

Index partagé, dont chaque outil tire sa propre vue en mémoire :
  oracle[nom_en_minuscules] = {champs Oracle..., "prints": [impressions]}
  alias[nom_alternatif]     = nom Oracle (noms de saveur / noms imprimés)
```

## Utilisé par

- [[Projet/Code/controleurs.apercu|controleurs.apercu]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/homogeneise_sets|homogeneise_sets]]
- [[Projet/Code/manabase|manabase]]
- [[Projet/Code/synergie|synergie]]
- [[Projet/Code/vault_obsidian|vault_obsidian]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### creature_subtypes

```python
def creature_subtypes(type_line: str) -> list[str]
```

Ligne : [src/scryfall_bulk.py:30](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/scryfall_bulk.py#L30)

```text
Types de créature d'une ligne de type (Merfolk, Time Lord), face avant ; vide hors créature / Kindred.
Règle 205.3m : Time Lord est le seul type de créature en deux mots (la ligne de type sépare par des espaces).
```

**Utilisée par** : [[Projet/Code/scryfall_bulk#add_custom_cards|scryfall_bulk.add_custom_cards]], [[Projet/Code/synergie#load_creature_types|synergie.load_creature_types]], [[Projet/Code/synergie#_types|synergie._types]], [[Projet/Code/synergie#traits|synergie.traits]], [[Projet/Code/vault_obsidian#creature_types|vault_obsidian.creature_types]]

### make_signature

```python
def make_signature(*parts: object) -> str
```

Ligne : [src/scryfall_bulk.py:39](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/scryfall_bulk.py#L39)

```text
Empreinte du code et des réglages qui déterminent le contenu d'un index.
Passe des fonctions (leur code source est hashé) et des constantes
(leur repr est hashé) : si l'un change, l'index est reconstruit.
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#shared_signature|controleurs.donnees.shared_signature]], [[Projet/Code/controleurs.donnees#get_token_index|controleurs.donnees.get_token_index]], [[Projet/Code/controleurs.donnees#get_print_index|controleurs.donnees.get_print_index]]

### front_type

```python
def front_type(c: Carte) -> str
```

Ligne : [src/scryfall_bulk.py:72](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/scryfall_bulk.py#L72)

```text
Ligne de type de la face avant d'une carte du bulk (« A // B » : A).
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#shared_signature|controleurs.donnees.shared_signature]], [[Projet/Code/scryfall_bulk#build_shared|scryfall_bulk.build_shared]]

### build_shared

```python
def build_shared(cards: Iterable[Carte]) -> tuple[Oracle, Alias]
```

Ligne : [src/scryfall_bulk.py:77](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/scryfall_bulk.py#L77)

```text
(oracle, alias) à partir des impressions du bulk (dict Scryfall) : cartes anglaises seulement, sans
jetons ni cartes hors jeu (SKIP_LAYOUTS).
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#_shared_raw|controleurs.donnees._shared_raw]], [[Projet/Code/controleurs.donnees#shared_signature|controleurs.donnees.shared_signature]]

### add_custom_cards

```python
def add_custom_cards(data: tuple[Oracle, Alias], cards: dict[str, Carte]) -> tuple[Oracle, Alias]
```

Ligne : [src/scryfall_bulk.py:158](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/scryfall_bulk.py#L158)

```text
Ajoute les cartes personnalisées (lues par controleurs/donnees.py) à l'index (oracle, alias).
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#get_shared_index|controleurs.donnees.get_shared_index]]

### build_tokens

```python
def build_tokens(
    cards: Iterable[Carte],
) -> tuple[dict[tuple[str, str], list[tuple[str, str, str]]], dict[str, dict[str, Any]]]
```

Ligne : [src/scryfall_bulk.py:197](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/scryfall_bulk.py#L197)

```text
Jetons et emblèmes, à part de l'index partagé (qui les exclut) :
links[(set, num) d'une carte] = [(jeton, set, num) de l'impression liée par Scryfall (all_parts)]
(un lien all_parts compte s'il mène à une carte de TOKEN_LAYOUTS, quel que soit son « component »)
prints[jeton] = {"name": nom, "prints": [(set, num)], "img": {(set, num): petite image},
                 "look": {(set, num): {champs d'apparence (LOOK)}}},
jeton = oracle_id (ou nom, à défaut).
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#get_token_index|controleurs.donnees.get_token_index]]

### build_prints

```python
def build_prints(cards: Iterable[Carte]) -> dict[tuple[str, str], tuple[Any, ...]]
```

Ligne : [src/scryfall_bulk.py:235](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/scryfall_bulk.py#L235)

```text
{(set, numéro): (nom du set, date de sortie, URL de la petite image, [[illustration_id, URL art_crop]])}.
La grande image a la même URL avec /normal/ au lieu de /small/. Les illustrations sont données face par
face (carte à deux faces : deux illustrations) ; le vault n'affiche qu'une fois une même illustration.
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#get_print_index|controleurs.donnees.get_print_index]]

### missing_fields

```python
def missing_fields(card: Carte) -> list[str]
```

Ligne : [src/scryfall_bulk.py:282](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/scryfall_bulk.py#L282)

```text
Champs de REQUIRED_FIELDS absents de la carte (format Scryfall modifié ?).
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#diagnostic|controleurs.donnees.diagnostic]]

## Tests

- `tests/test_donnees.py`
- `tests/test_equilibrage.py`
- `tests/test_scryfall_bulk.py`
- `tests/test_vault.py`

## Fonctions internes

### _price

```python
def _price(c: Carte) -> float | None
```

Ligne : [src/scryfall_bulk.py:57](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/scryfall_bulk.py#L57)

```text
Prix USD (non-foil, sinon foil) d'une impression, ou None.
```

**Utilisée par** : [[Projet/Code/scryfall_bulk#build_shared|scryfall_bulk.build_shared]]
