---
tags: [code, module]
fichier: "src/vues/notes.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# vues.notes

`src/vues/notes.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Vue markdown du vault Obsidian : notes de deck, de carte, de rapport, de mot-clé et de type, plan de jeu
et liens. Reçoit des données déjà lues (le contrôleur controleurs/vault.py lit et écrit les fichiers) et
l'analyse de vault_obsidian (archétypes, finisseurs, rôles) ; rend des lignes ou des textes.
```

## Utilise

- [[Projet/Code/regles_speciales|regles_speciales]]
- [[Projet/Code/vault_obsidian|vault_obsidian]]
- [[Projet/Code/vues.texte|vues.texte]]

## Fonctions et classes

- `tts_block` (ligne 72) : Section « Tabletop Simulator » de la note du deck : dos, playmat (urls, lues dans config/tts.json) et liste
- `scry_url` (ligne 106)
- `edhrec_url` (ligne 115)
- `dshow` (ligne 120)
- `synth_manabase` (ligne 124) : Synthèse markdown du rapport de manabase, lue dans les données JSON (pas dans le texte).
- `synth_sets` (ligne 201) : Synthèse markdown de l'homogénéisation, lue dans rapports/<deck>.homogeneisation.json (pas dans le texte).
- `card_link` (ligne 228) : Lien vers la note de la carte, nommée d'après le nom Scryfall : le nom de la decklist peut différer
- `card_line` (ligne 236) : Ligne de la liste d'un deck : quantité, nom (lien vers la note si --cartes), Scryfall, EDHREC.
- `print_label` (ligne 245) : « Nom du set (SET #num) » relié à la page Scryfall de l'impression.
- `report_note` (ligne 252) : Note Decks/Rapports/<deck> - rapport.md : synthèses lues dans les rapports JSON (manabase, sets : données
- `deck_note` (ligne 284) : Lignes de la note Decks/<deck>.md. hist : lancements du deck (historique) ; presentation : texte de
- `card_note` (ligne 407) : Texte de la note Cartes/<carte>.md. decks / side_decks : decks qui la jouent (sideboard seul à part) ;
- `_names` (ligne 523)
- `generate_plan` (ligne 528) : Texte de présentation généré : archétype, plan de jeu, wincon, type de jeu, points d'attention.
- `presentation_block` (ligne 693) : Présentation du deck GÉNÉRÉE automatiquement (archétype, plan de jeu, wincon, type de jeu,
- `keyword_notes` (ligne 728) : {nom de fichier : texte} des notes Mots-cles/. cr : texte des Comprehensive Rules (règle de chaque mot-clé
- `type_notes` (ligne 767) : {nom de fichier : texte} : une note par type de carte (Types/<type>.md), decks et cartes de ce type, d'après
- `creature_type_notes` (ligne 798) : {nom de fichier : texte} : une note par type de créature présent dans les decks (Types-creatures/<type>.md),

## Tests

- `tests/test_vault.py`
- `tests/test_vault_reset.py`

## Cartes particulières

### Whtz, the Bibliophile

[[Cartes/Whtz, the Bibliophile|Whtz, the Bibliophile]]

- ligne 605 : Rulebreaker, taille de deck libre
