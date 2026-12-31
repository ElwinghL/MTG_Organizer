---
tags: [code, module]
fichier: "src/equilibrage.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# equilibrage

`src/equilibrage.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
equilibrage.py — compte les cartes d'un deck Commander par fonction et propose des retraits / ajouts.

Catégories et fourchettes (cartes hors commandant), pour 99 cartes, multipliées par taille / 99 (--taille) :
  terrains 36-40 (rapport seulement : manabase.py s'en charge), ramp 10-12, pioche 10-12,
  removal ciblé 5-8, mass removal 1-3, utilitaire au moins 4 (cartes du thème donné par les options :
  --tribal, --mot-cle, --style ; sans thème, pas de
  fourchette), cœur au moins 25 (cartes sans aucune de ces fonctions). Thème et cœur n'ont pas de maximum.
Une carte compte dans chacune de ses fonctions. Un commandant qui pioche abaisse la pioche de 1.
Avec --style landfall, une fetch compte aussi dans l'utilitaire (deux déclencheurs pour une pose de terrain).

Ajouts : cartes légales, dans l'identité, classées par rang EDHREC (bulk Scryfall), les
polyvalentes favorisées ; valeur de mana bornée par --cout-min / --cout-max (tous les ajouts, ramp compris) ;
jamais de Game Changer ni de carte bannie pour ce deck
(touche e, « suggestions_bannies » de config/choix_cartes.json) ou pour tous les decks (touche b,
« suggestions_bannies_partout »). Retraits : cartes à une seule fonction ; jamais le commandant, un
terrain, une carte maison ni une carte du cœur du deck (touche c, « coeur » de config/choix_cartes.json).

L'entrée equilibrage (controleurs/deck.py) écrit rapports/<deck>.equilibrage.txt (et .json : données, options). Avec --interactif, deux écrans :
suggestions à cocher (↑ ↓, Espace, → Scryfall, b = bannir la suggestion pour ce deck, c = cœur du deck,
Entrée, Échap), puis tout le deck par catégorie (Espace = retirer, c = protéger / déprotéger) ; des cartes
retirées ramènent aux suggestions. Échap sort en gardant ce qui a été validé. La liste modifiée va dans
rapports/<deck>.equilibrage_propose.txt, sans toucher à decklist/ ni rien relancer. En fin d'entrée, la
liste finale (modifiée, sinon celle analysée) est copiée dans le presse-papier, sauf --no-clipboard.
Dans la chaîne, controleurs/deck.py l'appelle après la manabase, puis relance la manabase sur la liste modifiée.

Utilisation :
    lanceur.py equilibrage decklist/MonDeck.txt --commander "Nom" [--style landfall] [--tribal Merfolk]
    lanceur.py equilibrage decklist/MonDeck.txt --commander "Nom" --interactif
```

## Utilise

- [[Projet/Code/erreurs|erreurs]]
- [[Projet/Code/historique|historique]]
- [[Projet/Code/manabase|manabase]]
- [[Projet/Code/ordre|ordre]]
- [[Projet/Code/regles_speciales|regles_speciales]]
- [[Projet/Code/roles|roles]]
- [[Projet/Code/styles|styles]]
- [[Projet/Code/synergie|synergie]]

## Utilisé par

