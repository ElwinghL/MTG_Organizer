---
tags: [code, module]
fichier: "lanceur.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# lanceur

`lanceur.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
lanceur.py — seule entrée du programme : l'atelier en terminal, ou une entrée lancée sans écran.

    python3 lanceur.py                                   atelier
    python3 lanceur.py <entrée> [options]                sans écran (entrées : controleurs/entrees.py)
    python3 lanceur.py chaine originaux/MonDeck.txt --no-clipboard
    python3 lanceur.py relance --dry

Atelier : accueil (decks de decklist/ et originaux/, puis Outils), fiche de chaque deck (commandant, buts,
options, actions : chaîne, manabase, équilibrage, validation, TTS), menu Outils (outils sans deck, chacun avec
son formulaire : options lues dans son parseur, aide à droite, autocomplétion). Logique : atelier.py ; écrans :
vues/atelier.py ; fichiers : controleurs/atelier.py.

Ne tourne que dans le venv du projet (.venv, créé par installer.sh / installer.ps1) : lancé avec un autre
Python, le lanceur se relance dans .venv ; sans .venv, ou s'il y manque un paquet, il renvoie vers le script
d'installation. Les noms de commandants viennent du cache Scryfall :
lance d'abord l'outil « Données Scryfall » (lanceur.py scryfall) si besoin.
```

## Utilise

