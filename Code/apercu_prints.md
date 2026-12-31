---
tags: [code, module]
fichier: "src/apercu_prints.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# apercu_prints

`src/apercu_prints.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Données de la page d'aperçu des impressions (src/vues/web/apercu/) : classement et origine d'une
impression, impressions d'une carte ou d'un jeton, page d'un deck et mode Jetons. Le contrôleur
controleurs/apercu.py lit les fichiers, sert la page et enregistre les choix.
```

## Utilise

- [[Projet/Code/esthetique|esthetique]]
- [[Projet/Code/homogeneise_sets|homogeneise_sets]]
- [[Projet/Code/sets_config|sets_config]]
- [[Projet/Code/vault_obsidian|vault_obsidian]]

## Utilisé par

- [[Projet/Code/controleurs.apercu|controleurs.apercu]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### classify

```python
def classify(p: Dico, card: Dico, rg: hs.Reglages) -> tuple[str, str]
```

Ligne : [src/apercu_prints.py:22](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/apercu_prints.py#L22)

```text
(classe CSS, libellé) d'une impression, selon les réglages de l'homogénéisation (rg : hs.reglages de la
config, hs.classement).
```

**Utilisée par** : [[Projet/Code/apercu_prints#card_prints|apercu_prints.card_prints]]

### origin

```python
def origin(key: str, set_code: str | None, num: str | None, cfg: Dico) -> str
```

Ligne : [src/apercu_prints.py:36](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/apercu_prints.py#L36)

```text
Origine de l'impression actuelle d'une carte (clé = nom Scryfall en minuscules).
```

**Utilisée par** : [[Projet/Code/apercu_prints#deck_page|apercu_prints.deck_page]]

### card_prints

```python
def card_prints(card: Dico, pindex: IndexImpressions, cfg: Dico) -> list[Dico]
```

Ligne : [src/apercu_prints.py:50](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/apercu_prints.py#L50)

```text
Impressions d'une carte groupées par set, du plus récent au plus ancien (pour la page).
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]]

### tokens_page

```python
def tokens_page(tokens: dict[str, Dico], prints: dict[str, Dico], cfg: Dico) -> list[Dico]
```

Ligne : [src/apercu_prints.py:73](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/apercu_prints.py#L73)

```text
Mode Jetons, en données : un jeton par tuile, impression forcée (config) ou la plus choisie par l'algo.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]]

### token_prints

```python
def token_prints(key: str, prints: dict[str, Dico]) -> list[Dico]
```

Ligne : [src/apercu_prints.py:98](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/apercu_prints.py#L98)

```text
Impressions d'un jeton groupées par set (même forme que card_prints, sans état de set).
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]]

### deck_page

```python
def deck_page(
    deck: Path,
    cards: Iterable[tuple[int, str, str | None, str | None, Dico | None]],
    pindex: IndexImpressions,
    cfg: Dico,
    commanders: Iterable[str] = (),
    side: Collection[str] = frozenset(),
    tokens: Iterable[tuple[str, str, str, str]] = (),
    tprints: dict[str, Dico] | None = None,
    commander_imgs: dict[str, str] | None = None,
) -> Dico
```

Ligne : [src/apercu_prints.py:108](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/apercu_prints.py#L108)

```text
Page d'un deck, en données : sections commandant, types (vo.SORT_ORDER), sideboard (side : noms en minuscules
des cartes hors du deck), puis les jetons du deck [(clé, nom, set, num)].
commanders : noms (un, ou deux partenaires) ; commander_imgs : {nom en minuscules : URL de son image
(config/commandants.json)}, prioritaire sur Scryfall.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]]

### page_esthetique

```python
def page_esthetique(cfg: Dico, valeurs: Dico) -> Dico
```

Ligne : [src/apercu_prints.py:176](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/apercu_prints.py#L176)

```text
Écran des réglages esthétiques : niveaux, familles (et leur parente), valeurs connues de chaque critère
(esthetique.valeurs_connues) et réglages actuels de l'utilisateur.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]]

## Tests

- `tests/test_apercu.py`