- [[Projet/Code/atelier|atelier]]
- [[Projet/Code/controleurs.atelier|controleurs.atelier]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.ecrans|controleurs.ecrans]]
- [[Projet/Code/controleurs.entrees|controleurs.entrees]]
- [[Projet/Code/controleurs.web|controleurs.web]]
- [[Projet/Code/generation|generation]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### theme_patterns

```python
def theme_patterns(opts: argparse.Namespace) -> list[Theme]
```

Ligne : [src/equilibrage.py:189](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L189)

```text
Motifs des cartes « utilitaires » d'après les options de thème de la manabase.
```

**Utilisée par** : [[Projet/Code/atelier#contexte_synergie|atelier.contexte_synergie]], [[Projet/Code/equilibrage#analyse|equilibrage.analyse]]

### is_land_card

```python
def is_land_card(c: Carte) -> bool
```

Ligne : [src/equilibrage.py:200](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L200)

```text
Terrain, ou MDFC dont le verso est un terrain : compté avec les terrains (comme la manabase).
```

**Utilisée par** : [[Projet/Code/atelier#AjoutSession.mvs|atelier.AjoutSession.mvs]], [[Projet/Code/equilibrage#categories|equilibrage.categories]], [[Projet/Code/equilibrage#_addable|equilibrage._addable]], [[Projet/Code/equilibrage#suggest_synergy|equilibrage.suggest_synergy]], [[Projet/Code/equilibrage#cut_candidates|equilibrage.cut_candidates]], [[Projet/Code/equilibrage#starved_searchers|equilibrage.starved_searchers]], [[Projet/Code/equilibrage#deck_identity|equilibrage.deck_identity]]

### categories

```python
def categories(c: Carte, themes: Sequence[Theme], *, impulse_draw: bool = False) -> set[str]
```

Ligne : [src/equilibrage.py:205](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L205)

```text
impulse_draw : deck qui joue hors de la main (EXILE_DECK_RE), l'impulse draw compte en Pioche.
```

**Utilisée par** : [[Projet/Code/equilibrage#bilan|equilibrage.bilan]], [[Projet/Code/equilibrage#suggest_synergy|equilibrage.suggest_synergy]], [[Projet/Code/equilibrage#add_pool|equilibrage.add_pool]], [[Projet/Code/equilibrage#cut_candidates|equilibrage.cut_candidates]]

### bilan

```python
def bilan(
    deck: Iterable[Ligne],
    cmds: Sequence[Carte],
    themes: Sequence[Theme],
    size: int = 99,
    *,
    impulse_draw: bool = False,
    bracket: int | None = None,
    sans: Collection[str] = (),
) -> Bilan
```

Ligne : [src/equilibrage.py:226](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L226)

```text
{catégorie: {"n", "min", "max", "floor", "cartes"}} ; deck : [(qté, carte)]. Cartes maison et
commandants (liste, partenaires compris) hors comptes. Sans thème, utilitaire sans bornes ; thème et cœur sans maximum.
Fourchettes et planchers (ROOM_FLOOR) calés sur 99 cartes, multipliés par size / 99 (--taille),
jamais sous 1 ; une borne None (pas de minimum ou de maximum) reste None. bracket (--bracket, None = défaut) :
RANGES_HAUT en bracket 4 ou 5, RANGES sinon. sans (--sans-categorie) : catégories désactivées, sans bornes ni
plancher (« off ») ; « bornes » garde leur fourchette pour l'écran des catégories.
```

**Utilisée par** : [[Projet/Code/equilibrage#analyse|equilibrage.analyse]]

### tribal_types

```python
def tribal_types(opts: argparse.Namespace) -> list[str]
```

Ligne : [src/equilibrage.py:338](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L338)

```text
Types tribaux déclarés (--tribal), en minuscules : ceux du profil de synergie.
```

**Utilisée par** : [[Projet/Code/atelier#contexte_synergie|atelier.contexte_synergie]], [[Projet/Code/equilibrage#analyse|equilibrage.analyse]]

### suggest_synergy

```python
def suggest_synergy(
    spells: Sequence[Ligne],
    cmds: Sequence[Carte],
    oracle: Oracle,
    f: FiltreAjouts,
    themes: Sequence[Theme],
    *,
    impulse_draw: bool = False,
    plan: Sequence[Theme] = (),
    traits: dict[int, Any] | None = None,
    hist: Signaux | None = None,
    tribal: Sequence[str] = (),
) -> list[Proposition]
```

Ligne : [src/equilibrage.py:343](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L343)

```text
« Cartes qui synergisent » : les SYNERGY_SHOWN cartes hors deck les plus liées au deck (synergie.relevance, dans
les deux sens), classées par synergie puis rang EDHREC ; une carte maison (custom/), sans rang, y a sa place.
spells : [(quantité, carte)] du deck, terrains compris (ignorés). f : FiltreAjouts. themes : motifs des catégories ; plan : thèmes
déclarés hors tribal (synergie.relevance). traits : {id(carte) : synergie.traits}, gardé par l'appelant d'un appel
à l'autre et complété ici, valable pour un même plan : chaque carte n'est lue qu'une fois (atelier : un appel par
carte ajoutée).
```

**Utilisée par** : [[Projet/Code/atelier#synergie|atelier.synergie]], [[Projet/Code/equilibrage#analyse|equilibrage.analyse]]

### add_pool

```python
def add_pool(
    oracle: Oracle,
    f: FiltreAjouts,
    themes: Sequence[Theme],
    favored: Sequence[str],
    *,
    impulse_draw: bool,
    hist: Signaux | None,
) -> list[Candidat]
```

Ligne : [src/equilibrage.py:386](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L386)

```text
Ajouts possibles classés, du meilleur au moins bon : [(score, carte, catégories, types favorisés, balayage
asymétrique)]. Score : rang EDHREC, divisé pour une carte à plusieurs fonctions, un balayage asymétrique, un type
favorisé (favored, le premier compte le plus) ; les choix passés (hist) le multiplient ou le divisent.
```

**Utilisée par** : [[Projet/Code/equilibrage#suggest_adds|equilibrage.suggest_adds]]

### suggest_adds

```python
def suggest_adds(
    b: Bilan,
    oracle: Oracle,
    f: FiltreAjouts,
    themes: Sequence[Theme],
    favored: Sequence[str] = (),
    free: int = 0,
    *,
    impulse_draw: bool = False,
    hist: Signaux | None = None,
) -> list[Proposition]
```

Ligne : [src/equilibrage.py:423](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L423)

```text
[{"name", "cats", "rank"}] : pour chaque catégorie sous son minimum, le manque + 2 cartes.
f : FiltreAjouts (cartes proposables).
favored : types de carte (CARD_TYPES) favorisés, le premier en priorité ; un type absent passe la barrière
HORS_LISTE ou n'est pas proposé.
free : places libres (deck sous sa taille) ; on complète jusqu'à free + 2 propositions avec les meilleures
cartes dont aucune fonction n'est à son maximum.
```

**Utilisée par** : [[Projet/Code/equilibrage#analyse|equilibrage.analyse]]

### cut_candidates

```python
def cut_candidates(
    deck: Iterable[Ligne],
    cmds: Sequence[Carte],
    themes: Sequence[Theme],
    keep: Collection[str],
    *,
    impulse_draw: bool,
    hist: Signaux | None,
) -> list[tuple[set[str], Carte]]
```

Ligne : [src/equilibrage.py:480](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L480)

```text
Retraits possibles [(catégories, carte)], le premier à retirer d'abord : cartes comptées hors terrains, hors
cœur (keep) et hors Game Changers.
```

**Utilisée par** : [[Projet/Code/equilibrage#suggest_cuts|equilibrage.suggest_cuts]]

### suggest_cuts

```python
def suggest_cuts(
    b: Bilan,
    deck: Iterable[Ligne],
    cmds: Sequence[Carte],
    themes: Sequence[Theme],
    n_needed: int,
    keep: Collection[str] = frozenset(),
    *,
    impulse_draw: bool = False,
    hist: Signaux | None = None,
) -> list[Proposition]
```

Ligne : [src/equilibrage.py:516](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L516)

```text
[{"name", "cats", "rank"}] : excédents d'abord, puis de quoi faire n_needed places sans faire
passer une catégorie sous son minimum (plancher ROOM_FLOOR s'il y en a un), pour chacune des catégories
de la carte. Cartes à une seule fonction d'abord (cœur en dernier), puis à plusieurs fonctions.
keep : noms en minuscules des cartes du cœur de ce deck (touche c), jamais retirées. Game Changers du deck
jamais retirés.
```

**Utilisée par** : [[Projet/Code/equilibrage#analyse|equilibrage.analyse]]

### starved_searchers

```python
def starved_searchers(deck: Sequence[Ligne]) -> list[tuple[Carte, list[str]]]
```

Ligne : [src/equilibrage.py:569](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L569)

```text
[(carte, [types])] : sorts qui cherchent un basique nommé (« basic Plains », « basic Forest or
Plains ») alors que le deck en a moins de MIN_SEARCHED_BASICS de chacun des types nommés : presque
morts en main (« basic land » : tout basique convient, jamais concerné).
```

**Utilisée par** : [[Projet/Code/equilibrage#analyse|equilibrage.analyse]]

### read_deck

```python
def read_deck(
    entries: Iterable[dict[str, Any]], cmds: Sequence[Carte], oracle: Oracle, alias: dict[str, str], notes: list[str]
) -> tuple[list[Ligne], list[Ligne], int]
```

Ligne : [src/equilibrage.py:588](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L588)

```text
(deck, cartes maison, total) des lignes lues : [(qté, carte)] comptées, cartes maison (hors comptes, jamais
retirées) à part, commandants écrits dans la liste hors des 99 ; une note par introuvable et par carte maison.
```

**Utilisée par** : [[Projet/Code/equilibrage#analyse|equilibrage.analyse]]

### deck_identity

```python
def deck_identity(cmds: Sequence[Carte], deck: Iterable[Ligne], notes: list[str]) -> set[str]
```

Ligne : [src/equilibrage.py:613](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L613)

```text
Identité de couleur du deck : celle des commandants, ou celle des sorts du deck s'ils sont inconnus (noté).
```

**Utilisée par** : [[Projet/Code/equilibrage#analyse|equilibrage.analyse]]

### deck_choices

```python
def deck_choices(
    prefs: dict[str, Any], stem: str | None, oracle: Oracle, alias: dict[str, str], notes: list[str]
) -> tuple[list[str], list[str]]
```

Ligne : [src/equilibrage.py:623](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L623)

```text
(suggestions bannies, cœur) du deck stem dans les choix de cartes (config/choix_cartes.json), avec une note
pour le cœur et pour chaque bannie qui ne correspond à aucune carte.
```

**Utilisée par** : [[Projet/Code/equilibrage#analyse|equilibrage.analyse]]

### analyse

```python
def analyse(
    entries: list[dict[str, Any]],
    cmds: Sequence[Carte],
    oracle: Oracle,
    alias: dict[str, str],
    opts: argparse.Namespace,
    target: int,
    prefs: dict[str, Any],
    stem: str | None = None,
    hist: Signaux | None = None,
) -> Analyse
```

Ligne : [src/equilibrage.py:640](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L640)

```text
Tout le calcul, sans écran ni fichier : (bilan, ajouts, retraits, notes, entrées, total). cmds : commandants
(liste de cartes, vide si inconnus).
entries : lignes de la liste lues (manabase.parse_lines) ; prefs : choix de cartes (controleurs/config.load_choix) ;
hist : choix passés (historique.signaux), qui ordonnent les suggestions et donnent leur raison (clé « hist »).
```

**Utilisée par** : [[Projet/Code/equilibrage#EquilibrageSession._analyse|equilibrage.EquilibrageSession._analyse]], [[Projet/Code/generation#complement|generation.complement]]

### report_data

```python
def report_data(
    stem: str,
    b: Bilan,
    adds: list[Proposition],
    cuts: list[Proposition],
    notes: list[str],
    total: int,
    target: int,
) -> dict[str, Any]
```

Ligne : [src/equilibrage.py:731](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L731)

```text
Rapport d'équilibrage en données (sérialisable en JSON) : la vue texte (vues/texte.py) le met en forme.
```

**Utilisée par** : [[Projet/Code/equilibrage#EquilibrageSession.report|equilibrage.EquilibrageSession.report]]

### report_json

```python
def report_json(data: dict[str, Any], cmds: Sequence[Carte], opts: argparse.Namespace) -> dict[str, Any]
```

Ligne : [src/equilibrage.py:769](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L769)

```text
Contenu de rapports/<deck>.equilibrage.json (écrit par controleurs/deck.py) : données, options, empreinte.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#equilibrer|controleurs.deck.equilibrer]]

### parser

```python
def parser() -> argparse.ArgumentParser
```

Ligne : [src/equilibrage.py:1060](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L1060)

```text
Options de l'équilibrage lancé seul (lues par controleurs/deck.py).
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#generer|controleurs.atelier.generer]], [[Projet/Code/controleurs.atelier#ajout|controleurs.atelier.ajout]], [[Projet/Code/controleurs.deck#equilibrage|controleurs.deck.equilibrage]], [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module), [[Projet/Code/controleurs.web|controleurs.web]] (niveau du module)

## Classes

### FiltreAjouts

```python
class FiltreAjouts(NamedTuple)
```

Ligne : [src/equilibrage.py:281](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L281)

```text
Ce qu'une carte doit respecter pour être proposée en ajout (_addable), par suggest_adds comme par
suggest_synergy.
```

**Utilisée par** : [[Projet/Code/atelier#synergie|atelier.synergie]], [[Projet/Code/equilibrage#_addable|equilibrage._addable]], [[Projet/Code/equilibrage#suggest_synergy|equilibrage.suggest_synergy]], [[Projet/Code/equilibrage#add_pool|equilibrage.add_pool]], [[Projet/Code/equilibrage#suggest_adds|equilibrage.suggest_adds]], [[Projet/Code/equilibrage#analyse|equilibrage.analyse]]

### Store

```python
class Store(Protocol)
```

Ligne : [src/equilibrage.py:781](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L781)

```text
Ce que l'équilibrage lit et écrit hors de lui (controleurs/deck.EqStore) : choix de cartes, journal, fiche.
```

**Utilisée par** : [[Projet/Code/equilibrage#EquilibrageSession.__init__|equilibrage.EquilibrageSession.__init__]]

#### Store.prefs

```python
def prefs(self) -> dict[str, Any]
```

Ligne : [src/equilibrage.py:784](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L784)

```text
Choix de cartes (config/choix_cartes.json).
```

_Aucune utilisation relevée dans le projet._

#### Store.historique

```python
def historique(self) -> list[dict[str, Any]]
```

Ligne : [src/equilibrage.py:787](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L787)

```text
Journal des choix passés.
```

_Aucune utilisation relevée dans le projet._

#### Store.memoriser_categories

```python
def memoriser_categories(self, stem: str, sans: list[str]) -> str | None
```

Ligne : [src/equilibrage.py:790](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L790)

```text
Garde les catégories écartées du deck ; message d'erreur ou None.
```

_Aucune utilisation relevée dans le projet._

#### Store.ban_suggestion_all

```python
def ban_suggestion_all(self, name: str) -> None
```

Ligne : [src/equilibrage.py:793](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L793)

```text
Bannit la suggestion pour tous les decks.
```

_Aucune utilisation relevée dans le projet._

#### Store.ban_suggestion

```python
def ban_suggestion(self, deck: str, name: str) -> None
```

Ligne : [src/equilibrage.py:796](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L796)

```text
Bannit la suggestion pour ce deck.
```

_Aucune utilisation relevée dans le projet._

#### Store.mark_core

```python
def mark_core(self, deck: str, name: str) -> None
```

Ligne : [src/equilibrage.py:799](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L799)

```text
Met la carte dans le cœur du deck.
```

_Aucune utilisation relevée dans le projet._

#### Store.unmark_core

```python
def unmark_core(self, deck: str, name: str) -> None
```

Ligne : [src/equilibrage.py:802](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L802)

```text
Sort la carte du cœur du deck.
```

_Aucune utilisation relevée dans le projet._

#### Store.journal

```python
def journal(self, ecran: str, lignes: list[dict[str, Any]]) -> None
```

Ligne : [src/equilibrage.py:805](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L805)

```text
Écrit les choix d'un écran validé dans le journal.
```

_Aucune utilisation relevée dans le projet._

### EquilibrageSession

```python
class EquilibrageSession
```

Ligne : [src/equilibrage.py:809](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L809)

```text
Logique des deux écrans d'équilibrage, sans affichage (contrôleur terminal : controleurs/ecrans.py ; plus tard le web).
Écran « suggestions » (retraits / ajouts proposés), puis écran « deck » (tout le deck par catégorie) ; des
cartes retirées ou sorties du cœur à l'écran deck : bilan refait, retour aux suggestions ; aucune : fin.
Un compte faux après validation des suggestions : l'écran revient avec de quoi combler. None (Échap) : fin,
en gardant ce qui a été validé. ban et protect viennent des touches b et c de l'écran suggestions, set_core
de la touche c de l'écran deck. Chaque écran validé écrit ses choix au journal. Rien n'est écrit ici : choix de
cartes et journal passent par store (controleurs/deck.py, EqStore), la liste de travail reste en mémoire.
Usage : tant que not done, afficher screen() puis submit(coches) ou submit_deck(marquées) selon
screen()["ecran"] ; result() = lignes de la liste modifiée, ou None.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#equilibrer|controleurs.deck.equilibrer]], [[Projet/Code/controleurs.ecrans#categories|controleurs.ecrans.categories]], [[Projet/Code/controleurs.ecrans#equilibrage|controleurs.ecrans.equilibrage]]

#### EquilibrageSession.__init__

```python
def __init__(
    self,
    lines: Iterable[str],
    stem: str,
    cmds: list[Carte],
    oracle: Oracle,
    alias: dict[str, str],
    opts: argparse.Namespace,
    target: int,
    store: Store,
) -> None
```

Ligne : [src/equilibrage.py:820](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L820)

```text
lines : liste du deck ; stem : nom du deck ; cmds : cartes des commandants ; opts : options de l'équilibrage ; target : nombre de cartes visé.
```

_Aucune utilisation relevée dans le projet._

#### EquilibrageSession._analyse

```python
def _analyse(self) -> Analyse
```

Ligne : [src/equilibrage.py:844](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L844)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/equilibrage#EquilibrageSession.__init__|equilibrage.EquilibrageSession.__init__]], [[Projet/Code/equilibrage#EquilibrageSession._redo|equilibrage.EquilibrageSession._redo]]

#### EquilibrageSession._redo

```python
def _redo(self) -> None
```

Ligne : [src/equilibrage.py:857](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L857)

```text
Bilan refait sur la liste courante (bannies, cœur changés) sans rien appliquer.
```

**Utilisée par** : [[Projet/Code/equilibrage#EquilibrageSession._apply|equilibrage.EquilibrageSession._apply]], [[Projet/Code/equilibrage#EquilibrageSession.set_categories|equilibrage.EquilibrageSession.set_categories]], [[Projet/Code/equilibrage#EquilibrageSession.submit|equilibrage.EquilibrageSession.submit]], [[Projet/Code/equilibrage#EquilibrageSession.submit_deck|equilibrage.EquilibrageSession.submit_deck]]

#### EquilibrageSession._apply

```python
def _apply(self, cut_names: Iterable[str], add_names: Iterable[str]) -> None
```

Ligne : [src/equilibrage.py:861](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L861)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/equilibrage#EquilibrageSession.submit|equilibrage.EquilibrageSession.submit]], [[Projet/Code/equilibrage#EquilibrageSession.submit_deck|equilibrage.EquilibrageSession.submit_deck]]

#### EquilibrageSession._resolve

```python
def _resolve(self, n: str) -> str | None
```

Ligne : [src/equilibrage.py:868](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L868)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/equilibrage#EquilibrageSession._apply|equilibrage.EquilibrageSession._apply]]

#### EquilibrageSession.categories

```python
def categories(self) -> list[dict[str, Any]]
```

Ligne : [src/equilibrage.py:872](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L872)

```text
Lignes de l'écran des catégories : [{"cle", "n", "min", "max", "actif"}], fourchette d'origine même
pour une catégorie désactivée.
```

_Aucune utilisation relevée dans le projet._

#### EquilibrageSession.set_categories

```python
def set_categories(self, choisies: Iterable[str]) -> str | None
```

Ligne : [src/equilibrage.py:881](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L881)

```text
Catégories désactivées choisies à l'écran : bilan refait, choix mémorisé (fiche du deck) ; rend le
message du store (None : rien à signaler).
```

_Aucune utilisation relevée dans le projet._

#### EquilibrageSession.report

```python
def report(self) -> dict[str, Any]
```

Ligne : [src/equilibrage.py:891](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L891)

```text
Données du rapport d'équilibrage, d'après le dernier bilan.
```

_Aucune utilisation relevée dans le projet._

#### EquilibrageSession._info

```python
def _info(self, name: str) -> dict[str, Any]
```

Ligne : [src/equilibrage.py:895](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L895)

```text
Rang et catégories d'une carte du deck (écran deck), pour le journal.
```

**Utilisée par** : [[Projet/Code/equilibrage#EquilibrageSession.submit_deck|equilibrage.EquilibrageSession.submit_deck]]

#### EquilibrageSession.ban

```python
def ban(self, name: str) -> str
```

Ligne : [src/equilibrage.py:903](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L903)

```text
Bannit name des suggestions de tous les decks (touche b) ; renvoie le message à afficher.
```

_Aucune utilisation relevée dans le projet._

#### EquilibrageSession.exclude

```python
def exclude(self, name: str) -> None
```

Ligne : [src/equilibrage.py:909](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L909)

```text
Bannit name des suggestions de ce deck seulement (touche e).
```

_Aucune utilisation relevée dans le projet._

#### EquilibrageSession.protect

```python
def protect(self, name: str) -> None
```

Ligne : [src/equilibrage.py:914](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L914)

```text
Met name dans le cœur du deck (touche c de l'écran suggestions) : il n'est plus proposé au retrait.
```

_Aucune utilisation relevée dans le projet._

#### EquilibrageSession.set_core

```python
def set_core(self, name: str, *, on: bool) -> None
```

Ligne : [src/equilibrage.py:919](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L919)

```text
Met name dans le cœur du deck (on) ou l'en sort (touche c de l'écran deck).
```

_Aucune utilisation relevée dans le projet._

#### EquilibrageSession._deck_rows

```python
def _deck_rows(self) -> list[tuple[str, dict[str, Any]]]
```

Ligne : [src/equilibrage.py:928](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L928)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/equilibrage#EquilibrageSession.screen|equilibrage.EquilibrageSession.screen]]

#### EquilibrageSession.curve

```python
def curve(self) -> dict[str, Any]
```

Ligne : [src/equilibrage.py:951](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L951)

```text
Courbe de l'écran : {"deck": MV des sorts de la liste courante (ni terrains ni commandant),
"mv": {nom : MV} des sorts du deck et des cartes proposées}, pour recalculer la courbe selon les coches.
```

_Aucune utilisation relevée dans le projet._

#### EquilibrageSession.screen

```python
def screen(self) -> dict[str, Any]
```

Ligne : [src/equilibrage.py:968](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L968)

```text
Données de l'écran courant : propositions de l'écran suggestions, ou lignes de l'écran deck par catégorie.
```

_Aucune utilisation relevée dans le projet._

#### EquilibrageSession.submit

```python
def submit(self, picked: tuple[list[str], list[str]] | None) -> None
```

Ligne : [src/equilibrage.py:988](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L988)

```text
picked : (noms retirés, noms ajoutés) cochés à l'écran suggestions, None = Échap.
```

_Aucune utilisation relevée dans le projet._

#### EquilibrageSession.submit_deck

```python
def submit_deck(self, marked: list[str] | None) -> None
```

Ligne : [src/equilibrage.py:1035](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L1035)

```text
marked : noms marqués pour retrait à l'écran deck, None = Échap.
```

_Aucune utilisation relevée dans le projet._

#### EquilibrageSession.result

```python
def result(self) -> list[str] | None
```

Ligne : [src/equilibrage.py:1055](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L1055)

```text
Lignes de la liste modifiée, ou None si aucun écran validé n'a rien changé.
```

_Aucune utilisation relevée dans le projet._

## Tests

- `tests/test_atelier.py`
- `tests/test_categories_equilibrage.py`
- `tests/test_decks_reference.py`
- `tests/test_equilibrage.py`
- `tests/test_fiche.py`
- `tests/test_historique.py`
- `tests/test_ordre.py`
- `tests/test_regles_speciales.py`
- `tests/test_styles.py`
- `tests/test_synergie.py`

## Fonctions internes

### _counted

```python
def _counted(c: Carte, cmds: Iterable[Carte]) -> bool
```

Ligne : [src/equilibrage.py:222](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L222)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/equilibrage#bilan|equilibrage.bilan]], [[Projet/Code/equilibrage#cut_candidates|equilibrage.cut_candidates]]

### _deficits

```python
def _deficits(b: Bilan) -> dict[str, int]
```

Ligne : [src/equilibrage.py:268](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L268)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/equilibrage#suggest_adds|equilibrage.suggest_adds]], [[Projet/Code/equilibrage#analyse|equilibrage.analyse]]

### _asym

```python
def _asym(c: Carte, cats: Collection[str]) -> bool
```

Ligne : [src/equilibrage.py:272](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L272)

```text
Balayage asymétrique : l'épargne est dans la phrase même du balayage (The Meathook Massacre, symétrique,
parle des créatures adverses dans une autre phrase).
```

**Utilisée par** : [[Projet/Code/equilibrage#suggest_synergy|equilibrage.suggest_synergy]], [[Projet/Code/equilibrage#add_pool|equilibrage.add_pool]], [[Projet/Code/equilibrage#cut_candidates|equilibrage.cut_candidates]], [[Projet/Code/equilibrage#suggest_cuts|equilibrage.suggest_cuts]]

### _addable

```python
def _addable(c: Carte, f: FiltreAjouts) -> bool
```

Ligne : [src/equilibrage.py:296](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L296)

```text
Carte proposable en ajout (f : FiltreAjouts) : sort légal hors deck, ni game changer ni bannie, dans
l'identité (ou hors identité permise par le commandant, dans les couleurs déjà jouées), dans les bornes de valeur
de mana.
```

**Utilisée par** : [[Projet/Code/equilibrage#suggest_synergy|equilibrage.suggest_synergy]], [[Projet/Code/equilibrage#add_pool|equilibrage.add_pool]]

### _proposition

```python
def _proposition(c: Carte, cats: list[str], *, asym: bool, **extra: object) -> Proposition
```

Ligne : [src/equilibrage.py:315](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L315)

```text
Proposition d'ajout ou de retrait pour les écrans et le rapport ; extra (syn, fav) entre le rang et asym,
à la place qu'il a dans le rapport JSON.
```

**Utilisée par** : [[Projet/Code/equilibrage#suggest_synergy|equilibrage.suggest_synergy]], [[Projet/Code/equilibrage#suggest_adds|equilibrage.suggest_adds]], [[Projet/Code/equilibrage#suggest_cuts|equilibrage.suggest_cuts]]

### _worst_first

```python
def _worst_first(c: Carte) -> tuple[bool, int]
```

Ligne : [src/equilibrage.py:475](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/equilibrage.py#L475)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/equilibrage#cut_candidates|equilibrage.cut_candidates]]
