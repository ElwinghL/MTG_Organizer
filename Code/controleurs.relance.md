---
tags: [code, module]
fichier: "src/controleurs/relance.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.relance

`src/controleurs/relance.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Relance de tous les decks de decklist/ (entrée relance) : la chaîne de chaque deck, en parallèle sans écrans.

Les modèles gardent un état de module (identité couleur de la manabase, réglages des impressions) : chaque deck
tourne dans son propre processus (lanceur.py chaine). Ces processus n'écrivent que les fichiers de leur deck
(rapports/) ; ce qui est commun à plusieurs decks (config/commandants.json, notes de cartes du vault) est écrit
ensuite par ce processus, un deck après l'autre.
```

## Utilise

- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/controleurs.memoire|controleurs.memoire]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/fiche|fiche]]
- [[Projet/Code/vues.messages|vues.messages]]

## Utilisé par

- [[Projet/Code/controleurs.entrees|controleurs.entrees]]
- [[Projet/Code/controleurs.web|controleurs.web]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### parser

```python
def parser() -> argparse.ArgumentParser
```

Ligne : [src/controleurs/relance.py:53](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/relance.py#L53)

```text
Options de l'entrée « relance » (leur aide est aussi celle du menu du lanceur).
```

**Utilisée par** : [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module), [[Projet/Code/controleurs.relance#relance|controleurs.relance.relance]]

### deck_command

```python
def deck_command(path: Path, full: list[str], *, interactif: bool, sans_equilibrage: bool) -> list[str]
```

Ligne : [src/controleurs/relance.py:78](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/relance.py#L78)

```text
Options de la chaîne pour un deck : écrans seulement si interactif.
```

**Utilisée par** : [[Projet/Code/controleurs.relance#en_parallele|controleurs.relance.en_parallele]], [[Projet/Code/controleurs.relance#relance|controleurs.relance.relance]], [[Projet/Code/controleurs.relance#un_par_un|controleurs.relance.un_par_un]]

### degre

```python
def degre(n: int, cpus: int, memoire: int | None) -> int
```

Ligne : [src/controleurs/relance.py:89](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/relance.py#L89)

```text
Decks lancés à la fois : un par processeur, 1 Go par chaîne (pic mesuré : 0,9 Go, optimiseur compris) en
laissant 1 Go au reste du PC ; un seul si la mémoire est inconnue.
```

**Utilisée par** : [[Projet/Code/controleurs.relance#en_parallele|controleurs.relance.en_parallele]]

### planifier

```python
def planifier(a: argparse.Namespace) -> Plan
```

Ligne : [src/controleurs/relance.py:97](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/relance.py#L97)

```text
[(deck, mention, options)] des decks de decklist/ retenus par --seulement / --sauf ; arrêt sans
config/decks.json (tous les decks repartiraient sans option et decklist/ et le vault seraient réécrits ainsi).
```

**Utilisée par** : [[Projet/Code/controleurs.relance#relance|controleurs.relance.relance]]

### lancer_deck

```python
def lancer_deck(cmd: list[str], journal: Path) -> int
```

Ligne : [src/controleurs/relance.py:128](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/relance.py#L128)

```text
Chaîne d'un deck dans son propre processus, sortie dans journal ; rend le code de sortie.
```

**Utilisée par** : [[Projet/Code/controleurs.relance#en_parallele|controleurs.relance.en_parallele]]

### en_parallele

```python
def en_parallele(plan: Plan, a: argparse.Namespace) -> tuple[Resultats, bool]
```

Ligne : [src/controleurs/relance.py:144](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/relance.py#L144)

```text
Chaîne sans écrans ni impressions de chaque deck, plusieurs à la fois ; rend {deck: statut}.
```

**Utilisée par** : [[Projet/Code/controleurs.relance#relance|controleurs.relance.relance]]

### relance

```python
def relance(argv: list[str]) -> int
```

Ligne : [src/controleurs/relance.py:180](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/relance.py#L180)

```text
Entrée relance : relance la chaîne (ou les impressions) sur les decks planifiés ; 1 s'il n'y en a aucun.
```

**Utilisée par** : [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module)

### finir

```python
def finir(plan: Plan, res: Resultats, a: argparse.Namespace) -> tuple[Resultats, str]
```

Ligne : [src/controleurs/relance.py:228](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/relance.py#L228)

```text
Impressions de chaque deck réussi, l'un après l'autre (config/commandants.json est commun), puis le vault de
tous ces decks en une fois (notes de cartes communes). Rend (res, statut du vault : « ok » s'il n'avait rien à
faire).
```

**Utilisée par** : [[Projet/Code/controleurs.relance#relance|controleurs.relance.relance]]

### un_par_un

```python
def un_par_un(plan: Plan, a: argparse.Namespace) -> tuple[Resultats, bool]
```

Ligne : [src/controleurs/relance.py:266](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/relance.py#L266)

```text
Relance avec écrans : chaque deck dans ce processus, l'un après l'autre (vault compris).
```

**Utilisée par** : [[Projet/Code/controleurs.relance#relance|controleurs.relance.relance]]

## Tests

- `tests/test_equilibrage.py`
- `tests/test_relance.py`
