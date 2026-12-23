---
tags: [code, module]
fichier: "src/controleurs/atelier.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.atelier

`src/controleurs/atelier.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Atelier : lit et écrit ce que montrent l'accueil et la fiche de deck (decklist/, originaux/, rapports/,
config/decks.json) ; la logique est dans atelier.py, l'affichage dans vues/atelier.py.
```

## Utilise

- [[Projet/Code/atelier|atelier]]
- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/controleurs.outils|controleurs.outils]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/equilibrage|equilibrage]]
- [[Projet/Code/fiche|fiche]]
- [[Projet/Code/manabase|manabase]]
- [[Projet/Code/vault_obsidian|vault_obsidian]]

## Fonctions et classes

- `index` (ligne 21) : (oracle, alias, find) de l'index partagé, sans ses messages (l'écran plein terminal les recouvrirait).
- `load_card_data` (ligne 28) : atelier.aides_cartes de l'index partagé ; vides si pas de cache ou s'il est illisible.
- `aides` (ligne 41) : Aides des champs de la fiche : {"commandants", "types", "mots", "options", "valeurs"} ; cartes :
- `migrer_si_absent` (ligne 57) : Premier lancement de l'atelier : config/decks.json absent, les fiches sont tirées de la mémoire de l'ancien
- `_dossier` (ligne 67)
- `liste_decks` (ligne 71) : [{"nom", "en_cours"}] : decks de decklist/ et de originaux/ (même nom = même deck), triés ; en cours = pas
- `chemin` (ligne 79) : Liste lue par l'entrée : la liste d'origine pour la chaîne et la manabase, la liste finale sinon ; l'autre
- `dernier_passage` (ligne 94) : (date AAAA-MM-JJ, étape) du rapport JSON le plus récent du deck, ou None.
- `resume` (ligne 104) : atelier.resume de la liste du deck (decklist/, sinon originaux/).
- `fiche` (ligne 110) : Fiche du deck dans decks.json ; absente (deck arrivé après la migration) : commandant déduit comme le vault
- `enregistrer` (ligne 120) : Fiche du deck écrite dans decks.json, les autres fiches relues juste avant (rien d'écrasé).
- `creer` (ligne 127) : Nouveau deck : originaux/<nom>.txt vide (la liste se construit dans l'atelier) et sa fiche dans decks.json.
- `lignes_ajout` (ligne 136) : Lignes de la liste que l'ajout de cartes modifie : originaux/, sinon decklist/.
- `ajout` (ligne 141) : atelier.AjoutSession du deck : liste lue dans originaux/ (sinon decklist/), toujours réécrite dans

## Tests

- `tests/test_atelier.py`
- `tests/test_web.py`
