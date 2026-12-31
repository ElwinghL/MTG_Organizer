---
tags: [code, module]
fichier: "src/controleurs/deck.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.deck

`src/controleurs/deck.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Contrôleur de deck : seul à enchaîner les étapes d'un deck, dans ce processus (plus de script lancé à part).

  manabase (terrains) -> équilibrage -> si l'équilibrage a changé ce que la manabase lit de la courbe (terrains
  conseillés, ou ±1 source visée d'une couleur), manabase refaite sur la liste équilibrée (ou si elle a plus de
  cartes que la taille visée, même après Échap) -> homogénéisation des impressions -> vault Obsidian -> decklist
  finale copiée dans le presse-papier.

Les modèles décrivent leurs options (manabase.parser(), equilibrage.parser()) et calculent ; les écrans passent par
controleurs/ecrans.py. Entrées : chaine, manabase, equilibrage, homogeneisation (lanceur.py, controleurs/entrees.py).

Options de la chaîne (toute option inconnue ici est passée à la manabase : --gate, --sans-degats, --biland...) :
    --interactif        écrans à cocher : terrains (à chaque passage de la manabase), puis équilibrage
                        (ajouté par le lanceur) ; sans lui, terrains appliqués d'office et rapport
                        d'équilibrage seulement
    --sans-equilibrage  saute l'équilibrage
    --no-homogeneise    s'arrête après la manabase et l'équilibrage (ni impressions, ni vault, ni copie)
    --no-vault          ne met pas à jour le vault Obsidian
    --no-clipboard      pas de copie dans le presse-papier
Options partagées avec la manabase (aussi lues par l'équilibrage) :
    --commander NOM, --taille N, --tribal TYPE, --mot-cle MOT, --style landfall / lifeloss / lifegain
Équilibrage seulement :
    --type "T1>T2"      types de carte préférés dans les ajouts (creature, instant, sorcery, artifact,
                        enchantment, planeswalker, battle), le premier d'abord ; un type absent n'est proposé
                        que si son rang EDHREC est 4 fois meilleur ; répétable (ancien nom : --favoriser-type) ;
                        ne vaut pas --mot-cle : sans effet sur les terrains ni sur le thème
    --cout-min N / --cout-max N  valeur de mana min / max des ajouts proposés (tous, ramp compris)
    --bracket N         bracket du deck (1 à 5) : fourchettes des fonctions plus larges en 4 et 5
    --style NOM         style de jeu (aristocrats, voltron, tokens...) : ses cartes comptent dans le thème ;
                        répétable, liste dans src/styles.py
    --sans-categorie CAT  catégorie ignorée (ramp, pioche, removal, mass, utilitaire, coeur ; répétable) ;
                        réglée par l'écran des catégories (--interactif), mémorisée dans la fiche du deck
```

## Utilise

- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/controleurs.ecrans|controleurs.ecrans]]
- [[Projet/Code/controleurs.memoire|controleurs.memoire]]
- [[Projet/Code/controleurs.presse_papier|controleurs.presse_papier]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/equilibrage|equilibrage]]
- [[Projet/Code/erreurs|erreurs]]
- [[Projet/Code/fiche|fiche]]
- [[Projet/Code/homogeneise_sets|homogeneise_sets]]
- [[Projet/Code/journal_choix|journal_choix]]
- [[Projet/Code/manabase|manabase]]
- [[Projet/Code/ordre|ordre]]
- [[Projet/Code/styles|styles]]
- [[Projet/Code/synergie|synergie]]
- [[Projet/Code/vues.messages|vues.messages]]
- [[Projet/Code/vues.texte|vues.texte]]

## Utilisé par

