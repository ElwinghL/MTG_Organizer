---
tags: [code, module]
fichier: "src/controleurs/atelier.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.atelier

`src/controleurs/atelier.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Atelier : lit et écrit ce que montrent l'accueil et la fiche de deck (decklist/, originaux/, rapports/,
config/decks.json) ; la logique est dans atelier.py, l'affichage dans vues/atelier.py.
```

## Utilise

- [[Projet/Code/atelier|atelier]]
- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/controleurs.outils|controleurs.outils]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/equilibrage|equilibrage]]
- [[Projet/Code/fiche|fiche]]
- [[Projet/Code/generation|generation]]
- [[Projet/Code/manabase|manabase]]
- [[Projet/Code/mtgjson|mtgjson]]
- [[Projet/Code/regles_speciales|regles_speciales]]
- [[Projet/Code/vault_obsidian|vault_obsidian]]
- [[Projet/Code/vues.messages|vues.messages]]

## Utilisé par

- [[Projet/Code/controleurs.web|controleurs.web]]
- [[Projet/Code/lanceur|lanceur]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### index

```python
def index() -> tuple[dict[str, Carte], dict[str, str], Find]
```

Ligne : [src/controleurs/atelier.py:34](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/atelier.py#L34)

```text
(oracle, alias, find) de l'index partagé, sans ses messages (l'écran plein terminal les recouvrirait).
```

**Utilisée par** : [[Projet/Code/controleurs.web#main|controleurs.web.main]], [[Projet/Code/lanceur#atelier|lanceur.atelier]]

### load_card_data

```python
def load_card_data() -> DonneesCartes
```

Ligne : [src/controleurs/atelier.py:41](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/atelier.py#L41)

```text
atelier.aides_cartes de l'index partagé ; vides si pas de cache ou s'il est illisible.
```

**Utilisée par** : [[Projet/Code/lanceur#atelier|lanceur.atelier]]

### aides

```python
def aides(cartes: DonneesCartes) -> dict[str, Any]
```

Ligne : [src/controleurs/atelier.py:54](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/atelier.py#L54)

```text
Aides des champs de la fiche : {"commandants", "types", "mots", "options", "valeurs"} ; cartes :
atelier.aides_cartes (ou load_card_data).
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#generer|controleurs.atelier.generer]], [[Projet/Code/controleurs.web#main|controleurs.web.main]], [[Projet/Code/lanceur#atelier|lanceur.atelier]]

### migrer_si_absent

```python
def migrer_si_absent() -> bool
```

Ligne : [src/controleurs/atelier.py:70](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/atelier.py#L70)

```text
Premier lancement de l'atelier : config/decks.json absent, les fiches sont tirées de la mémoire de l'ancien
menu (entrée fiches), sinon cette mémoire serait perdue. Rend True si la migration a eu lieu.
```

**Utilisée par** : [[Projet/Code/controleurs.web#main|controleurs.web.main]], [[Projet/Code/lanceur#atelier|lanceur.atelier]]

### liste_decks

```python
def liste_decks() -> list[dict[str, Any]]
```

Ligne : [src/controleurs/atelier.py:84](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/atelier.py#L84)

```text
[{"nom", "en_cours"}] : decks de decklist/ et de originaux/ (même nom = même deck), triés ; en cours = pas
encore dans decklist/.
```

**Utilisée par** : [[Projet/Code/controleurs.web#decks|controleurs.web.decks]], [[Projet/Code/controleurs.web#deck_connu|controleurs.web.deck_connu]], [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]], [[Projet/Code/lanceur#atelier|lanceur.atelier]]

### chemin

```python
def chemin(nom: str, entree: str) -> Path
```

Ligne : [src/controleurs/atelier.py:92](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/atelier.py#L92)

```text
Liste lue par l'entrée : la liste d'origine pour la chaîne et la manabase, la liste finale sinon ; l'autre
dossier si le deck n'y est pas.
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#resume|controleurs.atelier.resume]], [[Projet/Code/controleurs.atelier#lignes_ajout|controleurs.atelier.lignes_ajout]], [[Projet/Code/controleurs.atelier#ajout|controleurs.atelier.ajout]], [[Projet/Code/controleurs.web#commande_action|controleurs.web.commande_action]], [[Projet/Code/lanceur#fiche_deck|lanceur.fiche_deck]]

### dernier_passage

```python
def dernier_passage(nom: str) -> tuple[str, str] | None
```

Ligne : [src/controleurs/atelier.py:111](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/atelier.py#L111)

```text
(date AAAA-MM-JJ, étape) du rapport JSON le plus récent du deck, ou None.
```

**Utilisée par** : [[Projet/Code/controleurs.web#decks|controleurs.web.decks]], [[Projet/Code/controleurs.web#page_fiche|controleurs.web.page_fiche]], [[Projet/Code/lanceur#infos_deck|lanceur.infos_deck]]

### resume

```python
def resume(nom: str, find: Find) -> dict[str, Any]
```

Ligne : [src/controleurs/atelier.py:121](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/atelier.py#L121)

```text
atelier.resume de la liste du deck (decklist/, sinon originaux/).
```

**Utilisée par** : [[Projet/Code/controleurs.web#page_fiche|controleurs.web.page_fiche]], [[Projet/Code/lanceur#infos_deck|lanceur.infos_deck]], [[Projet/Code/lanceur#fiche_deck|lanceur.fiche_deck]]

### fiche

```python
def fiche(nom: str, oracle: dict[str, Carte], find: Find) -> Fiche
```

Ligne : [src/controleurs/atelier.py:127](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/atelier.py#L127)

```text
Fiche du deck dans decks.json ; absente (deck arrivé après la migration) : commandant déduit comme le vault
(rapports/, config/commandants.json), sans but ni option, enregistrée au premier changement.
```

**Utilisée par** : [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]], [[Projet/Code/lanceur#infos_deck|lanceur.infos_deck]], [[Projet/Code/lanceur#fiche_deck|lanceur.fiche_deck]]

### enregistrer

```python
def enregistrer(nom: str, f: Fiche) -> None
```

Ligne : [src/controleurs/atelier.py:137](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/atelier.py#L137)

```text
Fiche du deck écrite dans decks.json, les autres fiches relues juste avant (rien d'écrasé).
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#creer|controleurs.atelier.creer]], [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]], [[Projet/Code/lanceur#fiche_deck|lanceur.fiche_deck]]

### creer

```python
def creer(nom: str, f: Fiche, lignes: Iterable[str] = ()) -> None
```

Ligne : [src/controleurs/atelier.py:144](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/atelier.py#L144)

```text
Nouveau deck : originaux/<nom>.txt (vide, la liste se construit dans l'atelier, ou les lignes générées) et
sa fiche dans decks.json.
```

**Utilisée par** : [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]], [[Projet/Code/lanceur#nouveau_deck|lanceur.nouveau_deck]]

### generer

```python
def generer(
    nom: str,
    f: Fiche,
    texte: str,
    essentielles: str,
    oracle: dict[str, Carte],
    alias: dict[str, str],
    find: Find,
    aides: dict[str, Any],
) -> tuple[Fiche, list[Carte]]
```

Ligne : [src/controleurs/atelier.py:154](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/atelier.py#L154)

```text
(fiche, cartes) d'un deck généré (generation.py) : buts tirés de texte, cartes essentielles (« A ; B »),
cœur par synergie et complément des sorts ; rien n'est écrit (le joueur valide d'abord). ValueError (raison)
pour une carte essentielle refusée. aides : controleurs.atelier.aides (types de créature, mots-clés).
```

**Utilisée par** : [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]], [[Projet/Code/lanceur#nouveau_deck|lanceur.nouveau_deck]]

### lignes_ajout

```python
def lignes_ajout(nom: str) -> list[str]
```

Ligne : [src/controleurs/atelier.py:185](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/atelier.py#L185)

```text
Lignes de la liste que l'ajout de cartes modifie : originaux/, sinon decklist/.
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#ajout|controleurs.atelier.ajout]], [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]]

### ajout

```python
def ajout(nom: str, f: Fiche, oracle: dict[str, Carte], find: Find) -> at.AjoutSession
```

Ligne : [src/controleurs/atelier.py:190](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/atelier.py#L190)

```text
atelier.AjoutSession du deck : liste lue dans originaux/ (sinon decklist/), toujours réécrite dans
originaux/<nom>.txt (le deck en construction ; decklist/ reste le résultat de la chaîne).
```

**Utilisée par** : [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]], [[Projet/Code/lanceur#fiche_deck|lanceur.fiche_deck]]

## Tests

- `tests/test_atelier.py`
- `tests/test_web.py`

## Fonctions internes

### _dossier

```python
def _dossier(nom: str) -> Path
```

Ligne : [src/controleurs/atelier.py:80](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/atelier.py#L80)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/controleurs.atelier#liste_decks|controleurs.atelier.liste_decks]], [[Projet/Code/controleurs.atelier#chemin|controleurs.atelier.chemin]], [[Projet/Code/controleurs.atelier#dernier_passage|controleurs.atelier.dernier_passage]], [[Projet/Code/controleurs.atelier#creer|controleurs.atelier.creer]], [[Projet/Code/controleurs.atelier#ajout|controleurs.atelier.ajout]]
