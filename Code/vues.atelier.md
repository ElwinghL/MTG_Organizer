---
tags: [code, module]
fichier: "src/vues/atelier.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# vues.atelier

`src/vues/atelier.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Vue terminal (prompt_toolkit) de l'atelier : accueil (decks, Outils) et fiche de deck. Affichage et touches
seulement : la logique est dans atelier.AccueilSession et atelier.FicheSession.
```

## Utilise

- [[Projet/Code/atelier|atelier]]
- [[Projet/Code/vues.terminal|vues.terminal]]

## Fonctions et classes

- `espace` (ligne 21) : Espace dans un champ d'options : termine une liste ordonnée en cours (« --type "a>b> » -> « --type "a>b" »,
- `accueil` (ligne 33) : Liste des decks et résumé du deck choisi ; infos(nom) -> lignes du résumé. Rend session.choix(), ou None
- `fiche` (ligne 143) : Fiche du deck : commandant, buts, options, courbe ; touches des actions (atelier.ACTIONS). Rend la touche
- `nouveau` (ligne 358) : Formulaire du nouveau deck : (nom, commandant tapé) ou None (Échap). message : refus précédent.
- `ajout` (ligne 462) : Ajout de cartes (atelier.AjoutSession) : lettres = filtre par nom (liste de gauche), ↑↓ choisir, Tab changer

## Tests

- `tests/test_atelier.py`
- `tests/test_ordre.py`
