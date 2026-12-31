---
tags: [code, module]
fichier: "src/controleurs/ecrans.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.ecrans

`src/controleurs/ecrans.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Contrôleurs des écrans à cocher en terminal : modèle (LandSession, EquilibrageSession) <-> vue (vues/terminal.py).
Les vues sont appelées par le module (vterm.choose) : les tests les remplacent là.
```

## Utilise

- [[Projet/Code/equilibrage|equilibrage]]
- [[Projet/Code/manabase|manabase]]
- [[Projet/Code/vues.messages|vues.messages]]
- [[Projet/Code/vues.terminal|vues.terminal]]

## Utilisé par

- [[Projet/Code/controleurs.deck|controleurs.deck]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### terrains

```python
def terrains(s: mb.LandSession, pt_input: vterm.Entree | None = None, pt_output: vterm.Sortie | None = None) -> None
```

Ligne : [src/controleurs/ecrans.py:15](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/ecrans.py#L15)

```text
Écran des terrains (--interactif) jusqu'à s.done ; résultat dans s.res (proposal = liste choisie).
s est créée par l'appelant (controleurs/deck.py).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]]

### categories

```python
def categories(s: eq.EquilibrageSession) -> None
```

Ligne : [src/controleurs/ecrans.py:49](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/ecrans.py#L49)

```text
Écran des catégories (--interactif), avant le rapport et les suggestions : le choix refait le bilan et va
dans la fiche du deck (s.set_categories).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#equilibrer|controleurs.deck.equilibrer]]

### equilibrage

```python
def equilibrage(s: eq.EquilibrageSession) -> None
```

Ligne : [src/controleurs/ecrans.py:59](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/ecrans.py#L59)

```text
Les deux écrans d'équilibrage (--interactif) jusqu'à s.done ; liste choisie : s.result().
s est créée par l'appelant (controleurs/deck.py, equilibrer).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#equilibrer|controleurs.deck.equilibrer]]

## Tests

- `tests/test_ecran_terrains.py`

## Fonctions internes

### _deck_title

```python
def _deck_title(stem: str) -> str
```

Ligne : [src/controleurs/ecrans.py:10](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/ecrans.py#L10)

```text
Nom du deck en tête des écrans : la relance de tous les decks les enchaîne, il faut savoir lequel est affiché.
```

**Utilisée par** : [[Projet/Code/controleurs.ecrans#terrains|controleurs.ecrans.terrains]], [[Projet/Code/controleurs.ecrans#categories|controleurs.ecrans.categories]], [[Projet/Code/controleurs.ecrans#equilibrage|controleurs.ecrans.equilibrage]]
