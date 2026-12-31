---
tags: [code, module]
fichier: "src/erreurs.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# erreurs

`src/erreurs.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Erreurs d'entrée de l'utilisateur levées par les modèles (option impossible, commandant introuvable...) : seules
celles-ci sont attrapées par les contrôleurs et affichées comme un message ; toute autre exception, bug compris,
remonte avec sa trace.
```

## Utilisé par

- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/equilibrage|equilibrage]]
- [[Projet/Code/manabase|manabase]]
- [[Projet/Code/vault_obsidian|vault_obsidian]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Classes

### EntreeInvalideError

```python
class EntreeInvalideError(ValueError)
```

Ligne : [src/erreurs.py:6](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/erreurs.py#L6)

```text
Entrée de l'utilisateur refusée ; le message s'affiche tel quel. Sous-classe de ValueError : les appelants
qui attendent ValueError la reçoivent toujours.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#commanders|controleurs.deck.commanders]], [[Projet/Code/controleurs.deck#equilibrer|controleurs.deck.equilibrer]], [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]], [[Projet/Code/controleurs.vault#_notes_cartes|controleurs.vault._notes_cartes]], [[Projet/Code/equilibrage#analyse|equilibrage.analyse]], [[Projet/Code/manabase#find_commanders|manabase.find_commanders]], [[Projet/Code/manabase#run|manabase.run]], [[Projet/Code/vault_obsidian#resolve_card_refs|vault_obsidian.resolve_card_refs]]

## Tests

- `tests/test_chaine.py`
- `tests/test_equilibrage.py`
- `tests/test_terrains.py`
- `tests/test_vault.py`
