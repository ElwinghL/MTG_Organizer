---
tags: [code, module]
fichier: "src/commentaires.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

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

## Utilisé par

- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### valider

```python
def valider(data: object) -> None
```

Ligne : [src/commentaires.py:19](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/commentaires.py#L19)

```text
ValueError avec un message lisible si data n'a pas la structure attendue ; un fichier invalide arrête les
scripts au lieu d'être réécrit.
```

**Utilisée par** : [[Projet/Code/controleurs.config#load_commentaires|controleurs.config.load_commentaires]]

### de_la_carte

```python
def de_la_carte(data: Commentaires, deck: str, carte: str) -> list[str]
```

Ligne : [src/commentaires.py:41](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/commentaires.py#L41)

```text
Commentaires d'une carte dans un deck (liste vide s'il n'y en a pas).
```

**Utilisée par** : [[Projet/Code/commentaires#par_deck|commentaires.par_deck]], [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]]

### par_deck

```python
def par_deck(data: Commentaires, carte: str) -> dict[str, list[str]]
```

Ligne : [src/commentaires.py:47](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/commentaires.py#L47)

```text
{deck : commentaires} d'une carte, pour sa note du vault.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_notes_cartes|controleurs.vault._notes_cartes]]

### ajouter

```python
def ajouter(data: Commentaires, deck: str, carte: str, texte: str) -> Commentaires
```

Ligne : [src/commentaires.py:52](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/commentaires.py#L52)

```text
Nouvelle structure avec le commentaire ajouté (data n'est pas modifié) ; un doublon n'est pas ajouté.
```

**Utilisée par** : [[Projet/Code/controleurs.config#commenter|controleurs.config.commenter]]

### retirer

```python
def retirer(data: Commentaires, deck: str, carte: str, texte: str) -> Commentaires
```

Ligne : [src/commentaires.py:66](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/commentaires.py#L66)

```text
Nouvelle structure sans ce commentaire ; une carte ou un deck sans commentaire disparaît du fichier. L'ordre
des decks est gardé : le fichier ne change que là où le commentaire est retiré.
```

**Utilisée par** : [[Projet/Code/controleurs.config#commenter|controleurs.config.commenter]]

### hors_du_deck

```python
def hors_du_deck(data: Commentaires, deck: str, noms: Iterable[str]) -> list[str]
```

Ligne : [src/commentaires.py:82](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/commentaires.py#L82)

```text
Cartes commentées du deck absentes de noms, les noms Scryfall des cartes du deck (cartes sorties du deck :
commentaires gardés).
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]]

## Tests

- `tests/test_commentaires.py`

## Fonctions internes

### _cle

```python
def _cle(cartes: dict[str, list[str]], carte: str) -> str
```

Ligne : [src/commentaires.py:36](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/commentaires.py#L36)

```text
Clé de la carte dans le deck telle qu'écrite dans le fichier, sinon le nom donné.
```

**Utilisée par** : [[Projet/Code/commentaires#de_la_carte|commentaires.de_la_carte]], [[Projet/Code/commentaires#ajouter|commentaires.ajouter]], [[Projet/Code/commentaires#retirer|commentaires.retirer]]
