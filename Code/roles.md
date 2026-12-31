---
tags: [code, module]
fichier: "src/roles.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# roles

`src/roles.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
roles.py — fonctions d'une carte (ramp, pioche, removal...) repérées sur son texte Oracle.

Partagé par vault_obsidian.py (composition et présentation des decks) et equilibrage.py
(comptage par catégorie) : une seule définition des rôles.

Classements tranchés carte par carte (docstring : reprise dans la note Code/roles du vault)
- Hors Ramp : jetons de mana créés par un autre joueur (An Offer You Can't Refuse, Buy Your Silence,
  Wanted Scoundrels). Reste Ramp : « that player, you create » (Guild Artisan).
- Hors Pioche : pioche d'un adversaire, du contrôleur ou du propriétaire d'une autre carte
  (Smothering Tithe, Fate Unraveler, Prophesied End, Master of the Feast, Apple of Eden, Isu Relic).
- Laissés en Pioche par choix, alors que ce n'est pas forcément soi qui pioche :
  - « each player draws », pioche symétrique (Nekusar, the Mindrazer ; Círdan the Shipwright ; Fascination) ;
  - « that player draws », surtout la pioche de chaque joueur à son tour (Kami of the Crescent Moon,
    Glademuse) et la cible d'un effet (Lodestone Bauble) ;
  - « they draw », sens variable (Wildfire Howl, Mishra's Command, Coiling Rebirth) ;
  - « target player draws », soi en pratique (Stroke of Genius, Mind Spiral) ;
  - « a player draws », punition de la pioche des autres (Phyrexian Tyranny, Booby Trap, Norn's Decree).
```

## Utilisé par

