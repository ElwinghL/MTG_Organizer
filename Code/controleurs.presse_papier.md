---
tags: [code, module]
fichier: "src/controleurs/presse_papier.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.presse_papier

`src/controleurs/presse_papier.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Presse-papier : copie d'une liste (decklist finale, liste équilibrée, liste Tabletop Simulator).
Rend le nom de l'outil utilisé, ou None si aucun n'a marché (l'appelant le dit).
```

## Utilisé par

- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.tts|controleurs.tts]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### copier

```python
def copier(text: str) -> str | None
```

Ligne : [src/controleurs/presse_papier.py:17](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/presse_papier.py#L17)

```text
Copie `text` dans le presse-papier. Renvoie le nom de la méthode
utilisée, ou None si aucune n'a fonctionné.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#equilibrage|controleurs.deck.equilibrage]], [[Projet/Code/controleurs.deck#_copier_decklist|controleurs.deck._copier_decklist]], [[Projet/Code/controleurs.tts#main|controleurs.tts.main]]

## Tests

- `tests/test_equilibrage.py`
- `tests/test_presse_papier.py`
- `tests/test_tts.py`
