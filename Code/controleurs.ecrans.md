---
tags: [code, module]
fichier: "src/controleurs/ecrans.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.ecrans

`src/controleurs/ecrans.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Contrôleurs des écrans à cocher en terminal : modèle (LandSession, EquilibrageSession) <-> vue (vues/terminal.py).
Les vues sont appelées par le module (vterm.choose) : les tests les remplacent là.
```

## Utilise

- [[Projet/Code/vues.terminal|vues.terminal]]

## Fonctions et classes

- `_deck_title` (ligne 7) : Nom du deck en tête des écrans : la relance de tous les decks les enchaîne, il faut savoir lequel est affiché.
- `terrains` (ligne 12) : Écran des terrains (--interactif) jusqu'à s.done ; résultat dans s.res (proposal = liste choisie).
- `categories` (ligne 46) : Écran des catégories (--interactif), avant le rapport et les suggestions : le choix refait le bilan et va
- `equilibrage` (ligne 56) : Les deux écrans d'équilibrage (--interactif) jusqu'à s.done ; liste choisie : s.result().

## Tests

- `tests/test_ecran_terrains.py`
