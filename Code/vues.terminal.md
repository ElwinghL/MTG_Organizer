---
tags: [code, module]
fichier: "src/vues/terminal.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# vues.terminal

`src/vues/terminal.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Vue terminal (prompt_toolkit) : écrans à cocher de l'équilibrage (suggestions, deck complet) et des terrains
(contrôleur : controleurs/ecrans.py). Affichage et touches seulement : la logique est dans EquilibrageSession et LandSession.
```

## Utilise

- [[Projet/Code/vues.notes|vues.notes]]
- [[Projet/Code/vues.texte|vues.texte]]

## Fonctions et classes

- `_fit` (ligne 18)
- `_label` (ligne 22) : Nom affiché : précédé de la quantité quand elle est donnée (terrains : « 3 Island »).
- `_row_line` (ligne 27) : Ligne de l'écran à cocher, à la largeur du terminal (cols) : le nom prend au plus la moitié de la
- `total_after` (ligne 40)
- `_state_line` (ligne 44)
- `curve_lines` (ligne 62) : Courbe de mana dessinée en blocs Unicode : MV des sorts avant et après les cases cochées ; une colonne
- `_give_focus_back` (ligne 97) : Attend (5 s au plus) que le navigateur prenne le focus, puis le rend à la fenêtre win.
- `open_keep_focus` (ligne 106) : Ouvre url dans le navigateur sans quitter le terminal : sous X11 avec xdotool, la fenêtre active
- `_pt` (ligne 129) : Classes prompt_toolkit des écrans ; absent (hors venv du lanceur) : arrêt avec la marche à suivre.
- `_run` (ligne 153) : header : en-tête (titre, bilan, courbe), toujours visible en haut ; text : liste qui défile ;
- `choose` (ligne 171) : Écran 1, liste à cocher : (noms retirés, noms ajoutés) ; None si Échap (sortie de la boucle).
- `choose_categories` (ligne 536) : Écran des catégories, avant les suggestions de l'équilibrage : rows = EquilibrageSession.categories().
- `choose_deck` (ligne 601) : Écran 2, tout le deck par catégorie : noms marqués pour retrait (Entrée) ; None si Échap.

## Tests

- `tests/test_categories_equilibrage.py`
- `tests/test_ecran_terrains.py`
- `tests/test_equilibrage.py`
- `tests/test_synergie.py`
