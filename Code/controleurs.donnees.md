---
tags: [code, module]
fichier: "src/controleurs/donnees.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.donnees

`src/controleurs/donnees.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Contrôleur des données : seul code qui télécharge ou lit les données externes (Scryfall, Wizards, MTGJSON), tient
leurs caches dans scryfall_data/, lit les cartes maison de custom/ et connaît les dossiers decklist/ et rapports/.
Les modèles reçoivent ce qu'il charge : scryfall_bulk convertit les impressions du bulk en index, mtgjson fusionne
le complément, cartes_custom lit le texte d'une carte maison.

Entrée « Données Scryfall » (main) :

    lanceur.py scryfall              # télécharge si le cache est absent
    lanceur.py scryfall --refresh    # met à jour seulement si Scryfall a du neuf
    lanceur.py scryfall --force      # retélécharge sans condition
    lanceur.py scryfall --info       # affiche l'emplacement et l'âge du cache
    lanceur.py scryfall --sans-index # télécharge sans préparer l'index partagé
    lanceur.py scryfall --diagnostic # vérifie que l'API Scryfall répond (code 1 sinon)

Sans --sans-index, l'entrée prépare AUSSI l'index partagé (lecture du fichier compressé, une seule fois) : les
autres outils n'ont plus à l'indexer.

Deux niveaux de cache évitent tout travail inutile :
  1. le fichier bulk lui-même : `--refresh` ne retélécharge QUE si Scryfall a
     publié une version plus récente (champ updated_at, mémorisé à côté) ;
     `--force` retélécharge sans condition ;
  2. l'INDEX PARTAGÉ (get_shared_index) : le bulk n'est parsé qu'une fois pour
     tous les outils ; tant qu'il n'a pas changé (ni le code qui le convertit), l'index est rechargé en
     une seconde. Chaque outil en tire ensuite sa propre vue en mémoire.

Depuis le 20 juillet 2026 Scryfall ne fournit plus que du JSONL compressé
(champ 'jsonl_download_uri'). Bibliothèque standard uniquement.
```

## Utilise

- [[Projet/Code/cartes_custom|cartes_custom]]
- [[Projet/Code/mtgjson|mtgjson]]
- [[Projet/Code/scryfall_bulk|scryfall_bulk]]
- [[Projet/Code/vues.messages|vues.messages]]

## Utilisé par

