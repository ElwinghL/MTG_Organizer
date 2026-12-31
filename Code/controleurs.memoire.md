---
tags: [code, module]
fichier: "src/controleurs/memoire.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.memoire

`src/controleurs/memoire.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Mémoire du PC : combien de processus lancer sans la saturer (relance des decks, optimiseur de la manabase).
Sans import d'un autre contrôleur : relance, deck et outils s'importent entre eux.
```

## Utilisé par

- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.relance|controleurs.relance]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### memoire_disponible

```python
def memoire_disponible() -> int | None
```

Ligne : [src/controleurs/memoire.py:10](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/memoire.py#L10)

```text
Mémoire disponible (octets) d'après /proc/meminfo ; None hors Linux.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]], [[Projet/Code/controleurs.relance#en_parallele|controleurs.relance.en_parallele]]

### processus

```python
def processus(cpus: int, memoire: int | None, restarts: int) -> int
```

Ligne : [src/controleurs/memoire.py:22](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/memoire.py#L22)

```text
Processus de l'optimiseur (best_of_restarts) : un par processeur et par essai, PROCESSUS chacun en laissant
1 Go au reste du PC, au moins un ; mémoire inconnue : un par processeur, comme avant.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]]

## Tests

- `tests/test_chaine.py`
- `tests/test_relance.py`
