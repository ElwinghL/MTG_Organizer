---
tags: [code, module]
fichier: "src/esthetique.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# esthetique

`src/esthetique.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Réglages esthétiques des impressions (clé « esthetique » de config/sets_config.json) : pour chaque critère
(bordure, cadre...), les valeurs que l'utilisateur favorise, accepte, prend en second choix, écarte (dernier
recours), prend en tout dernier recours ou n'utilise jamais. Le niveau d'une impression est le pire de ses
critères ; homogeneise_sets.py range les impressions par niveau, apercu_prints.py les colore, vault_obsidian.py
choisit les jetons avec.

Familles de cartes : « cartes » (toutes), « terrains », « basiques » (terrains de base), « artefacts » (artéfacts
et enchantements non-créatures), « cailloux » (artéfacts qui produisent du mana). Une famille ne donne que ce
qu'elle change par rapport à sa famille parente (basiques < terrains < cartes, cailloux < artefacts < cartes),
valeur par valeur. Clés d'une famille, en plus des critères :
  sets      : {set: {critère: niveaux}} : réglages propres aux impressions de ce set ;
  favoris   : sets privilégiés pour la famille, dans l'ordre ; « * » marque la place des favoris globaux ; une
              entrée {"sets": [...], "si": {critère: valeur}} ne vaut que pour les impressions qui ont ces valeurs,
              et ces impressions passent alors outre tous les critères (style imposé) ;
  favoris_acceptent_tout : les sets favoris globaux prennent toutes les impressions sauf « dernier » et « jamais ».
```

## Utilisé par