- [[Projet/Code/equilibrage|equilibrage]]
- [[Projet/Code/styles|styles]]
- [[Projet/Code/vault_obsidian|vault_obsidian]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### draw_by_others

```python
def draw_by_others(c: dict[str, Any]) -> bool
```

Ligne : [src/roles.py:139](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/roles.py#L139)

```text
Vrai si toutes les pioches de la carte sont faites par « each / that / target / a player » ou « they ».
```

**Utilisée par** : [[Projet/Code/equilibrage#_proposition|equilibrage._proposition]], [[Projet/Code/equilibrage#EquilibrageSession._deck_rows|equilibrage.EquilibrageSession._deck_rows]]

### card_roles

```python
def card_roles(c: dict[str, Any]) -> set[str]
```

Ligne : [src/roles.py:145](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/roles.py#L145)

```text
Clés de ROLE_PATTERNS dont le motif trouve le texte de la carte (Ramp, jetons : hors ce qui est donné à
un autre joueur).
```

**Utilisée par** : [[Projet/Code/equilibrage#categories|equilibrage.categories]], [[Projet/Code/equilibrage#bilan|equilibrage.bilan]], [[Projet/Code/vault_obsidian#detect_roles|vault_obsidian.detect_roles]]

## Tests

- `tests/test_equilibrage.py`

## Cartes particulières

### All That Glitters

[[Cartes/All That Glitters|All That Glitters]]

- ligne 107 : équipement ou aura qui renforce sa créature

### An Offer You Can't Refuse

[[Cartes/An Offer You Can't Refuse|An Offer You Can't Refuse]]

- ligne 126 : Trésors donnés à un adversaire, hors Ramp

### Apple of Eden, Isu Relic

[[Cartes/Apple of Eden, Isu Relic|Apple of Eden, Isu Relic]]

- ligne 31 : pioche d'un autre joueur, hors Pioche

### Archaeomancer's Map

[[Cartes/Archaeomancer's Map|Archaeomancer's Map]]

- ligne 88 : terrain posé depuis la main, pas de la triche

### Bident of Thassa

[[Cartes/Bident of Thassa|Bident of Thassa]]

- ligne 61 : créatures adverses, ciblées ou toutes forcées d'attaquer

### Buy Your Silence

[[Cartes/Buy Your Silence|Buy Your Silence]]

- ligne 126 : Trésors donnés à un adversaire, hors Ramp

### Chandra's Ignition

[[Cartes/Chandra's Ignition|Chandra's Ignition]]

- ligne 119 : dégâts égaux à la force d'une créature

### Crux of Fate

[[Cartes/Crux of Fate|Crux of Fate]]

- ligne 44 : « non-Dragon creatures », balayage

### Cyclonic Rift

[[Cartes/Cyclonic Rift|Cyclonic Rift]]

- ligne 45 : la surcharge d'une suppression ciblée en fait un balayage, ajouté par card_roles

### Dig Through Time

[[Cartes/Dig Through Time|Dig Through Time]]

- ligne 84 : regarder le dessus et prendre en main sans le mot « draw »

### Doubling Season

[[Cartes/Doubling Season|Doubling Season]]

- ligne 112 : déclenchements, jetons ou marqueurs doublés

### Farseek

[[Cartes/Farseek|Farseek]]

- ligne 24 : terrain cherché par son type (« Forest card »), du ramp

### Grim Hireling

[[Cartes/Grim Hireling|Grim Hireling]]

- ligne 25 : Trésors sans texte de rappel (« Add one mana » absent), du ramp

### Guild Artisan

[[Cartes/Guild Artisan|Guild Artisan]]

- ligne 128 : « that player, you create » reste du ramp, le sujet doit précéder directement « create »

### Impact Tremors

[[Cartes/Impact Tremors|Impact Tremors]]

- ligne 79 : perte de vie ou dégâts infligés à toute la table adverse

### Insurrection

[[Cartes/Insurrection|Insurrection]]

- ligne 110 : prendre le contrôle des permanents adverses

### Jeska's Will

[[Cartes/Jeska's Will|Jeska's Will]]

- ligne 67 : exil du dessus de la bibliothèque jouable ensuite, pas « Pioche »

### Juggernaut

[[Cartes/Juggernaut|Juggernaut]]

- ligne 62 : « This creature attacks each combat if able », contrainte sur sa propre créature, hors catégorie

### Lightning Greaves

[[Cartes/Lightning Greaves|Lightning Greaves]]

- ligne 107 : équipement ou aura qui renforce sa créature

### Master of the Feast

[[Cartes/Master of the Feast|Master of the Feast]]

- ligne 31 : pioche d'un autre joueur, hors Pioche

### Nature's Lore

[[Cartes/Nature's Lore|Nature's Lore]]

- ligne 24 : terrain cherché par son type (« Forest card »), du ramp

### Pacifism

[[Cartes/Pacifism|Pacifism]]

- ligne 108 : « Enchanted creature can't attack », une aura qui handicape, hors catégorie

### Panharmonicon

[[Cartes/Panharmonicon|Panharmonicon]]

- ligne 112 : déclenchements, jetons ou marqueurs doublés

### Prophesied End

[[Cartes/Prophesied End|Prophesied End]]

- ligne 31 : pioche d'un autre joueur, hors Pioche

### Ram Through

[[Cartes/Ram Through|Ram Through]]

- ligne 119 : dégâts égaux à la force d'une créature

### Reanimate

[[Cartes/Reanimate|Reanimate]]

- ligne 57 : « put ... from a graveyard onto the battlefield », réanimation sans le mot « return »

### Rest in Peace

[[Cartes/Rest in Peace|Rest in Peace]]

- ligne 33 : exil d'un cimetière ou d'une carte d'un cimetière, « Exil du cimetière », pas du removal

### Smothering Tithe

[[Cartes/Smothering Tithe|Smothering Tithe]]

- ligne 31 : pioche d'un autre joueur, hors Pioche

### Soul Warden

[[Cartes/Soul Warden|Soul Warden]]

- ligne 94 : source de gain de vie

### Swan Song

[[Cartes/Swan Song|Swan Song]]

- ligne 127 : l'oiseau est pour le joueur contré, hors Jetons

### Swords to Plowshares

[[Cartes/Swords to Plowshares|Swords to Plowshares]]

- ligne 95 : « Its controller gains life », la vie va à un adversaire

### Veyran, Voice of Duality

[[Cartes/Veyran, Voice of Duality|Veyran, Voice of Duality]]

- ligne 114 : récompense des éphémères et rituels lancés

### Wanted Scoundrels

[[Cartes/Wanted Scoundrels|Wanted Scoundrels]]

- ligne 126 : Trésors donnés à un adversaire, hors Ramp

### Whispersilk Cloak

[[Cartes/Whispersilk Cloak|Whispersilk Cloak]]

- ligne 117 : la créature passe sans être bloquée
