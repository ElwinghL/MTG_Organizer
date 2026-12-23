---
tags: [code, module]
fichier: "src/journal_choix.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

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

## Fonctions et classes

- `Journal` (ligne 22) : Une session d'écran (un deck, un outil) ; la ligne session n'est écrite qu'au premier choix : un