- [[Projet/Code/controleurs.apercu|controleurs.apercu]]
- [[Projet/Code/controleurs.atelier|controleurs.atelier]]
- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.doc|controleurs.doc]]
- [[Projet/Code/controleurs.entrees|controleurs.entrees]]
- [[Projet/Code/controleurs.outils|controleurs.outils]]
- [[Projet/Code/controleurs.relance|controleurs.relance]]
- [[Projet/Code/controleurs.tts|controleurs.tts]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### reports_dir

```python
def reports_dir() -> Path
```

Ligne : [src/controleurs/donnees.py:72](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L72)

```text
<racine>/rapports (créé au besoin).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#write_manabase|controleurs.deck.write_manabase]], [[Projet/Code/controleurs.deck#equilibrer|controleurs.deck.equilibrer]], [[Projet/Code/controleurs.deck#equilibrage|controleurs.deck.equilibrage]], [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]], [[Projet/Code/controleurs.deck#chaine|controleurs.deck.chaine]], [[Projet/Code/controleurs.relance#en_parallele|controleurs.relance.en_parallele]], [[Projet/Code/controleurs.relance#finir|controleurs.relance.finir]]

### decklist_dir

```python
def decklist_dir() -> Path
```

Ligne : [src/controleurs/donnees.py:79](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L79)

```text
<racine>/decklist (créé au besoin).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]], [[Projet/Code/controleurs.donnees#deck_files|controleurs.donnees.deck_files]]

### deck_files

```python
def deck_files() -> list[Path]
```

Ligne : [src/controleurs/donnees.py:86](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L86)

```text
Decklists de decklist/ (les rapports sont dans rapports/).
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#all_tokens|controleurs.apercu.all_tokens]], [[Projet/Code/controleurs.apercu#main|controleurs.apercu.main]], [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]], [[Projet/Code/controleurs.donnees#find_deck|controleurs.donnees.find_deck]], [[Projet/Code/controleurs.tts#main|controleurs.tts.main]]

### find_deck

```python
def find_deck(arg: str, files: Sequence[Path] | None = None) -> Path
```

Ligne : [src/controleurs/donnees.py:91](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L91)

```text
Deck d'après un chemin existant, sinon un nom exact puis un début de nom (sans casse) dans
decklist/. ValueError si aucun ou plusieurs.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#main|controleurs.apercu.main]], [[Projet/Code/controleurs.deck#equilibrage|controleurs.deck.equilibrage]], [[Projet/Code/controleurs.tts#main|controleurs.tts.main]]

### get_bulk_info

```python
def get_bulk_info() -> dict[str, Any]
```

Ligne : [src/controleurs/donnees.py:110](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L110)

```text
Renvoie {'url', 'size', 'updated_at'} du fichier 'default_cards'.
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#download_bulk_file|controleurs.donnees.download_bulk_file]]

### download_bulk_file

```python
def download_bulk_file(*, force_refresh: bool = False, force: bool = False) -> None
```

Ligne : [src/controleurs/donnees.py:137](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L137)

```text
Télécharge le bulk si absent.
- cache présent, sans option : réutilisé tel quel ;
- force_refresh : retélécharge seulement si Scryfall a une version plus récente ;
- force : retélécharge sans condition.
Construit ou met à jour aussi le complément MTGJSON (ensure_complement), selon les mêmes options.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#main|controleurs.apercu.main]], [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]], [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]], [[Projet/Code/controleurs.donnees#get_shared_index|controleurs.donnees.get_shared_index]], [[Projet/Code/controleurs.donnees#get_token_index|controleurs.donnees.get_token_index]], [[Projet/Code/controleurs.donnees#get_print_index|controleurs.donnees.get_print_index]], [[Projet/Code/controleurs.donnees#main|controleurs.donnees.main]], [[Projet/Code/controleurs.vault#_index_a_jour|controleurs.vault._index_a_jour]]

### art_search

```python
def art_search(word: str, *, refresh: bool = False) -> tuple[str, set[tuple[str, str]]]
```

Ligne : [src/controleurs/donnees.py:201](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L201)

```text
(date, {(set, numéro)}) des impressions dont l'illustration porte l'étiquette Scryfall art:<mot>
(Tagger : uniquement via l'API en ligne). Gardé dans illustrations.json : un mot déjà cherché ne
repart pas en ligne, sauf refresh.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]]

### scryfall_fuzzy_name

```python
def scryfall_fuzzy_name(card_name: str) -> str | None
```

Ligne : [src/controleurs/donnees.py:243](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L243)

```text
Dernier recours : demande à l'API Scryfall (1 requête, uniquement pour
les cartes introuvables) quel est le nom officiel le plus proche.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]]

### download_comp_rules

```python
def download_comp_rules() -> str | None
```

Ligne : [src/controleurs/donnees.py:262](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L262)

```text
Texte des Comprehensive Rules (fichier TXT de Wizards), en cache dans scryfall_data/.
Retéléchargé quand la page des règles publie un nouveau fichier (le nom porte la date).
Sans réseau : le cache, avec un avertissement ; sans cache non plus : None.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### download_rulings

```python
def download_rulings(*, force: bool = False) -> Rulings | None
```

Ligne : [src/controleurs/donnees.py:293](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L293)

```text
Télécharge le bulk « rulings » de Scryfall (UN seul fichier pour toutes les cartes)
et le met en cache. Retélécharge seulement si Scryfall a une version plus récente.
Renvoie {oracle_id: [{"date", "text"}]} ou None en cas d'échec.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_rulings_bulk|controleurs.vault._rulings_bulk]]

### lire_historique

```python
def lire_historique(chemin: str | Path) -> list[dict[str, Any]]
```

Ligne : [src/controleurs/donnees.py:372](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L372)

```text
Lancements historisés d'un fichier .historique.jsonl (un objet JSON par ligne), lus par la chaîne et le vault.
Fichier absent : historique vide. Ligne illisible : arrêt avec fichier et numéro, sinon on reprendrait sans
bruit des options plus anciennes.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#load_history|controleurs.deck.load_history]], [[Projet/Code/controleurs.vault#load_history|controleurs.vault.load_history]]

### ecrire_texte

```python
def ecrire_texte(chemin: str | Path, text: str) -> None
```

Ligne : [src/controleurs/donnees.py:400](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L400)

```text
Écrit text (UTF-8) dans path sans jamais laisser un fichier vide ou coupé (Ctrl+C, plantage, disque plein) :
fichier temporaire dans le même dossier, écrit jusqu'au disque, puis os.replace, qui remplace d'un coup.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#rewrite_line|controleurs.apercu.rewrite_line]], [[Projet/Code/controleurs.atelier#creer|controleurs.atelier.creer]], [[Projet/Code/controleurs.atelier#ajout|controleurs.atelier.ajout]], [[Projet/Code/controleurs.config#_write|controleurs.config._write]], [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]], [[Projet/Code/controleurs.donnees#download_rulings|controleurs.donnees.download_rulings]], [[Projet/Code/controleurs.vault#moxfield_links|controleurs.vault.moxfield_links]], [[Projet/Code/controleurs.vault#_update_obsidian_json|controleurs.vault._update_obsidian_json]], [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### load_index

