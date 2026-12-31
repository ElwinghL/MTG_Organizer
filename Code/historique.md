---
tags: [code, module]
fichier: "src/historique.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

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

## Utilisé par

- [[Projet/Code/equilibrage|equilibrage]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### signaux

```python
def signaux(lignes: list[dict[str, Any]], deck: str, opts: argparse.Namespace) -> dict[str, tuple[int, str]]
```

Ligne : [src/historique.py:50](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/historique.py#L50)

```text
{nom de carte en minuscules : (+1 ou -1, raison)} pour le deck (son nom de fichier sans extension) et ses
options (--style, --tribal). lignes : le journal lu (dicts, format de journal_choix.py).
```

**Utilisée par** : [[Projet/Code/equilibrage#EquilibrageSession._analyse|equilibrage.EquilibrageSession._analyse]]

## Tests

- `tests/test_historique.py`

## Fonctions internes

### _profil

```python
def _profil(options: dict[str, Any] | None) -> tuple[set[str], set[str]]
```

Ligne : [src/historique.py:32](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/historique.py#L32)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/historique#_origine|historique._origine]], [[Projet/Code/historique#signaux|historique.signaux]]

### _origine

```python
def _origine(session: dict[str, Any], deck: str, styles: set[str], tribal: set[str]) -> str | None
```

Ligne : [src/historique.py:38](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/historique.py#L38)

```text
D'où vient le signal d'une session pour ce deck (texte de la raison), ou None : deck pas semblable.
```

**Utilisée par** : [[Projet/Code/historique#signaux|historique.signaux]]
