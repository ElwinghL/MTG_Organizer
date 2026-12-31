---
tags: [code, module]
fichier: "src/controleurs/doc.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.doc

`src/controleurs/doc.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Entrée « doc » : écrit la documentation du projet (README, notes du code, couverture des tests, qualité du code)
dans un dossier. La CI la lance après chaque push dans main et publie ce dossier dans la branche doc ; l'entrée
vault le recopie dans vault/Projet/. Lit le source et les rapports JSON de coverage et de ruff : ni index Scryfall
ni données de l'utilisateur.
```

## Utilise

- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/doc_html|doc_html]]
- [[Projet/Code/doc_projet|doc_projet]]
- [[Projet/Code/vues.doc_html|vues.doc_html]]
- [[Projet/Code/vues.messages|vues.messages]]

## Utilisé par

- [[Projet/Code/controleurs.entrees|controleurs.entrees]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### parser

```python
def parser() -> argparse.ArgumentParser
```

Ligne : [src/controleurs/doc.py:23](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/doc.py#L23)

```text
Options de l'entrée doc (lancée par la CI).
```

**Utilisée par** : [[Projet/Code/controleurs.doc#main|controleurs.doc.main]], [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module)

### main

```python
def main(argv: list[str] | None = None) -> None
```

Ligne : [src/controleurs/doc.py:51](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/doc.py#L51)

```text
Entrée doc : écrit dans --sortie les notes du projet et du code (README, couverture, qualité, Code/).
```

**Utilisée par** : [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module)

### ecrire_html

```python
def ecrire_html(d: Path, notes: dict[str, str], blob: str | None) -> None
```

Ligne : [src/controleurs/doc.py:89](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/doc.py#L89)

```text
Écrit la doc en pages HTML dans d : une page par note (gabarit page.html), doc.css et doc.js. Un lien vers
une note ou une ancre absente arrête l'entrée avant toute écriture.
```

**Utilisée par** : [[Projet/Code/controleurs.doc#main|controleurs.doc.main]]

## Tests

- `tests/test_doc_projet.py`

## Fonctions internes

### _vide

```python
def _vide(d: Path, option: str) -> None
```

Ligne : [src/controleurs/doc.py:46](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/doc.py#L46)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/controleurs.doc#main|controleurs.doc.main]]
