---
tags: [code, module]
fichier: "src/doc_projet.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# doc_projet

`src/doc_projet.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Notes de la documentation du projet (README, couverture des tests, qualité du code) pour le dossier Projet/ du
vault. Écrites par la CI dans la branche doc (entrée « doc »), recopiées en entier dans vault/Projet/ par l'entrée
vault : une note modifiée à la main y est perdue à la recopie suivante, d'où l'avertissement en tête de chacune.
```

## Fonctions et classes

- `avertissement` (ligne 8) : Ligne mise en tête de chaque note générée : relevé daté, à ne pas modifier.
- `lien_module` (ligne 16) : Lien vers la note de code du module ; un fichier sans note (tests) reste en texte.
- `_tete` (ligne 24)
- `note_readme` (ligne 39)
- `note_couverture` (ligne 43) : total : taux global (%) ; modules : [(module, taux %, lignes non couvertes)], le moins couvert d'abord.
- `note_qualite` (ligne 59) : avertissements : [(module ou fichier, ligne, règle, message)] de ruff check ; modules : ceux qui ont une

## Tests

- `tests/test_doc_projet.py`
