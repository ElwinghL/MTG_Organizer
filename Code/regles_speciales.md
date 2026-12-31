---
tags: [code, module]
fichier: "src/regles_speciales.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# regles_speciales

`src/regles_speciales.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
regles_speciales.py — cartes qui brisent les règles de construction (Rulebreaker, exemplaires multiples, deux
commandants...) ou de jeu (signalées dans le vault). Cœur sans I/O : la règle elle-même est le texte officiel
Scryfall de la carte (c["text"]) ; les tables disent seulement ce que le code en fait.
Les decks servent entre amis : une carte hors règles n'est jamais refusée, seulement signalée (avertissements).
```

## Utilisé par

- [[Projet/Code/atelier|atelier]]
- [[Projet/Code/controleurs.atelier|controleurs.atelier]]
- [[Projet/Code/equilibrage|equilibrage]]
- [[Projet/Code/fiche|fiche]]
- [[Projet/Code/manabase|manabase]]
- [[Projet/Code/vues.notes|vues.notes]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### rule_of

```python
def rule_of(cmd: Carte | None) -> Regle | None
```

Ligne : [src/regles_speciales.py:143](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/regles_speciales.py#L143)

```text
Ce qu'autorise le commandant hors de son identité : {"autorise": prédicat, None si illisible, ou absent,
"basiques": tous basiques, "terrains": tous terrains}. Commandant ordinaire : None.
```

**Utilisée par** : [[Projet/Code/regles_speciales#deck_rule|regles_speciales.deck_rule]], [[Projet/Code/vues.notes#_regles_du_commandant|vues.notes._regles_du_commandant]]

### deck_rule

```python
def deck_rule(cmds: Iterable[Carte]) -> Regle | None
```

Ligne : [src/regles_speciales.py:161](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/regles_speciales.py#L161)

```text
Règle du deck (rule_of) d'après ses commandants : celle du premier qui en a une ; None sinon.
```

**Utilisée par** : [[Projet/Code/atelier#contexte_synergie|atelier.contexte_synergie]], [[Projet/Code/equilibrage#analyse|equilibrage.analyse]], [[Projet/Code/manabase#run|manabase.run]], [[Projet/Code/regles_speciales#land_identity|regles_speciales.land_identity]], [[Projet/Code/regles_speciales#warnings|regles_speciales.warnings]]

### identity

```python
def identity(cmds: Iterable[Carte]) -> set[str]
```

Ligne : [src/regles_speciales.py:166](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/regles_speciales.py#L166)

```text
Identité couleur des commandants : union (partenaires).
```

**Utilisée par** : [[Projet/Code/atelier#contexte_synergie|atelier.contexte_synergie]], [[Projet/Code/controleurs.atelier#generer|controleurs.atelier.generer]], [[Projet/Code/equilibrage#deck_identity|equilibrage.deck_identity]], [[Projet/Code/manabase#deck_identity|manabase.deck_identity]], [[Projet/Code/regles_speciales#mana_colors|regles_speciales.mana_colors]], [[Projet/Code/regles_speciales#land_identity|regles_speciales.land_identity]], [[Projet/Code/regles_speciales#warnings|regles_speciales.warnings]]

### pair_problem

```python
def pair_problem(a: Carte, b: Carte) -> str | None
```

Ligne : [src/regles_speciales.py:175](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/regles_speciales.py#L175)

```text
Pourquoi a et b ne peuvent pas commander ensemble (texte), ou None : Partner (ou Partner—groupe identique),
Partner with l'autre, Friends forever, Choose a Background avec un Background, Doctor's companion avec un
Doctor.
```

**Utilisée par** : [[Projet/Code/atelier#commander_completions|atelier.commander_completions]], [[Projet/Code/fiche#valider|fiche.valider]], [[Projet/Code/manabase#find_commanders|manabase.find_commanders]], [[Projet/Code/manabase#commander_in_list|manabase.commander_in_list]]

### allows_second

```python
def allows_second(c: Carte) -> bool
```

Ligne : [src/regles_speciales.py:199](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/regles_speciales.py#L199)

```text
Le commandant c peut-il en avoir un second (mêmes mots-clés que pair_problem) ? Sert à l'autocomplétion
du lanceur, qui ne propose « ; » qu'après un tel commandant (décision de l'utilisateur).
```

**Utilisée par** : [[Projet/Code/atelier#commander_completions|atelier.commander_completions]]

### allowed_off_identity

```python
def allowed_off_identity(rule: Regle | None, c: Carte) -> bool
```

Ligne : [src/regles_speciales.py:210](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/regles_speciales.py#L210)

```text
Carte hors identité qu'on peut PROPOSER (équilibrage, utilitaires de mana) : le prédicat la reconnaît.
```

**Utilisée par** : [[Projet/Code/equilibrage#_addable|equilibrage._addable]], [[Projet/Code/manabase#identity_ok|manabase.identity_ok]]

### is_land

```python
def is_land(c: Carte) -> bool
```

Ligne : [src/regles_speciales.py:215](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/regles_speciales.py#L215)

```text
Vrai si la carte est un terrain (ligne de type de la face avant).
```

**Utilisée par** : [[Projet/Code/regles_speciales#mana_colors|regles_speciales.mana_colors]], [[Projet/Code/regles_speciales#warnings|regles_speciales.warnings]]

### mana_colors

```python
def mana_colors(cmds: Iterable[Carte], cards: Iterable[Carte]) -> set[str]
```

Ligne : [src/regles_speciales.py:220](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/regles_speciales.py#L220)

```text
Couleurs que la manabase sert : commandants + cartes non-terrains du deck. Une carte hors identité
présente est supposée voulue (Rulebreaker, ou zozoterie entre amis, signalée par warnings).
```

**Utilisée par** : [[Projet/Code/atelier#synergie|atelier.synergie]], [[Projet/Code/equilibrage#analyse|equilibrage.analyse]], [[Projet/Code/manabase#list_needs|manabase.list_needs]], [[Projet/Code/manabase#deck_identity|manabase.deck_identity]]

### land_identity

```python
def land_identity(cmds: Sequence[Carte]) -> set[str]
```

Ligne : [src/regles_speciales.py:230](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/regles_speciales.py#L230)

```text
Identité des terrains non basiques et des cailloux proposés : celle des commandants, toutes les couleurs
si un Rulebreaker autorise tous les terrains (Grizzlegom).
```

**Utilisée par** : [[Projet/Code/manabase#deck_identity|manabase.deck_identity]]

### max_copies

```python
def max_copies(c: Carte, cmds: Iterable[Carte] = ()) -> float
```

Ligne : [src/regles_speciales.py:237](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/regles_speciales.py#L237)

```text
Exemplaires permis dans un deck Commander : 1, sauf basiques et cartes qui le disent.
```

**Utilisée par** : [[Projet/Code/regles_speciales#rules_broken|regles_speciales.rules_broken]], [[Projet/Code/regles_speciales#warnings|regles_speciales.warnings]]

### rules_broken

```python
def rules_broken(c: Carte) -> list[str]
```

Ligne : [src/regles_speciales.py:253](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/regles_speciales.py#L253)

```text
Règles que la carte brise, d'après le texte officiel et GAME_RULES (vault) : [libellé].
```

**Utilisée par** : [[Projet/Code/vues.notes#_carte_entete|vues.notes._carte_entete]]

### warnings

```python
def warnings(cmds: Sequence[Carte], entries: Sequence[tuple[int, Carte]]) -> list[tuple[str, str]]
```

Ligne : [src/regles_speciales.py:275](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/regles_speciales.py#L275)

```text
[(carte, raison)] pour un deck [(quantité, carte)] et ses commandants (liste, vide si inconnus) : non légale
en Commander, hors identité sans règle qui l'autorise, trop d'exemplaires. Avertissement seulement.
```

**Utilisée par** : [[Projet/Code/vues.notes#_regles_du_commandant|vues.notes._regles_du_commandant]]

## Tests

- `tests/test_cartes_custom.py`
- `tests/test_commandant_liste.py`
- `tests/test_regles_speciales.py`

## Cartes particulières

### Aeon Engine

[[Cartes/Aeon Engine|Aeon Engine]]

- ligne 101 : structure des tours

### Alesha, Who Makes History

[[Cartes/Alesha, Who Makes History|Alesha, Who Makes History]]

- ligne 70 : Rulebreaker, « trans characters » (pas dans les données)

### Animate Spell

[[Cartes/Animate Spell|Animate Spell]]

- ligne 120 : cartes Un-set et playtest

### Arvad of the Weatherlight

[[Cartes/Arvad of the Weatherlight|Arvad of the Weatherlight]]

- ligne 60 : Rulebreaker, permanents légendaires de toute couleur

### Brothers Yamazaki

[[Cartes/Brothers Yamazaki|Brothers Yamazaki]]

- ligne 90 : règle des légendes

### Byode, Inverse Sun

[[Cartes/Byode, Inverse Sun|Byode, Inverse Sun]]

- ligne 74 : cartes Universes Beyond de toute identité (sans le mot Rulebreaker)

### Cheatyface

[[Cartes/Cheatyface|Cheatyface]]

- ligne 116 : cartes Un-set

### Cunning Wish

[[Cartes/Cunning Wish|Cunning Wish]]

- ligne 112 : cartes hors de la partie

### Daxiver, Izzet Electromancer

[[Cartes/Daxiver, Izzet Electromancer|Daxiver, Izzet Electromancer]]

- ligne 62 : Rulebreaker, éphémères et rituels de toute couleur

### Eon Hub

[[Cartes/Eon Hub|Eon Hub]]

- ligne 101 : structure des tours

### Exploration

[[Cartes/Exploration|Exploration]]

- ligne 93 : un terrain par tour

### Fastbond

[[Cartes/Fastbond|Fastbond]]

- ligne 93 : un terrain par tour

### Grizzlegom, Hurloon Hero

[[Cartes/Grizzlegom, Hurloon Hero|Grizzlegom, Hurloon Hero]]

- ligne 58 : Rulebreaker, tous les terrains

### Hadran, Naya Sunseeder

[[Cartes/Hadran, Naya Sunseeder|Hadran, Naya Sunseeder]]

- ligne 66 : Rulebreaker, créatures de force 4 ou plus de toute couleur

### Laboratory Maniac

[[Cartes/Laboratory Maniac|Laboratory Maniac]]

- ligne 83 : défaite

### Lich's Mirror

[[Cartes/Lich's Mirror|Lich's Mirror]]

- ligne 83 : défaite

### Living Wish

[[Cartes/Living Wish|Living Wish]]

- ligne 112 : cartes hors de la partie

### Maular, the Next Evolution

[[Cartes/Maular, the Next Evolution|Maular, the Next Evolution]]

- ligne 56 : Rulebreaker, créatures de valeur de mana 7 ou plus, tous basiques

### Mirror Gallery

[[Cartes/Mirror Gallery|Mirror Gallery]]

- ligne 90 : règle des légendes

### Mister Cheddar, Cheese Sliver

[[Cartes/Mister Cheddar, Cheese Sliver|Mister Cheddar, Cheese Sliver]]

- ligne 241 : en commandant, autant de chaque Sliver qu'on veut

### Mothers Yamazaki

[[Cartes/Mothers Yamazaki|Mothers Yamazaki]]

- ligne 247 : deux exemplaires, commandants tous les deux

### Mox Lotus

[[Cartes/Mox Lotus|Mox Lotus]]

- ligne 120 : cartes Un-set et playtest

### Omnath, Locus of Mana

[[Cartes/Omnath, Locus of Mana|Omnath, Locus of Mana]]

- ligne 98 : la réserve de mana ne se vide plus

### One with Death

[[Cartes/One with Death|One with Death]]

- ligne 88 : un sort qui fait perdre la partie

### Panglacial Wurm

[[Cartes/Panglacial Wurm|Panglacial Wurm]]

- ligne 108 : lancée depuis la bibliothèque pendant une recherche

### Paradox Haze

[[Cartes/Paradox Haze|Paradox Haze]]

- ligne 101 : structure des tours

### Platinum Angel

[[Cartes/Platinum Angel|Platinum Angel]]

- ligne 83 : défaite

### R&D's Secret Lair

[[Cartes/R&D's Secret Lair|R&D's Secret Lair]]

- ligne 116 : cartes Un-set

### Reliquary Tower

[[Cartes/Reliquary Tower|Reliquary Tower]]

- ligne 96 : taille maximale de la main

### Richard Garfield, Ph.D.

[[Cartes/Richard Garfield, Ph.D.|Richard Garfield, Ph.D.]]

- ligne 116 : cartes Un-set

### Rules Lawyer

[[Cartes/Rules Lawyer|Rules Lawyer]]

- ligne 83 : défaite

### Seluma, Light of Aysen

[[Cartes/Seluma, Light of Aysen|Seluma, Light of Aysen]]

- ligne 50 : Rulebreaker, Angels de toute identité et tous basiques

### Shahrazad

[[Cartes/Shahrazad|Shahrazad]]

- ligne 110 : sous-partie

### Spike, Tournament Grinder

[[Cartes/Spike, Tournament Grinder|Spike, Tournament Grinder]]

- ligne 112 : cartes hors de la partie

### Staying Power

[[Cartes/Staying Power|Staying Power]]

- ligne 120 : cartes Un-set et playtest

### Teferi, Time Raveler

[[Cartes/Teferi, Time Raveler|Teferi, Time Raveler]]

- ligne 106 : timing des sorts adverses

### The Everforger

[[Cartes/The Everforger|The Everforger]]

- ligne 54 : Rulebreaker, créatures-artefacts et Equipment de toute identité, tous basiques

### The Flavormancer

[[Cartes/The Flavormancer|The Flavormancer]]

- ligne 124 : types selon le lore

### The Mystery Booster

[[Cartes/The Mystery Booster|The Mystery Booster]]

- ligne 72 : Rulebreaker companion, cartes Mystery Booster et playtest seulement

### The Unluckiest Planeswalker

[[Cartes/The Unluckiest Planeswalker|The Unluckiest Planeswalker]]

- ligne 48 : Rulebreaker, Auras de toute identité et tous basiques

### Time Sidewalk

[[Cartes/Time Sidewalk|Time Sidewalk]]

- ligne 101 : structure des tours

### Tolabow, Loch Rascal

[[Cartes/Tolabow, Loch Rascal|Tolabow, Loch Rascal]]

- ligne 68 : Rulebreaker, une couleur au choix pour les éphémères et rituels

### Upwelling

[[Cartes/Upwelling|Upwelling]]

- ligne 98 : la réserve de mana ne se vide plus

### Valko Indorian

[[Cartes/Valko Indorian|Valko Indorian]]

- ligne 52 : Rulebreaker, cartes Phyrexian (lu comme le type de créature) et tous basiques

### Valko Indorian, Researcher

[[Cartes/Valko Indorian, Researcher|Valko Indorian, Researcher]]

- ligne 64 : Rulebreaker, artefacts et enchantements de toute couleur

### Whtz, the Bibliophile

[[Cartes/Whtz, the Bibliophile|Whtz, the Bibliophile]]

- ligne 76 : Rulebreaker, pas de taille maximale ; aucune carte hors identité

## Fonctions internes

### _types

```python
def _types(c: Carte) -> str
```

Ligne : [src/regles_speciales.py:18](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/regles_speciales.py#L18)

```text
Supertypes et types de la face avant (avant « — »).
```

**Utilisée par** : [[Projet/Code/regles_speciales#_is|regles_speciales._is]], [[Projet/Code/regles_speciales#max_copies|regles_speciales.max_copies]], [[Projet/Code/regles_speciales#rules_broken|regles_speciales.rules_broken]], [[Projet/Code/regles_speciales#warnings|regles_speciales.warnings]]

### _sub

```python
def _sub(c: Carte, word: str) -> bool
```

Ligne : [src/regles_speciales.py:23](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/regles_speciales.py#L23)

```text
Sous-type de la face avant (après « — »).
```

**Utilisée par** : [[Projet/Code/regles_speciales|regles_speciales]] (niveau du module), [[Projet/Code/regles_speciales#pair_problem|regles_speciales.pair_problem]], [[Projet/Code/regles_speciales#allows_second|regles_speciales.allows_second]], [[Projet/Code/regles_speciales#max_copies|regles_speciales.max_copies]]

### _is

```python
def _is(c: Carte, word: str) -> bool
```

Ligne : [src/regles_speciales.py:29](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/regles_speciales.py#L29)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/regles_speciales|regles_speciales]] (niveau du module), [[Projet/Code/regles_speciales#is_land|regles_speciales.is_land]]

### _power

```python
def _power(c: Carte) -> int
```

Ligne : [src/regles_speciales.py:33](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/regles_speciales.py#L33)

```text
Force imprimée (face avant) en nombre, 0 si absente ou variable (« * »).
```

**Utilisée par** : [[Projet/Code/regles_speciales|regles_speciales]] (niveau du module)

### _universes_beyond

```python
def _universes_beyond(c: Carte) -> bool
```

Ligne : [src/regles_speciales.py:39](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/regles_speciales.py#L39)

```text
Carte Universes Beyond : une de ses impressions porte la marque Scryfall « universesbeyond ».
```

**Utilisée par** : [[Projet/Code/regles_speciales|regles_speciales]] (niveau du module)