- [[Projet/Code/apercu_prints|apercu_prints]]
- [[Projet/Code/controleurs.apercu|controleurs.apercu]]
- [[Projet/Code/controleurs.tts|controleurs.tts]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/homogeneise_sets|homogeneise_sets]]
- [[Projet/Code/sets_config|sets_config]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### normalise

```python
def normalise(data: object) -> Dico
```

Ligne : [src/esthetique.py:113](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/esthetique.py#L113)

```text
Bloc « esthetique » validé (valeurs en minuscules). Famille, critère ou niveau inconnu : ValueError,
comme le reste de la config (un réglage ignoré en silence serait perdu à la sauvegarde suivante).
```

**Utilisée par** : [[Projet/Code/esthetique#regler|esthetique.regler]], [[Projet/Code/sets_config#normalise|sets_config.normalise]]

### famille

```python
def famille(type_line: str, *, produit_du_mana: bool = False) -> str
```

Ligne : [src/esthetique.py:140](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/esthetique.py#L140)

```text
Famille d'une carte d'après sa ligne de type (face avant).
```

**Utilisée par** : [[Projet/Code/apercu_prints#classify|apercu_prints.classify]], [[Projet/Code/homogeneise_sets#build_index|homogeneise_sets.build_index]], [[Projet/Code/homogeneise_sets#current_print_ok|homogeneise_sets.current_print_ok]]

### regler

```python
def regler(esth: Dico, fam: str, crit: str, valeur: str, niveau: str | None) -> Dico
```

Ligne : [src/esthetique.py:212](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/esthetique.py#L212)

```text
Copie de esth où la valeur du critère a ce niveau dans cette famille (niveau None : plus citée, elle hérite
de la famille parente). Une liste ou un critère vidé disparaît. Résultat validé par normalise.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]]

### valeurs_connues

```python
def valeurs_connues(oracle: dict[str, Dico]) -> dict[str, list[Any]]
```

Ligne : [src/esthetique.py:233](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/esthetique.py#L233)

```text
{critère: valeurs triées} rencontrées dans les impressions de l'index (pour l'écran de réglage).
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]]

## Classes

### Regles

```python
class Regles
```

Ligne : [src/esthetique.py:149](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/esthetique.py#L149)

```text
Réglages esthétiques appliqués : niveau d'une impression, favoris d'une famille.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#all_tokens|controleurs.apercu.all_tokens]], [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]], [[Projet/Code/controleurs.tts#steps|controleurs.tts.steps]], [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]], [[Projet/Code/homogeneise_sets#Reglages|homogeneise_sets.Reglages]], [[Projet/Code/homogeneise_sets#reglages|homogeneise_sets.reglages]]

#### Regles.__init__

```python
def __init__(self, esth: Dico) -> None
```

Ligne : [src/esthetique.py:152](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/esthetique.py#L152)

```text
esth : bloc « esthetique » de la config, déjà validé (normalise).
```

_Aucune utilisation relevée dans le projet._

#### Regles._chaine

```python
def _chaine(self, fam: str | None) -> list[str]
```

Ligne : [src/esthetique.py:157](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/esthetique.py#L157)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/esthetique#Regles.table|esthetique.Regles.table]], [[Projet/Code/esthetique#Regles.favoris_acceptent_tout|esthetique.Regles.favoris_acceptent_tout]]

#### Regles.table

```python
def table(self, fam: str, set_code: str | None) -> dict[str, dict[Any, tuple[int, int]]]
```

Ligne : [src/esthetique.py:164](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/esthetique.py#L164)

```text
{critère: {valeur: (rang, faveur)}} pour une impression de ce set dans cette famille.
```

**Utilisée par** : [[Projet/Code/esthetique#Regles.niveau|esthetique.Regles.niveau]]

#### Regles.niveau

```python
def niveau(self, p: Dico, fam: str) -> tuple[int, int, str | None]
```

Ligne : [src/esthetique.py:178](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/esthetique.py#L178)

```text
(rang, faveur, raison) : rang du pire critère (0 favorisé ou accepté ... 5 jamais), somme des faveurs
(plus haut = mieux, pour départager), et « critère valeur » qui donne le rang (None si accepté).
```

_Aucune utilisation relevée dans le projet._

#### Regles.favoris

```python
def favoris(self, fam: str) -> list[str | Dico]
```

Ligne : [src/esthetique.py:192](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/esthetique.py#L192)

```text
Favoris de la famille (sans héritage : la famille donne sa liste entière), « * » par défaut.
```

**Utilisée par** : [[Projet/Code/esthetique#Regles.style|esthetique.Regles.style]]

#### Regles.favoris_acceptent_tout

```python
def favoris_acceptent_tout(self, fam: str) -> bool
```

Ligne : [src/esthetique.py:196](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/esthetique.py#L196)

```text
Les sets favoris globaux prennent-ils toute impression de la famille, sauf « dernier » et « jamais » ? Le
réglage de la famille la plus proche décide (elle, puis ses parentes) ; aucun : oui.
```

_Aucune utilisation relevée dans le projet._

#### Regles.style

```python
def style(self, p: Dico, fam: str) -> bool
```

Ligne : [src/esthetique.py:204](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/esthetique.py#L204)

```text
L'impression répond à une entrée conditionnelle des favoris de la famille (style imposé).
```

_Aucune utilisation relevée dans le projet._

## Tests

- `tests/test_esthetique.py`
- `tests/test_vault.py`

## Fonctions internes

### _oui

```python
def _oui(v: object) -> list[str]
```

Ligne : [src/esthetique.py:37](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/esthetique.py#L37)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/esthetique|esthetique]] (niveau du module)

### _foil_seul

```python
def _foil_seul(p: Dico) -> bool
```

Ligne : [src/esthetique.py:41](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/esthetique.py#L41)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/esthetique|esthetique]] (niveau du module)

### _texte

```python
def _texte(v: object, quoi: str) -> str
```

Ligne : [src/esthetique.py:63](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/esthetique.py#L63)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/esthetique#_niveaux|esthetique._niveaux]], [[Projet/Code/esthetique#_favori|esthetique._favori]], [[Projet/Code/esthetique#normalise|esthetique.normalise]], [[Projet/Code/esthetique#regler|esthetique.regler]]

### _niveaux

```python
def _niveaux(data: object, quoi: str) -> dict[str, list[str]]
```

Ligne : [src/esthetique.py:69](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/esthetique.py#L69)

```text
{niveau: [valeurs]} validé ; une valeur citée à deux niveaux est une erreur (lequel garder ?).
```

**Utilisée par** : [[Projet/Code/esthetique#_criteres|esthetique._criteres]]

### _criteres

```python
def _criteres(data: object, quoi: str, autres: Iterable[str] = ()) -> Dico
```

Ligne : [src/esthetique.py:90](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/esthetique.py#L90)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/esthetique#normalise|esthetique.normalise]]

### _favori

```python
def _favori(e: object, quoi: str) -> str | Dico
```

Ligne : [src/esthetique.py:102](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/esthetique.py#L102)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/esthetique#normalise|esthetique.normalise]]
