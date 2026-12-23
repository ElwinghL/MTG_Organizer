---
tags: [code, module]
fichier: "src/regles_speciales.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# regles_speciales

`src/regles_speciales.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
regles_speciales.py — cartes qui brisent les règles de construction (Rulebreaker, exemplaires multiples, deux
commandants...) ou de jeu (signalées dans le vault). Cœur sans I/O : la règle elle-même est le texte officiel
Scryfall de la carte (c["text"]) ; les tables disent seulement ce que le code en fait.
Les decks servent entre amis : une carte hors règles n'est jamais refusée, seulement signalée (avertissements).
```

## Fonctions et classes

- `_types` (ligne 12) : Supertypes et types de la face avant (avant « — »).
- `_sub` (ligne 17) : Sous-type de la face avant (après « — »).
- `_is` (ligne 23)
- `_power` (ligne 27) : Force imprimée (face avant) en nombre, 0 si absente ou variable (« * »).
- `_universes_beyond` (ligne 33) : Carte Universes Beyond : une de ses impressions porte la marque Scryfall « universesbeyond ».
- `rule_of` (ligne 137) : Ce qu'autorise le commandant hors de son identité : {"autorise": prédicat, None si illisible, ou absent,
- `deck_rule` (ligne 155) : Règle du deck (rule_of) d'après ses commandants : celle du premier qui en a une ; None sinon.
- `identity` (ligne 160) : Identité couleur des commandants : union (partenaires).
- `pair_problem` (ligne 169) : Pourquoi a et b ne peuvent pas commander ensemble (texte), ou None : Partner (ou Partner—groupe identique),
- `allows_second` (ligne 193) : Le commandant c peut-il en avoir un second (mêmes mots-clés que pair_problem) ? Sert à l'autocomplétion
- `allowed_off_identity` (ligne 204) : Carte hors identité qu'on peut PROPOSER (équilibrage, utilitaires de mana) : le prédicat la reconnaît.
- `is_land` (ligne 209)
- `mana_colors` (ligne 213) : Couleurs que la manabase sert : commandants + cartes non-terrains du deck. Une carte hors identité
- `land_identity` (ligne 223) : Identité des terrains non basiques et des cailloux proposés : celle des commandants, toutes les couleurs
- `max_copies` (ligne 230) : Exemplaires permis dans un deck Commander : 1, sauf basiques et cartes qui le disent.
- `rules_broken` (ligne 246) : Règles que la carte brise, d'après le texte officiel et GAME_RULES (vault) : [libellé].
- `warnings` (ligne 268) : [(carte, raison)] pour un deck [(quantité, carte)] et ses commandants (liste, vide si inconnus) : non légale

## Tests

- `tests/test_cartes_custom.py`
- `tests/test_commandant_liste.py`
- `tests/test_regles_speciales.py`

## Cartes particulières

### Aeon Engine

[[Cartes/Aeon Engine|Aeon Engine]]

- ligne 95 : structure des tours

### Alesha, Who Makes History

[[Cartes/Alesha, Who Makes History|Alesha, Who Makes History]]

- ligne 64 : Rulebreaker, « trans characters » (pas dans les données)

### Animate Spell

[[Cartes/Animate Spell|Animate Spell]]

- ligne 114 : cartes Un-set et playtest

### Arvad of the Weatherlight

[[Cartes/Arvad of the Weatherlight|Arvad of the Weatherlight]]

- ligne 54 : Rulebreaker, permanents légendaires de toute couleur

### Brothers Yamazaki

[[Cartes/Brothers Yamazaki|Brothers Yamazaki]]

- ligne 84 : règle des légendes

### Byode, Inverse Sun

[[Cartes/Byode, Inverse Sun|Byode, Inverse Sun]]

- ligne 68 : cartes Universes Beyond de toute identité (sans le mot Rulebreaker)

### Cheatyface

[[Cartes/Cheatyface|Cheatyface]]

- ligne 110 : cartes Un-set

### Cunning Wish

[[Cartes/Cunning Wish|Cunning Wish]]

- ligne 106 : cartes hors de la partie

### Daxiver, Izzet Electromancer

[[Cartes/Daxiver, Izzet Electromancer|Daxiver, Izzet Electromancer]]

- ligne 56 : Rulebreaker, éphémères et rituels de toute couleur

### Eon Hub

[[Cartes/Eon Hub|Eon Hub]]

- ligne 95 : structure des tours

### Exploration

[[Cartes/Exploration|Exploration]]

- ligne 87 : un terrain par tour

### Fastbond

[[Cartes/Fastbond|Fastbond]]

- ligne 87 : un terrain par tour

### Grizzlegom, Hurloon Hero

[[Cartes/Grizzlegom, Hurloon Hero|Grizzlegom, Hurloon Hero]]

- ligne 52 : Rulebreaker, tous les terrains

### Hadran, Naya Sunseeder

[[Cartes/Hadran, Naya Sunseeder|Hadran, Naya Sunseeder]]

- ligne 60 : Rulebreaker, créatures de force 4 ou plus de toute couleur

### Laboratory Maniac