```python
def load_index(name: str, signature: str, *, lecture_seule: bool = False) -> object
```

Ligne : [src/controleurs/donnees.py:426](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L426)

```text
Renvoie l'index mis en cache, ou None s'il est absent / périmé (bulk modifié, ou code/réglages différents).
Illisible (fichier coupé, abîmé) : message puis None, l'appelant le reconstruit ; en lecture seule, RuntimeError
(un test sur l'index réel doit échouer, pas être ignoré comme si l'index manquait).
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#get_shared_index|controleurs.donnees.get_shared_index]], [[Projet/Code/controleurs.donnees#get_token_index|controleurs.donnees.get_token_index]], [[Projet/Code/controleurs.donnees#get_print_index|controleurs.donnees.get_print_index]], [[Projet/Code/controleurs.outils#known_set_codes|controleurs.outils.known_set_codes]]

### save_index

```python
def save_index(name: str, signature: str, data: object) -> None
```

Ligne : [src/controleurs/donnees.py:447](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L447)

```text
Met l'index name en cache (pickle), avec l'empreinte du bulk et sa signature ; un échec n'est qu'un avertissement.
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#get_shared_index|controleurs.donnees.get_shared_index]], [[Projet/Code/controleurs.donnees#get_token_index|controleurs.donnees.get_token_index]], [[Projet/Code/controleurs.donnees#get_print_index|controleurs.donnees.get_print_index]]

### bulk_cards

```python
def bulk_cards(path: Path | None = None) -> Iterator[sb.Carte]
```

Ligne : [src/controleurs/donnees.py:461](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L461)

```text
Impressions du bulk (dict Scryfall), une par ligne du fichier JSONL gzippé (ou d'un tableau JSON écrit
une impression par ligne) ; les lignes illisibles sont sautées.
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#_shared_raw|controleurs.donnees._shared_raw]], [[Projet/Code/controleurs.donnees#get_token_index|controleurs.donnees.get_token_index]], [[Projet/Code/controleurs.donnees#get_print_index|controleurs.donnees.get_print_index]]

### load_custom_cards

```python
def load_custom_cards(dossier: str | Path | None = None) -> tuple[dict[str, sb.Carte], list[str]]
```

Ligne : [src/controleurs/donnees.py:492](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L492)

```text
({clé: info}, [erreurs]) des cartes maison : tous les .txt du dossier (hors _*.txt), relus à chaque
lancement (l'index Scryfall n'a pas à être reconstruit quand on les modifie).
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#get_shared_index|controleurs.donnees.get_shared_index]], [[Projet/Code/controleurs.outils#cartes_custom|controleurs.outils.cartes_custom]]

### shared_signature

```python
def shared_signature() -> str
```

Ligne : [src/controleurs/donnees.py:511](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L511)

