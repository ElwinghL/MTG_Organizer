---
tags: [code, module]
fichier: "src/controleurs/outils.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.outils

`src/controleurs/outils.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Entrées des petits outils du menu : cartes personnalisées (custom/), préférences de sets (config/sets_config.json)
et migration des fiches de deck (config/decks.json).
Lisent et écrivent les fichiers ; les modèles (cartes_custom, sets_config) ne font que calculer.
```

## Utilise

- [[Projet/Code/cartes_custom|cartes_custom]]
- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/fiche|fiche]]
- [[Projet/Code/sets_config|sets_config]]
- [[Projet/Code/vault_obsidian|vault_obsidian]]

## Fonctions et classes

- `cartes_custom` (ligne 18) : Entrée « Cartes personnalisées » du lanceur : liste et vérifie custom/ (aucune option).
- `known_set_codes` (ligne 35) : Codes de set de l'index Scryfall partagé, sans le construire (une édition de sets ne doit pas lancer
- `show` (ligne 46)
- `sets_parser` (ligne 57) : Parseur de l'entrée « sets » (son aide est aussi celle du menu du lanceur) ; les anciens mots (list, reset,
- `sets` (ligne 101) : Entrée « sets » : éditeur de config/sets_config.json (favoris, interdits, bannis, terrains).
- `fiches_parser` (ligne 147)
- `options_retenues` (ligne 159) : argv de la chaîne retenu pour ce deck : mémoire du menu (entrée chaine), sinon historique, sinon rien.
- `fiches` (ligne 167) : Entrée « fiches » : migration, une fois, vers config/decks.json (voir fiches_parser).

## Tests

- `tests/test_atelier.py`
- `tests/test_choix_cartes.py`
- `tests/test_fiche.py`
- `tests/test_preferences.py`