- [[Projet/Code/controleurs.atelier|controleurs.atelier]]
- [[Projet/Code/controleurs.entrees|controleurs.entrees]]
- [[Projet/Code/controleurs.outils|controleurs.outils]]
- [[Projet/Code/controleurs.relance|controleurs.relance]]
- [[Projet/Code/controleurs.web|controleurs.web]]
- [[Projet/Code/lanceur|lanceur]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### chaine_parser

```python
def chaine_parser() -> argparse.ArgumentParser
```

Ligne : [src/controleurs/deck.py:63](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L63)

```text
Options de l'entrée chaine.
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#aides|controleurs.atelier.aides]], [[Projet/Code/controleurs.deck#commandants_de_la_chaine|controleurs.deck.commandants_de_la_chaine]], [[Projet/Code/controleurs.deck#chaine|controleurs.deck.chaine]], [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module), [[Projet/Code/controleurs.web|controleurs.web]] (niveau du module)

### manabase_args

```python
def manabase_args(a: argparse.Namespace, rest: list[str]) -> list[str]
```

Ligne : [src/controleurs/deck.py:141](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L141)

```text
Options passées à la manabase : les partagées, puis toutes celles que la chaîne ne connaît pas.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#chaine|controleurs.deck.chaine]]

### read_entries

```python
def read_entries(path: Chemin) -> list[dict[str, Any]]
```

Ligne : [src/controleurs/deck.py:149](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L149)

```text
Entrées d'une decklist : le contrôleur lit, le modèle analyse le texte.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#commander_from_list|controleurs.deck.commander_from_list]], [[Projet/Code/controleurs.deck#deck_count|controleurs.deck.deck_count]], [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]], [[Projet/Code/controleurs.deck#chaine|controleurs.deck.chaine]]

### commander_from_list

```python
def commander_from_list(path: Chemin, cards: Cartes, alias: Alias) -> str | None
```

Ligne : [src/controleurs/deck.py:154](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L154)

```text
Commandant écrit dans la liste (dernier bloc, même après SIDEBOARD:), utilisé faute de --commander ; None
sinon. Annoncé : c'est une déduction, --commander la remplace.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#commandants_de_la_chaine|controleurs.deck.commandants_de_la_chaine]], [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]], [[Projet/Code/controleurs.deck#equilibrage|controleurs.deck.equilibrage]], [[Projet/Code/controleurs.deck#chaine|controleurs.deck.chaine]]

### deck_count

```python
def deck_count(path: Chemin, cmds: Sequence[Carte], cards: Cartes, alias: Alias) -> int
```

Ligne : [src/controleurs/deck.py:163](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L163)

```text
Cartes de la liste, commandants exclus.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#deck_size|controleurs.deck.deck_size]], [[Projet/Code/controleurs.deck#chaine|controleurs.deck.chaine]]

### deck_size

```python
def deck_size(path: Chemin, cmds: Sequence[Carte], cards: Cartes, alias: Alias) -> int
```

Ligne : [src/controleurs/deck.py:170](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L170)

```text
Taille visée, comme la manabase : 99, ou la taille de la liste (sans commandants) à partir de 150.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#chaine|controleurs.deck.chaine]]

### commanders

```python
def commanders(cards: Cartes, alias: Alias, text: str | None) -> list[Carte]
```

Ligne : [src/controleurs/deck.py:175](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L175)

```text
Commandants de --commander (liste de cartes, vide sans option) ; arrêt sur un nom introuvable ou un couple
de partenaires non permis.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#commandants_de_la_chaine|controleurs.deck.commandants_de_la_chaine]], [[Projet/Code/controleurs.deck#equilibrage|controleurs.deck.equilibrage]], [[Projet/Code/controleurs.deck#chaine|controleurs.deck.chaine]]

### commandants_de_la_chaine

```python
def commandants_de_la_chaine(path: Chemin, argv: Sequence[str]) -> list[Carte]
```

Ligne : [src/controleurs/deck.py:184](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L184)

```text
Commandants d'un deck comme la chaîne les lit (relance) : --commander des options, sinon celui de la liste.
```

**Utilisée par** : [[Projet/Code/controleurs.relance#finir|controleurs.relance.finir]]

### commander_option

```python
def commander_option(cmds: Sequence[Carte]) -> list[str]
```

Ligne : [src/controleurs/deck.py:192](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L192)

```text
Valeur de --commandant (homogénéisation) : « A », ou « A ; B » pour des partenaires.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#impressions|controleurs.deck.impressions]]

### avec_faces_avant

```python
def avec_faces_avant(oracle: Cartes) -> Cartes
```

Ligne : [src/controleurs/deck.py:197](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L197)

```text
Index de la manabase : face avant des cartes doubles en plus.
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#generer|controleurs.atelier.generer]], [[Projet/Code/controleurs.deck#commandants_de_la_chaine|controleurs.deck.commandants_de_la_chaine]], [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]], [[Projet/Code/controleurs.deck#equilibrage|controleurs.deck.equilibrage]], [[Projet/Code/controleurs.deck#chaine|controleurs.deck.chaine]]

### unexpected_error

```python
def unexpected_error(what: str, exc: BaseException) -> str
```

Ligne : [src/controleurs/deck.py:206](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L206)

```text
Erreur que le code ne prévoit pas (KeyError...) : diagnostic lisible, puis la trace complète à joindre au
signalement ; l'appelant reprend (menu, deck suivant). Les erreurs prévues arrêtent par sys.exit(message).
```

**Utilisée par** : [[Projet/Code/controleurs.relance#finir|controleurs.relance.finir]], [[Projet/Code/controleurs.relance#un_par_un|controleurs.relance.un_par_un]], [[Projet/Code/lanceur#run_entry|lanceur.run_entry]]

### annoncer_validation

```python
def annoncer_validation(path: Chemin, deck_name: str) -> None
```

Ligne : [src/controleurs/deck.py:218](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L218)

```text
Manabase ou équilibrage seuls : la liste choisie reste dans rapports/ ; une seule porte l'écrit comme deck
final (impressions, decklist/, vault), l'homogénéisation (touche v de l'atelier, qui prend cette liste si elle
est plus récente que decklist/), au terminal comme dans le navigateur.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]], [[Projet/Code/controleurs.deck#equilibrage|controleurs.deck.equilibrage]]

### afficher_manabase

```python
def afficher_manabase(res: Resultat) -> None
```

Ligne : [src/controleurs/deck.py:228](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L228)

```text
Rapport de la manabase dans la console (après chaque passage, relances de l'écran des terrains comprises).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#LandStore|controleurs.deck.LandStore]], [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]]

### write_manabase

```python
def write_manabase(stem: str, res: Resultat) -> tuple[Path, Path]
```

Ligne : [src/controleurs/deck.py:260](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L260)

```text
Rapport (texte, JSON) et liste proposée du dernier passage de la manabase dans rapports/ ; rend
(rapport, liste proposée).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]]

