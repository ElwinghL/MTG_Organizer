---
tags: [code, module]
fichier: "src/vues/notes.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# vues.notes

`src/vues/notes.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Vue markdown du vault Obsidian : notes de deck, de carte, de rapport, de mot-clé et de type, plan de jeu
et liens. Reçoit des données déjà lues (le contrôleur controleurs/vault.py lit et écrit les fichiers) et
l'analyse de vault_obsidian (archétypes, finisseurs, rôles) ; rend des lignes ou des textes.
```

## Utilise

- [[Projet/Code/regles_speciales|regles_speciales]]
- [[Projet/Code/vault_obsidian|vault_obsidian]]
- [[Projet/Code/vues.texte|vues.texte]]

## Utilisé par

- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/vues.terminal|vues.terminal]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### tts_block

```python
def tts_block(
    identity: str | None,
    commanders: Sequence[str],
    cards: Sequence[Any],
    find: Find,
    urls: dict[str, str],
    moxfield: str | None = None,
    stem: str | None = None,
    side: Sequence[Any] = (),
    tokens: Sequence[Any] = (),
    table: dict[str, Any] | None = None,
) -> list[str]
```

Ligne : [src/vues/notes.py:86](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L86)

```text
Section « Tabletop Simulator » de la note du deck : dos, playmat (urls, lues dans config/tts.json) et liste
pour l'importeur.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]]

### scry_url

```python
def scry_url(card: Carte, setn: str | None = None, num: str | None = None) -> str
```

Ligne : [src/vues/notes.py:131](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L131)

```text
Lien Scryfall de l'impression (set, numéro), sinon de la première impression connue, sinon une recherche par nom exact.
```

**Utilisée par** : [[Projet/Code/vues.notes#card_line|vues.notes.card_line]], [[Projet/Code/vues.notes#print_label|vues.notes.print_label]], [[Projet/Code/vues.notes#_carte_scryfall|vues.notes._carte_scryfall]], [[Projet/Code/vues.terminal#choose|vues.terminal.choose]], [[Projet/Code/vues.terminal#choose_deck|vues.terminal.choose_deck]]

### edhrec_url

```python
def edhrec_url(name: str) -> str
```

Ligne : [src/vues/notes.py:141](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L141)

```text
Lien EDHREC de la carte (face avant pour une carte double).
```

**Utilisée par** : [[Projet/Code/vues.notes#card_line|vues.notes.card_line]], [[Projet/Code/vues.notes#_carte_scryfall|vues.notes._carte_scryfall]]

### dshow

```python
def dshow(e: dict[str, Any]) -> str
```

Ligne : [src/vues/notes.py:147](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L147)

```text
Date d'une entrée de l'historique, à la minute ; une date non numérique est gardée telle quelle.
```

**Utilisée par** : [[Projet/Code/vues.notes#_options_utilisees|vues.notes._options_utilisees]]

### synth_manabase

```python
def synth_manabase(data: dict[str, Any]) -> str
```

Ligne : [src/vues/notes.py:152](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L152)

```text
Synthèse markdown du rapport de manabase, lue dans les données JSON (pas dans le texte).
```

**Utilisée par** : [[Projet/Code/vues.notes#report_note|vues.notes.report_note]]

### synth_sets

```python
def synth_sets(data: dict[str, Any]) -> str
```

Ligne : [src/vues/notes.py:229](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L229)

```text
Synthèse markdown de l'homogénéisation, lue dans rapports/<deck>.homogeneisation.json (pas dans le texte).
```

**Utilisée par** : [[Projet/Code/vues.notes#report_note|vues.notes.report_note]]

### card_link

```python
def card_link(name: str, lien_carte: Find | None) -> str
```

Ligne : [src/vues/notes.py:253](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L253)

```text
Lien vers la note de la carte, nommée d'après le nom Scryfall : le nom de la decklist peut différer
(Moxfield « A / B » contre « A // B », nom alternatif), et un lien vers une note absente crée une note
vide au clic dans Obsidian. Carte introuvable : pas de note, donc pas de lien. lien_carte : recherche de carte
quand les notes de carte existent (--cartes), sinon None : pas de lien.
```

**Utilisée par** : [[Projet/Code/vues.notes#card_line|vues.notes.card_line]], [[Projet/Code/vues.notes#_resume_deck|vues.notes._resume_deck]], [[Projet/Code/vues.notes#_regles_du_commandant|vues.notes._regles_du_commandant]], [[Projet/Code/vues.notes#_sortis|vues.notes._sortis]], [[Projet/Code/vues.notes#_names|vues.notes._names]]

### card_line

```python
def card_line(q: int, name: str, c: Carte | None, st: str | None, num: str | None, lien_carte: Find | None) -> str
```

Ligne : [src/vues/notes.py:262](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L262)

```text
Ligne de la liste d'un deck : quantité, nom (lien vers la note si --cartes), Scryfall, EDHREC.
```

**Utilisée par** : [[Projet/Code/vues.notes#_liste|vues.notes._liste]], [[Projet/Code/vues.notes#_sideboard|vues.notes._sideboard]]

### print_label

```python
def print_label(pr: tuple[str, str], pindex: IndexImpressions) -> str
```

Ligne : [src/vues/notes.py:271](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L271)

```text
« Nom du set (SET #num) » relié à la page Scryfall de l'impression.
```

**Utilisée par** : [[Projet/Code/vues.notes#_carte_decks|vues.notes._carte_decks]]

### report_note

```python
def report_note(
    stem: str,
    manabase: dict[str, Any] | None = None,
    sets: dict[str, Any] | None = None,
    *,
    old_manabase: bool = False,
    old_sets: bool = False,
) -> str
```

Ligne : [src/vues/notes.py:278](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L278)

```text
Note Decks/Rapports/<deck> - rapport.md : synthèses lues dans les rapports JSON (manabase, sets : données
chargées) ; old_* : seul un rapport texte d'avant le JSON existe (pas de relecture du texte).
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_note_rapport|controleurs.vault._note_rapport]]

