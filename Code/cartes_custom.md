---
tags: [code, module]
fichier: "src/cartes_custom.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# cartes_custom

`src/cartes_custom.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
cartes_custom.py — cartes personnalisées (hors Scryfall).

Dépose un fichier .txt par carte dans le dossier « custom/ » (à la racine du projet).
Ces cartes sont ajoutées automatiquement à l'index partagé : tu peux ensuite les
utiliser comme commandant (manabase.py --commander "Chat Pelle") ou les mettre dans
une decklist. L'index Scryfall n'a PAS besoin d'être reconstruit.

Format d'un fichier (voir custom/_modele.txt ; les fichiers commençant par _ sont ignorés) :

    Nom: Chat Pelle
    Coût: {1}{R}{G}
    Type: Legendary Creature — Human Berserker
    FE: 3/2
    Identité: R G          (facultatif : déduite du coût et du texte sinon)
    Produit: C             (facultatif, terrains / sources : couleurs produites)
    Texte:
    Initiative
    Whenever ... (une ligne par capacité, EN ANGLAIS comme le texte Oracle,
    pour que les détections de synergie — Gate, landfall, Add {C}... — fonctionnent)

Une image du même nom (Chat Pelle.png) peut rester à côté : elle est simplement ignorée.

Utilisation en ligne de commande :
    lanceur.py cartes-custom            liste et vérifie les cartes du dossier custom/
```

## Utilisé par

- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/controleurs.outils|controleurs.outils]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### parse_card

```python
def parse_card(raw: str) -> tuple[str, dict[str, Any]]
```

Ligne : [src/cartes_custom.py:71](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/cartes_custom.py#L71)

```text
Carte maison d'après le texte de son fichier (lu par controleurs/donnees.py). Renvoie (clé, info) ou lève
ValueError.
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#load_custom_cards|controleurs.donnees.load_custom_cards]]

## Tests

- `tests/test_cartes_custom.py`

## Fonctions internes

### _cmc

```python
def _cmc(cost: str) -> int
```

Ligne : [src/cartes_custom.py:52](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/cartes_custom.py#L52)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/cartes_custom#parse_card|cartes_custom.parse_card]]

### _symbol_colors

```python
def _symbol_colors(text: str) -> set[str]
```

Ligne : [src/cartes_custom.py:64](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/cartes_custom.py#L64)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/cartes_custom#parse_card|cartes_custom.parse_card]]