```text
Signature de l'index partagé : le code qui le construit (un changement de ce code le rend périmé).
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#get_shared_index|controleurs.donnees.get_shared_index]], [[Projet/Code/controleurs.outils#known_set_codes|controleurs.outils.known_set_codes]]

### get_shared_index

```python
@overload
def get_shared_index(*, force: bool=False, lecture_seule: Literal[False]=False) -> Index
```

Ligne : [src/controleurs/donnees.py:535](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L535)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/controleurs.apercu#main|controleurs.apercu.main]], [[Projet/Code/controleurs.atelier#index|controleurs.atelier.index]], [[Projet/Code/controleurs.atelier#load_card_data|controleurs.atelier.load_card_data]], [[Projet/Code/controleurs.deck#commandants_de_la_chaine|controleurs.deck.commandants_de_la_chaine]], [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]], [[Projet/Code/controleurs.deck#equilibrage|controleurs.deck.equilibrage]], [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]], [[Projet/Code/controleurs.deck#chaine|controleurs.deck.chaine]], [[Projet/Code/controleurs.donnees#main|controleurs.donnees.main]], [[Projet/Code/controleurs.outils#fiches|controleurs.outils.fiches]], [[Projet/Code/controleurs.relance#en_parallele|controleurs.relance.en_parallele]], [[Projet/Code/controleurs.tts#steps|controleurs.tts.steps]], [[Projet/Code/controleurs.vault#_index_a_jour|controleurs.vault._index_a_jour]]

### get_shared_index

```python
@overload
def get_shared_index(*, force: bool=False, lecture_seule: bool) -> Index | None
```

Ligne : [src/controleurs/donnees.py:537](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L537)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/controleurs.apercu#main|controleurs.apercu.main]], [[Projet/Code/controleurs.atelier#index|controleurs.atelier.index]], [[Projet/Code/controleurs.atelier#load_card_data|controleurs.atelier.load_card_data]], [[Projet/Code/controleurs.deck#commandants_de_la_chaine|controleurs.deck.commandants_de_la_chaine]], [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]], [[Projet/Code/controleurs.deck#equilibrage|controleurs.deck.equilibrage]], [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]], [[Projet/Code/controleurs.deck#chaine|controleurs.deck.chaine]], [[Projet/Code/controleurs.donnees#main|controleurs.donnees.main]], [[Projet/Code/controleurs.outils#fiches|controleurs.outils.fiches]], [[Projet/Code/controleurs.relance#en_parallele|controleurs.relance.en_parallele]], [[Projet/Code/controleurs.tts#steps|controleurs.tts.steps]], [[Projet/Code/controleurs.vault#_index_a_jour|controleurs.vault._index_a_jour]]

### get_shared_index

```python
def get_shared_index(*, force: bool = False, lecture_seule: bool = False) -> Index | None
```

Ligne : [src/controleurs/donnees.py:538](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L538)

```text
Renvoie (oracle, alias) + complément MTGJSON + cartes personnalisées. Reconstruit seulement si le bulk a
changé (ou si force=True). Télécharge le bulk s'il est absent.
lecture_seule : None plutôt que télécharger ou reconstruire (les tests sur l'index réel ne doivent jamais
écrire dans scryfall_data/).
Gardé en mémoire pour les appels suivants du processus ; chacun reçoit des copies des deux dicts, qu'il peut
modifier sans toucher à celui des autres.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#main|controleurs.apercu.main]], [[Projet/Code/controleurs.atelier#index|controleurs.atelier.index]], [[Projet/Code/controleurs.atelier#load_card_data|controleurs.atelier.load_card_data]], [[Projet/Code/controleurs.deck#commandants_de_la_chaine|controleurs.deck.commandants_de_la_chaine]], [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]], [[Projet/Code/controleurs.deck#equilibrage|controleurs.deck.equilibrage]], [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]], [[Projet/Code/controleurs.deck#chaine|controleurs.deck.chaine]], [[Projet/Code/controleurs.donnees#main|controleurs.donnees.main]], [[Projet/Code/controleurs.outils#fiches|controleurs.outils.fiches]], [[Projet/Code/controleurs.relance#en_parallele|controleurs.relance.en_parallele]], [[Projet/Code/controleurs.tts#steps|controleurs.tts.steps]], [[Projet/Code/controleurs.vault#_index_a_jour|controleurs.vault._index_a_jour]]

### get_token_index

```python
def get_token_index() -> Jetons
```

Ligne : [src/controleurs/donnees.py:589](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L589)

```text
(links, prints) des jetons, voir scryfall_bulk.build_tokens. Reconstruit seulement si le bulk a changé.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#main|controleurs.apercu.main]], [[Projet/Code/controleurs.tts#steps|controleurs.tts.steps]], [[Projet/Code/controleurs.vault#_index_a_jour|controleurs.vault._index_a_jour]]

### get_print_index

```python
def get_print_index() -> dict[tuple[str, str], tuple[Any, ...]]
```

Ligne : [src/controleurs/donnees.py:602](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L602)

```text
Index de scryfall_bulk.build_prints. Reconstruit seulement si le bulk a changé.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#main|controleurs.apercu.main]], [[Projet/Code/controleurs.vault#_notes_cartes|controleurs.vault._notes_cartes]]

### load_complement

```python
def load_complement() -> dict[str, Any] | None
```

Ligne : [src/controleurs/donnees.py:638](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L638)

