---
tags: [code, module]
fichier: "src/controleurs/vault.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.vault

`src/controleurs/vault.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Vault Obsidian (entrée « vault », usage : docstring de vault_obsidian.py) : lit les decklists, l'historique des
lancements, les rapports, la config et le source, récupère les rulings, et écrit les notes que vault_obsidian rend.
```

## Utilise

- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/doc_projet|doc_projet]]
- [[Projet/Code/esthetique|esthetique]]
- [[Projet/Code/vault_obsidian|vault_obsidian]]
- [[Projet/Code/vues.messages|vues.messages]]
- [[Projet/Code/vues.notes|vues.notes]]

## Fonctions et classes

- `parse_deck` (ligne 38) : Cartes du deck (q, nom, set, num), ou avec side=True celles après SIDEBOARD: / MAYBEBOARD: (hors du deck).
- `moxfield_links` (ligne 43) : Liens decklist -> Moxfield (config/moxfield.json, {nom du deck: URL}, écrit par l'écriture sûre : jamais coupé).
- `deck_commander` (ligne 56) : ([noms], [cartes]) des commandants (un, ou deux partenaires « A ; B ») : donnés, sinon la fiche du deck
- `last_manabase_cmd` (ligne 89) : Dernier lancement de la chaîne ou de la manabase sur ce deck (historique du lanceur), ou None.
- `tts_urls` (ligne 101) : {"dos": URL, "playmat": URL} de config/tts.json : entrée du deck, sinon de son identité
- `load_history` (ligne 117) : Lancements du lanceur concernant ce deck (vault/.historique.jsonl, et celui du vault demandé).
- `load_report_json` (ligne 129) : Données d'un rapports/<deck>.*.json ; une version inconnue arrête le script (format changé :
- `load_manabase_json` (ligne 141)
- `read_presentation` (ligne 145) : Texte de config/presentations/<deck>.md (notes personnelles de la présentation), ou None.
- `deck_prints` (ligne 154) : {nom Scryfall: {deck: (set, numéro)}} : impression jouée par chaque deck, sideboard compris.
- `deck_membership` (ligne 166) : Appartenance calculée sur TOUTES les decklists (pas seulement celles du lancement) :
- `_api_wait` (ligne 198) : Cadence globale (tous fils confondus) : une requête toutes les 0,15 s au plus.
- `fetch_rulings` (ligne 207) : Rulings d'une carte : bulk Scryfall d'abord (instantané), sinon API carte par carte
- `code_files` (ligne 266) : Modules documentés dans Code/ (et lus pour les liens vers les cartes) : tout src/, sous-dossiers compris
- `module_name` (ligne 272) : Nom de la note Code/ d'un fichier : chemin relatif à src/ avec des points (controleurs.vault), pour que
- `card_refs` (ligne 281) : {module: [(ligne, note de carte, raison)]} lus dans les commentaires « # [[Cartes/<note>]] : raison » :
- `code_notes` (ligne 295) : {module: note Projet/Code/<module>.md} lues dans le source : docstring, modules du projet importés
- `recopie_doc` (ligne 380) : Remplace <vault>/Projet/ par la branche doc que la CI publie après chaque push dans main (README, notes du
- `_write_notes` (ligne 407)
- `write_keyword_notes` (ligne 413)
- `write_type_notes` (ligne 419)
- `write_creature_type_notes` (ligne 425)
- `_update_obsidian_json` (ligne 431) : Relit un réglage Obsidian (.obsidian/*.json), le modifie (change : dict -> dict) et le réécrit ; illisible :
- `write_graph_colors` (ligne 442)
- `write_graph_startup` (ligne 446)
- `parser` (ligne 452) : Options de l'entrée « vault » (leur aide est aussi celle du menu du lanceur).
- `main` (ligne 495)

## Tests

- `tests/test_apercu.py`
- `tests/test_atelier.py`
- `tests/test_doc_projet.py`
- `tests/test_fiche.py`
- `tests/test_isolation.py`
- `tests/test_lecture_decklist.py`
- `tests/test_relance.py`
- `tests/test_tts.py`
- `tests/test_vault.py`
- `tests/test_vault_reset.py`
- `tests/test_web.py`
