---
tags: [code, module]
fichier: "src/vues/texte.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# vues.texte

`src/vues/texte.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Vue texte des rapports : données du cœur (dict) -> lignes. Manabase : (texte, couleur ANSI, où) ;
où : "tout" (console et fichier rapport), "console" (notes grises), "fichier" (détail trop long pour la console).
équilibrage : lignes de texte simples (fichier seulement) ; homogénéisation : texte des deux fichiers. Aucun
calcul de règle ici : verdicts, plafonds et totaux viennent du cœur.
```

## Fonctions et classes

- `candidats_ligne` (ligne 15) : Terrains que l'optimiseur peut ajouter ; pour 0, la raison réelle et la section des terrains utilitaires
- `manabase_lignes` (ligne 37)
- `fonctions` (ligne 278) : Toutes les catégories d'une proposition, puis ses types favorisés (--favoriser-type) ; « desc » si
- `ligne_proposition` (ligne 300)
- `equilibrage_lignes` (ligne 304) : Rapport d'équilibrage (equilibrage.report_data) -> lignes du fichier rapports/<deck>.equilibrage.txt.
- `sets_total` (ligne 337) : Ligne « Total » des sets (fichier sets_choisis.txt et note du vault).
- `sets_choisis_texte` (ligne 346) : Rapport d'homogénéisation (homogeneise_sets.report_data) -> texte de rapports/<entrée>.sets_choisis.txt.
- `_avant_apres` (ligne 360)
- `homogeneisation_texte` (ligne 386) : Rapport d'homogénéisation -> texte de rapports/<entrée>.rapport.txt (sans fin de ligne finale, comme avant).

## Tests

- `tests/test_categories_equilibrage.py`
- `tests/test_equilibrage.py`
- `tests/test_historique.py`
- `tests/test_mtgjson.py`
- `tests/test_rapport_texte.py`
