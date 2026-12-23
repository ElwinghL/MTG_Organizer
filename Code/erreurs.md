---
tags: [code, module]
fichier: "src/erreurs.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# erreurs

`src/erreurs.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Erreurs d'entrée de l'utilisateur levées par les modèles (option impossible, commandant introuvable...) : seules
celles-ci sont attrapées par les contrôleurs et affichées comme un message ; toute autre exception, bug compris,
remonte avec sa trace.
```

## Fonctions et classes

- `EntreeInvalideError` (ligne 6) : Entrée de l'utilisateur refusée ; le message s'affiche tel quel. Sous-classe de ValueError : les appelants

## Tests

- `tests/test_chaine.py`
- `tests/test_equilibrage.py`
- `tests/test_terrains.py`
