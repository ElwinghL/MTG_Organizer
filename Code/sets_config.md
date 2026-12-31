---
tags: [code, module]
fichier: "src/sets_config.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# sets_config

`src/sets_config.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
sets_config.py — gère les sets FAVORIS, DÉCONSEILLÉS (« interdits ») et BANNIS de l'homogénéisation.

Fichier de configuration : <racine>/config/sets_config.json (créé au premier usage),
lu par homogeneise_sets.py à chaque lancement.

  favoris   : sets privilégiés (le premier de la liste gagne). Leurs impressions
              passent avant le set-cover, même si leur cadre est « spécial ».
  interdits : sets déconseillés, utilisés en tout dernier recours seulement.
  bannis    : sets évités plus encore que les « interdits » : utilisés seulement
              si une carte n'existe NULLE PART ailleurs (dernier recours absolu).
  terrains  : set imposé pour les terrains de base (et prioritaire pour les autres).
  esthetique : réglages esthétiques des impressions (bordure, cadre...), voir esthetique.py.

Utilisation :
    lanceur.py sets liste
    lanceur.py sets favori ajouter sos sta [--position 1]
    lanceur.py sets favori retirer sta
    lanceur.py sets interdit ajouter tmc msc
    lanceur.py sets interdit retirer tmc
    lanceur.py sets banni ajouter sld
    lanceur.py sets banni retirer sld
    lanceur.py sets terrains sos
    lanceur.py sets reinitialiser

Les choix de cartes (terrains bannis, cœur, exclus...) sont dans config/choix_cartes.json (choix_cartes.py).

Un set ajouté à une liste est retiré des deux autres. Les codes sont
ceux de Scryfall (sos, sta, plst...), insensibles à la casse ; un code inconnu du
cache Scryfall est signalé (mais accepté).
```

## Utilise

- [[Projet/Code/esthetique|esthetique]]

## Utilisé par

- [[Projet/Code/apercu_prints|apercu_prints]]
- [[Projet/Code/controleurs.apercu|controleurs.apercu]]
- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.outils|controleurs.outils]]
- [[Projet/Code/homogeneise_sets|homogeneise_sets]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### normalise

```python
def normalise(data: object) -> Config
```

Ligne : [src/sets_config.py:144](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/sets_config.py#L144)

```text
{"favoris", "interdits", "bannis", "terrains", "esthetique"[, "impressions", "jetons"]} depuis le JSON lu, défauts pour les
clés absentes (HISTORIQUE pour une config d'avant les réglages esthétiques). Une valeur mal typée lève ValueError : l'ignorer la ferait effacer par la sauvegarde suivante.
Les clés inconnues (ajoutées à la main) sont gardées telles quelles, pour la même raison.
```

**Utilisée par** : [[Projet/Code/controleurs.config#load_config|controleurs.config.load_config]]

### state_of

```python
def state_of(cfg: Config, code: str) -> str
```

Ligne : [src/sets_config.py:178](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/sets_config.py#L178)

```text
État d'un set dans la config : favori, deconseille (liste interdits), banni, sinon neutre.
```

**Utilisée par** : [[Projet/Code/apercu_prints#card_prints|apercu_prints.card_prints]]

### set_state

```python
def set_state(cfg: Config, code: str, state: str) -> Config
```

Ligne : [src/sets_config.py:187](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/sets_config.py#L187)

```text
Met un set dans l'état donné (favori / neutre / deconseille / banni) en le
retirant des autres listes. Un favori est ajouté en fin de liste (priorité la plus basse).
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]]

### set_print

```python
def set_print(cfg: Config, card_key: str, set_code: str, num: str | int) -> Config
```

Ligne : [src/sets_config.py:201](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/sets_config.py#L201)

```text
Impose une impression à une carte (nom Scryfall en minuscules), pour tous les decks.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]]

### set_token

```python
def set_token(
    cfg: Config, key: str, set_code: str | None = None, num: str | int | None = None, name: str = ""
) -> Config
```

Ligne : [src/sets_config.py:207](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/sets_config.py#L207)

```text
Force l'impression d'un jeton (clé = oracle_id) pour tous les decks ; sans set_code : retire le
forçage (le vault choisit alors selon les sets du deck).
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]]

### normalise_codes

```python
def normalise_codes(codes: Iterable[str]) -> list[str]
```

Ligne : [src/sets_config.py:220](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/sets_config.py#L220)

```text
Codes de set en minuscules, sans vide ni doublon, dans l'ordre donné.
```

**Utilisée par** : [[Projet/Code/controleurs.outils#sets|controleurs.outils.sets]]

### ajouter_sets

```python
def ajouter_sets(
    cfg: Config, key: str, codes: Iterable[str], position: int | None = None
) -> tuple[Config, dict[str, list[str]]]
```

Ligne : [src/sets_config.py:230](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/sets_config.py#L230)

```text
Ajoute codes à la liste key (favoris, interdits, bannis) : en fin, ou à partir du rang position (1 = premier).
Un code déjà présent est déplacé ; un code d'une autre liste en est retiré. Rend (cfg modifiée,
{code: [listes dont il a été retiré]}).
```

**Utilisée par** : [[Projet/Code/controleurs.outils#sets|controleurs.outils.sets]]

### retirer_sets

```python
def retirer_sets(cfg: Config, key: str, codes: Iterable[str]) -> tuple[Config, list[str]]
```

Ligne : [src/sets_config.py:252](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/sets_config.py#L252)

```text
Retire codes de la liste key ; rend (cfg modifiée, [codes qui y étaient]).
```

**Utilisée par** : [[Projet/Code/controleurs.outils#sets|controleurs.outils.sets]]

### reinitialiser

```python
def reinitialiser(cfg: Config) -> Config
```

Ligne : [src/sets_config.py:260](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/sets_config.py#L260)

```text
Seules les listes de sets et le set des terrains reviennent aux défauts : réglages esthétiques, impressions,
jetons et clés ajoutées à la main restent.
```

**Utilisée par** : [[Projet/Code/controleurs.outils#sets|controleurs.outils.sets]]

## Tests

- `tests/test_apercu.py`
- `tests/test_choix_cartes.py`
- `tests/test_esthetique.py`
- `tests/test_esthetique_reference.py`
- `tests/test_illustration.py`
- `tests/test_impressions.py`
- `tests/test_preferences.py`

## Fonctions internes

### _textes

```python
def _textes(v: object, n: int | None = None) -> bool
```

Ligne : [src/sets_config.py:139](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/sets_config.py#L139)

```text
v est une liste de textes (de n éléments si n est donné).
```

**Utilisée par** : [[Projet/Code/sets_config#normalise|sets_config.normalise]]
