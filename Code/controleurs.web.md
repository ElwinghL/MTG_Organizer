---
tags: [code, module]
fichier: "src/controleurs/web.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.web

`src/controleurs/web.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
web — l'atelier dans le navigateur : page locale (127.0.0.1) des decks et de leur fiche.

Accueil : chaque deck de decklist/ et de originaux/, avec son état (en cours : pas encore dans decklist/) et son
dernier passage (date et étape du rapport le plus récent dans rapports/), et le formulaire « Nouveau deck » ;
mécanique ou cartes essentielles remplies, le deck est généré (controleurs/atelier.generer) et créé seulement après
validation de la proposition, que le serveur garde : la page n'envoie jamais de liste de cartes.
Fiche d'un deck : commandant, buts, options et résumé de la liste ; chaque changement est vérifié puis enregistré
dans config/decks.json, comme dans l'atelier du terminal.
Ajout de cartes : les cartes jouables (rang EDHREC, filtre par nom) et la synergie avec le deck ; chaque ajout ou
retrait réécrit originaux/<deck>.txt, comme dans l'atelier du terminal. Commentaires des cartes du deck
(config/commentaires.json), gardés même quand la carte sort du deck.
Actions de la fiche (chaîne, manabase, équilibrage, validation, TTS) : sans les écrans à cocher, chacune dans un
processus lanceur.py dont la page suit la sortie ; une action à la fois par deck ; copie dans le presse-papier au choix.
La page est faite de fichiers statiques (src/vues/web/atelier/) ; le serveur (controleurs/serveur.py) ne fournit
que des données JSON.

Utilisation :
    lanceur.py web                    ouvre la page ; Ctrl+C pour arrêter
    lanceur.py web --port 8800
```

## Utilise

- [[Projet/Code/atelier|atelier]]
- [[Projet/Code/controleurs.atelier|controleurs.atelier]]
- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.relance|controleurs.relance]]
- [[Projet/Code/controleurs.serveur|controleurs.serveur]]
- [[Projet/Code/controleurs.tts|controleurs.tts]]
- [[Projet/Code/equilibrage|equilibrage]]
- [[Projet/Code/generation|generation]]
- [[Projet/Code/homogeneise_sets|homogeneise_sets]]
- [[Projet/Code/manabase|manabase]]
- [[Projet/Code/vues.messages|vues.messages]]

## Utilisé par

