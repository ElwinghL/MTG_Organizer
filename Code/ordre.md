---
tags: [code, module]
fichier: "src/ordre.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# ordre

`src/ordre.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Options à préférences ordonnées (--type, --mot-cle) : « a>b>c » ou option répétée, la première valeur est la
préférée. Les deux formes se cumulent dans l'ordre donné : une fiche (un but par mot-clé) ou un historique écrits
avant la forme « a>b>c » restent valides.
```

## Utilisé par

- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/equilibrage|equilibrage]]
- [[Projet/Code/manabase|manabase]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Classes

### Ordre

```python
class Ordre(argparse.Action)
```

Ligne : [src/ordre.py:10](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/ordre.py#L10)

```text
Ajoute les valeurs de « a>b>c » (minuscules, sans doublon) à la liste de l'option. valeurs : valeurs
permises (None : libres) ; une valeur inconnue arrête avec la liste des valeurs permises. argparse vérifierait
choices sur la chaîne entière (« instant>sorcery »), d'où la vérification ici.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#chaine_parser|controleurs.deck.chaine_parser]], [[Projet/Code/equilibrage#parser|equilibrage.parser]], [[Projet/Code/manabase#parser|manabase.parser]]

#### Ordre.__init__

```python
def __init__(
    self, option_strings: Sequence[str], dest: str, valeurs: Sequence[str] | None = None, **k: Any
) -> None
```

Ligne : [src/ordre.py:15](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/ordre.py#L15)

```text
Option de liste (défaut : liste vide) ; valeurs : valeurs permises, None pour des valeurs libres. Les
autres arguments sont ceux d'argparse.Action.
```

_Aucune utilisation relevée dans le projet._

#### Ordre.__call__

```python
def __call__(
    self,
    parser: argparse.ArgumentParser,
    namespace: argparse.Namespace,
    texte: str | Sequence[Any] | None,
    option_string: str | None = None,
) -> None
```

Ligne : [src/ordre.py:24](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/ordre.py#L24)

```text
Appelée par argparse à chaque occurrence de l'option : ajoute les valeurs de texte (« a>b>c ») à la
liste, sans doublon ; une valeur hors de valeurs arrête par parser.error.
```

_Aucune utilisation relevée dans le projet._