### deck_note

```python
def deck_note(
    stem: str,
    commanders: Sequence[str],
    ccards: Sequence[Carte],
    identity: str,
    groups: Groupes,
    total: int,
    missing: Iterable[str],
    side: Sequence[tuple[int, str, str | None, str | None]],
    find: Find,
    deck_kw: dict[str, list[str]],
    hist: Sequence[dict[str, Any]],
    moxfield: str | None = None,
    presentation: str | None = None,
    report: str | None = None,
    tts: Iterable[str] = (),
    sortis: dict[str, list[str]] | None = None,
    lien_carte: Find | None = None,
) -> list[str]
```

Ligne : [src/vues/notes.py:457](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L457)

```text
Lignes de la note Decks/<deck>.md. hist : lancements du deck (historique) ; presentation : texte de
config/presentations/<deck>.md ou None ; report : nom de la note de rapport, ou None ; tts : section TTS ;
sortis : {carte : commentaires} des cartes commentées sorties du deck (config/commentaires.json) ; lien_carte :
card_link.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]]

### card_note

```python
def card_note(
    c: Carte,
    decks: Iterable[str],
    side_decks: Iterable[str],
    all_kw: Iterable[str],
    played: dict[str, tuple[str, str]],
    pindex: IndexImpressions,
    rulings: list[dict[str, str]] | None = None,
    in_code: Sequence[tuple[str, int, str]] | None = None,
    commentaires: dict[str, list[str]] | None = None,
) -> str
```

Ligne : [src/vues/notes.py:608](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L608)

```text
Texte de la note Cartes/<carte>.md. decks / side_decks : decks qui la jouent (sideboard seul à part) ;
played : {deck : (set, num)} ; rulings : liste, [] (aucun) ou None (non demandés ou indisponibles) ;
in_code : [(module, ligne, raison)] des commentaires [[Cartes/...]] du code, ou None ; commentaires : {deck :
commentaires} de config/commentaires.json.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_notes_cartes|controleurs.vault._notes_cartes]]

### generate_plan

```python
def generate_plan(
    ccards: Sequence[Carte],
    allc: Sequence[Jouee],
    spells: Sequence[Jouee],
    nspell: int,
    comp: dict[str, int],
    roles: Sequence[tuple[str, list[str]]],
    deck_kw: dict[str, list[str]],
    total_gc: int,
    *,
    lien_carte: Find | None = None,
) -> tuple[list[str], Finisseurs]
```

Ligne : [src/vues/notes.py:849](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L849)

```text
Présentation générée : (lignes de l'archétype, du plan de jeu, de la wincon, du type de jeu et des points
d'attention ; finisseurs reconnus, pour les tags de la note).
```

