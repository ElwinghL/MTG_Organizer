---
tags: [code, module]
fichier: "src/styles.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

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

## Utilisé par

- [[Projet/Code/atelier|atelier]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/equilibrage|equilibrage]]
- [[Projet/Code/fiche|fiche]]
- [[Projet/Code/generation|generation]]
- [[Projet/Code/manabase|manabase]]
- [[Projet/Code/synergie|synergie]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### alias_styles

```python
def alias_styles(ap: argparse.ArgumentParser) -> None
```

Ligne : [src/styles.py:306](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/styles.py#L306)

```text
Options cachées --landfall, --gain-vie, --perte-vie du parser ap (qui a déjà --style).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#chaine_parser|controleurs.deck.chaine_parser]], [[Projet/Code/equilibrage#parser|equilibrage.parser]], [[Projet/Code/manabase#parser|manabase.parser]]

### patterns

```python
def patterns(names: Iterable[str]) -> list[re.Pattern[str] | OnCard]
```

Ligne : [src/styles.py:312](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/styles.py#L312)

```text
Motifs compilés des styles nommés : re.Pattern pour le texte, OnCard pour le coût et la ligne de type.
```

**Utilisée par** : [[Projet/Code/equilibrage#theme_patterns|equilibrage.theme_patterns]]

### theme_hit

```python
def theme_hit(c: dict[str, Any], themes: Iterable[re.Pattern[str] | OnCard], text: str | None = None) -> bool
```

Ligne : [src/styles.py:323](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/styles.py#L323)

```text
Vrai si un motif du thème trouve la carte ; text : texte à lire à la place de c["text"] (synergie le nettoie).
```

**Utilisée par** : [[Projet/Code/equilibrage#categories|equilibrage.categories]], [[Projet/Code/synergie#traits|synergie.traits]]

## Classes

### OnCard

```python
class OnCard(NamedTuple)
```

Ligne : [src/styles.py:292](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/styles.py#L292)

```text
Motif cherché sur « coût ligne de type » de la carte, pas sur son texte (theme_hit).
```

**Utilisée par** : [[Projet/Code/equilibrage|equilibrage]] (niveau du module), [[Projet/Code/styles#patterns|styles.patterns]], [[Projet/Code/styles#theme_hit|styles.theme_hit]]

## Tests

- `tests/test_styles.py`