- [[Projet/Code/controleurs.entrees|controleurs.entrees]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### decks

```python
def decks() -> list[dict[str, Any]]
```

Ligne : [src/controleurs/web.py:72](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/web.py#L72)

```text
[{"nom", "en_cours", "passage": [date, étape] ou None}] de la page d'accueil.
```

**Utilisée par** : [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]]

### deck_connu

```python
def deck_connu(nom: str) -> str
```

Ligne : [src/controleurs/web.py:77](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/web.py#L77)

```text
nom, s'il est un deck de decklist/ ou de originaux/ ; il sert à construire des chemins de fichiers, un nom
venu de la requête (../config/x) n'y passe donc jamais tel quel.
```

**Utilisée par** : [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]]

### page_fiche

```python
def page_fiche(nom: str, f: Fiche, find: Find, message: str = "") -> dict[str, Any]
```

Ligne : [src/controleurs/web.py:85](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/web.py#L85)

```text
Fiche affichée : buts en texte (atelier.but_texte), résumé de la liste et dernier passage.
```

**Utilisée par** : [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]]

### completer

```python
def completer(aides: dict[str, Any], champ: str, texte: str) -> list[dict[str, str]]
```

Ligne : [src/controleurs/web.py:99](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/web.py#L99)

```text
[{"valeur": texte complet du champ une fois la proposition prise, "vu": libellé}] pour un champ de la fiche
(ou du nouveau deck) ; aides : controleurs.atelier.aides. Mêmes propositions que l'atelier du terminal.
```

**Utilisée par** : [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]]

### page_ajout

```python
def page_ajout(s: at.AjoutSession) -> dict[str, Any]
```

Ligne : [src/controleurs/web.py:117](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/web.py#L117)

```text
Écran d'ajout de cartes (atelier.AjoutSession) : compte, cartes jouables filtrées, synergie, courbe des MV
(0 à 6, puis 7 et plus) et dernier message.
```

**Utilisée par** : [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]]

### commande_action

```python
def commande_action(action: str, nom: str, f: Fiche, presse_papier: object) -> list[str]
```

Ligne : [src/controleurs/web.py:185](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/web.py#L185)

```text
Ligne de l'action de la fiche (atelier.commande), sans écrans à cocher ; sans presse-papier : --no-clipboard
pour les entrées qui copient.
```

**Utilisée par** : [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]]

### make_server

```python
def make_server(
    port: int, oracle: dict[str, Carte], alias: dict[str, str], find: Find, aides: dict[str, Any]
) -> tuple[ThreadingHTTPServer, Actions]
```

Ligne : [src/controleurs/web.py:200](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/web.py#L200)

```text
Serveur de la page, pas encore lancé (port libre à partir de port) ; oracle, alias, find : index partagé ;
aides : controleurs.atelier.aides (autocomplétion des champs). Rend (serveur, actions) : les actions lancées
(Actions), à arrêter avec le serveur.
```

**Utilisée par** : [[Projet/Code/controleurs.web#main|controleurs.web.main]]

### parser

```python
def parser() -> argparse.ArgumentParser
```

Ligne : [src/controleurs/web.py:316](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/web.py#L316)

```text
Options de l'entrée « web » (leur aide est aussi celle du menu du lanceur).
```

**Utilisée par** : [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module), [[Projet/Code/controleurs.web#main|controleurs.web.main]]

### main

```python
def main(argv: list[str] | None = None) -> None
```

Ligne : [src/controleurs/web.py:325](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/web.py#L325)

```text
Entrée web : charge l'index puis sert l'atelier dans le navigateur ; les actions en cours sont arrêtées en sortant.
```

**Utilisée par** : [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module)

## Classes

### Actions

```python
class Actions
```

Ligne : [src/controleurs/web.py:140](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/web.py#L140)

```text
Actions de la fiche, chacune dans un processus lanceur.py dont la sortie va dans un journal par deck (dossier
temporaire du serveur), relu par la page ; une action à la fois par deck.
```

**Utilisée par** : [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]]

#### Actions.__init__

```python
def __init__(self) -> None
```

Ligne : [src/controleurs/web.py:144](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/web.py#L144)

```text
Journaux dans un dossier temporaire, effacé à l'arrêt du serveur ; aucune action en cours.
```

_Aucune utilisation relevée dans le projet._

#### Actions._journal

```python
def _journal(self, nom: str) -> Path
```

Ligne : [src/controleurs/web.py:150](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/web.py#L150)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/controleurs.web#Actions.lancer|controleurs.web.Actions.lancer]], [[Projet/Code/controleurs.web#Actions.etat|controleurs.web.Actions.etat]]

#### Actions.lancer

```python
def lancer(self, nom: str, cmd: list[str]) -> None
```

Ligne : [src/controleurs/web.py:153](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/web.py#L153)

```text
Lance lanceur.py cmd pour le deck nom, sortie dans son journal ; ValueError si une action du deck tourne encore.
```

_Aucune utilisation relevée dans le projet._

#### Actions.etat

```python
def etat(self, nom: str) -> dict[str, Any]
```

Ligne : [src/controleurs/web.py:166](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/web.py#L166)

```text
{"cmd", "texte", "fini", "code"} de la dernière action du deck ; {} s'il n'y en a pas eu.
```

_Aucune utilisation relevée dans le projet._

#### Actions.arreter

```python
def arreter(self) -> None
```

Ligne : [src/controleurs/web.py:175](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/web.py#L175)

```text
Arrête les actions encore en cours (arrêt du serveur) et efface les journaux.
```

_Aucune utilisation relevée dans le projet._

## Tests

- `tests/test_web.py`