**Utilisée par** : [[Projet/Code/vues.notes#presentation_block|vues.notes.presentation_block]]

### presentation_block

```python
def presentation_block(
    ccards: Sequence[Carte],
    groups: Groupes,
    deck_kw: dict[str, list[str]],
    raw: str | None = None,
    *,
    lien_carte: Find | None = None,
) -> tuple[list[str], Finisseurs]
```

Ligne : [src/vues/notes.py:872](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L872)

```text
Présentation du deck GÉNÉRÉE automatiquement (archétype, plan de jeu, wincon, type de jeu,
points d'attention) ; raw : texte de config/presentations/<deck>.md (notes personnelles ajoutées), ou None.
Renvoie (lignes, finisseurs reconnus du plan généré ; aucun si le texte rédigé le remplace).
```

**Utilisée par** : [[Projet/Code/vues.notes#deck_note|vues.notes.deck_note]]

### keyword_notes

```python
def keyword_notes(
    kw_cards: Mapping[str, Collection[str]],
    kw_decks: Mapping[str, Iterable[str]],
    *,
    with_cards: bool,
    cr: str | None = None,
) -> dict[str, str]
```

Ligne : [src/vues/notes.py:919](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L919)

```text
{nom de fichier : texte} des notes Mots-cles/. cr : texte des Comprehensive Rules (règle de chaque mot-clé
recopiée dans sa note), None si indisponible.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#write_keyword_notes|controleurs.vault.write_keyword_notes]]

### type_notes

```python
def type_notes(card_decks: Mapping[str, Iterable[str]], find: Find, *, with_cards: bool) -> dict[str, str]
```

Ligne : [src/vues/notes.py:980](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L980)

```text
{nom de fichier : texte} : une note par type de carte (Types/<type>.md), decks et cartes de ce type, d'après
le type principal (main_type) des cartes de toutes les decklists (card_decks : {nom Scryfall: decks}).
```

**Utilisée par** : [[Projet/Code/controleurs.vault#write_type_notes|controleurs.vault.write_type_notes]]

### creature_type_notes

```python
def creature_type_notes(card_decks: Mapping[str, Iterable[str]], find: Find, *, with_cards: bool) -> dict[str, str]
```

Ligne : [src/vues/notes.py:998](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L998)

```text
{nom de fichier : texte} : une note par type de créature présent dans les decks (Types-creatures/<type>.md),
decks et cartes de ce type. Les notes de carte y renvoient : chaque type devient un nœud du graphe.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#write_creature_type_notes|controleurs.vault.write_creature_type_notes]]

## Tests

- `tests/test_notes_deck.py`
- `tests/test_vault.py`

## Cartes particulières

### Whtz, the Bibliophile

[[Cartes/Whtz, the Bibliophile|Whtz, the Bibliophile]]

- ligne 752 : Rulebreaker, taille de deck libre

## Fonctions internes

### _frontmatter_deck

```python
def _frontmatter_deck(
    stem: str, commanders: Sequence[str], identity: str, total: int, finishers: Finisseurs
) -> list[str]
```

Ligne : [src/vues/notes.py:317](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L317)

```text
Propriétés de la note du deck ; un tag finisher-<catégorie> par finisseur reconnu du plan généré.
```

**Utilisée par** : [[Projet/Code/vues.notes#deck_note|vues.notes.deck_note]]

### _resume_deck

```python
def _resume_deck(
    commanders: Sequence[str], ccards: Sequence[Carte], identity: str, moxfield: str | None, lien_carte: Find | None
) -> list[str]
```

Ligne : [src/vues/notes.py:342](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L342)

```text
Commandants, identité et lien Moxfield en tête de note.
```

**Utilisée par** : [[Projet/Code/vues.notes#deck_note|vues.notes.deck_note]]

### _regles_du_commandant

```python
def _regles_du_commandant(ccards: Sequence[Carte], groups: Groupes, lien_carte: Find | None) -> list[str]
```

Ligne : [src/vues/notes.py:359](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L359)

```text
Règle spéciale du commandant (texte officiel) et cartes hors règles (avertissement).
```

**Utilisée par** : [[Projet/Code/vues.notes#deck_note|vues.notes.deck_note]]

### _options_utilisees

```python
def _options_utilisees(hist: Sequence[dict[str, Any]]) -> list[str]
```

Ligne : [src/vues/notes.py:376](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L376)

```text
Dernier lancement de chaque script sur ce deck (historique).
```

**Utilisée par** : [[Projet/Code/vues.notes#deck_note|vues.notes.deck_note]]

### _mots_cles_du_deck

```python
def _mots_cles_du_deck(deck_kw: dict[str, list[str]]) -> list[str]
```

Ligne : [src/vues/notes.py:396](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L396)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/vues.notes#deck_note|vues.notes.deck_note]]

### _liste

```python
def _liste(groups: Groupes, lien_carte: Find | None) -> list[str]
```

Ligne : [src/vues/notes.py:410](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L410)

```text
Liste du deck, par type.
```

**Utilisée par** : [[Projet/Code/vues.notes#deck_note|vues.notes.deck_note]]

### _sideboard

```python
def _sideboard(
    side: Sequence[tuple[int, str, str | None, str | None]], find: Find, lien_carte: Find | None
) -> tuple[list[str], list[str]]
```

Ligne : [src/vues/notes.py:426](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L426)

```text
(lignes du sideboard, cartes du sideboard introuvables dans l'index).
```

**Utilisée par** : [[Projet/Code/vues.notes#deck_note|vues.notes.deck_note]]

### _sortis

```python
def _sortis(sortis: dict[str, list[str]] | None, lien_carte: Find | None) -> list[str]
```

Ligne : [src/vues/notes.py:448](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L448)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/vues.notes#deck_note|vues.notes.deck_note]]

### _carte_entete

```python
def _carte_entete(c: Carte, all_kw: Iterable[str]) -> list[str]
```

Ligne : [src/vues/notes.py:501](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L501)

```text
Propriétés, texte, types de créature, règle brisée et mots-clés de la carte.
```

**Utilisée par** : [[Projet/Code/vues.notes#card_note|vues.notes.card_note]]

### _carte_scryfall

```python
def _carte_scryfall(
    c: Carte, played: dict[str, tuple[str, str]], pindex: IndexImpressions, rulings: list[dict[str, str]] | None
) -> list[str]
```

Ligne : [src/vues/notes.py:532](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L532)

```text
Ce qui vient de Scryfall et d'EDHREC : illustrations jouées, liens, saltiness, decks officiels, rulings.
```

**Utilisée par** : [[Projet/Code/vues.notes#card_note|vues.notes.card_note]]

### _carte_code_et_commentaires

```python
def _carte_code_et_commentaires(
    c: Carte, in_code: Sequence[tuple[str, int, str]] | None, commentaires: dict[str, list[str]] | None
) -> list[str]
```

Ligne : [src/vues/notes.py:572](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L572)

```text
Endroits du code qui citent la carte, et ses commentaires par deck.
```

**Utilisée par** : [[Projet/Code/vues.notes#card_note|vues.notes.card_note]]

### _carte_decks

```python
def _carte_decks(
    c: Carte,
    decks: Iterable[str],
    side_decks: Iterable[str],
    played: dict[str, tuple[str, str]],
    pindex: IndexImpressions,
) -> list[str]
```

Ligne : [src/vues/notes.py:593](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L593)

```text
Decks qui jouent la carte (sideboard à part), avec l'impression jouée.
```

**Utilisée par** : [[Projet/Code/vues.notes#card_note|vues.notes.card_note]]

### _names

```python
def _names(ns: Sequence[str], n: int = 8, *, lien_carte: Find | None) -> str
```

Ligne : [src/vues/notes.py:666](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L666)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/vues.notes#_plan_de_jeu|vues.notes._plan_de_jeu]], [[Projet/Code/vues.notes#_victoire|vues.notes._victoire]]

### _plan_de_jeu

```python
def _plan_de_jeu(arch: Sequence[Archetype], ccards: Sequence[Carte], lien_carte: Find | None) -> list[str]
```

Ligne : [src/vues/notes.py:671](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L671)

```text
Archétypes détectés et plan de jeu.
```

**Utilisée par** : [[Projet/Code/vues.notes#generate_plan|vues.notes.generate_plan]]

### _victoire

```python
def _victoire(
    ccards: Sequence[Carte], allc: Sequence[Jouee], arch: Sequence[Archetype], lien_carte: Find | None
) -> tuple[list[str], Finisseurs]
```

Ligne : [src/vues/notes.py:720](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L720)

```text
(lignes de la condition de victoire, finisseurs reconnus [(catégorie, noms)]).
```

**Utilisée par** : [[Projet/Code/vues.notes#generate_plan|vues.notes.generate_plan]]

### _type_de_jeu

```python
def _type_de_jeu(
    rolecount: dict[str, int], spells: Sequence[Jouee], nspell: int, comp: dict[str, int], total_gc: int
) -> list[str]
```

Ligne : [src/vues/notes.py:800](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L800)

```text
Style du deck : ramp, courbe, créatures, protection, Game Changers.
```

**Utilisée par** : [[Projet/Code/vues.notes#generate_plan|vues.notes.generate_plan]]

### _points_attention

```python
def _points_attention(keys: Sequence[str], rolecount: dict[str, int], allc: Sequence[Jouee]) -> list[str]
```

Ligne : [src/vues/notes.py:825](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L825)

```text
Faiblesses du plan : protection, pioche, interaction.
```

**Utilisée par** : [[Projet/Code/vues.notes#generate_plan|vues.notes.generate_plan]]

### _note_de_type

```python
def _note_de_type(
    proprietes: list[str], titre: str, quoi: str, cards: list[tuple[str, Iterable[str]]], *, with_cards: bool
) -> str
```

Ligne : [src/vues/notes.py:964](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/notes.py#L964)

```text
Texte d'une note Types/ ou Types-creatures/ : decks (nombre de cartes du type dans chacun) et cartes.
cards : [(nom, decks)].
```

**Utilisée par** : [[Projet/Code/vues.notes#type_notes|vues.notes.type_notes]], [[Projet/Code/vues.notes#creature_type_notes|vues.notes.creature_type_notes]]
