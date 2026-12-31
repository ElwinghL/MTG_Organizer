---
tags: [code, module]
fichier: "src/vues/atelier.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# vues.atelier

`src/vues/atelier.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Vue terminal (prompt_toolkit) de l'atelier : accueil (decks, Outils) et fiche de deck. Affichage et touches
seulement : la logique est dans atelier.AccueilSession et atelier.FicheSession.
```

## Utilise

- [[Projet/Code/atelier|atelier]]
- [[Projet/Code/vues.terminal|vues.terminal]]

## Utilisé par

- [[Projet/Code/lanceur|lanceur]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### espace

```python
def espace(buf: Tampon) -> None
```

Ligne : [src/vues/atelier.py:53](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L53)

```text
Espace dans un champ d'options : termine une liste ordonnée en cours (« --type "a>b> » -> « --type "a>b" »,
atelier.fin_de_liste), sinon insère un espace. Partagé par la fiche et le formulaire d'outil du lanceur.
```

**Utilisée par** : [[Projet/Code/vues.atelier#fiche|vues.atelier.fiche]], [[Projet/Code/lanceur#_touches_menu|lanceur._touches_menu]]

### tab_completion

```python
def tab_completion(b: Tampon) -> None
```

Ligne : [src/vues/atelier.py:159](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L159)

```text
Tab dans un champ : complétion suivante, ou ouvre la liste sur la première. Partagé avec le lanceur.
```

**Utilisée par** : [[Projet/Code/vues.atelier#fiche|vues.atelier.fiche]], [[Projet/Code/vues.atelier#nouveau|vues.atelier.nouveau]], [[Projet/Code/lanceur#_touches_menu|lanceur._touches_menu]]

### completion_validee

```python
def completion_validee(b: Tampon) -> bool
```

Ligne : [src/vues/atelier.py:167](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L167)

```text
Entrée sur une complétion choisie : la valide (sans enregistrer le champ) et dit True. Partagé avec le
lanceur.
```

**Utilisée par** : [[Projet/Code/vues.atelier#fiche|vues.atelier.fiche]], [[Projet/Code/vues.atelier#nouveau|vues.atelier.nouveau]], [[Projet/Code/lanceur#_touches_menu|lanceur._touches_menu]]

### accueil

```python
def accueil(
    session: at.AccueilSession,
    infos: Callable[[str], Iterable[str]],
    pt_input: Entree | None = None,
    pt_output: Sortie | None = None,
) -> tuple[str, str | None] | None
```

Ligne : [src/vues/atelier.py:210](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L210)

```text
Liste des decks et résumé du deck choisi ; infos(nom) -> lignes du résumé. Rend session.choix(), ou None
(Échap : quitter).
```

**Utilisée par** : [[Projet/Code/lanceur#atelier|lanceur.atelier]]

### fiche

```python
def fiche(
    session: at.FicheSession,
    mvs: Sequence[float],
    aides: dict[str, Any],
    pt_input: Entree | None = None,
    pt_output: Sortie | None = None,
) -> str | None
```

Ligne : [src/vues/atelier.py:290](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L290)

```text
Fiche du deck : commandant, buts, options, courbe ; touches des actions (atelier.ACTIONS). Rend la touche
choisie, ou None (Échap : retour à l'accueil). aides : {"commandants": {nom: carte}, "types", "mots",
"options": [(option, argument, description, répétable)], "valeurs": {option: [valeurs]}}.
```

**Utilisée par** : [[Projet/Code/vues.atelier#generation|vues.atelier.generation]], [[Projet/Code/lanceur#fiche_deck|lanceur.fiche_deck]]

### nouveau

```python
def nouveau(
    aides: dict[str, Any], message: str = "", pt_input: Entree | None = None, pt_output: Sortie | None = None
) -> tuple[str, str, str, str] | None
```

Ligne : [src/vues/atelier.py:440](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L440)

```text
Formulaire du nouveau deck : (nom, commandant, mécanique, cartes essentielles) tapés, ou None (Échap) ;
mécanique et cartes essentielles sont facultatives (remplies : deck généré). message : refus précédent.
```

**Utilisée par** : [[Projet/Code/lanceur#nouveau_deck|lanceur.nouveau_deck]]

### generation

```python
def generation(
    fiche: dict[str, Any], cartes: Sequence[Carte], pt_input: Entree | None = None, pt_output: Sortie | None = None
) -> bool
```

Ligne : [src/vues/atelier.py:515](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L515)

```text
Proposition du deck généré (buts de la fiche, cartes) : True (Entrée : créer le deck), False (Échap : retour
au formulaire, rien d'écrit). ↑↓ font défiler la liste.
```

**Utilisée par** : [[Projet/Code/lanceur#nouveau_deck|lanceur.nouveau_deck]]

### ajout

```python
def ajout(session: at.AjoutSession, pt_input: Entree | None = None, pt_output: Sortie | None = None) -> None
```

Ligne : [src/vues/atelier.py:612](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L612)

```text
Ajout de cartes (atelier.AjoutSession) : lettres = filtre par nom (liste de gauche), ↑↓ choisir, Tab changer
de liste, Entrée ajouter, Suppr retirer, Échap retour à la fiche.
```

**Utilisée par** : [[Projet/Code/lanceur#fiche_deck|lanceur.fiche_deck]]

## Tests

- `tests/test_atelier.py`
- `tests/test_ordre.py`

## Fonctions internes

### _lancer

```python
def _lancer(
    racine: Racine, kb: Clavier, pt_input: Entree | None, pt_output: Sortie | None, focus: Focus | None = None
) -> None
```

Ligne : [src/vues/atelier.py:65](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L65)

```text
Lance un écran plein terminal ; focus : élément actif au départ (défaut : le premier).
```

**Utilisée par** : [[Projet/Code/vues.atelier#accueil|vues.atelier.accueil]], [[Projet/Code/vues.atelier#fiche|vues.atelier.fiche]], [[Projet/Code/vues.atelier#nouveau|vues.atelier.nouveau]], [[Projet/Code/vues.atelier#generation|vues.atelier.generation]], [[Projet/Code/vues.atelier#ajout|vues.atelier.ajout]]

### _pied

```python
def _pied(texte: str) -> Fenetre
```

Ligne : [src/vues/atelier.py:83](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L83)

```text
Ligne d'aide des touches, en bas de l'écran.
```

**Utilisée par** : [[Projet/Code/vues.atelier#accueil|vues.atelier.accueil]], [[Projet/Code/vues.atelier#fiche|vues.atelier.fiche]], [[Projet/Code/vues.atelier#nouveau|vues.atelier.nouveau]], [[Projet/Code/vues.atelier#generation|vues.atelier.generation]], [[Projet/Code/vues.atelier#ajout|vues.atelier.ajout]]

### _sortie

```python
def _sortie(kb: Clavier, *touches: str) -> None
```

Ligne : [src/vues/atelier.py:92](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L92)

```text
Échap (et les touches données) ferment l'écran.
```

**Utilisée par** : [[Projet/Code/vues.atelier#accueil|vues.atelier.accueil]], [[Projet/Code/vues.atelier#fiche|vues.atelier.fiche]], [[Projet/Code/vues.atelier#nouveau|vues.atelier.nouveau]], [[Projet/Code/vues.atelier#generation|vues.atelier.generation]], [[Projet/Code/vues.atelier#ajout|vues.atelier.ajout]]

### _completer_commandants

```python
def _completer_commandants(commandants: dict[str, Carte]) -> Completeur
```

Ligne : [src/vues/atelier.py:103](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L103)

```text
Complétion du champ commandant (fiche, nouveau deck) : noms de l'index, « A ; B » pour deux partenaires.
```

**Utilisée par** : [[Projet/Code/vues.atelier#fiche|vues.atelier.fiche]], [[Projet/Code/vues.atelier#nouveau|vues.atelier.nouveau]]

### _completer_buts

```python
def _completer_buts(types: Iterable[str], mots: Iterable[str]) -> Completeur
```

Ligne : [src/vues/atelier.py:116](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L116)

```text
Complétion du champ « Nouveau but » de la fiche : types de carte et mots-clés.
```

**Utilisée par** : [[Projet/Code/vues.atelier#fiche|vues.atelier.fiche]]

### _completer_options

```python
def _completer_options(options: Sequence[tuple[Any, ...]], valeurs: dict[str, list[str]]) -> Completeur
```

Ligne : [src/vues/atelier.py:129](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L129)

```text
Complétion du champ Options de la fiche : options de la chaîne, puis leurs valeurs.
```

**Utilisée par** : [[Projet/Code/vues.atelier#fiche|vues.atelier.fiche]]

### _champ

```python
def _champ(texte: str = "", completer: Completeur | None = None) -> Champ
```

Ligne : [src/vues/atelier.py:142](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L142)

```text
Champ d'une ligne ; wrap_lines=False : sinon le menu de complétion perd la position du curseur (voir le
formulaire d'outil).
```

**Utilisée par** : [[Projet/Code/vues.atelier#fiche|vues.atelier.fiche]], [[Projet/Code/vues.atelier#nouveau|vues.atelier.nouveau]]

### _decks_accueil

```python
def _decks_accueil(session: at.AccueilSession) -> Texte
```

Ligne : [src/vues/atelier.py:176](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L176)

```text
Liste de gauche de l'accueil : decks, Nouveau deck, Outils.
```

**Utilisée par** : [[Projet/Code/vues.atelier#accueil|vues.atelier.accueil]]

### _resume_accueil

```python
def _resume_accueil(session: at.AccueilSession, infos: Callable[[str], Iterable[str]]) -> Texte
```

Ligne : [src/vues/atelier.py:191](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L191)

```text
Partie droite de l'accueil : résumé du deck choisi, ou de Nouveau deck / Outils.
```

**Utilisée par** : [[Projet/Code/vues.atelier#accueil|vues.atelier.accueil]]

### _actions_fiche

```python
def _actions_fiche(session: at.FicheSession) -> Texte
```

Ligne : [src/vues/atelier.py:276](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L276)

```text
Zone Actions de la fiche : touches, liste proposée à valider, message du dernier enregistrement.
```

**Utilisée par** : [[Projet/Code/vues.atelier#fiche|vues.atelier.fiche]]

### _tete_ajout

```python
def _tete_ajout(session: at.AjoutSession) -> Texte
```

Ligne : [src/vues/atelier.py:557](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L557)

```text
En-tête de l'ajout : deck, nombre de cartes, filtre tapé.
```

**Utilisée par** : [[Projet/Code/vues.atelier#ajout|vues.atelier.ajout]]

### _cartes_ajout

```python
def _cartes_ajout(session: at.AjoutSession) -> Texte
```

Ligne : [src/vues/atelier.py:570](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L570)

```text
Liste de gauche : cartes jouables filtrées par nom, ✔ si déjà au deck.
```

**Utilisée par** : [[Projet/Code/vues.atelier#ajout|vues.atelier.ajout]]

### _synergies_ajout

```python
def _synergies_ajout(session: at.AjoutSession) -> Texte
```

Ligne : [src/vues/atelier.py:584](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L584)

```text
Liste de droite : synergies du deck en cours.
```

**Utilisée par** : [[Projet/Code/vues.atelier#ajout|vues.atelier.ajout]]

### _bas_ajout

```python
def _bas_ajout(session: at.AjoutSession) -> Texte
```

Ligne : [src/vues/atelier.py:596](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/atelier.py#L596)

```text
Courbe de mana du deck et message du dernier ajout.
```

**Utilisée par** : [[Projet/Code/vues.atelier#ajout|vues.atelier.ajout]]
