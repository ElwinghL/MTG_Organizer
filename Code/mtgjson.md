---
tags: [code, module]
fichier: "src/mtgjson.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# mtgjson

`src/mtgjson.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
mtgjson.py — complément MTGJSON de l'index Scryfall : ce que Scryfall ne donne pas.

  - saltiness EDHREC (edhrecSaltiness d'AtomicCards : à quel point la carte frustre la table, 0 à ~3) ;
  - decks Commander officiels où la carte apparaît (DeckList + un fichier par deck) ;
  - nom français de la carte et sous-types de créature français de sa ligne de type imprimée (foreignData) : le
    joueur peut taper « Anneau solaire » ou « des ours », les outils gardent le nom Scryfall.

Le complément tient dans scryfall_data/mtgjson_complement.json (clé = nom Scryfall en minuscules) ; il est
téléchargé et lu par controleurs/donnees.py (ensure_complement, load_complement). Ce module le construit
(build_complement) et le fusionne à l'oracle (merge) : les outils trouvent c["salt"], c["decks_officiels"],
c["nom_fr"] et c["types_fr"] dans l'oracle, et les noms français parmi les alias.
Source : https://mtgjson.com/api/v5/ (licence MIT).
```

## Utilisé par

- [[Projet/Code/controleurs.atelier|controleurs.atelier]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### build_complement

```python
def build_complement(
    atomic: dict[str, list[dict[str, Any]]], decks: list[tuple[dict[str, Any], dict[str, Any]]]
) -> dict[str, dict[str, Any]]
```

Ligne : [src/mtgjson.py:37](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/mtgjson.py#L37)

```text
atomic : data d'AtomicCards {nom: [faces]} ; decks : [(entrée de DeckList, data du deck)].
Renvoie {nom en minuscules: {"salt": float, "decks": [[nom, code, date]], "fr": nom français, "types_fr":
[[fr, en]]}} (clés absentes si inconnues).
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#ensure_complement|controleurs.donnees.ensure_complement]]

### merge

```python
def merge(oracle: dict[str, dict[str, Any]], data: dict[str, Any], alias: dict[str, str] | None = None) -> None
```

Ligne : [src/mtgjson.py:62](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/mtgjson.py#L62)

```text
Ajoute c["salt"], c["decks_officiels"], c["nom_fr"] et c["types_fr"] aux cartes de l'oracle ; data : le
complément {"version", "cartes"} (lu par controleurs/donnees.py). alias : les noms français y sont ajoutés (nom
entier et face avant), sauf un nom déjà carte ou alias (« Dragon » français d'une carte, nom anglais d'une
autre) et un nom porté par deux cartes : find ne doit jamais rendre une autre carte que celle qu'il rendait.
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#get_shared_index|controleurs.donnees.get_shared_index]]

### types_fr

```python
def types_fr(oracle: dict[str, dict[str, Any]]) -> dict[str, str]
```

Ligne : [src/mtgjson.py:91](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/mtgjson.py#L91)

```text
{type de créature français : type anglais} tiré des c["types_fr"] de l'oracle ; gardé seulement si au moins
PART_MIN des cartes le traduisent ainsi (« elfe » : Elf 411 fois, Barbarian une fois ; « légende » : dix types,
écarté).
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#generer|controleurs.atelier.generer]]

## Tests

- `tests/test_mtgjson.py`

## Fonctions internes

### _francais

```python
def _francais(face: dict[str, Any]) -> dict[str, Any] | None
```

Ligne : [src/mtgjson.py:22](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/mtgjson.py#L22)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/mtgjson#build_complement|mtgjson.build_complement]]

### _sous_types_fr

```python
def _sous_types_fr(face: dict[str, Any], fr: dict[str, Any]) -> list[list[str]]
```

Ligne : [src/mtgjson.py:26](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/mtgjson.py#L26)

```text
[[type français, type anglais]] de la ligne de type d'une créature, appariés dans l'ordre ; [] si les deux
lignes n'ont pas autant de sous-types (« Créature : elfe druide » ancien, texte rangé dans le type...).
```

**Utilisée par** : [[Projet/Code/mtgjson#build_complement|mtgjson.build_complement]]
