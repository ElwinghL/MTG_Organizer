---
tags: [code, module]
fichier: "src/controleurs/tts.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.tts

`src/controleurs/tts.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
tts.py — prépare l'import d'un deck dans Tabletop Simulator, une étape à la fois.

  1. l'URL du dos de carte est copiée dans le presse-papier ;
  2. Entrée : la liste du deck (commandant, deck, sideboard, jetons) est copiée : colle-la dans l'importeur ;
  3. Entrée : s'il y en a un, la commande « playmat URL » est copiée : colle-la dans le chat TTS.

La liste est la même que dans la section « Tabletop Simulator » de la note du deck (vues/notes.py) ;
le dos et le playmat viennent de config/tts.json (entrée du deck, sinon de son identité de couleur).

Utilisation :
    lanceur.py tts                       choisit le deck dans decklist/
    lanceur.py tts Kenrith               nom (ou début de nom) d'un deck de decklist/, ou chemin
    lanceur.py tts Kenrith --commander "Kenrith, the Returned King"
    lanceur.py tts Kenrith --no-clipboard    affiche au lieu de copier
```

## Utilise

- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/controleurs.presse_papier|controleurs.presse_papier]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/esthetique|esthetique]]
- [[Projet/Code/vault_obsidian|vault_obsidian]]
- [[Projet/Code/vues.messages|vues.messages]]

## Utilisé par

- [[Projet/Code/controleurs.entrees|controleurs.entrees]]
- [[Projet/Code/controleurs.web|controleurs.web]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### choose_deck

```python
def choose_deck(files: list[Path]) -> Path
```

Ligne : [src/controleurs/tts.py:31](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/tts.py#L31)

```text
Deck choisi par son numéro dans la liste affichée ; quitte s'il n'y a aucun deck.
```

**Utilisée par** : [[Projet/Code/controleurs.tts#main|controleurs.tts.main]]

### steps

```python
def steps(deck_file: Path, explicit_commander: str | None = None) -> list[tuple[str, str | None]]
```

Ligne : [src/controleurs/tts.py:44](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/tts.py#L44)

```text
[(libellé, texte à copier)] : dos, liste, puis playmat s'il existe.
```

**Utilisée par** : [[Projet/Code/controleurs.tts#main|controleurs.tts.main]]

### parser

```python
def parser() -> argparse.ArgumentParser
```

Ligne : [src/controleurs/tts.py:82](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/tts.py#L82)

```text
Options de l'entrée « tts » (leur aide est aussi celle du menu du lanceur).
```

**Utilisée par** : [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module), [[Projet/Code/controleurs.tts#main|controleurs.tts.main]], [[Projet/Code/controleurs.web|controleurs.web]] (niveau du module)

### main

```python
def main(argv: list[str] | None = None) -> int
```

Ligne : [src/controleurs/tts.py:95](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/tts.py#L95)

```text
Entrée tts : copie le deck étape par étape pour Tabletop Simulator, Entrée entre deux étapes.
```

**Utilisée par** : [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module)

## Tests

- `tests/test_tts.py`
