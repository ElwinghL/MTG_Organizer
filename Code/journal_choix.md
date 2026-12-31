---
tags: [code, module]
fichier: "src/journal_choix.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# journal_choix

`src/journal_choix.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Journal des choix faits aux écrans (équilibrage, terrains) : config/journal_choix.jsonl, une ligne JSON par
événement, jamais réécrit. Sert à croiser plus tard les choix et ce qui caractérise les decks (tâche du TODO).

Deux types de lignes, chacune avec "v" (version du schéma) :
  session : {"v", "type": "session", "id", "date" (jour), "outil", "deck", "commandant", "couleurs", "options",
             "empreinte"} : écrite une fois, au premier choix journalisé.
  choix   : {"v", "type": "choix", "session" (id), "ecran", "carte", "sens" ("ajout" | "retrait"),
             "action", "precochee", "rang", "categories"} : une ligne par carte et par décision.
Actions : cochee, ignoree (proposée, laissée décochée), bannie, coeur, decoeur (sortie du cœur), exclue,
retiree (écran deck de l'équilibrage, ou terrain imposé retiré).
Une ligne par carte (et non par écran) : compter « refusée N fois pour tel type de deck » reste un simple comptage.
```

## Utilise

- [[Projet/Code/manabase|manabase]]

## Utilisé par

- [[Projet/Code/controleurs.deck|controleurs.deck]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Classes

### Journal

```python
class Journal
```

Ligne : [src/journal_choix.py:25](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/journal_choix.py#L25)

```text
Une session d'écran (un deck, un outil) ; la ligne session n'est écrite qu'au premier choix : un
lancement sans écran ne laisse rien. ecrire(lignes) : ajout au fichier (controleurs/config.ecrire_journal).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#LandStore.__init__|controleurs.deck.LandStore.__init__]], [[Projet/Code/controleurs.deck#EqStore.__init__|controleurs.deck.EqStore.__init__]]

#### Journal.__init__

```python
def __init__(
    self,
    outil: str,
    deck: str,
    cmds: list[dict[str, Any]],
    opts: argparse.Namespace,
    ecrire: Callable[[list[dict[str, Any]]], None],
) -> None
```

Ligne : [src/journal_choix.py:29](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/journal_choix.py#L29)

```text
outil : "equilibrage" ou "terrains" ; deck : nom du deck ; cmds : cartes des commandants (identité) ; opts :
options du lancement, recopiées dans la ligne session ; ecrire : ajout de lignes au journal.
```

_Aucune utilisation relevée dans le projet._

#### Journal.choix

```python
def choix(self, ecran: str, lignes: list[dict[str, Any]]) -> None
```

Ligne : [src/journal_choix.py:43](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/journal_choix.py#L43)

```text
Note les choix faits sur un écran (ecran : nom de l'écran), précédés de la ligne session au premier
appel. lignes : [{"carte", "sens", "action", "rang", "categories", "precochee"}] ; rien à écrire si vide.
```

_Aucune utilisation relevée dans le projet._
