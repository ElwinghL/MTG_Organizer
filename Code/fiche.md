---
tags: [code, module]
fichier: "src/fiche.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# fiche

`src/fiche.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Fiche d'un deck (config/decks.json) : ce qui le décrit d'un lancement à l'autre, à la place des options retenues
par le menu ou l'historique. Modèle pur : le contrôleur (controleurs/config.py) lit et écrit le fichier.

Forme : {"commandant": ["Nom Scryfall", ...], "buts": [{"sorte": ..., "nom": ...}], "options": [argv]}
- commandant : un nom, ou deux (partenaires) ;
- buts : ce que le deck cherche à faire : tribal, mot-cle ou style, avec un nom ; les anciens buts sans nom landfall,
  gain-vie et perte-vie sont lus comme les styles landfall, lifegain et lifeloss (a_jour) ;
- options : les autres options de la chaîne (manabase, équilibrage), en argv, sans les options d'un seul lancement
  (EXECUTION).
```

## Utilise

- [[Projet/Code/manabase|manabase]]
- [[Projet/Code/regles_speciales|regles_speciales]]
- [[Projet/Code/styles|styles]]

## Fonctions et classes

- `a_jour` (ligne 23) : Fiche dont les anciens buts (landfall, gain-vie, perte-vie) sont devenus des buts style ; un but en double
- `_groupes` (ligne 36) : [[option, valeurs...]] : une option suivie des mots sans -- qui la suivent (« --taille 100 »).
- `options` (ligne 47) : argv de la chaîne pour cette fiche : commandant, buts, puis les autres options.
- `avec_sans_categories` (ligne 55) : Fiche dont les options ne gardent, des --sans-categorie, que celles de sans (écran des catégories de
- `depuis_argv` (ligne 62) : Fiche tirée d'une ligne de commande de la chaîne (migration depuis le menu ou l'historique). Les noms du
- `valider` (ligne 87) : Arrête (ValueError, message clair) une fiche mal formée ; find(nom) -> carte de l'index ou None.

## Tests

- `tests/test_categories_equilibrage.py`
- `tests/test_fiche.py`