```text
Le complément {"version", "cartes"}, ou None s'il n'a jamais été construit.
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#get_shared_index|controleurs.donnees.get_shared_index]], [[Projet/Code/controleurs.donnees#ensure_complement|controleurs.donnees.ensure_complement]]

### ensure_complement

```python
def ensure_complement(*, refresh: bool = False, force: bool = False) -> None
```

Ligne : [src/controleurs/donnees.py:649](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L649)

```text
Construit le complément s'il est absent ; avec refresh, le reconstruit si MTGJSON a une nouvelle version ;
avec force, sans condition. AtomicCards (26 Mo compressé) n'est gardé que le temps de la construction.
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#download_bulk_file|controleurs.donnees.download_bulk_file]]

### diagnostic

```python
def diagnostic() -> bool
```

Ligne : [src/controleurs/donnees.py:677](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L677)

```text
Vérifie, sans rien télécharger, que tout ce que le projet utilise chez Scryfall répond.
Renvoie True si tout est OK.
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#main|controleurs.donnees.main]]

### scryfall_parser

```python
def scryfall_parser() -> argparse.ArgumentParser
```

Ligne : [src/controleurs/donnees.py:758](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L758)

```text
Options de l'entrée « scryfall » (leur aide est aussi celle du menu du lanceur).
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#main|controleurs.donnees.main]], [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module)

### main

```python
def main(argv: list[str] | None) -> None
```

Ligne : [src/controleurs/donnees.py:780](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L780)

```text
Entrée « Données Scryfall » du lanceur : téléchargement (--refresh, --force), --info, --diagnostic.
```

**Utilisée par** : [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module)

## Tests

- `tests/test_apercu.py`
- `tests/test_atelier.py`
- `tests/test_cartes_custom.py`
- `tests/test_chaine.py`
- `tests/test_donnees.py`
- `tests/test_equilibrage.py`
- `tests/test_fiche.py`
- `tests/test_illustration.py`
- `tests/test_impressions.py`
- `tests/test_mtgjson.py`
- `tests/test_relance.py`
- `tests/test_tts.py`
- `tests/test_vault.py`
- `tests/test_vault_reset.py`
- `tests/test_web.py`

## Fonctions internes

### _read_meta

```python
def _read_meta() -> dict[str, Any]
```

Ligne : [src/controleurs/donnees.py:130](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L130)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/controleurs.donnees#download_bulk_file|controleurs.donnees.download_bulk_file]], [[Projet/Code/controleurs.donnees#diagnostic|controleurs.donnees.diagnostic]], [[Projet/Code/controleurs.donnees#main|controleurs.donnees.main]]

### _bulk_fingerprint

```python
def _bulk_fingerprint() -> tuple[int, int]
```

Ligne : [src/controleurs/donnees.py:417](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L417)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/controleurs.donnees#load_index|controleurs.donnees.load_index]], [[Projet/Code/controleurs.donnees#save_index|controleurs.donnees.save_index]], [[Projet/Code/controleurs.donnees#_index_key|controleurs.donnees._index_key]]

### _index_path

```python
def _index_path(name: str) -> Path
```

Ligne : [src/controleurs/donnees.py:422](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L422)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/controleurs.donnees#load_index|controleurs.donnees.load_index]], [[Projet/Code/controleurs.donnees#save_index|controleurs.donnees.save_index]]

### _shared_raw

```python
def _shared_raw() -> Index
```

Ligne : [src/controleurs/donnees.py:480](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L480)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/controleurs.donnees#get_shared_index|controleurs.donnees.get_shared_index]]

### _index_key

```python
def _index_key(sig: str) -> tuple[object, ...]
```

Ligne : [src/controleurs/donnees.py:522](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L522)

```text
Tout ce dont dépend l'index rendu : bulk, code, complément MTGJSON et fichiers de custom/.
```

**Utilisée par** : [[Projet/Code/controleurs.donnees#get_shared_index|controleurs.donnees.get_shared_index]]

### _mtgjson_get

```python
def _mtgjson_get(path: str) -> bytes
```

Ligne : [src/controleurs/donnees.py:625](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L625)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/controleurs.donnees#_mtgjson_get_json|controleurs.donnees._mtgjson_get_json]]

### _mtgjson_get_json

```python
def _mtgjson_get_json(path: str) -> dict[str, Any]
```

Ligne : [src/controleurs/donnees.py:633](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/donnees.py#L633)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/controleurs.donnees#ensure_complement|controleurs.donnees.ensure_complement]]
