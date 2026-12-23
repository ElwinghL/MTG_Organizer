---
tags: [code, module]
fichier: "src/mtgjson.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# mtgjson

`src/mtgjson.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
mtgjson.py — complément MTGJSON de l'index Scryfall : ce que Scryfall ne donne pas.

  - saltiness EDHREC (edhrecSaltiness d'AtomicCards : à quel point la carte frustre la table, 0 à ~3) ;
  - decks Commander officiels où la carte apparaît (DeckList + un fichier par deck).

Le complément tient dans scryfall_data/mtgjson_complement.json (clé = nom Scryfall en minuscules) ; il est
téléchargé et lu par controleurs/donnees.py (ensure_complement, load_complement). Ce module le construit
(build_complement) et le fusionne à l'oracle (merge) : les outils trouvent c["salt"] et c["decks_officiels"]
dans l'oracle.
Source : https://mtgjson.com/api/v5/ (licence MIT).
```

## Fonctions et classes

- `build_complement` (ligne 14) : atomic : data d'AtomicCards {nom: [faces]} ; decks : [(entrée de DeckList, data du deck)].
- `merge` (ligne 29) : Ajoute c["salt"] et c["decks_officiels"] aux cartes de l'oracle ; data : le complément {"version", "cartes"}

## Tests

- `tests/test_mtgjson.py`
