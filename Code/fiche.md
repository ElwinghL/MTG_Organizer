---
tags: [code, module]
fichier: "src/fiche.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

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

## Utilisé par

- [[Projet/Code/atelier|atelier]]
- [[Projet/Code/controleurs.atelier|controleurs.atelier]]
- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.outils|controleurs.outils]]
- [[Projet/Code/controleurs.relance|controleurs.relance]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### a_jour

```python
def a_jour(fiche: dict[str, Any]) -> dict[str, Any]
```

Ligne : [src/fiche.py:26](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/fiche.py#L26)

```text
Fiche dont les anciens buts (landfall, gain-vie, perte-vie) sont devenus des buts style ; un but en double
après la conversion n'est gardé qu'une fois. Les autres fiches sont rendues telles quelles.
```

**Utilisée par** : [[Projet/Code/controleurs.config#load_decks|controleurs.config.load_decks]], [[Projet/Code/fiche#options|fiche.options]]

### groupes

```python
def groupes(argv: list[str]) -> list[list[str]]
```

Ligne : [src/fiche.py:43](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/fiche.py#L43)

```text
[[option, valeurs...]] : une option suivie des mots sans -- qui la suivent (« --taille 100 »).
```

**Utilisée par** : [[Projet/Code/atelier#pour_parseur|atelier.pour_parseur]], [[Projet/Code/fiche#avec_sans_categories|fiche.avec_sans_categories]], [[Projet/Code/fiche#depuis_argv|fiche.depuis_argv]]

### options

```python
def options(fiche: dict[str, Any]) -> list[str]
```

Ligne : [src/fiche.py:54](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/fiche.py#L54)

```text
argv de la chaîne pour cette fiche : commandant, buts, puis les autres options.
```

**Utilisée par** : [[Projet/Code/atelier#commande|atelier.commande]], [[Projet/Code/controleurs.atelier#generer|controleurs.atelier.generer]], [[Projet/Code/controleurs.atelier#ajout|controleurs.atelier.ajout]], [[Projet/Code/controleurs.outils#fiches|controleurs.outils.fiches]], [[Projet/Code/controleurs.relance#planifier|controleurs.relance.planifier]]

### avec_sans_categories

```python
def avec_sans_categories(fiche: dict[str, Any], sans: list[str]) -> dict[str, Any]
```

Ligne : [src/fiche.py:62](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/fiche.py#L62)

```text
Fiche dont les options ne gardent, des --sans-categorie, que celles de sans (écran des catégories de
l'équilibrage).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#EqStore.memoriser_categories|controleurs.deck.EqStore.memoriser_categories]]

### depuis_argv

```python
def depuis_argv(argv: list[str]) -> dict[str, Any]
```

Ligne : [src/fiche.py:69](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/fiche.py#L69)

```text
Fiche tirée d'une ligne de commande de la chaîne (migration depuis le menu ou l'historique). Les noms du
commandant restent tels que donnés (« Arzakon ») : le contrôleur les complète avec l'index. Un but répété
(« --tribal Merfolk --tribal Merfolk ») n'est gardé qu'une fois.
```

**Utilisée par** : [[Projet/Code/controleurs.outils#fiches|controleurs.outils.fiches]]

### valider

```python
def valider(fiche: dict[str, Any], find: Callable[[str], dict[str, Any] | None]) -> None
```

Ligne : [src/fiche.py:94](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/fiche.py#L94)

```text
Arrête (ValueError, message clair) une fiche mal formée ; find(nom) -> carte de l'index ou None.
```

**Utilisée par** : [[Projet/Code/atelier#nouveau_deck|atelier.nouveau_deck]], [[Projet/Code/atelier#FicheSession._changer|atelier.FicheSession._changer]], [[Projet/Code/controleurs.outils#fiches|controleurs.outils.fiches]]

## Tests

- `tests/test_categories_equilibrage.py`
- `tests/test_fiche.py`
