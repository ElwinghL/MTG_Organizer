---
tags: [code, module]
fichier: "src/vault_obsidian.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# vault_obsidian

`src/vault_obsidian.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Génère / met à jour un vault Obsidian qui documente les decks.

Pour chaque decklist : une note <vault>/Decks/<deck>.md avec
  - commandant, identité couleur, nombre de cartes, date de mise à jour ;
  - les OPTIONS utilisées : dernière commande rejouable de chaque script (historique du lanceur) ;
  - la liste des cartes par type, chacune avec un lien Scryfall (page de la carte, où
    figurent les rulings) et un lien EDHREC ; les cartes personnalisées sont signalées ;
  - les rapports de manabase et d'impressions (rapports/<deck>.manabase.json,
    <deck>.manabase_proposee.homogeneisation.json) dans une note jointe.
Avec --cartes : une note par carte (<vault>/Cartes/<nom>.md : texte, liens, decks qui
l'utilisent, liens [[wiki]] pour le graphe Obsidian).
Avec --rulings : télécharge les rulings officiels (API Scryfall, mis en cache dans
scryfall_data/rulings_cache.json) et les recopie dans les notes de cartes (--cartes).
À chaque passage : <vault>/Types/ (une note par type de carte), <vault>/Types-creatures/ (une par type de créature), <vault>/Projet/ (doc du projet publiée par la CI : README, code, couverture, qualité) et les couleurs
du graphe (.obsidian/graph.json : code, decks, mots-clés, une couleur par type de carte) ; le vault
s'ouvre sur la vue graphique globale (.obsidian/workspace.json, à générer Obsidian fermé).

Usage :
    lanceur.py vault decklist/MonDeck.txt [autres.txt ...] [--vault vault]
                              [--cartes] [--rulings] [--commander NOM]
    lanceur.py vault --scan [DOSSIER]   # tous les decks existants (decklist/ uniquement)
    lanceur.py vault "decklist/*.txt"  # ou un dossier, ou plusieurs fichiers

--scan : reprend tous les .txt de decklist/ (ou du dossier indiqué), jamais ceux de la racine sans rien refaire. Les options sont retrouvées, par
ordre de priorité, dans l'historique du lanceur (vault/.historique.jsonl), dans la mémoire des
options du lanceur (config/lanceur.json) et, à défaut, le commandant est lu dans le rapport
de manabase (rapports/<deck>.manabase.json).
```

## Utilise

- [[Projet/Code/roles|roles]]
- [[Projet/Code/scryfall_bulk|scryfall_bulk]]

## Fonctions et classes

- `safe` (ligne 42)
- `deck_lines` (ligne 46) : Cartes du deck (q, nom, set, num), ou avec side=True celles après SIDEBOARD: / MAYBEBOARD: (hors du deck).
- `deck_token_prints` (ligne 65) : [(jeton, nom, set, num)] des jetons créés par les cartes (q, nom, set, num), un par jeton (l'importeur
- `deck_tokens` (ligne 104) : Lignes « 1 Nom (SET) num » de deck_token_prints, pour l'importeur TTS.
- `lookup` (ligne 112) : Carte de l'index d'après un nom de decklist (alias, « A / B » de Moxfield, face avant seule).
- `deck_identity` (ligne 123) : Lettres WUBRG (« C » si incolore) : celles des commandants (union), sinon, commandant inconnu, celles des
- `commander_entry` (ligne 130) : (1, nom, set, num) du commandant absent de la decklist : impression notée dans table (config/commandants.json :
- `tts_list` (ligne 140) : (lignes, cartes maison exclues) de la liste à coller dans l'importeur TTS. Format vérifié à l'import
- `type_rank` (ligne 188) : Rang de la carte dans SORT_ORDER (len(SORT_ORDER) : autre ou inconnue), d'après la face avant :
- `main_type` (ligne 197)
- `creature_types` (ligne 205) : Types de créature de la face avant (Merfolk, Time Lord), pour une créature ou une carte Kindred (ex-Tribal).
- `creature_tags` (ligne 211) : Tags des types de créature (time-lord) : sans groupe dans GRAPH_GROUPS, ils ne colorent pas la carte.
- `is_report` (ligne 221)
- `card_keywords` (ligne 230) : Mots-clés d'une carte : champ Scryfall ; pour une carte personnalisée, repérés dans le texte.
- `print_arts` (ligne 243) : Illustrations d'une carte (une ligne par face) pour les impressions de ses decks, la plus jouée
- `split_cmd` (ligne 255) : (entrée, [(option, valeur)]) à partir de la ligne de commande enregistrée : [entrée, deck, options...]
- `group_cards` (ligne 274) : ({type : [(q, nom, carte, set, num)]}, total, [introuvables]) des cartes du deck ; les commandants à part.
- `deck_keywords` (ligne 292) : {mot-clé : [noms]} des cartes du deck (le nom répété autant de fois que de lignes).
- `detect_archetypes` (ligne 331) : [(archétype, nb de cartes, [noms])] triés ; le texte du commandant compte triple.
- `known_finishers` (ligne 487) : [(catégorie, [noms])] : finisseurs connus présents dans le deck (commandants exclus), dans l'ordre de force.
- `win_groups` (ligne 531) : [(libellé, [noms])] : chaque carte du deck (hors commandant) classée dans la première famille qui la reconnaît.
- `voltron_pieces` (ligne 549) : Équipements / auras du deck triés par efficacité (bonus de force/endurance, double strike, évasion, protection).
- `detect_roles` (ligne 577) : [(rôle, [noms])] des sorts (q, nom, carte) selon ROLE_PATTERNS.
- `keyword_rule` (ligne 587) : Texte des Comprehensive Rules (cr) sur un mot-clé, en paragraphes : sa règle (701 / 702), sinon
- `refs_by_card` (ligne 627) : {note de carte: [(module, ligne, raison)]} : refs (card_refs) vues depuis les cartes.
- `resolve_card_refs` (ligne 636) : {note: nom Scryfall} des cartes citées dans le code. Arrête le script sur un lien qui ne mène à aucune
- `graph_colors` (ligne 651) : Groupes de couleur du graphe Obsidian (.obsidian/graph.json) : code d'un côté, decks et cartes de
- `graph_startup` (ligne 661) : Obsidian rouvre la disposition de .obsidian/workspace.json : la zone principale y devient un seul

## Tests

- `tests/test_equilibrage.py`
- `tests/test_vault.py`
