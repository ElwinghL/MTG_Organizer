---
tags: [code, module]
fichier: "src/controleurs/config.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.config

`src/controleurs/config.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Préférences de l'utilisateur dans config/ : sets_config.json (sets, impressions, jetons), choix_cartes.json (choix de
cartes), commandants.json (impression du commandant de chaque deck), decks.json (fiche de chaque deck, fiche.py),
commentaires.json (commentaires par carte, commentaires.py) et journal_choix.jsonl. Seul code qui lit ou
écrit ces fichiers ; les modèles sets_config, choix_cartes et journal_choix travaillent sur les données.

Un JSON invalide arrête les scripts : repartir des valeurs par défaut écraserait les choix à la sauvegarde suivante.
```

## Utilise

- [[Projet/Code/choix_cartes|choix_cartes]]
- [[Projet/Code/commentaires|commentaires]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/fiche|fiche]]
- [[Projet/Code/sets_config|sets_config]]
- [[Projet/Code/vues.messages|vues.messages]]

## Utilisé par

- [[Projet/Code/controleurs.apercu|controleurs.apercu]]
- [[Projet/Code/controleurs.atelier|controleurs.atelier]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.outils|controleurs.outils]]
- [[Projet/Code/controleurs.relance|controleurs.relance]]
- [[Projet/Code/controleurs.tts|controleurs.tts]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/controleurs.web|controleurs.web]]
- [[Projet/Code/lanceur|lanceur]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### load_config

```python
def load_config() -> sc.Config
```

Ligne : [src/controleurs/config.py:48](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L48)

```text
Réglages des sets (sets_config.normalise) ; valeurs par défaut si le fichier est absent.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]], [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]], [[Projet/Code/controleurs.outils#sets|controleurs.outils.sets]], [[Projet/Code/controleurs.tts#steps|controleurs.tts.steps]], [[Projet/Code/controleurs.vault#main|controleurs.vault.main]], [[Projet/Code/lanceur#completions_sets|lanceur.completions_sets]]

### save_config

```python
def save_config(cfg: sc.Config) -> None
```

Ligne : [src/controleurs/config.py:58](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L58)

```text
Écrit config/sets_config.json.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]], [[Projet/Code/controleurs.outils#sets|controleurs.outils.sets]]

### load_commanders

```python
def load_commanders() -> dict[str, list[Impression]]
```

Ligne : [src/controleurs/config.py:82](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L82)

```text
{deck : [[carte, set, numéro]]} : impression de chaque commandant (un, ou deux partenaires), gardée hors de
decklist/ (bulk edit Moxfield). Écrit par l'homogénéisation (chaîne avec --commander) et par la page d'aperçu.
Un 4e élément (image, voir commander_image) est ignoré ici.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]], [[Projet/Code/controleurs.tts#steps|controleurs.tts.steps]], [[Projet/Code/controleurs.vault#deck_commander|controleurs.vault.deck_commander]], [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### commander_image

```python
def commander_image(stem: str, name: str) -> Path | None
```

Ligne : [src/controleurs/config.py:89](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L89)

```text
Chemin de l'image du commandant name du deck (4e élément, relatif à la racine du projet), ou None.
Sert aux commandants maison, qui n'ont pas d'image Scryfall.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]]

### set_commander

```python
def set_commander(stem: str, prints: Iterable[tuple[str, str | None, str | None]]) -> None
```

Ligne : [src/controleurs/config.py:97](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L97)

```text
prints : [(carte, set, numéro)], un commandant (forme plate) ou deux partenaires (forme double). L'image
(4e élément, notée à la main) reste sur sa carte, même quand on passe d'une forme à l'autre.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]], [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]]

### load_decks

```python
def load_decks() -> dict[str, dict[str, Any]]
```

Ligne : [src/controleurs/config.py:115](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L115)

```text
{deck sans .txt : fiche} ; vide si le fichier est absent (JSON invalide : arrêt, comme les autres). Anciens
buts landfall / gain-vie / perte-vie lus comme des styles (fiche.a_jour), réécrits ainsi au prochain
enregistrement.
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#fiche|controleurs.atelier.fiche]], [[Projet/Code/controleurs.atelier#enregistrer|controleurs.atelier.enregistrer]], [[Projet/Code/controleurs.deck#EqStore.memoriser_categories|controleurs.deck.EqStore.memoriser_categories]], [[Projet/Code/controleurs.outils#fiches|controleurs.outils.fiches]], [[Projet/Code/controleurs.relance#planifier|controleurs.relance.planifier]], [[Projet/Code/controleurs.vault#deck_commander|controleurs.vault.deck_commander]]