### equilibrer

```python
def equilibrer(
    path: Chemin,
    stem: str,
    cmds: list[Carte],
    cards: Cartes,
    alias: Alias,
    opts: argparse.Namespace,
    target: int,
    *,
    interactive: bool,
) -> Path | None
```

Ligne : [src/controleurs/deck.py:310](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L310)

```text
Étape d'équilibrage (entrée equilibrage et chaîne) : si interactive, écran des catégories ; rapport dans
rapports/, puis, si interactive, les deux écrans de cartes. Rend rapports/<deck>.equilibrage_propose.txt s'il y a eu des changements, sinon None. Ne relance rien :
la relance de la manabase est l'affaire de la chaîne.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#equilibrage|controleurs.deck.equilibrage]], [[Projet/Code/controleurs.deck#chaine|controleurs.deck.chaine]]

### manabase

```python
def manabase(argv: list[str]) -> None
```

Ligne : [src/controleurs/deck.py:351](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L351)

```text
Manabase seule (ou un passage de la chaîne, --chaine : la chaîne valide elle-même).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#chaine|controleurs.deck.chaine]], [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module)

### equilibrage

```python
def equilibrage(argv: list[str]) -> int
```

Ligne : [src/controleurs/deck.py:388](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L388)

```text
Équilibrage seul : rien n'est relancé ; la liste cochée reste dans rapports/, decklist/ seulement si elle
est validée.
```

**Utilisée par** : [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module)

### homogeneisation

```python
def homogeneisation(argv: list[str]) -> None
```

Ligne : [src/controleurs/deck.py:446](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L446)

```text
Impressions harmonisées (homogeneise_sets) : rapports/, decklist/, impression du commandant
(config/commandants.json), presse-papier, puis le vault (sauf --no-vault).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#impressions|controleurs.deck.impressions]], [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module)

### chaine

```python
def chaine(argv: list[str]) -> int
```

Ligne : [src/controleurs/deck.py:507](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L507)

```text
Chaîne complète sur un deck.
```

**Utilisée par** : [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module), [[Projet/Code/controleurs.relance#un_par_un|controleurs.relance.un_par_un]]

### impressions

```python
def impressions(
    source: Chemin, nom: str, cmds: Sequence[Carte], *, no_clipboard: bool, no_vault: bool, ecraser: bool = False
) -> None
```

Ligne : [src/controleurs/deck.py:554](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L554)

```text
Dernière étape de la chaîne (et de la relance) : impressions de source vers decklist/<nom>, puis le vault sauf
no_vault. ecraser : source est decklist/<nom> elle-même (relance --impressions), réécrite sur place.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#chaine|controleurs.deck.chaine]], [[Projet/Code/controleurs.relance#finir|controleurs.relance.finir]]

### load_history

```python
def load_history() -> list[dict[str, Any]]
```

Ligne : [src/controleurs/deck.py:583](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L583)

```text
Lancements historisés (vault/.historique.jsonl) : donnees.lire_historique (absent : vide ; ligne illisible :
arrêt, sinon la relance reprendrait sans bruit des options plus anciennes pour ce deck).
```

