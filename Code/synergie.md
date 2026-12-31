---
tags: [code, module]
fichier: "src/synergie.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# synergie

`src/synergie.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
synergie.py : pertinence d'une carte pour un deck, commune aux terrains utilitaires (manabase.py, écran des terrains)
et aux « Cartes qui synergisent » de l'équilibrage. Ne dépend pas du rang EDHREC : une carte maison (custom/) y a sa
place ; le rang ne sert qu'à départager (au plus 1 point).

Usage : prof = profile(sorts, commandants), puis relevance(carte, prof) pour chaque candidate. Le profil est calculé une
fois : parcourir l'oracle entier ne relit pas le deck à chaque carte.
```

## Utilise

- [[Projet/Code/scryfall_bulk|scryfall_bulk]]
- [[Projet/Code/styles|styles]]

## Utilisé par

- [[Projet/Code/atelier|atelier]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/equilibrage|equilibrage]]
- [[Projet/Code/manabase|manabase]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### strip_reminder

```python
def strip_reminder(text)
```

Ligne : [src/synergie.py:19](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/synergie.py#L19)

```text
Texte sans les rappels de règles (entre parenthèses).
```

**Utilisée par** : [[Projet/Code/manabase#fetch_spec|manabase.fetch_spec]], [[Projet/Code/manabase#loses_life|manabase.loses_life]], [[Projet/Code/manabase#gains_life|manabase.gains_life]], [[Projet/Code/manabase#family_of|manabase.family_of]], [[Projet/Code/manabase#keyword_hit|manabase.keyword_hit]], [[Projet/Code/manabase#is_pure_fixing|manabase.is_pure_fixing]], [[Projet/Code/manabase#effect_sigs|manabase.effect_sigs]], [[Projet/Code/manabase#land_exclusion|manabase.land_exclusion]], [[Projet/Code/manabase#proposal_rejection|manabase.proposal_rejection]], [[Projet/Code/manabase#count_refs|manabase.count_refs]], [[Projet/Code/manabase#searches_basic_only|manabase.searches_basic_only]], [[Projet/Code/synergie#creature_words|synergie.creature_words]], [[Projet/Code/synergie#cited_creature_types|synergie.cited_creature_types]], [[Projet/Code/synergie#plan_text|synergie.plan_text]]

### load_creature_types

```python
def load_creature_types(cards, land_subtypes=())
```

Ligne : [src/synergie.py:24](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/synergie.py#L24)

```text
Remplit CREATURE_TYPES d'après l'index (une fois par processus).
```

**Utilisée par** : [[Projet/Code/atelier#contexte_synergie|atelier.contexte_synergie]], [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]], [[Projet/Code/equilibrage#analyse|equilibrage.analyse]]

### creature_words

```python
def creature_words(c)
```

Ligne : [src/synergie.py:42](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/synergie.py#L42)

```text
Types de créature cités dans le texte de la carte (pluriels compris), hors rappels, nom de la carte et « non-X ».
```

**Utilisée par** : [[Projet/Code/manabase#land_exclusion|manabase.land_exclusion]], [[Projet/Code/synergie#cited_creature_types|synergie.cited_creature_types]], [[Projet/Code/synergie#traits|synergie.traits]]

### cited_creature_types

```python
def cited_creature_types(spells)
```

Ligne : [src/synergie.py:65](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/synergie.py#L65)

```text
{type minuscule : première carte qui le cite} : types que les sorts du deck soutiennent (« Saprolings you
control », « other Merfolk », « that's a Fungus or Saproling »). Un type seulement nommé (jeton donné à
l'adversaire par Beast Within) ou exclu (« non-Human ») ne compte pas.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]], [[Projet/Code/synergie#profile|synergie.profile]]

### plan_text

```python
def plan_text(text)
```

Ligne : [src/synergie.py:140](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/synergie.py#L140)

```text
Ce que demande le texte d'un commandant : conditions de ses déclencheurs (« Whenever ..., ») et coûts de ses
capacités (avant « : »). Le reste (effets, capacités statiques) n'est qu'une mention : « for each +1/+1 counter on
Zimone » ou « return a creature card from your graveyard » de Sauron faisaient compter le commandant comme plan.
```

**Utilisée par** : [[Projet/Code/synergie#profile|synergie.profile]]

### profile

```python
def profile(spells, cmds=(), tribal=())
```

Ligne : [src/synergie.py:153](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/synergie.py#L153)

```text
Ce que le deck est et demande, pondéré par les quantités. spells : [(carte, quantité)], hors commandants
(cmds : liste, partenaires compris) ; tribal : types tribaux du deck en minuscules (--tribal).
```

**Utilisée par** : [[Projet/Code/equilibrage#suggest_synergy|equilibrage.suggest_synergy]], [[Projet/Code/manabase#utility_lands|manabase.utility_lands]]

### traits

```python
def traits(c, themes=())
```

Ligne : [src/synergie.py:182](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/synergie.py#L182)

```text
Ce que relevance lit d'une carte, indépendamment du deck : calculé une fois par carte (atelier : à l'ouverture
du deck), puis score() ne fait que des comptes. themes : comme relevance.
```

**Utilisée par** : [[Projet/Code/equilibrage#suggest_synergy|equilibrage.suggest_synergy]], [[Projet/Code/synergie#relevance|synergie.relevance]]

### relevance

```python
def relevance(c, prof, basic_counts=None, *, two_way=False, themes=())
```

Ligne : [src/synergie.py:199](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/synergie.py#L199)

```text
(score, [étiquettes]) : part du deck qui répond à ce que demande la carte, poids de SIGNALS ; two_way : aussi
ce que la carte apporte à ce que le deck demande (son type de créature tribal ou cité, ses motifs). Plus la
notoriété EDHREC (au plus 1) pour départager. basic_counts : {type de basique : copies au deck}.
themes : motifs du plan déclaré du deck (equilibrage.theme_patterns : --mot-cle, --landfall...), un seul bonus.
```

**Utilisée par** : [[Projet/Code/manabase#utility_lands|manabase.utility_lands]]

### score

```python
def score(tr, prof, basic_counts=None, *, two_way=False)
```

Ligne : [src/synergie.py:207](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/synergie.py#L207)

```text
relevance sur les traits d'une carte (traits) : sans regex sur la carte, rapide sur tout l'index.
```

**Utilisée par** : [[Projet/Code/equilibrage#suggest_synergy|equilibrage.suggest_synergy]], [[Projet/Code/synergie#relevance|synergie.relevance]]

## Tests

- `tests/test_decks_reference.py`
- `tests/test_equilibrage.py`
- `tests/test_synergie.py`

## Cartes particulières

### Drannith Ruins

[[Cartes/Drannith Ruins|Drannith Ruins]]

- ligne 53 : « non-Human » exclut ce type, ne le cite pas

## Fonctions internes

### _types

```python
def _types(c)
```

Ligne : [src/synergie.py:134](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/synergie.py#L134)

```text
Types de créature d'une carte ; aucun pour un changelin : tous les types, donc aucun thème
([[Cartes/Chat Plot de Paille]], commandant maison, ferait de chaque type cité un type du deck).
```

**Utilisée par** : [[Projet/Code/synergie#profile|synergie.profile]]
