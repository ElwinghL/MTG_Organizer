---
tags: [code, module]
fichier: "src/synergie.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# synergie

`src/synergie.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
synergie.py : pertinence d'une carte pour un deck, commune aux terrains utilitaires (manabase.py, écran des terrains)
et aux « Cartes qui synergisent » de l'équilibrage. Ne dépend pas du rang EDHREC : une carte maison (custom/) y a sa
place ; le rang ne sert qu'à départager (au plus 1 point).

Usage : prof = profile(sorts, commandants), puis relevance(carte, prof) pour chaque candidate. Le profil est calculé une
fois : parcourir l'oracle entier ne relit pas le deck à chaque carte.
```

## Utilise

- [[Projet/Code/scryfall_bulk|scryfall_bulk]]
- [[Projet/Code/styles|styles]]

## Fonctions et classes

- `strip_reminder` (ligne 20)
- `load_creature_types` (ligne 24) : Remplit CREATURE_TYPES d'après l'index (une fois par processus).
- `creature_words` (ligne 42)
- `cited_creature_types` (ligne 64) : {type minuscule : première carte qui le cite} : types que les sorts du deck soutiennent (« Saprolings you
- `_types` (ligne 133) : Types de créature d'une carte ; aucun pour un changelin : tous les types, donc aucun thème
- `plan_text` (ligne 139) : Ce que demande le texte d'un commandant : conditions de ses déclencheurs (« Whenever ..., ») et coûts de ses
- `profile` (ligne 152) : Ce que le deck est et demande, pondéré par les quantités. spells : [(carte, quantité)], hors commandants
- `traits` (ligne 180) : Ce que relevance lit d'une carte, indépendamment du deck : calculé une fois par carte (atelier : à l'ouverture
- `relevance` (ligne 197) : (score, [étiquettes]) : part du deck qui répond à ce que demande la carte, poids de SIGNALS ; two_way : aussi
- `score` (ligne 205) : relevance sur les traits d'une carte (traits) : sans regex sur la carte, rapide sur tout l'index.

## Tests

- `tests/test_decks_reference.py`
- `tests/test_equilibrage.py`
- `tests/test_synergie.py`

## Cartes particulières

### Drannith Ruins

[[Cartes/Drannith Ruins|Drannith Ruins]]

- ligne 52 : « non-Human » exclut ce type, ne le cite pas