**Utilisée par** : [[Projet/Code/controleurs.outils#fiches|controleurs.outils.fiches]], [[Projet/Code/controleurs.relance#planifier|controleurs.relance.planifier]]

### last_manabase

```python
def last_manabase(hist: Sequence[dict[str, Any]], deck: Path) -> list[str] | None
```

Ligne : [src/controleurs/deck.py:589](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L589)

```text
Options (liste) du dernier lancement de la chaîne ou de la manabase pour ce deck, ou None.
```

**Utilisée par** : [[Projet/Code/controleurs.outils#options_retenues|controleurs.outils.options_retenues]], [[Projet/Code/controleurs.relance#planifier|controleurs.relance.planifier]]

### merge_options

```python
def merge_options(hist: list[str], extra: list[str]) -> list[str]
```

Ligne : [src/controleurs/deck.py:603](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L603)

```text
Options de l'historique complétées par --opts de la relance : chaque option est prise avec ses valeurs (mots
suivants sans --), et une option donnée dans --opts remplace celle de l'historique (sinon « --taille 100 » et
« --taille 99 » donnaient « --taille 100 99 »).
```

**Utilisée par** : [[Projet/Code/controleurs.relance#planifier|controleurs.relance.planifier]]

### log

```python
def log(cmd: Iterable[object]) -> None
```

Ligne : [src/controleurs/deck.py:622](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L622)

```text
Historise un lancement dans vault/.historique.jsonl (lu par le vault et par la relance).
```

**Utilisée par** : [[Projet/Code/controleurs.relance#relance|controleurs.relance.relance]], [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]], [[Projet/Code/lanceur#lancer|lanceur.lancer]]

## Classes

### LandStore

```python
class LandStore
```

Ligne : [src/controleurs/deck.py:236](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L236)

```text
Écritures de l'écran des terrains (touches b, e, d, r, planchers, journal) et choix relus avant une relance :
LandSession n'écrit rien elle-même.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]]

#### LandStore.__init__

```python
def __init__(self, stem: str, cmds: list[Carte], args: argparse.Namespace) -> None
```

Ligne : [src/controleurs/deck.py:249](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L249)

```text
stem : nom du deck ; cmds : cartes des commandants ; args : options de la manabase (écrites au journal).
```

_Aucune utilisation relevée dans le projet._

#### LandStore.journal

```python
def journal(self, lignes: list[dict[str, Any]]) -> None
```

Ligne : [src/controleurs/deck.py:255](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L255)

```text
Écrit au journal les choix d'un écran des terrains validé.
```

_Aucune utilisation relevée dans le projet._

### EqStore

```python
class EqStore
```

Ligne : [src/controleurs/deck.py:277](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L277)

```text
Écritures des écrans d'équilibrage (touches b, e, c, journal) et choix relus à chaque bilan :
EquilibrageSession n'écrit rien elle-même.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#equilibrer|controleurs.deck.equilibrer]]

#### EqStore.__init__

```python
def __init__(self, stem: str, cmds: list[Carte], opts: argparse.Namespace) -> None
```

Ligne : [src/controleurs/deck.py:288](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L288)

```text
stem : nom du deck ; cmds : cartes des commandants ; opts : options de l'équilibrage (écrites au journal).
```

_Aucune utilisation relevée dans le projet._

#### EqStore.journal

```python
def journal(self, ecran: str, lignes: list[dict[str, Any]]) -> None
```

Ligne : [src/controleurs/deck.py:294](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L294)

```text
Écrit au journal les choix d'un écran d'équilibrage validé (ecran : « suggestions » ou « deck »).
```

_Aucune utilisation relevée dans le projet._

#### EqStore.memoriser_categories

```python
@staticmethod
def memoriser_categories(stem: str, sans: list[str]) -> str | None
```

Ligne : [src/controleurs/deck.py:299](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L299)

```text
Catégories désactivées à l'écran : écrites dans la fiche du deck (config/decks.json), relues par
l'atelier et la relance ; rend un message si le deck n'a pas de fiche.
```

_Aucune utilisation relevée dans le projet._

## Tests

- `tests/test_categories_equilibrage.py`
- `tests/test_chaine.py`
- `tests/test_commandant_liste.py`
- `tests/test_decks_reference.py`
- `tests/test_ecran_terrains.py`
- `tests/test_equilibrage.py`
- `tests/test_fiche.py`
- `tests/test_fusion_lignes.py`
- `tests/test_impressions.py`
- `tests/test_isolation.py`
- `tests/test_lecture_decklist.py`
- `tests/test_ordre.py`
- `tests/test_relance.py`
- `tests/test_styles.py`
- `tests/test_web.py`

## Fonctions internes

### _rapports_homogeneisation

```python
def _rapports_homogeneisation(rep_dir: Path, stem: str, res: Resultat) -> list[tuple[str, Path]]
```

Ligne : [src/controleurs/deck.py:413](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L413)

```text
Écrit les rapports de l'homogénéisation dans rapports/ ; renvoie (libellé, chemin) de ceux à annoncer.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]]

### _copier_decklist

```python
def _copier_decklist(text: str, lignes: int, path: Path, dire: Callable[[str, str], object]) -> None
```

Ligne : [src/controleurs/deck.py:430](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/deck.py#L430)

```text
Copie la decklist à jour pour la coller dans Moxfield, ou dit où la prendre.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]]
