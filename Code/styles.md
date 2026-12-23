---
tags: [code, module]
fichier: "src/styles.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# styles

`src/styles.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
styles.py — styles de jeu d'un deck (--style NOM) : chacun est une recette de motifs qui repère ses cartes.

Une carte suit un style si un motif « texte » trouve son texte Oracle, ou si un motif « carte » trouve son coût
de mana ou sa ligne de type (un artefact compte pour le style artifacts, un sort à {X} pour x-spells). Les
motifs déjà définis comme fonctions (roles.ROLE_PATTERNS) sont repris tels quels : une seule définition.
L'équilibrage compte ces cartes dans la catégorie Thème et les met en avant dans les suggestions par synergie ;
la manabase n'est concernée que par landfall, lifeloss et lifegain (SYNERGIES : ils forcent sa synergie).
```

## Utilise

- [[Projet/Code/roles|roles]]

## Fonctions et classes

- `OnCard` (ligne 281)
- `alias_styles` (ligne 293) : Options cachées --landfall, --gain-vie, --perte-vie du parser ap (qui a déjà --style).
- `patterns` (ligne 299) : Motifs compilés des styles nommés : re.Pattern pour le texte, OnCard pour le coût et la ligne de type.
- `theme_hit` (ligne 310) : Vrai si un motif du thème trouve la carte ; text : texte à lire à la place de c["text"] (synergie le nettoie).

## Tests

- `tests/test_styles.py`
