---
tags: [code, module]
fichier: "src/commentaires.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# commentaires

`src/commentaires.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
commentaires.py : commentaires sur une carte au sein d'un deck, gardés hors des listes (config/commentaires.json)
pour survivre aux régénérations de decklist/ et du vault.

Structure : {"<deck>": {"<Carte>": ["Commentaire", ...]}}, deck = nom du fichier sans .txt (comme choix_cartes.json),
carte = nom Scryfall, retrouvée sans casse : l'appelant résout d'abord les noms de la decklist (alias Universes
Beyond, faces) en noms Scryfall, sinon une carte présente sous un autre nom paraîtrait sortie du deck.
Une carte sortie du deck garde ses commentaires (hors_du_deck les signale).
Modèle pur : la lecture et l'écriture du fichier sont l'affaire des contrôleurs.
```

## Fonctions et classes

- `valider` (ligne 13) : ValueError avec un message lisible si data n'a pas la structure attendue ; un fichier invalide arrête les
- `_cle` (ligne 30) : Clé de la carte dans le deck telle qu'écrite dans le fichier, sinon le nom donné.
- `de_la_carte` (ligne 35) : Commentaires d'une carte dans un deck (liste vide s'il n'y en a pas).
- `par_deck` (ligne 41) : {deck : commentaires} d'une carte, pour sa note du vault.
- `ajouter` (ligne 46) : Nouvelle structure avec le commentaire ajouté (data n'est pas modifié) ; un doublon n'est pas ajouté.
- `retirer` (ligne 58) : Nouvelle structure sans ce commentaire ; une carte ou un deck sans commentaire disparaît du fichier. L'ordre
- `hors_du_deck` (ligne 74) : Cartes commentées du deck absentes de noms, les noms Scryfall des cartes du deck (cartes sorties du deck :

## Tests

- `tests/test_commentaires.py`
