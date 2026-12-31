---
tags: [code, module]
fichier: "src/controleurs/outils.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.outils

`src/controleurs/outils.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Entrées des petits outils du menu : cartes personnalisées (custom/), préférences de sets (config/sets_config.json)
et migration des fiches de deck (config/decks.json).
Lisent et écrivent les fichiers ; les modèles (cartes_custom, sets_config) ne font que calculer.
```

## Utilise

- [[Projet/Code/cartes_custom|cartes_custom]]
- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/fiche|fiche]]
- [[Projet/Code/sets_config|sets_config]]
- [[Projet/Code/vault_obsidian|vault_obsidian]]
- [[Projet/Code/vues.messages|vues.messages]]

## Utilisé par

- [[Projet/Code/controleurs.atelier|controleurs.atelier]]
- [[Projet/Code/controleurs.entrees|controleurs.entrees]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### cartes_custom

```python
def cartes_custom(_argv: Sequence[str] = ()) -> int
```

Ligne : [src/controleurs/outils.py:22](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/outils.py#L22)

```text
Entrée « Cartes personnalisées » du lanceur : liste et vérifie custom/ (aucune option).
```

**Utilisée par** : [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module)

### known_set_codes

```python
def known_set_codes() -> set[str] | None
```

Ligne : [src/controleurs/outils.py:39](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/outils.py#L39)

```text
Codes de set de l'index Scryfall partagé, sans le construire (une édition de sets ne doit pas lancer
l'indexation). Index absent ou périmé : None, après une ligne qui dit que les codes ne sont pas vérifiés.
Index Scryfall seul, lu sans message : les cartes maison et le complément n'ont pas de set.
```

**Utilisée par** : [[Projet/Code/controleurs.outils#sets|controleurs.outils.sets]]

### show

```python
def show(cfg: dict[str, Any]) -> None
```

Ligne : [src/controleurs/outils.py:51](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/outils.py#L51)

```text
Affiche les réglages de sets (favoris, interdits, bannis, set des terrains de base).
```

**Utilisée par** : [[Projet/Code/controleurs.outils#sets|controleurs.outils.sets]]

### sets_parser

```python
def sets_parser() -> argparse.ArgumentParser
```

Ligne : [src/controleurs/outils.py:63](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/outils.py#L63)

```text
Parseur de l'entrée « sets » (son aide est aussi celle du menu du lanceur) ; les anciens mots (list, reset,
add, remove, au pluriel...) restent acceptés.
```

**Utilisée par** : [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module), [[Projet/Code/controleurs.outils#sets|controleurs.outils.sets]]

### sets

```python
def sets(argv: list[str] | None = None) -> int
```

Ligne : [src/controleurs/outils.py:107](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/outils.py#L107)

```text
Entrée « sets » : éditeur de config/sets_config.json (favoris, interdits, bannis, terrains).
```

**Utilisée par** : [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module)

### fiches_parser

```python
def fiches_parser() -> argparse.ArgumentParser
```

Ligne : [src/controleurs/outils.py:153](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/outils.py#L153)

```text
Options de l'entrée fiches.
```

**Utilisée par** : [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module), [[Projet/Code/controleurs.outils#fiches|controleurs.outils.fiches]]

### options_retenues

```python
def options_retenues(deck_file: Path, memo: dict[str, Any], hist: list[dict[str, Any]]) -> list[str]
```

Ligne : [src/controleurs/outils.py:166](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/outils.py#L166)

```text
argv de la chaîne retenu pour ce deck : mémoire du menu (entrée chaine), sinon historique, sinon rien.
```

**Utilisée par** : [[Projet/Code/controleurs.outils#fiches|controleurs.outils.fiches]]

### fiches

```python
def fiches(argv: list[str] | None = None) -> int
```

Ligne : [src/controleurs/outils.py:174](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/outils.py#L174)

```text
Entrée « fiches » : migration, une fois, vers config/decks.json (voir fiches_parser).
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#migrer_si_absent|controleurs.atelier.migrer_si_absent]], [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module)

## Tests

- `tests/test_atelier.py`
- `tests/test_choix_cartes.py`
- `tests/test_fiche.py`
- `tests/test_preferences.py`
