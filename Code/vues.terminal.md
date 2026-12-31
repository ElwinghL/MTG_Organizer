---
tags: [code, module]
fichier: "src/vues/terminal.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# vues.terminal

`src/vues/terminal.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Vue terminal (prompt_toolkit) : écrans à cocher de l'équilibrage (suggestions, deck complet) et des terrains
(contrôleur : controleurs/ecrans.py). Affichage et touches seulement : la logique est dans EquilibrageSession et LandSession.
```

## Utilise

- [[Projet/Code/vues.notes|vues.notes]]
- [[Projet/Code/vues.texte|vues.texte]]

## Utilisé par

- [[Projet/Code/controleurs.ecrans|controleurs.ecrans]]
- [[Projet/Code/vues.atelier|vues.atelier]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### total_after

```python
def total_after(total: int, cuts_sel: Collection[str], adds_sel: Collection[str]) -> int
```

Ligne : [src/vues/terminal.py:67](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L67)

```text
Nombre de cartes du deck après les retraits et les ajouts cochés.
```

**Utilisée par** : [[Projet/Code/vues.terminal#_Choix.header|vues.terminal._Choix.header]]

### curve_lines

```python
def curve_lines(before: Sequence[float], after: Sequence[float], height: int = 5) -> Fragments
```

Ligne : [src/vues/terminal.py:87](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L87)

```text
Courbe de mana dessinée en blocs Unicode : MV des sorts avant et après les cases cochées ; une colonne
de 6 caractères par MV (0 à 7+), barres de la courbe après, compte dessous, puis l'écart (vert +, rouge -).
Fragments prompt_toolkit (style, texte).
```

**Utilisée par** : [[Projet/Code/vues.atelier#fiche|vues.atelier.fiche]], [[Projet/Code/vues.atelier#_bas_ajout|vues.atelier._bas_ajout]], [[Projet/Code/vues.terminal#_courbe|vues.terminal._courbe]]

### open_keep_focus

```python
def open_keep_focus(url: str) -> None
```

Ligne : [src/vues/terminal.py:133](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L133)

```text
Ouvre url dans le navigateur sans quitter le terminal : sous X11 avec xdotool, la fenêtre active
reprend le focus que le navigateur lui vole. Ailleurs (Wayland, pas de xdotool) le navigateur le garde.
```

**Utilisée par** : [[Projet/Code/vues.terminal#choose|vues.terminal.choose]], [[Projet/Code/vues.terminal#choose_deck|vues.terminal.choose_deck]]

### choose

```python
def choose(
    b: Bilan,
    adds: Sequence[Carte],
    cuts: Sequence[Carte],
    total: int,
    target: int,
    on_ban: Callable[[str], str | None],
    *,
    pt_input: Entree | None = None,
    pt_output: Sortie | None = None,
    open_url: Action | None = None,
    on_core: Action | None = None,
    msg: str = "",
    title: str = "Équilibrage",
    state: str | None = None,
    imposed: Sequence[Carte] = (),
    on_retire: Action | None = None,
    preselect: bool = False,
    on_exclude: Action | None = None,
    option: Carte | None = None,
    basics: Sequence[Carte] = (),
    on_floor: Callable[[str, int], object] | None = None,
    locked: Sequence[Carte] = (),
    on_unlock: Action | None = None,
    extras: Sequence[Carte] = (),
    curve: Courbe | None = None,
    lands: int | None = None,
) -> Selection | None
```

Ligne : [src/vues/terminal.py:427](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L427)

```text
Écran 1, liste à cocher : (noms retirés, noms ajoutés) ; None si Échap (sortie de la boucle).
Aucune proposition : pas d'écran, ([], []).
↑ ↓ naviguer, Espace cocher, → ouvrir la carte sur Scryfall (open_url, défaut : open_keep_focus),
b bannir (on_ban(nom), ligne retirée), c carte du cœur du deck (retraits seulement : on_core(nom),
ligne retirée ; touche absente sans on_core), Entrée valider (même si le compte est faux : l'appelant
refait alors des propositions), Échap ou Ctrl+C : sortie, rien de cet écran n'est appliqué.
msg : message affiché à l'ouverture.
Écran des terrains (manabase.py) : title, state (ligne d'état à la place du bilan b), lignes avec
« qty » et « desc », preselect (tout coché au départ), imposed (section « Imposés », non cochable)
et r (on_retire(nom) : imposé retiré de ce deck, ligne retirée ; touche absente sans on_retire), e
(on_exclude(nom) : ajout plus jamais proposé pour ce deck, ligne retirée ; touche absente sans on_exclude).
option : {"name", "checked"}, case en tête de l'écran (Espace la coche), relue par l'appelant après coup
(terrains : accepter plus de terrains que le plafond conseillé).
basics : section « Basiques », {"name", "qty" (nombre voulu), "deck", "proposed", "floor"} ; + / - changent qty,
p (on_floor(nom, qty)) en fait le plancher de ce deck (floor) ; dicts relus par l'appelant après coup.
locked : section « Verrouillés » (terrains du deck gardés par prudence, non cochable) ; d (on_unlock(nom)) :
remplaçable pour ce deck, ligne retirée. extras : section « Terrains utilitaires », en dernier, à cocher (jamais
cochés au départ), rendus avec les ajouts.
lands : terrains de la liste d'entrée (écran des terrains) : nombre courant en tête, suivant les coches.
curve : {"deck": [MV des sorts], "mv": {nom : MV}} (équilibrage) : courbe de mana en tête, avant -> après coches.
Titre, bilan et courbe restent en haut, les touches en bas ; seule la liste défile.
```

**Utilisée par** : [[Projet/Code/controleurs.ecrans#terrains|controleurs.ecrans.terrains]], [[Projet/Code/controleurs.ecrans#equilibrage|controleurs.ecrans.equilibrage]]

### choose_categories

```python
def choose_categories(
    rows: list[Carte], pt_input: Entree | None = None, pt_output: Sortie | None = None, deck: str = "", msg: str = ""
) -> list[str] | None
```

Ligne : [src/vues/terminal.py:599](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L599)

```text
Écran des catégories, avant les suggestions de l'équilibrage : rows = EquilibrageSession.categories().
Espace active / désactive la catégorie choisie ; Entrée rend la liste des clés désactivées, Échap None (choix
inchangé). msg : remarque affichée en bas (deck sans fiche...).
```

**Utilisée par** : [[Projet/Code/controleurs.ecrans#categories|controleurs.ecrans.categories]]

### choose_deck

```python
def choose_deck(
    rows: Sequence[Rangee],
    core: Iterable[str],
    on_core: Callable[[str, bool], object],
    pt_input: Entree | None = None,
    pt_output: Sortie | None = None,
    open_url: Action | None = None,
    curve: Courbe | None = None,
    count: tuple[int, int] | None = None,
    deck: str = "",
) -> list[str] | None
```

Ligne : [src/vues/terminal.py:730](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L730)

```text
Écran 2, tout le deck par catégorie : noms marqués pour retrait (Entrée) ; None si Échap.
rows : [(catégorie, {"name", "cats", "rank"})], une ligne par catégorie où la carte compte ; la marquer
la marque partout. core : noms du cœur protégé (touche c de l'écran 1). Touches : ↑ ↓, Espace marquer
(carte du cœur : la sort seulement du cœur, sans la retirer du deck), c protéger / déprotéger
(on_core(nom, protégée), écrit aussitôt), → Scryfall, Entrée, Échap. count : (cartes du deck, taille visée),
affiché en tête avec ce qui reste à retirer. deck : nom du deck, dans le titre.
```

**Utilisée par** : [[Projet/Code/controleurs.ecrans#equilibrage|controleurs.ecrans.equilibrage]]

## Tests

- `tests/test_categories_equilibrage.py`
- `tests/test_ecran_terrains.py`
- `tests/test_equilibrage.py`
- `tests/test_synergie.py`

## Fonctions internes

### _fit

```python
def _fit(text: str, width: int) -> str
```

Ligne : [src/vues/terminal.py:45](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L45)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/vues.terminal#_row_line|vues.terminal._row_line]]

### _label

```python
def _label(p: Carte) -> str
```

Ligne : [src/vues/terminal.py:49](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L49)

```text
Nom affiché : précédé de la quantité quand elle est donnée (terrains : « 3 Island »).
```

**Utilisée par** : [[Projet/Code/vues.terminal#_row_line|vues.terminal._row_line]], [[Projet/Code/vues.terminal#_Choix.text|vues.terminal._Choix.text]]

### _row_line

```python
def _row_line(p: Carte, cols: int, name_max: int, roles_max: int = 40, *, checked: bool) -> str
```

Ligne : [src/vues/terminal.py:54](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L54)

```text
Ligne de l'écran à cocher, à la largeur du terminal (cols) : le nom prend au plus la moitié de la
place utile, les fonctions le reste, le rang EDHREC est calé à droite ; un texte trop long est coupé.
```

**Utilisée par** : [[Projet/Code/vues.terminal#_Choix.text|vues.terminal._Choix.text]], [[Projet/Code/vues.terminal#_Deck.text|vues.terminal._Deck.text]]

### _state_line

```python
def _state_line(b: Bilan) -> str
```

Ligne : [src/vues/terminal.py:72](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L72)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/vues.terminal#_Choix.header|vues.terminal._Choix.header]]

### _give_focus_back

```python
def _give_focus_back(
    win: str, active: Callable[[], str], activate: Callable[[str], object], wait: float = 0.1, tries: int = 50
) -> None
```

Ligne : [src/vues/terminal.py:122](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L122)

```text
Attend (5 s au plus) que le navigateur prenne le focus, puis le rend à la fenêtre win.
```

**Utilisée par** : [[Projet/Code/vues.terminal#open_keep_focus|vues.terminal.open_keep_focus]]

### _pt

```python
def _pt() -> SimpleNamespace
```

Ligne : [src/vues/terminal.py:156](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L156)

```text
Classes prompt_toolkit des écrans ; absent (hors venv du lanceur) : arrêt avec la marche à suivre.
```

**Utilisée par** : [[Projet/Code/vues.terminal#_run|vues.terminal._run]], [[Projet/Code/vues.terminal#choose|vues.terminal.choose]], [[Projet/Code/vues.terminal#choose_categories|vues.terminal.choose_categories]], [[Projet/Code/vues.terminal#choose_deck|vues.terminal.choose_deck]]

### _run

```python
def _run(
    text: Rendu,
    footer: Rendu,
    kb: Clavier,
    pt_input: Entree | None,
    pt_output: Sortie | None,
    header: Rendu | None = None,
) -> None
```

Ligne : [src/vues/terminal.py:180](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L180)

```text
header : en-tête (titre, bilan, courbe), toujours visible en haut ; text : liste qui défile ;
footer : rappel des touches et message, toujours visibles en bas.
```

**Utilisée par** : [[Projet/Code/vues.terminal#choose|vues.terminal.choose]], [[Projet/Code/vues.terminal#choose_categories|vues.terminal.choose_categories]], [[Projet/Code/vues.terminal#choose_deck|vues.terminal.choose_deck]]

### _fleches

```python
def _fleches(kb: Clavier, deplacer: Callable[[int], object]) -> None
```

Ligne : [src/vues/terminal.py:205](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L205)

```text
↑ ↓ : ligne choisie d'un cran (deplacer(pas)).
```

**Utilisée par** : [[Projet/Code/vues.terminal#choose|vues.terminal.choose]], [[Projet/Code/vues.terminal#choose_categories|vues.terminal.choose_categories]], [[Projet/Code/vues.terminal#choose_deck|vues.terminal.choose_deck]]

### _sortie

```python
def _sortie(kb: Clavier, *, filtre: Filtre = True) -> None
```

Ligne : [src/vues/terminal.py:211](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L211)

```text
Ctrl+C et Échap (filtre : hors recherche dans choose) : sortie, rien de l'écran n'est appliqué.
```

**Utilisée par** : [[Projet/Code/vues.terminal#choose|vues.terminal.choose]], [[Projet/Code/vues.terminal#choose_categories|vues.terminal.choose_categories]], [[Projet/Code/vues.terminal#choose_deck|vues.terminal.choose_deck]]

### _courbe

```python
def _courbe(curve: Courbe, retires: Iterable[str], ajoutes: Iterable[str] = ()) -> Fragments
```

Ligne : [src/vues/terminal.py:217](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L217)

```text
Courbe de mana en tête, avant -> après : retires et ajoutes sont des noms de curve["mv"].
```

**Utilisée par** : [[Projet/Code/vues.terminal#_Choix.header|vues.terminal._Choix.header]], [[Projet/Code/vues.terminal#_Deck.header|vues.terminal._Deck.header]]

### _Choix

```python
class _Choix
```

Ligne : [src/vues/terminal.py:245](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L245)

```text
État de l'écran choose : lignes [sorte, carte], coches, ligne choisie, recherche f et message.
cadre : ce que l'en-tête et le pied affichent (titre, bilan, courbe, touches présentes).
```

**Utilisée par** : [[Projet/Code/vues.terminal#choose|vues.terminal.choose]]

#### _Choix.__init__

```python
def __init__(self, rows: list[Rangee], checked: set[str], msg: str, option: Carte, cadre: SimpleNamespace) -> None
```

Ligne : [src/vues/terminal.py:249](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L249)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Choix.visible

```python
def visible(self) -> list[int]
```

Ligne : [src/vues/terminal.py:255](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L255)

```text
Indices des lignes affichées : toutes, ou celles dont le nom contient le filtre de f (option masquée).
```

**Utilisée par** : [[Projet/Code/vues.terminal#_Choix.snap|vues.terminal._Choix.snap]], [[Projet/Code/vues.terminal#_Choix.move|vues.terminal._Choix.move]], [[Projet/Code/vues.terminal#_Choix.text|vues.terminal._Choix.text]], [[Projet/Code/vues.terminal#_Choix.footer|vues.terminal._Choix.footer]], [[Projet/Code/vues.terminal#_Choix.garder_filtre|vues.terminal._Choix.garder_filtre]]

#### _Choix.snap

```python
def snap(self) -> None
```

Ligne : [src/vues/terminal.py:260](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L260)

```text
Ligne choisie ramenée sur une ligne affichée (filtre changé, ligne retirée par b, e, r ou d).
```

**Utilisée par** : [[Projet/Code/vues.terminal#_Choix.move|vues.terminal._Choix.move]], [[Projet/Code/vues.terminal#_Choix.text|vues.terminal._Choix.text]], [[Projet/Code/vues.terminal#_Choix.taper|vues.terminal._Choix.taper]], [[Projet/Code/vues.terminal#_Choix.effacer|vues.terminal._Choix.effacer]]

#### _Choix.move

```python
def move(self, step: int) -> None
```

Ligne : [src/vues/terminal.py:266](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L266)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Choix.selection

```python
def selection(self) -> Selection
```

Ligne : [src/vues/terminal.py:272](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L272)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/vues.terminal#_Choix.header|vues.terminal._Choix.header]]

#### _Choix.header

```python
def header(self) -> Fragments
```

Ligne : [src/vues/terminal.py:278](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L278)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Choix.text

```python
def text(self, cols: int) -> Fragments
```

Ligne : [src/vues/terminal.py:298](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L298)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Choix.footer

```python
def footer(self) -> Fragments
```

Ligne : [src/vues/terminal.py:320](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L320)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Choix.taper

```python
def taper(self, data: str) -> None
```

Ligne : [src/vues/terminal.py:339](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L339)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Choix.effacer

```python
def effacer(self) -> None
```

Ligne : [src/vues/terminal.py:344](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L344)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Choix.garder_filtre

```python
def garder_filtre(self) -> None
```

Ligne : [src/vues/terminal.py:348](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L348)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Choix.espace

```python
def espace(self) -> None
```

Ligne : [src/vues/terminal.py:353](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L353)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Choix.bannir

```python
def bannir(self, on_ban: Callable[[str], str | None]) -> None
```

Ligne : [src/vues/terminal.py:366](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L366)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Choix.retirer

```python
def retirer(self, sortes: Collection[str], refus: str, action: Action, fait: str) -> None
```

Ligne : [src/vues/terminal.py:375](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L375)

```text
Touches c, e, r, d : la ligne choisie, si sa sorte est dans sortes, quitte l'écran et action(nom) est appelée ;
sinon refus est affiché. fait : message, {nom} remplacé par le nom de la carte.
```

_Aucune utilisation relevée dans le projet._

#### _Choix.basique

```python
def basique(self) -> Carte | None
```

Ligne : [src/vues/terminal.py:391](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L391)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/vues.terminal#_Choix.plus|vues.terminal._Choix.plus]], [[Projet/Code/vues.terminal#_Choix.moins|vues.terminal._Choix.moins]], [[Projet/Code/vues.terminal#_Choix.plancher|vues.terminal._Choix.plancher]]

#### _Choix.plus

```python
def plus(self) -> None
```

Ligne : [src/vues/terminal.py:397](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L397)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Choix.moins

```python
def moins(self) -> None
```

Ligne : [src/vues/terminal.py:403](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L403)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Choix.plancher

```python
def plancher(self, on_floor: Callable[[str, int], object]) -> None
```

Ligne : [src/vues/terminal.py:413](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L413)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

### _shown

```python
def _shown(k: str, p: Carte) -> Carte
```

Ligne : [src/vues/terminal.py:421](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L421)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/vues.terminal#_Choix.text|vues.terminal._Choix.text]]

### _fourchette

```python
def _fourchette(lo: int | None, hi: int | None) -> str
```

Ligne : [src/vues/terminal.py:591](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L591)

```text
Fourchette d'une catégorie (au moins une borne) : ≤max (balayages des brackets 4 et 5 : aucun minimum),
min-max ou ≥min.
```

**Utilisée par** : [[Projet/Code/vues.terminal#_state_line|vues.terminal._state_line]], [[Projet/Code/vues.terminal#choose_categories|vues.terminal.choose_categories]]

### _Deck

```python
class _Deck
```

Ligne : [src/vues/terminal.py:653](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L653)

```text
État de l'écran choose_deck : lignes (catégorie, carte), cœur protégé (noms en minuscules), cartes marquées.
```

**Utilisée par** : [[Projet/Code/vues.terminal#choose_deck|vues.terminal.choose_deck]]

#### _Deck.__init__

```python
def __init__(self, rows: Sequence[Rangee], core: Iterable[str], on_core: Callable[[str, bool], object]) -> None
```

Ligne : [src/vues/terminal.py:656](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L656)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Deck.shown

```python
def shown(self, p: Carte) -> Carte
```

Ligne : [src/vues/terminal.py:662](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L662)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/vues.terminal#_Deck.text|vues.terminal._Deck.text]]

#### _Deck.text

```python
def text(self, cols: int) -> Fragments
```

Ligne : [src/vues/terminal.py:665](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L665)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Deck.footer

```python
def footer(self) -> Fragments
```

Ligne : [src/vues/terminal.py:680](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L680)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Deck.header

```python
def header(self, curve: Courbe | None, count: tuple[int, int] | None, deck: str) -> Fragments
```

Ligne : [src/vues/terminal.py:695](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L695)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Deck.deplacer

```python
def deplacer(self, pas: int) -> None
```

Ligne : [src/vues/terminal.py:707](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L707)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Deck.nom

```python
def nom(self) -> str
```

Ligne : [src/vues/terminal.py:710](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L710)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/vues.terminal#_Deck.espace|vues.terminal._Deck.espace]]

#### _Deck.basculer_coeur

```python
def basculer_coeur(self, name: str) -> None
```

Ligne : [src/vues/terminal.py:713](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L713)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/vues.terminal#_Deck.espace|vues.terminal._Deck.espace]]

#### _Deck.espace

```python
def espace(self) -> None
```

Ligne : [src/vues/terminal.py:721](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/terminal.py#L721)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._