### save_decks

```python
def save_decks(decks: dict[str, dict[str, Any]]) -> None
```

Ligne : [src/controleurs/config.py:122](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L122)

```text
Écrit config/decks.json (fiches des decks).
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#enregistrer|controleurs.atelier.enregistrer]], [[Projet/Code/controleurs.deck#EqStore.memoriser_categories|controleurs.deck.EqStore.memoriser_categories]], [[Projet/Code/controleurs.outils#fiches|controleurs.outils.fiches]]

### memo_decks

```python
def memo_decks() -> dict[str, dict[str, str]]
```

Ligne : [src/controleurs/config.py:127](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L127)

```text
Options mémorisées par le menu pour chaque deck (config/lanceur.json, clé memo_decks), lues pour la
migration vers decks.json : {"<deck>.txt": {entrée : ligne d'options}}.
```

**Utilisée par** : [[Projet/Code/controleurs.outils#fiches|controleurs.outils.fiches]]

### commentaires_file

```python
def commentaires_file() -> Path
```

Ligne : [src/controleurs/config.py:138](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L138)

```text
Chemin de config/commentaires.json.
```

**Utilisée par** : [[Projet/Code/controleurs.config#load_commentaires|controleurs.config.load_commentaires]], [[Projet/Code/controleurs.config#commenter|controleurs.config.commenter]]

### load_commentaires

```python
def load_commentaires() -> cm.Commentaires
```

Ligne : [src/controleurs/config.py:143](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L143)

```text
{deck : {carte : [commentaires]}} ; vide si le fichier est absent ; structure invalide : arrêt.
```

**Utilisée par** : [[Projet/Code/controleurs.config#commenter|controleurs.config.commenter]], [[Projet/Code/controleurs.vault#main|controleurs.vault.main]], [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]]

### commenter

```python
def commenter(deck: str, carte: str, texte: str, *, retirer: bool = False) -> cm.Commentaires
```

Ligne : [src/controleurs/config.py:153](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L153)

```text
Ajoute (ou retire) un commentaire, relu juste avant pour ne pas écraser une modification faite à la main ;
rend la nouvelle structure. ValueError (commentaire vide, trop long, introuvable) : rien n'est écrit.
```

**Utilisée par** : [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]]

### choix_file

```python
def choix_file() -> Path
```

Ligne : [src/controleurs/config.py:166](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L166)

```text
config/choix_cartes.json, à côté de sets_config.json : un test qui déplace l'un déplace l'autre.
```

**Utilisée par** : [[Projet/Code/controleurs.config#migrate|controleurs.config.migrate]], [[Projet/Code/controleurs.config#load_choix|controleurs.config.load_choix]], [[Projet/Code/controleurs.config#save_choix|controleurs.config.save_choix]]

### migrate

```python
def migrate() -> None
```

Ligne : [src/controleurs/config.py:171](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L171)

```text
Déplace une fois les choix rangés autrefois dans sets_config.json vers choix_cartes.json. Une même clé
dans les deux fichiers : arrêt, sans rien toucher (à trancher à la main).
```

**Utilisée par** : [[Projet/Code/controleurs.config#load_config|controleurs.config.load_config]], [[Projet/Code/controleurs.config#load_choix|controleurs.config.load_choix]]

### load_choix

```python
def load_choix() -> cc.Choix
```

Ligne : [src/controleurs/config.py:190](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L190)

```text
{clé : valeur} pour toutes les clés de choix_cartes.KEYS (choix_cartes.normalise).
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#generer|controleurs.atelier.generer]], [[Projet/Code/controleurs.atelier#ajout|controleurs.atelier.ajout]], [[Projet/Code/controleurs.config#_modifier|controleurs.config._modifier]], [[Projet/Code/controleurs.deck#LandStore|controleurs.deck.LandStore]], [[Projet/Code/controleurs.deck#EqStore|controleurs.deck.EqStore]], [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]]

### save_choix

```python
def save_choix(c: cc.Choix) -> None
```

Ligne : [src/controleurs/config.py:200](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L200)

```text
Écrit config/choix_cartes.json.
```

**Utilisée par** : [[Projet/Code/controleurs.config#_modifier|controleurs.config._modifier]]

### ban_land

```python
def ban_land(name: str) -> None
```

Ligne : [src/controleurs/config.py:212](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L212)

```text
Terrain banni de la manabase, pour tous les decks (touche b de l'écran des terrains).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#LandStore|controleurs.deck.LandStore]]

### ban_suggestion_all

```python
def ban_suggestion_all(name: str) -> None
```

Ligne : [src/controleurs/config.py:217](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L217)

```text
Carte bannie des suggestions de l'équilibrage, pour tous les decks (touche b).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#EqStore|controleurs.deck.EqStore]]

### ban_suggestion

```python
def ban_suggestion(deck: str, name: str) -> None
```

Ligne : [src/controleurs/config.py:222](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L222)

```text
Carte bannie des suggestions de l'équilibrage, pour ce deck seulement (touche e).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#EqStore|controleurs.deck.EqStore]]

### exclude_land

```python
def exclude_land(deck: str, name: str) -> None
```

Ligne : [src/controleurs/config.py:227](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L227)

```text
Terrain plus jamais proposé en ajout pour ce deck, sans être banni des autres (touche e).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#LandStore|controleurs.deck.LandStore]]

### unlock_land

```python
def unlock_land(deck: str, name: str) -> None
```

Ligne : [src/controleurs/config.py:232](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L232)

```text
Terrain du deck verrouillé (règle de prudence) rendu remplaçable pour ce deck (touche d).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#LandStore|controleurs.deck.LandStore]]

### retire_land

```python
def retire_land(deck: str, name: str) -> None
```

Ligne : [src/controleurs/config.py:237](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L237)

```text
Terrain imposé (Urborg, Gond Gate..., ou plancher d'un basique) retiré de ce deck (touche r).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#LandStore|controleurs.deck.LandStore]]

### mark_core

```python
def mark_core(deck: str, name: str) -> None
```

Ligne : [src/controleurs/config.py:242](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L242)

```text
Carte du cœur de ce deck : jamais proposée au retrait par l'équilibrage (touche c).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#EqStore|controleurs.deck.EqStore]]

### unmark_core

```python
def unmark_core(deck: str, name: str) -> None
```

Ligne : [src/controleurs/config.py:247](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L247)

```text
Retire une carte du cœur de ce deck (touche c de l'écran « deck complet »).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#EqStore|controleurs.deck.EqStore]]

### set_floor

```python
def set_floor(deck: str, name: str, n: int) -> None
```

Ligne : [src/controleurs/config.py:252](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L252)

```text
Plancher d'un basique fixé à la main pour ce deck (touche p de l'écran des terrains).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#LandStore|controleurs.deck.LandStore]]

### ecrire_journal

```python
def ecrire_journal(lines: Iterable[object]) -> None
```

Ligne : [src/controleurs/config.py:262](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L262)

```text
Ajoute des lignes au journal, jamais réécrit.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#LandStore.__init__|controleurs.deck.LandStore.__init__]], [[Projet/Code/controleurs.deck#EqStore.__init__|controleurs.deck.EqStore.__init__]]

### lire_journal

```python
def lire_journal() -> list[dict[str, Any]]
```

Ligne : [src/controleurs/config.py:268](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L268)

```text
Lignes du journal (dicts), [] s'il n'existe pas encore ; une ligne illisible arrête avec son numéro.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#EqStore|controleurs.deck.EqStore]]

## Tests

- `tests/test_apercu.py`
- `tests/test_atelier.py`
- `tests/test_categories_equilibrage.py`
- `tests/test_choix_cartes.py`
- `tests/test_commentaires.py`
- `tests/test_ecran_terrains.py`
- `tests/test_equilibrage.py`
- `tests/test_fiche.py`
- `tests/test_historique.py`
- `tests/test_impressions.py`
- `tests/test_isolation.py`
- `tests/test_preferences.py`
- `tests/test_relance.py`
- `tests/test_tts.py`
- `tests/test_vault.py`
- `tests/test_vault_reset.py`
- `tests/test_web.py`

## Fonctions internes

### _read

```python
def _read(path: Path) -> dict[str, Any]
```

Ligne : [src/controleurs/config.py:30](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L30)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/controleurs.config#load_config|controleurs.config.load_config]], [[Projet/Code/controleurs.config#_raw_commanders|controleurs.config._raw_commanders]], [[Projet/Code/controleurs.config#load_decks|controleurs.config.load_decks]], [[Projet/Code/controleurs.config#memo_decks|controleurs.config.memo_decks]], [[Projet/Code/controleurs.config#load_commentaires|controleurs.config.load_commentaires]], [[Projet/Code/controleurs.config#migrate|controleurs.config.migrate]], [[Projet/Code/controleurs.config#load_choix|controleurs.config.load_choix]]

### _write

```python
def _write(path: Path, data: object) -> None
```

Ligne : [src/controleurs/config.py:39](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L39)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/controleurs.config#save_config|controleurs.config.save_config]], [[Projet/Code/controleurs.config#set_commander|controleurs.config.set_commander]], [[Projet/Code/controleurs.config#save_decks|controleurs.config.save_decks]], [[Projet/Code/controleurs.config#commenter|controleurs.config.commenter]], [[Projet/Code/controleurs.config#migrate|controleurs.config.migrate]], [[Projet/Code/controleurs.config#save_choix|controleurs.config.save_choix]]

### _raw_commanders

```python
def _raw_commanders() -> dict[str, Any]
```

Ligne : [src/controleurs/config.py:68](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L68)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/controleurs.config#load_commanders|controleurs.config.load_commanders]], [[Projet/Code/controleurs.config#commander_image|controleurs.config.commander_image]], [[Projet/Code/controleurs.config#set_commander|controleurs.config.set_commander]]

### _double

```python
def _double(v: object) -> TypeGuard[list[list[Any]]]
```

Ligne : [src/controleurs/config.py:72](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L72)

```text
Forme des partenaires : [[carte, set, numéro, image?], [carte, set, numéro, image?]].
```

**Utilisée par** : [[Projet/Code/controleurs.config#_entries|controleurs.config._entries]], [[Projet/Code/controleurs.config#set_commander|controleurs.config.set_commander]]

### _entries

```python
def _entries(v: object) -> list[list[Any]]
```

Ligne : [src/controleurs/config.py:77](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L77)

```text
Les entrées [carte, set, numéro, image?] d'un deck, forme plate ou double.
```

**Utilisée par** : [[Projet/Code/controleurs.config#load_commanders|controleurs.config.load_commanders]], [[Projet/Code/controleurs.config#commander_image|controleurs.config.commander_image]]

### _modifier

```python
def _modifier(change: Callable[..., bool], *args: object) -> None
```

Ligne : [src/controleurs/config.py:205](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/config.py#L205)

```text
Lecture, modification par le modèle, écriture seulement si les choix ont changé.
```

**Utilisée par** : [[Projet/Code/controleurs.config#ban_land|controleurs.config.ban_land]], [[Projet/Code/controleurs.config#ban_suggestion_all|controleurs.config.ban_suggestion_all]], [[Projet/Code/controleurs.config#ban_suggestion|controleurs.config.ban_suggestion]], [[Projet/Code/controleurs.config#exclude_land|controleurs.config.exclude_land]], [[Projet/Code/controleurs.config#unlock_land|controleurs.config.unlock_land]], [[Projet/Code/controleurs.config#retire_land|controleurs.config.retire_land]], [[Projet/Code/controleurs.config#mark_core|controleurs.config.mark_core]], [[Projet/Code/controleurs.config#unmark_core|controleurs.config.unmark_core]], [[Projet/Code/controleurs.config#set_floor|controleurs.config.set_floor]]
