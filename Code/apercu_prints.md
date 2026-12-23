---
tags: [code, module]
fichier: "src/apercu_prints.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# apercu_prints

`src/apercu_prints.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Données de la page d'aperçu des impressions (src/vues/web/apercu/) : classement et origine d'une
impression, impressions d'une carte ou d'un jeton, page d'un deck et mode Jetons. Le contrôleur
controleurs/apercu.py lit les fichiers, sert la page et enregistre les choix.
```

## Utilise

- [[Projet/Code/esthetique|esthetique]]
- [[Projet/Code/homogeneise_sets|homogeneise_sets]]
- [[Projet/Code/sets_config|sets_config]]
- [[Projet/Code/vault_obsidian|vault_obsidian]]

## Fonctions et classes

- `classify` (ligne 14) : (classe CSS, libellé) d'une impression, selon les réglages de l'homogénéisation (hs.classement).
- `origin` (ligne 27) : Origine de l'impression actuelle d'une carte (clé = nom Scryfall en minuscules).
- `card_prints` (ligne 41) : Impressions d'une carte groupées par set, du plus récent au plus ancien (pour la page).
- `tokens_page` (ligne 63) : Mode Jetons, en données : un jeton par tuile, impression forcée (config) ou la plus choisie par l'algo.
- `token_prints` (ligne 88) : Impressions d'un jeton groupées par set (même forme que card_prints, sans état de set).
- `deck_page` (ligne 98) : Page d'un deck, en données : sections commandant, types (vo.SORT_ORDER), sideboard (side : noms en minuscules
- `page_esthetique` (ligne 155) : Écran des réglages esthétiques : niveaux, familles (et leur parente), valeurs connues de chaque critère

## Tests

- `tests/test_apercu.py`
