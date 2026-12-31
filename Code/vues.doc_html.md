---
tags: [code, module]
fichier: "src/vues/doc_html.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# vues.doc_html

`src/vues/doc_html.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Pages HTML de la doc du projet : remplit le gabarit src/vues/web/doc/page.html avec les données d'une page
(doc_html.site). Le gabarit et doc.js font la page ; ici, seulement le remplissage de ses trois repères.
```

## Utilisé par

- [[Projet/Code/controleurs.doc|controleurs.doc]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### remplir

```python
def remplir(gabarit: str, donnees: dict[str, Any]) -> str
```

Ligne : [src/vues/doc_html.py:12](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/doc_html.py#L12)

```text
Page d'après le gabarit : titre et chemin de la racine échappés pour le HTML, données en JSON où chaque < est
écrit \u003c (le JSON reste le même, mais rien ne peut fermer le <script> qui le contient). ValueError si un
repère manque au gabarit.
```

**Utilisée par** : [[Projet/Code/controleurs.doc#ecrire_html|controleurs.doc.ecrire_html]]

## Tests

- `tests/test_doc_html.py`
