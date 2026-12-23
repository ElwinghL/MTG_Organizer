---
tags: [code, module]
fichier: "src/controleurs/presse_papier.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.presse_papier

`src/controleurs/presse_papier.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Presse-papier : copie d'une liste (decklist finale, liste équilibrée, liste Tabletop Simulator).
Rend le nom de l'outil utilisé, ou None si aucun n'a marché (l'appelant le dit).
```

## Fonctions et classes

- `copier` (ligne 13) : Copie `text` dans le presse-papier. Renvoie le nom de la méthode

## Tests

- `tests/test_equilibrage.py`
- `tests/test_presse_papier.py`
- `tests/test_tts.py`
