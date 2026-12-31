---
tags: [code, module]
fichier: "src/controleurs/entrees.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.entrees

`src/controleurs/entrees.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Entrées du programme : seule porte vers les outils (menu de lanceur.py, ou `lanceur.py <entrée> [options]`).
Aucun fichier de src/ ne se lance seul ; chaque entrée prend la liste des options (argv) et rend un code de sortie
(None vaut 0).
```

## Utilise

- [[Projet/Code/controleurs.apercu|controleurs.apercu]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.doc|controleurs.doc]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/controleurs.outils|controleurs.outils]]
- [[Projet/Code/controleurs.relance|controleurs.relance]]
- [[Projet/Code/controleurs.tts|controleurs.tts]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/controleurs.web|controleurs.web]]
- [[Projet/Code/equilibrage|equilibrage]]
- [[Projet/Code/homogeneise_sets|homogeneise_sets]]
- [[Projet/Code/manabase|manabase]]

## Utilisé par

- [[Projet/Code/lanceur|lanceur]]

## Tests

- `tests/test_lanceur_dossiers.py`
- `tests/test_web.py`
