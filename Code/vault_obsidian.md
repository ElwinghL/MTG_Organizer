---
tags: [code, module]
fichier: "src/vault_obsidian.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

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

- [[Projet/Code/erreurs|erreurs]]
- [[Projet/Code/roles|roles]]
- [[Projet/Code/scryfall_bulk|scryfall_bulk]]

## Utilisé par

- [[Projet/Code/apercu_prints|apercu_prints]]
- [[Projet/Code/controleurs.apercu|controleurs.apercu]]
- [[Projet/Code/controleurs.atelier|controleurs.atelier]]
- [[Projet/Code/controleurs.outils|controleurs.outils]]
- [[Projet/Code/controleurs.tts|controleurs.tts]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/vues.doc_code|vues.doc_code]]
- [[Projet/Code/vues.notes|vues.notes]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### safe

```python
def safe(name)
```

Ligne : [src/vault_obsidian.py:41](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L41)

```text
Nom de carte utilisable comme nom de fichier de note (caractères interdits par Obsidian remplacés par -).
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]], [[Projet/Code/controleurs.vault#_notes_cartes|controleurs.vault._notes_cartes]], [[Projet/Code/vault_obsidian#resolve_card_refs|vault_obsidian.resolve_card_refs]], [[Projet/Code/vues.notes#card_link|vues.notes.card_link]], [[Projet/Code/vues.notes#report_note|vues.notes.report_note]], [[Projet/Code/vues.notes#_mots_cles_du_deck|vues.notes._mots_cles_du_deck]], [[Projet/Code/vues.notes#_carte_entete|vues.notes._carte_entete]], [[Projet/Code/vues.notes#_carte_code_et_commentaires|vues.notes._carte_code_et_commentaires]], [[Projet/Code/vues.notes#_carte_decks|vues.notes._carte_decks]], [[Projet/Code/vues.notes#keyword_notes|vues.notes.keyword_notes]], [[Projet/Code/vues.notes#_note_de_type|vues.notes._note_de_type]], [[Projet/Code/vues.notes#type_notes|vues.notes.type_notes]], [[Projet/Code/vues.notes#creature_type_notes|vues.notes.creature_type_notes]]

### deck_lines

```python
def deck_lines(text, *, side=False)
```

Ligne : [src/vault_obsidian.py:46](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L46)

```text
Cartes du deck (q, nom, set, num), ou avec side=True celles après SIDEBOARD: / MAYBEBOARD: (hors du deck).
```

**Utilisée par** : [[Projet/Code/controleurs.vault#parse_deck|controleurs.vault.parse_deck]]

### deck_token_prints

```python
def deck_token_prints(entries, find, links, prints, forced=None, regles=None)
```

Ligne : [src/vault_obsidian.py:65](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L65)

```text
[(jeton, nom, set, num)] des jetons créés par les cartes (q, nom, set, num), un par jeton (l'importeur
TTS en crée un exemplaire par jeton). Impression : celle forcée dans les préférences (« jetons »), sinon,
parmi les impressions du meilleur niveau des réglages esthétiques (regles : esthetique.Regles), le set de
jetons d'un set du deck (« tcmm » pour CMM), le plus utilisé d'abord, sinon celle que Scryfall lie à la
carte. Cartes sans set : première impression connue de la carte.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#all_tokens|controleurs.apercu.all_tokens]], [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]], [[Projet/Code/vault_obsidian#deck_tokens|vault_obsidian.deck_tokens]]

### deck_tokens

```python
def deck_tokens(entries, find, links, prints, forced=None, regles=None)
```

Ligne : [src/vault_obsidian.py:104](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L104)

```text
Lignes « 1 Nom (SET) num » de deck_token_prints, pour l'importeur TTS.
```

**Utilisée par** : [[Projet/Code/controleurs.tts#steps|controleurs.tts.steps]], [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]]

### lookup

```python
def lookup(oracle, alias, n)
```

Ligne : [src/vault_obsidian.py:112](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L112)

```text
Carte de l'index d'après un nom de decklist (alias, « A / B » de Moxfield, face avant seule).
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#main|controleurs.apercu.main]], [[Projet/Code/controleurs.atelier#index|controleurs.atelier.index]], [[Projet/Code/controleurs.outils#fiches|controleurs.outils.fiches]], [[Projet/Code/controleurs.tts#steps|controleurs.tts.steps]], [[Projet/Code/controleurs.vault#_index_a_jour|controleurs.vault._index_a_jour]]

### deck_identity

```python
def deck_identity(ccards, cards)
```

Ligne : [src/vault_obsidian.py:123](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L123)

```text
Lettres WUBRG (« C » si incolore) : celles des commandants (union), sinon, commandant inconnu, celles des
non-terrains du deck (même déduction que manabase.py). cards peut contenir None (carte introuvable).
```

**Utilisée par** : [[Projet/Code/controleurs.tts#steps|controleurs.tts.steps]], [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]]

### commander_entry

```python
def commander_entry(stem, commander, table)
```

Ligne : [src/vault_obsidian.py:130](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L130)

```text
(1, nom, set, num) du commandant absent de la decklist : impression notée dans table (config/commandants.json :
homogénéisation de la chaîne avec --commander, ou choix sur la page d'aperçu), sinon sans impression.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]], [[Projet/Code/controleurs.vault#_notes_cartes|controleurs.vault._notes_cartes]], [[Projet/Code/vault_obsidian#tts_list|vault_obsidian.tts_list]]

### tts_list

```python
def tts_list(commanders, cards, find, side=(), tokens=(), stem=None, table=None)
```

Ligne : [src/vault_obsidian.py:140](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L140)

```text
(lignes, cartes maison exclues) de la liste à coller dans l'importeur TTS. Format vérifié à l'import
(tests/tts/FORMAT.md) : en-têtes Arena Commander / Deck / Sideboard, un bloc chacun ; le commandant
arrive alors dans une pile à part ; les jetons, rangés par type, vont dans le bloc Sideboard.
Deck et sideboard sont triés par type (SORT_ORDER). table : impressions des commandants (commander_entry).
```

**Utilisée par** : [[Projet/Code/controleurs.tts#steps|controleurs.tts.steps]], [[Projet/Code/vues.notes#tts_block|vues.notes.tts_block]]

### type_rank

```python
def type_rank(c)
```

Ligne : [src/vault_obsidian.py:188](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L188)

```text
Rang de la carte dans SORT_ORDER (len(SORT_ORDER) : autre ou inconnue), d'après la face avant :
une créature-artefact est une créature, un artefact-terrain un terrain, un MDFC rituel // terrain un rituel.
```

**Utilisée par** : [[Projet/Code/apercu_prints#deck_page|apercu_prints.deck_page]], [[Projet/Code/vault_obsidian#tts_list|vault_obsidian.tts_list]]

### main_type

```python
def main_type(c)
```

Ligne : [src/vault_obsidian.py:197](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L197)

```text
Type principal de la face avant (Land, Creature...), « Autre » si aucun ne figure dans la liste.
```

**Utilisée par** : [[Projet/Code/vault_obsidian#deck_identity|vault_obsidian.deck_identity]], [[Projet/Code/vault_obsidian#group_cards|vault_obsidian.group_cards]], [[Projet/Code/vues.notes#_carte_entete|vues.notes._carte_entete]], [[Projet/Code/vues.notes#type_notes|vues.notes.type_notes]]

### creature_types

```python
def creature_types(c)
```

Ligne : [src/vault_obsidian.py:206](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L206)

```text
Types de créature de la face avant (Merfolk, Time Lord), pour une créature ou une carte Kindred (ex-Tribal).
Un changelin maison garde ses types écrits (printed_type) : Shapeshifter sert à le retrouver.
```

**Utilisée par** : [[Projet/Code/vault_obsidian#creature_tags|vault_obsidian.creature_tags]], [[Projet/Code/vues.notes#_carte_entete|vues.notes._carte_entete]], [[Projet/Code/vues.notes#creature_type_notes|vues.notes.creature_type_notes]]

### creature_tags

```python
def creature_tags(c)
```

Ligne : [src/vault_obsidian.py:212](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L212)

```text
Tags des types de créature (time-lord) : sans groupe dans GRAPH_GROUPS, ils ne colorent pas la carte.
```

**Utilisée par** : [[Projet/Code/vues.notes#_carte_entete|vues.notes._carte_entete]]

### is_report

```python
def is_report(path)
```

Ligne : [src/vault_obsidian.py:222](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L222)

```text
Vrai pour un rapport (manabase, homogénéisation, sets choisis) ou un fichier du dossier rapports/, à ne pas lire comme un deck.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_decks_a_traiter|controleurs.vault._decks_a_traiter]], [[Projet/Code/controleurs.vault#main|controleurs.vault.main]]

### card_keywords

```python
def card_keywords(c, all_kw)
```

Ligne : [src/vault_obsidian.py:232](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L232)

```text
Mots-clés d'une carte : champ Scryfall ; pour une carte personnalisée, repérés dans le texte.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#deck_membership|controleurs.vault.deck_membership]], [[Projet/Code/controleurs.vault#main|controleurs.vault.main]], [[Projet/Code/vault_obsidian#deck_keywords|vault_obsidian.deck_keywords]], [[Projet/Code/vues.notes#_carte_entete|vues.notes._carte_entete]]

### print_arts

```python
def print_arts(by_deck, pindex)
```

Ligne : [src/vault_obsidian.py:245](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L245)

```text
Illustrations d'une carte (une ligne par face) pour les impressions de ses decks, la plus jouée
d'abord ; une illustration reprise par plusieurs impressions (réimpression) n'apparaît qu'une fois.
```

**Utilisée par** : [[Projet/Code/vues.notes#_carte_scryfall|vues.notes._carte_scryfall]]

### split_cmd

```python
def split_cmd(cmd)
```

Ligne : [src/vault_obsidian.py:257](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L257)

```text
(entrée, [(option, valeur)]) à partir de la ligne de commande enregistrée : [entrée, deck, options...]
depuis la refonte du lanceur, [python, chemin/script.py, deck, options...] avant (« chaine.py » -> « chaine »).
```

**Utilisée par** : [[Projet/Code/controleurs.vault#deck_commander|controleurs.vault.deck_commander]], [[Projet/Code/controleurs.vault#last_manabase_cmd|controleurs.vault.last_manabase_cmd]], [[Projet/Code/vues.notes#_options_utilisees|vues.notes._options_utilisees]]

### group_cards

```python
def group_cards(cards, find, commanders)
```

Ligne : [src/vault_obsidian.py:276](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L276)

```text
({type : [(q, nom, carte, set, num)]}, total, [introuvables]) des cartes du deck ; les commandants à part.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]]

### deck_keywords

```python
def deck_keywords(groups, all_kw)
```

Ligne : [src/vault_obsidian.py:294](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L294)

```text
{mot-clé : [noms]} des cartes du deck (le nom répété autant de fois que de lignes).
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]]

### detect_archetypes

```python
def detect_archetypes(allc, ccards, deck_kw)
```

Ligne : [src/vault_obsidian.py:333](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L333)

```text
[(archétype, nb de cartes, [noms])] triés ; le texte du commandant compte triple.
Les terrains ne comptent que pour gates / landfall (leurs effets de terrain ne définissent pas le plan).
```

**Utilisée par** : [[Projet/Code/vues.notes#generate_plan|vues.notes.generate_plan]]

### known_finishers

```python
def known_finishers(allc, ccards)
```

Ligne : [src/vault_obsidian.py:489](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L489)

```text
[(catégorie, [noms])] : finisseurs connus présents dans le deck (commandants exclus), dans l'ordre de force.
```

**Utilisée par** : [[Projet/Code/vues.notes#_victoire|vues.notes._victoire]]

### win_groups

```python
def win_groups(allc, ccards, exclude=())
```

Ligne : [src/vault_obsidian.py:539](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L539)

```text
[(libellé, [noms])] : chaque carte du deck (hors commandant) classée dans la première famille qui la reconnaît.
Seule la famille « vous gagnez la partie » inclut les terrains.
```

**Utilisée par** : [[Projet/Code/vues.notes#_victoire|vues.notes._victoire]]

### voltron_pieces

```python
def voltron_pieces(allc)
```

Ligne : [src/vault_obsidian.py:559](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L559)

```text
Équipements / auras du deck triés par efficacité (bonus de force/endurance, double strike, évasion, protection).
```

**Utilisée par** : [[Projet/Code/vault_obsidian#detect_archetypes|vault_obsidian.detect_archetypes]]

### detect_roles

```python
def detect_roles(spells)
```

Ligne : [src/vault_obsidian.py:587](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L587)

```text
[(rôle, [noms])] des sorts (q, nom, carte) selon ROLE_PATTERNS.
```

**Utilisée par** : [[Projet/Code/vues.notes#presentation_block|vues.notes.presentation_block]]

### keyword_rule

```python
def keyword_rule(cr, name)
```

Ligne : [src/vault_obsidian.py:597](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L597)

```text
Texte des Comprehensive Rules (cr) sur un mot-clé, en paragraphes : sa règle (701 / 702), sinon
son entrée du glossaire, sinon la règle 207.2c s'il est un mot de capacité ; None si rien.
```

**Utilisée par** : [[Projet/Code/vues.notes#keyword_notes|vues.notes.keyword_notes]]

### refs_by_card

```python
def refs_by_card(refs)
```

Ligne : [src/vault_obsidian.py:637](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L637)

```text
{note de carte: [(module, ligne, raison)]} : refs (card_refs) vues depuis les cartes.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_notes_cartes|controleurs.vault._notes_cartes]], [[Projet/Code/vues.doc_code#note_module|vues.doc_code.note_module]]

### resolve_card_refs

```python
def resolve_card_refs(by_card, find)
```

Ligne : [src/vault_obsidian.py:646](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L646)

```text
{note: nom Scryfall} des cartes citées dans le code. EntreeInvalideError sur un lien qui ne mène à aucune
note : nom inconnu de l'index, ou écrit autrement que le nom du fichier de la note (casse, « // »).
```

**Utilisée par** : [[Projet/Code/controleurs.vault#_notes_cartes|controleurs.vault._notes_cartes]]

### graph_colors

```python
def graph_colors(cfg)
```

Ligne : [src/vault_obsidian.py:663](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L663)

```text
Groupes de couleur du graphe Obsidian (.obsidian/graph.json) : code d'un côté, decks et cartes de
l'autre. Garde les autres réglages et groupes de l'utilisateur.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#write_graph_colors|controleurs.vault.write_graph_colors]]

### graph_startup

```python
def graph_startup(cfg)
```

Ligne : [src/vault_obsidian.py:673](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vault_obsidian.py#L673)

```text
Obsidian rouvre la disposition de .obsidian/workspace.json : la zone principale y devient un seul
onglet, la vue graphique globale (panneaux latéraux gardés), pour que le vault s'ouvre sur le graphe.
```

**Utilisée par** : [[Projet/Code/controleurs.vault#write_graph_startup|controleurs.vault.write_graph_startup]]

## Tests

- `tests/test_equilibrage.py`
- `tests/test_mtgjson.py`
- `tests/test_vault.py`
