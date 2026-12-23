---
tags: [code, module]
fichier: "src/historique.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# historique

`src/historique.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
historique.py : ce que les choix passés (journal des choix, journal_choix.py) disent d'une carte pour un deck.

Les suggestions de l'équilibrage s'en servent pour monter ou descendre une carte, jamais pour l'exclure (seules les
bannies le sont). Decks semblables : le deck lui-même, ou un deck qui partage un style (--style) ou un type tribal
(--tribal). Les couleurs seules ne comptent pas : un deck rejoué souvent (vert) étendait ses choix à tous les decks
verts.
```

## Fonctions et classes

- `_profil` (ligne 30)
- `_origine` (ligne 36) : D'où vient le signal d'une session pour ce deck (texte de la raison), ou None : deck pas semblable.
- `signaux` (ligne 48) : {nom de carte en minuscules : (+1 ou -1, raison)} pour le deck (son nom de fichier sans extension) et ses

## Tests

- `tests/test_historique.py`
