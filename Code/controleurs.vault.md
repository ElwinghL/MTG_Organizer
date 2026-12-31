---
tags: [code, module]
fichier: "src/controleurs/vault.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.vault

`src/controleurs/vault.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Vault Obsidian (entrée « vault », usage : docstring de vault_obsidian.py) : lit les decklists, l'historique des
lancements, les rapports, la config et le source, récupère les rulings, et écrit les notes que vault_obsidian rend.
```

## Utilise

- [[Projet/Code/commentaires|commentaires]]
- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/doc_code|doc_code]]
- [[Projet/Code/doc_projet|doc_projet]]
- [[Projet/Code/erreurs|erreurs]]
- [[Projet/Code/esthetique|esthetique]]
- [[Projet/Code/vault_obsidian|vault_obsidian]]
- [[Projet/Code/vues.doc_code|vues.doc_code]]
- [[Projet/Code/vues.messages|vues.messages]]
- [[Projet/Code/vues.notes|vues.notes]]

## Utilisé par

- [[Projet/Code/controleurs.apercu|controleurs.apercu]]
- [[Projet/Code/controleurs.atelier|controleurs.atelier]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.doc|controleurs.doc]]
- [[Projet/Code/controleurs.entrees|controleurs.entrees]]
- [[Projet/Code/controleurs.outils|controleurs.outils]]
- [[Projet/Code/controleurs.relance|controleurs.relance]]
- [[Projet/Code/controleurs.tts|controleurs.tts]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### parse_deck

```python
def parse_deck(path: Chemin, *, side: bool = False) -> list[Ligne]
```

Ligne : [src/controleurs/vault.py:55](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L55)

```text
Cartes du deck (q, nom, set, num), ou avec side=True celles après SIDEBOARD: / MAYBEBOARD: (hors du deck).
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#all_tokens|controleurs.apercu.all_tokens]], [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]], [[Projet/Code/controleurs.tts#steps|controleurs.tts.steps]], [[Projet/Code/controleurs.vault#deck_prints|controleurs.vault.deck_prints]], [[Projet/Code/controleurs.vault#deck_membership|controleurs.vault.deck_membership]], [[Projet/Code/controleurs.vault#_decks_a_traiter|controleurs.vault._decks_a_traiter]], [[Projet/Code/controleurs.vault#_index_a_jour|controleurs.vault._index_a_jour]], [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]], [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### moxfield_links

```python
def moxfield_links(config_dir: Chemin, set_stem: str | None = None, set_url: str | None = None) -> dict[str, str]
```

Ligne : [src/controleurs/vault.py:60](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L60)

```text
Liens decklist -> Moxfield (config/moxfield.json, {nom du deck: URL}, écrit par l'écriture sûre : jamais coupé).
Avec set_stem/set_url : valide l'URL, l'enregistre et renvoie la table à jour.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_decks_a_traiter|controleurs.vault._decks_a_traiter]], [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### deck_commander

```python
def deck_commander(
    stem: str, explicit: str | None, cmd_mana: dict[str, Any] | None, oracle: dict[str, Carte], find: Find
) -> tuple[list[str], list[Carte]]
```

Ligne : [src/controleurs/vault.py:74](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L74)

```text
([noms], [cartes]) des commandants (un, ou deux partenaires « A ; B ») : donnés, sinon la fiche du deck
(config/decks.json), sinon --commander du dernier lancement de manabase (historique), sinon
rapports/<deck>.manabase.json, sinon config/commandants.json.
Un nom partiel est complété (« Arzakon ») ; [cartes] ne garde que les commandants trouvés.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#all_tokens|controleurs.apercu.all_tokens]], [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]], [[Projet/Code/controleurs.atelier#fiche|controleurs.atelier.fiche]], [[Projet/Code/controleurs.outils#fiches|controleurs.outils.fiches]], [[Projet/Code/controleurs.tts#steps|controleurs.tts.steps]], [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]]

### last_manabase_cmd

```python
def last_manabase_cmd(deck_file: Chemin, vault_dir: Chemin | None = None) -> dict[str, Any] | None
```

Ligne : [src/controleurs/vault.py:110](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L110)

```text
Dernier lancement de la chaîne ou de la manabase sur ce deck (historique du lanceur), ou None.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#all_tokens|controleurs.apercu.all_tokens]], [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]], [[Projet/Code/controleurs.tts#steps|controleurs.tts.steps]], [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]]

### tts_urls

```python
def tts_urls(identity: str | None, stem: str | None, config_dir: Chemin) -> dict[str, str]
```

Ligne : [src/controleurs/vault.py:122](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L122)

```text
{"dos": URL, "playmat": URL} de config/tts.json : entrée du deck, sinon de son identité
(lettres WUBRG, "C" pour incolore, None si commandant inconnu).
```

**Utilisée par** : [[Projet/Code/controleurs.tts#steps|controleurs.tts.steps]], [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]]

### load_history

```python
def load_history(deck_file: Chemin, vault_dir: Chemin | None = None) -> list[dict[str, Any]]
```

Ligne : [src/controleurs/vault.py:138](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L138)

```text
Lancements du lanceur concernant ce deck (vault/.historique.jsonl, et celui du vault demandé).
```

**Utilisée par** : [[Projet/Code/controleurs.vault#last_manabase_cmd|controleurs.vault.last_manabase_cmd]], [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]]

### load_report_json

```python
def load_report_json(path: Chemin, version: int, relance: str) -> dict[str, Any]
```

Ligne : [src/controleurs/vault.py:150](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L150)

```text
Données d'un rapports/<deck>.*.json ; une version inconnue arrête le script (format changé :
le vault doit être mis à jour, pas deviner).
```

**Utilisée par** : [[Projet/Code/controleurs.vault#load_manabase_json|controleurs.vault.load_manabase_json]], [[Projet/Code/controleurs.vault#_note_rapport|controleurs.vault._note_rapport]]

### load_manabase_json

```python
def load_manabase_json(path: Chemin) -> dict[str, Any]
```

Ligne : [src/controleurs/vault.py:162](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L162)

```text
Données de rapports/<deck>.manabase.json (voir load_report_json).
```

**Utilisée par** : [[Projet/Code/controleurs.vault#deck_commander|controleurs.vault.deck_commander]], [[Projet/Code/controleurs.vault#_note_rapport|controleurs.vault._note_rapport]]

### read_presentation

```python
def read_presentation(stem: str, cfg_dir: Chemin) -> str | None
```

Ligne : [src/controleurs/vault.py:167](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L167)

```text
Texte de config/presentations/<deck>.md (notes personnelles de la présentation), ou None.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]]

### deck_prints

```python
def deck_prints(deck_files: Iterable[Chemin], find: Find) -> dict[str, dict[str, tuple[str, str]]]
```

Ligne : [src/controleurs/vault.py:176](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L176)

```text
{nom Scryfall: {deck: (set, numéro)}} : impression jouée par chaque deck, sideboard compris.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_notes_cartes|controleurs.vault._notes_cartes]]

### deck_membership

```python
def deck_membership(
    deck_files: Iterable[Chemin], find: Find, all_kw: Iterable[str]
) -> tuple[Appartenance, Appartenance, Appartenance, Appartenance]
```

Ligne : [src/controleurs/vault.py:188](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L188)

```text
Appartenance calculée sur TOUTES les decklists (pas seulement celles du lancement) :
{carte: decks}, {mot-clé: cartes}, {mot-clé: decks}, {carte: decks où elle n'est qu'au
sideboard}. Clés = noms Scryfall des cartes ; le sideboard ne compte pas pour les mots-clés.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### fetch_rulings

```python
def fetch_rulings(card: Carte, cache: dict[str, Rulings], bulk: Mapping[str, Rulings]) -> Rulings | None
```

Ligne : [src/controleurs/vault.py:233](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L233)

```text
Rulings d'une carte : bulk Scryfall d'abord (instantané), sinon API carte par carte
(cache disque, cadence limitée, reprise sur erreur 429). None = échec (on réessaiera).
bulk : {oracle_id: [rulings]} du fichier bulk, vide s'il manque.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_rulings_bulk|controleurs.vault._rulings_bulk]], [[Projet/Code/controleurs.vault#_notes_cartes|controleurs.vault._notes_cartes]]

### code_files

```python
def code_files() -> list[Path]
```

Ligne : [src/controleurs/vault.py:293](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L293)

```text
Modules documentés dans Code/ (et lus pour les liens vers les cartes) : tout src/, sous-dossiers compris
(contrôleurs, vues), et lanceur.py.
```

**Utilisée par** : [[Projet/Code/controleurs.doc#main|controleurs.doc.main]], [[Projet/Code/controleurs.vault#_notes_cartes|controleurs.vault._notes_cartes]]

### module_name

```python
def module_name(chemin: Chemin) -> str
```

Ligne : [src/controleurs/vault.py:299](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L299)

```text
Nom de la note Code/ d'un fichier : chemin relatif à src/ avec des points (controleurs.vault), pour que
controleurs/vault.py et vault_obsidian.py ne se chevauchent pas ; les modules de src/ gardent leur nom.
```

**Utilisée par** : [[Projet/Code/controleurs.doc#main|controleurs.doc.main]], [[Projet/Code/controleurs.vault#card_refs|controleurs.vault.card_refs]], [[Projet/Code/controleurs.vault#code_notes|controleurs.vault.code_notes]]

### card_refs

```python
def card_refs(paths: Iterable[Path]) -> dict[str, list[tuple[int, str, str]]]
```

Ligne : [src/controleurs/vault.py:308](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L308)

```text
{module: [(ligne, note de carte, raison)]} lus dans les commentaires « # [[Cartes/<note>]] : raison » :
chaque exception du code pour une carte est reliée à sa note, et la note à l'exception.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#code_notes|controleurs.vault.code_notes]], [[Projet/Code/controleurs.vault#_notes_cartes|controleurs.vault._notes_cartes]]

### code_notes

```python
def code_notes(
    paths: Sequence[Path],
    tests: Iterable[Path] = (),
    tete: Iterable[str] = (),
    *,
    depot: str | None = None,
    commit: str | None = None,
) -> dict[str, str]
```

Ligne : [src/controleurs/vault.py:322](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L322)

```text
{module: note Projet/Code/<module>.md}, plus « Index du code », lues dans le source (doc_code) et écrites par
vues/doc_code : une section par fonction, classe et méthode, modules importés et importateurs, tests qui
importent le module, cartes citées. tete : lignes sous les propriétés de chaque note (avertissement daté de la
CI) ; depot et commit : liens vers les lignes du source (entrée doc lancée par la CI), sinon ligne en texte.
```

**Utilisée par** : [[Projet/Code/controleurs.doc#main|controleurs.doc.main]]

### recopie_doc

```python
def recopie_doc(vault: Path) -> None
```

Ligne : [src/controleurs/vault.py:359](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L359)

```text
Remplace <vault>/Projet/ par la branche doc que la CI publie après chaque push dans main (README, notes du
code, couverture, qualité), sans son dossier html/. Sans réseau, ou avant la première publication, la recopie est sautée avec un
message et la doc déjà présente reste.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### write_keyword_notes

```python
def write_keyword_notes(
    vault: Path,
    kw_cards: Mapping[str, Collection[str]],
    kw_decks: Mapping[str, Iterable[str]],
    *,
    with_cards: bool,
    cr: str | None = None,
) -> None
```

Ligne : [src/controleurs/vault.py:396](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L396)

```text
Écrit les notes Mots-cles/ (cr : texte des Comprehensive Rules, pour la règle de chaque mot-clé).
```

**Utilisée par** : [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### write_type_notes

```python
def write_type_notes(vault: Path, card_decks: Mapping[str, Iterable[str]], find: Find, *, with_cards: bool) -> None
```

Ligne : [src/controleurs/vault.py:410](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L410)

```text
Écrit les notes Types/ (types de carte).
```

**Utilisée par** : [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### write_creature_type_notes

```python
def write_creature_type_notes(
    vault: Path, card_decks: Mapping[str, Iterable[str]], find: Find, *, with_cards: bool
) -> None
```

Ligne : [src/controleurs/vault.py:417](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L417)

```text
Écrit les notes Types-creatures/.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### write_graph_colors

```python
def write_graph_colors(vault: Path) -> None
```

Ligne : [src/controleurs/vault.py:437](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L437)

```text
Règle les groupes de couleur du graphe Obsidian (voir vault_obsidian.graph_colors).
```

**Utilisée par** : [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### write_graph_startup

```python
def write_graph_startup(vault: Path) -> None
```

Ligne : [src/controleurs/vault.py:442](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L442)

```text
Fait ouvrir le vault sur la vue graphique (voir vault_obsidian.graph_startup).
```

**Utilisée par** : [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### parser

```python
def parser() -> argparse.ArgumentParser
```

Ligne : [src/controleurs/vault.py:449](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L449)

```text
Options de l'entrée « vault » (leur aide est aussi celle du menu du lanceur).
```

**Utilisée par** : [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module), [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### main

```python
def main(argv: list[str] | None = None) -> None
```

Ligne : [src/controleurs/vault.py:779](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L779)

```text
Entrée vault : écrit dans --vault les notes des decks, des cartes et de leurs mots-clés et types.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]], [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module), [[Projet/Code/controleurs.relance#finir|controleurs.relance.finir]]

## Tests

- `tests/test_apercu.py`
- `tests/test_atelier.py`
- `tests/test_doc_projet.py`
- `tests/test_fiche.py`
- `tests/test_isolation.py`
- `tests/test_lecture_decklist.py`
- `tests/test_relance.py`
- `tests/test_tts.py`
- `tests/test_vault.py`
- `tests/test_vault_reset.py`
- `tests/test_web.py`

## Fonctions internes

### _api_wait

```python
def _api_wait() -> None
```

Ligne : [src/controleurs/vault.py:224](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L224)

```text
Cadence globale (tous fils confondus) : une requête toutes les 0,15 s au plus.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#fetch_rulings|controleurs.vault.fetch_rulings]]

### _write_notes

```python
def _write_notes(d: Path, notes: dict[str, str]) -> None
```

Ligne : [src/controleurs/vault.py:390](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L390)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/controleurs.vault#write_keyword_notes|controleurs.vault.write_keyword_notes]], [[Projet/Code/controleurs.vault#write_type_notes|controleurs.vault.write_type_notes]], [[Projet/Code/controleurs.vault#write_creature_type_notes|controleurs.vault.write_creature_type_notes]]

### _update_obsidian_json

```python
def _update_obsidian_json(path: Path, change: Callable[[dict[str, Any]], dict[str, Any]], what: str) -> None
```

Ligne : [src/controleurs/vault.py:426](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L426)

```text
Relit un réglage Obsidian (.obsidian/*.json), le modifie (change : dict -> dict) et le réécrit ; illisible :
message, fichier laissé tel quel (réglage de l'utilisateur).
```

**Utilisée par** : [[Projet/Code/controleurs.vault#write_graph_colors|controleurs.vault.write_graph_colors]], [[Projet/Code/controleurs.vault#write_graph_startup|controleurs.vault.write_graph_startup]]

### _Lancement

```python
class _Lancement(NamedTuple)
```

Ligne : [src/controleurs/vault.py:492](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L492)

```text
Ce que chaque note de deck et de carte d'un lancement du vault partage.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]], [[Projet/Code/controleurs.vault#_rulings_bulk|controleurs.vault._rulings_bulk]], [[Projet/Code/controleurs.vault#_notes_cartes|controleurs.vault._notes_cartes]], [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### _reset_prevu

```python
def _reset_prevu(args: argparse.Namespace) -> list[Path]
```

Ligne : [src/controleurs/vault.py:510](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L510)

```text
--reset : annonce ce qui sera supprimé et demande confirmation (arrêt si refus). Renvoie les chemins à
supprimer ; ils ne le sont qu'une fois decks et index chargés.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### _expand

```python
def _expand(items: Iterable[str]) -> list[str]
```

Ligne : [src/controleurs/vault.py:546](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L546)

```text
Fichier, dossier (tous ses .txt) ou motif (decklist/*.txt), sans doublon.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_decks_a_traiter|controleurs.vault._decks_a_traiter]]

### _decks_a_traiter

```python
def _decks_a_traiter(args: argparse.Namespace, ap: argparse.ArgumentParser) -> None
```

Ligne : [src/controleurs/vault.py:560](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L560)

```text
Decks donnés et --scan ; on ne garde que les vraies decklists (au moins 3 lignes « quantité nom »).
```

**Utilisée par** : [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### _index_a_jour

```python
def _index_a_jour(decks: Sequence[str]) -> tuple[dict[str, Carte], Find, Jetons]
```

Ligne : [src/controleurs/vault.py:588](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L588)

```text
(oracle, find, jetons) ; un index ancien est reconstruit, et des cartes introuvables font chercher une
version plus récente du bulk Scryfall (nouveau set) avant de relancer la détection.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### _find_rep

```python
def _find_rep(stem: str, *suffixes: str) -> Path | None
```

Ligne : [src/controleurs/vault.py:623](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L623)

```text
Premier rapport du deck trouvé, dans l'ordre des suffixes, dans rapports/ du dépôt puis du dossier courant.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_note_rapport|controleurs.vault._note_rapport]]

### _note_rapport

```python
def _note_rapport(vault: Path, stem: str) -> str | None
```

Ligne : [src/controleurs/vault.py:633](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L633)

```text
Note Decks/Rapports/<deck> - rapport.md, s'il y a un rapport ; renvoie son nom, ou None.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]]

### _note_deck

```python
def _note_deck(lc: _Lancement, deck_file: str) -> None
```

Ligne : [src/controleurs/vault.py:656](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L656)

```text
Écrit la note Decks/<deck>.md (et celle de son rapport) ; note dans lc.used et lc.commanders les cartes
du deck, pour les notes de carte.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### _rulings_bulk

```python
def _rulings_bulk(lc: _Lancement, rcache: dict[str, Rulings]) -> dict[str, Rulings]
```

Ligne : [src/controleurs/vault.py:722](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L722)

```text
Rulings du fichier bulk ({oracle_id: [rulings]}) ; sans lui, repli : API carte par carte en parallèle
(3 fils, cadence limitée) pour remplir rcache.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_notes_cartes|controleurs.vault._notes_cartes]]

### _notes_cartes

```python
def _notes_cartes(
    lc: _Lancement, every_deck: list[str], card_decks: Appartenance, card_side: Appartenance, rcache: dict[str, Rulings]
) -> None
```

Ligne : [src/controleurs/vault.py:737](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/vault.py#L737)

```text
Notes Cartes/<carte>.md : cartes des decks, commandants hors decklist et cartes citées dans le code.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]
