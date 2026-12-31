---
tags: [code, module]
fichier: "src/choix_cartes.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# choix_cartes

`src/choix_cartes.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
choix_cartes.py : tes choix de cartes, gardés d'un lancement à l'autre, dans config/choix_cartes.json.

Tous les decks :
  terrains_bannis              terrains jamais gardés ni proposés (écran des terrains, touche b)
  suggestions_bannies_partout  cartes jamais suggérées par l'équilibrage (écran d'équilibrage, touche b)
Par deck ({"<deck>": ...}, nom du fichier sans .txt) :
  suggestions_bannies     jamais suggérées pour ce deck (équilibrage, touche e)
  coeur                   jamais proposées au retrait (équilibrage, touche c)
  terrains_exclus         jamais proposés en ajout (terrains, touche e)
  terrains_retires        imposés retirés de ce deck (terrains, touche r)
  terrains_deverrouilles  terrains verrouillés rendus remplaçables (terrains, touche d)
  planchers               {basique : n}, plancher fixé à la main (terrains, touche p)

Les impressions (sets favoris, interdits, bannis, impressions et jetons choisis) restent dans sets_config.json.
Le fichier se trouve à côté de sets_config.json (même dossier config/), lu et écrit par controleurs/config.py ;
ce module travaille sur le dict des choix.
```

## Utilisé par

- [[Projet/Code/controleurs.config|controleurs.config]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### normalise

```python
def normalise(data: object) -> Choix
```

Ligne : [src/choix_cartes.py:37](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/choix_cartes.py#L37)

```text
{clé : valeur} pour toutes les clés de KEYS (listes ou dicts vides si absentes), depuis le JSON lu. Une valeur
mal typée lève ValueError (l'ignorer la ferait effacer par la sauvegarde suivante), comme l'ancien format liste de
« suggestions_bannies » (impossible de savoir à quels decks). Les clés inconnues sont gardées telles quelles.
```

**Utilisée par** : [[Projet/Code/controleurs.config#load_choix|controleurs.config.load_choix]]

### ajouter_partout

```python
def ajouter_partout(c: Choix, key: str, name: str) -> bool
```

Ligne : [src/choix_cartes.py:83](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/choix_cartes.py#L83)

```text
Choix valable pour tous les decks ; True si les choix ont changé.
```

**Utilisée par** : [[Projet/Code/controleurs.config#ban_land|controleurs.config.ban_land]], [[Projet/Code/controleurs.config#ban_suggestion_all|controleurs.config.ban_suggestion_all]]

### ajouter_au_deck

```python
def ajouter_au_deck(c: Choix, key: str, deck: str, name: str) -> bool
```

Ligne : [src/choix_cartes.py:88](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/choix_cartes.py#L88)

```text
Choix de ce deck seulement ; True si les choix ont changé.
```

**Utilisée par** : [[Projet/Code/controleurs.config#ban_suggestion|controleurs.config.ban_suggestion]], [[Projet/Code/controleurs.config#exclude_land|controleurs.config.exclude_land]], [[Projet/Code/controleurs.config#unlock_land|controleurs.config.unlock_land]], [[Projet/Code/controleurs.config#retire_land|controleurs.config.retire_land]], [[Projet/Code/controleurs.config#mark_core|controleurs.config.mark_core]]

### retirer_du_coeur

```python
def retirer_du_coeur(c: Choix, deck: str, name: str) -> bool
```

Ligne : [src/choix_cartes.py:93](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/choix_cartes.py#L93)

```text
Sort une carte du cœur de ce deck (casse ignorée) ; True si les choix ont changé.
```

**Utilisée par** : [[Projet/Code/controleurs.config#unmark_core|controleurs.config.unmark_core]]

### fixer_plancher

```python
def fixer_plancher(c: Choix, deck: str, name: str, n: int) -> bool
```

Ligne : [src/choix_cartes.py:103](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/choix_cartes.py#L103)

```text
Plancher d'un basique pour ce deck ; toujours écrit (True), comme avant.
```

**Utilisée par** : [[Projet/Code/controleurs.config#set_floor|controleurs.config.set_floor]]

## Tests

- `tests/test_decks_reference.py`

## Fonctions internes

### _textes

```python
def _textes(v: object) -> bool
```

Ligne : [src/choix_cartes.py:29](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/choix_cartes.py#L29)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/choix_cartes#normalise|choix_cartes.normalise]]

### _planchers

```python
def _planchers(v: object) -> bool
```

Ligne : [src/choix_cartes.py:33](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/choix_cartes.py#L33)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/choix_cartes#normalise|choix_cartes.normalise]]

### _add

```python
def _add(names: list[str], name: str) -> bool
```

Ligne : [src/choix_cartes.py:75](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/choix_cartes.py#L75)

```text
Ajoute name à la liste si absente (casse ignorée) ; True si la liste a changé.
```

**Utilisée par** : [[Projet/Code/choix_cartes#ajouter_partout|choix_cartes.ajouter_partout]], [[Projet/Code/choix_cartes#ajouter_au_deck|choix_cartes.ajouter_au_deck]]