- [[Projet/Code/atelier|atelier]]
- [[Projet/Code/controleurs.atelier|controleurs.atelier]]
- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.entrees|controleurs.entrees]]
- [[Projet/Code/generation|generation]]
- [[Projet/Code/vues.atelier|vues.atelier]]
- [[Projet/Code/vues.messages|vues.messages]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### split_args

```python
def split_args(text: str) -> list[str]
```

Ligne : [lanceur.py:146](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L146)

```text
Arguments d'une ligne d'options tapée : découpage shell, mot par mot si les guillemets sont mal fermés ; guillemets extérieurs retirés.
```

**Utilisée par** : [[Projet/Code/lanceur#build_command|lanceur.build_command]], [[Projet/Code/lanceur#completions_outil|lanceur.completions_outil]], [[Projet/Code/lanceur#aide_outil|lanceur.aide_outil]]

### options

```python
def options(script: dict[str, str]) -> list[Option]
```

Ligne : [lanceur.py:158](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L158)

```text
Options affichées et complétées pour une entrée, lues dans son parseur (controleurs/entrees.py PARSEURS) :
une seule source pour l'aide de l'atelier et celle de --help ; script : {"entree": nom}. La chaîne passe ses
options à la manabase : elle montre celles de la manabase (avec leur aide), puis les siennes.
```

**Utilisée par** : [[Projet/Code/lanceur#completions_outil|lanceur.completions_outil]], [[Projet/Code/lanceur#aide_outil|lanceur.aide_outil]]

### build_command

```python
def build_command(script: dict[str, str], args_text: str) -> list[str]
```

Ligne : [lanceur.py:171](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L171)

```text
[entrée, options...] d'un outil : lancée par controleurs/entrees.py dans ce processus.
```

**Utilisée par** : [[Projet/Code/lanceur#aide_outil|lanceur.aide_outil]], [[Projet/Code/lanceur#_Menu.launch|lanceur._Menu.launch]]

### preview

```python
def preview(cmd: Sequence[str]) -> str
```

Ligne : [lanceur.py:176](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L176)

```text
Ligne de commande affichée pour cmd (lanceur.py puis les arguments, entre guillemets s'il le faut).
```

**Utilisée par** : [[Projet/Code/lanceur#aide_outil|lanceur.aide_outil]], [[Projet/Code/lanceur#lancer|lanceur.lancer]]

### venv_python

```python
def venv_python() -> Path
```

Ligne : [lanceur.py:189](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L189)

```text
Interpréteur Python du venv du projet (Windows ou autre système).
```

**Utilisée par** : [[Projet/Code/lanceur#verifier_installation|lanceur.verifier_installation]]

### in_venv

```python
def in_venv() -> bool
```

Ligne : [lanceur.py:202](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L202)

```text
Vrai si ce processus tourne dans le venv du projet.
```

**Utilisée par** : [[Projet/Code/lanceur#verifier_installation|lanceur.verifier_installation]]

### paquets_manquants

```python
def paquets_manquants(fichier: Path = REQUIREMENTS) -> list[str]
```

Ligne : [lanceur.py:213](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L213)

```text
Paquets de requirements.txt absents de l'interpréteur courant (nom de distribution, pas de module).
```

**Utilisée par** : [[Projet/Code/lanceur#verifier_installation|lanceur.verifier_installation]]

### verifier_installation

```python
def verifier_installation() -> bool
```

Ligne : [lanceur.py:227](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L227)

```text
Le projet ne tourne que dans son venv (.venv, créé par installer.sh / installer.ps1) : hors du venv, s'y
relance ; venv absent, ou paquet de requirements.txt manquant : renvoie vers le script d'installation.
Renvoie True si tout est là.
```

**Utilisée par** : [[Projet/Code/lanceur#main|lanceur.main]]

### completions_sets

```python
def completions_sets(before: str, set_codes: Iterable[str]) -> tuple[str, list[tuple[str, str]]]
```

Ligne : [lanceur.py:265](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L265)

```text
(mot en cours, [(texte, aide)]) de l'outil sets : commande, puis ajouter / retirer, puis codes de set
(ceux de la liste pour retirer, lus dans config/sets_config.json).
```

**Utilisée par** : [[Projet/Code/lanceur#completions_outil|lanceur.completions_outil]]

### completions_outil

```python
def completions_outil(
    script: dict[str, str],
    before: str,
    names: dict[str, Carte],
    value_lists: dict[str, list[str]],
    set_codes: Iterable[str],
) -> list[dict[str, Any]]
```

Ligne : [lanceur.py:292](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L292)

```text
Complétions du champ d'options d'un outil, en arguments de Completion : outil sets, commandant après
--commander, valeurs de l'option en cours, sinon options de l'outil pas encore données (répétables comprises).
```

**Utilisée par** : [[Projet/Code/lanceur#run_menu|lanceur.run_menu]]

### aide_outil

```python
def aide_outil(s: dict[str, str], args_text: str) -> Fragments
```

Ligne : [lanceur.py:327](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L327)

```text
Colonne de droite du menu Outils : description de l'outil, ses options (✔ celles données), la commande.
```

**Utilisée par** : [[Projet/Code/lanceur#run_menu|lanceur.run_menu]]

### liste_outils

```python
def liste_outils(i: int) -> Fragments
```

Ligne : [lanceur.py:362](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L362)

```text
Liste des outils du menu Outils, l'outil i choisi.
```

**Utilisée par** : [[Projet/Code/lanceur#run_menu|lanceur.run_menu]]

### run_menu

```python
def run_menu(
    state: dict[str, Any],
    names: dict[str, Carte],
    ctypes: Iterable[str],
    sets: Iterable[str] | None = None,
    pt_input: Entree | None = None,
    pt_output: Sortie | None = None,
    keywords: Iterable[str] = (),
) -> list[str] | None
```

Ligne : [lanceur.py:501](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L501)

```text
Menu Outils de l'atelier : un outil (↑ ↓), ses options, son aide. Renvoie la commande à lancer (liste) ou
None (Échap : retour à l'accueil). Garde dans `state` l'outil et les options saisies, pour le retour.
```

**Utilisée par** : [[Projet/Code/lanceur#atelier|lanceur.atelier]]

### run_entry

```python
def run_entry(cmd: list[str]) -> int
```

Ligne : [lanceur.py:578](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L578)

```text
Lance une entrée dans ce processus ; un arrêt (sys.exit avec message, Ctrl+C) ou une erreur inattendue
(diagnostic et trace affichés) revient à l'appelant avec un code au lieu de quitter le lanceur.
```

**Utilisée par** : [[Projet/Code/lanceur#main|lanceur.main]], [[Projet/Code/lanceur#lancer|lanceur.lancer]]

### main

```python
def main(argv: list[str] | None = None) -> None
```

Ligne : [lanceur.py:598](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L598)

```text
Vérifie l'installation, puis lance l'entrée nommée dans argv, ou l'atelier sans argument.
```

**Utilisée par** : [[Projet/Code/lanceur|lanceur]] (niveau du module)

### lancer

```python
def lancer(cmd: list[str]) -> bool
```

Ligne : [lanceur.py:613](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L613)

```text
Lance une entrée depuis l'atelier, l'historise (vault, relance) et attend Entrée. Rend False si on quitte.
```

**Utilisée par** : [[Projet/Code/lanceur#atelier|lanceur.atelier]], [[Projet/Code/lanceur#fiche_deck|lanceur.fiche_deck]]

### infos_deck

```python
def infos_deck(nom: str, oracle: dict[str, Carte], find: Find, cache: dict[str, list[str]]) -> list[str]
```

Ligne : [lanceur.py:626](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L626)

```text
Lignes du résumé d'un deck à l'accueil, calculées une fois par passage sur l'accueil (cache).
```

**Utilisée par** : [[Projet/Code/lanceur#atelier|lanceur.atelier]]

### atelier

```python
def atelier() -> None
```

Ligne : [lanceur.py:641](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L641)

```text
Accueil (decks, nouveau deck, Outils) puis fiche du deck choisi ; chaque action revient à la fiche, Échap
remonte.
```

**Utilisée par** : [[Projet/Code/lanceur#main|lanceur.main]]

### nouveau_deck

```python
def nouveau_deck(
    existants: list[str], aides: dict[str, Any], oracle: dict[str, Carte], alias: dict[str, str], find: Find
) -> str | None
```

Ligne : [lanceur.py:681](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L681)

```text
Formulaire du nouveau deck jusqu'à un nom et un commandant acceptés (deck créé, nom rendu) ou Échap (None).
Mécanique ou cartes essentielles remplies : deck généré (controleurs.atelier.generer), créé seulement si le
joueur valide la proposition.
```

**Utilisée par** : [[Projet/Code/lanceur#atelier|lanceur.atelier]]

### fiche_deck

```python
def fiche_deck(nom: str, oracle: dict[str, Carte], find: Find, aides: dict[str, Any], *, ajouter: bool = False) -> bool
```

Ligne : [lanceur.py:710](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L710)

```text
Fiche du deck et ses actions (ajout de cartes compris) ; rend False si l'utilisateur quitte l'atelier.
```

**Utilisée par** : [[Projet/Code/lanceur#atelier|lanceur.atelier]]

## Fonctions internes

### _reexec

```python
def _reexec(python: Path) -> None
```

Ligne : [lanceur.py:194](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L194)

```text
Relance le lanceur avec l'interpréteur du venv.
```

**Utilisée par** : [[Projet/Code/lanceur#verifier_installation|lanceur.verifier_installation]]

### _Defilement

```python
class _Defilement
```

Ligne : [lanceur.py:346](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L346)

```text
Défilement de l'aide (PgUp/PgDn, Ctrl+Haut/Bas, molette) : y, ligne à garder visible (curseur virtuel du
contrôle) ; n, lignes de l'aide au dernier affichage.
```

**Utilisée par** : [[Projet/Code/lanceur#_touches_menu|lanceur._touches_menu]], [[Projet/Code/lanceur#run_menu|lanceur.run_menu]]

#### _Defilement.__init__

```python
def __init__(self) -> None
```

Ligne : [lanceur.py:350](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L350)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Defilement.compter

```python
def compter(self, frags: Fragments) -> Fragments
```

Ligne : [lanceur.py:353](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L353)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Defilement.bouger

```python
def bouger(self, delta: int) -> None
```

Ligne : [lanceur.py:358](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L358)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

### _mise_en_page

```python
def _mise_en_page(script_list: Fenetre, args_box: Champ, help_win: Fenetre) -> Flottants
```

Ligne : [lanceur.py:372](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L372)

```text
Menu Outils : outil et options à gauche, aide à droite, touches en bas, menu de complétion au curseur.
```

**Utilisée par** : [[Projet/Code/lanceur#run_menu|lanceur.run_menu]]

### _Menu

```python
class _Menu
```

Ligne : [lanceur.py:433](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L433)

```text
État du menu Outils : outil choisi (i), champ d'options, commande rendue (result) ; state garde l'outil et
les options saisies pour le retour au menu.
```

**Utilisée par** : [[Projet/Code/lanceur#_touches_menu|lanceur._touches_menu]], [[Projet/Code/lanceur#run_menu|lanceur.run_menu]]

#### _Menu.__init__

```python
def __init__(self, state: dict[str, Any]) -> None
```

Ligne : [lanceur.py:437](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L437)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Menu.cur

```python
def cur(self) -> dict[str, str]
```

Ligne : [lanceur.py:443](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L443)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/lanceur#_Menu.launch|lanceur._Menu.launch]]

#### _Menu.keep

```python
def keep(self) -> None
```

Ligne : [lanceur.py:446](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L446)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/lanceur#_Menu.launch|lanceur._Menu.launch]], [[Projet/Code/lanceur#_Menu.quitter|lanceur._Menu.quitter]]

#### _Menu.launch

```python
def launch(self, event: Evenement) -> None
```

Ligne : [lanceur.py:449](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L449)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Menu.quitter

```python
def quitter(self, event: Evenement) -> None
```

Ligne : [lanceur.py:454](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L454)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Menu.changer

```python
def changer(self, pas: int) -> None
```

Ligne : [lanceur.py:458](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L458)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

### _focus_suivant

```python
def _focus_suivant(app: Appli, ordre: Sequence[Fenetre], pas: int) -> None
```

Ligne : [lanceur.py:463](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L463)

```text
Entrée, Tab, Maj+Tab : zone suivante ou précédente (liste des outils, champ d'options).
```

**Utilisée par** : [[Projet/Code/lanceur#_touches_menu|lanceur._touches_menu]]

### _touches_menu

```python
def _touches_menu(m: _Menu, script_list: Fenetre, defil: _Defilement) -> Clavier
```

Ligne : [lanceur.py:469](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/lanceur.py#L469)

```text
Touches du menu Outils : ↑ ↓ outil, Entrée zone suivante puis lancer, F5 lancer, PgUp/PgDn aide,
Tab complétion dans le champ, Échap accueil.
```

**Utilisée par** : [[Projet/Code/lanceur#run_menu|lanceur.run_menu]]