[[Cartes/Laboratory Maniac|Laboratory Maniac]]

- ligne 77 : défaite

### Lich's Mirror

[[Cartes/Lich's Mirror|Lich's Mirror]]

- ligne 77 : défaite

### Living Wish

[[Cartes/Living Wish|Living Wish]]

- ligne 106 : cartes hors de la partie

### Maular, the Next Evolution

[[Cartes/Maular, the Next Evolution|Maular, the Next Evolution]]

- ligne 50 : Rulebreaker, créatures de valeur de mana 7 ou plus, tous basiques

### Mirror Gallery

[[Cartes/Mirror Gallery|Mirror Gallery]]

- ligne 84 : règle des légendes

### Mister Cheddar, Cheese Sliver

[[Cartes/Mister Cheddar, Cheese Sliver|Mister Cheddar, Cheese Sliver]]

- ligne 234 : en commandant, autant de chaque Sliver qu'on veut

### Mothers Yamazaki

[[Cartes/Mothers Yamazaki|Mothers Yamazaki]]

- ligne 240 : deux exemplaires, commandants tous les deux

### Mox Lotus

[[Cartes/Mox Lotus|Mox Lotus]]

- ligne 114 : cartes Un-set et playtest

### Omnath, Locus of Mana

[[Cartes/Omnath, Locus of Mana|Omnath, Locus of Mana]]

- ligne 92 : la réserve de mana ne se vide plus

### One with Death

[[Cartes/One with Death|One with Death]]

- ligne 82 : un sort qui fait perdre la partie

### Panglacial Wurm

[[Cartes/Panglacial Wurm|Panglacial Wurm]]

- ligne 102 : lancée depuis la bibliothèque pendant une recherche

### Paradox Haze

[[Cartes/Paradox Haze|Paradox Haze]]

- ligne 95 : structure des tours

### Platinum Angel

[[Cartes/Platinum Angel|Platinum Angel]]

- ligne 77 : défaite

### R&D's Secret Lair

[[Cartes/R&D's Secret Lair|R&D's Secret Lair]]

- ligne 110 : cartes Un-set

### Reliquary Tower

[[Cartes/Reliquary Tower|Reliquary Tower]]

- ligne 90 : taille maximale de la main

### Richard Garfield, Ph.D.

[[Cartes/Richard Garfield, Ph.D.|Richard Garfield, Ph.D.]]

- ligne 110 : cartes Un-set

### Rules Lawyer

[[Cartes/Rules Lawyer|Rules Lawyer]]

- ligne 77 : défaite

### Seluma, Light of Aysen

[[Cartes/Seluma, Light of Aysen|Seluma, Light of Aysen]]

- ligne 44 : Rulebreaker, Angels de toute identité et tous basiques

### Shahrazad

[[Cartes/Shahrazad|Shahrazad]]

- ligne 104 : sous-partie

### Spike, Tournament Grinder

[[Cartes/Spike, Tournament Grinder|Spike, Tournament Grinder]]

- ligne 106 : cartes hors de la partie

### Staying Power

[[Cartes/Staying Power|Staying Power]]

- ligne 114 : cartes Un-set et playtest

### Teferi, Time Raveler

[[Cartes/Teferi, Time Raveler|Teferi, Time Raveler]]

- ligne 100 : timing des sorts adverses

### The Everforger

[[Cartes/The Everforger|The Everforger]]

- ligne 48 : Rulebreaker, créatures-artefacts et Equipment de toute identité, tous basiques

### The Flavormancer

[[Cartes/The Flavormancer|The Flavormancer]]

- ligne 118 : types selon le lore

### The Mystery Booster

[[Cartes/The Mystery Booster|The Mystery Booster]]

- ligne 66 : Rulebreaker companion, cartes Mystery Booster et playtest seulement

### The Unluckiest Planeswalker

[[Cartes/The Unluckiest Planeswalker|The Unluckiest Planeswalker]]

- ligne 42 : Rulebreaker, Auras de toute identité et tous basiques

### Time Sidewalk

[[Cartes/Time Sidewalk|Time Sidewalk]]

- ligne 95 : structure des tours

### Tolabow, Loch Rascal

[[Cartes/Tolabow, Loch Rascal|Tolabow, Loch Rascal]]

- ligne 62 : Rulebreaker, une couleur au choix pour les éphémères et rituels

### Upwelling

[[Cartes/Upwelling|Upwelling]]

- ligne 92 : la réserve de mana ne se vide plus

### Valko Indorian

[[Cartes/Valko Indorian|Valko Indorian]]

- ligne 46 : Rulebreaker, cartes Phyrexian (lu comme le type de créature) et tous basiques

### Valko Indorian, Researcher

[[Cartes/Valko Indorian, Researcher|Valko Indorian, Researcher]]

- ligne 58 : Rulebreaker, artefacts et enchantements de toute couleur

### Whtz, the Bibliophile

[[Cartes/Whtz, the Bibliophile|Whtz, the Bibliophile]]

- ligne 70 : Rulebreaker, pas de taille maximale ; aucune carte hors identité
