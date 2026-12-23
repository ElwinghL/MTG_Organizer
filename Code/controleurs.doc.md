---
tags: [code, module]
fichier: "src/controleurs/doc.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.doc

`src/controleurs/doc.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Entrée « doc » : écrit la documentation du projet (README, notes du code, couverture des tests, qualité du code)
dans un dossier. La CI la lance après chaque push dans main et publie ce dossier dans la branche doc ; l'entrée
vault le recopie dans vault/Projet/. Lit le source et les rapports JSON de coverage et de ruff : ni index Scryfall
ni données de l'utilisateur.
```

## Utilise

- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/doc_projet|doc_projet]]

## Fonctions et classes

- `parser` (ligne 17)
- `main` (ligne 27)

## Tests

- `tests/test_doc_projet.py`
