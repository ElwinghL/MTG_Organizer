---
tags: [code, module]
fichier: "src/controleurs/donnees.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.donnees

`src/controleurs/donnees.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Contrôleur des données : seul code qui télécharge ou lit les données externes (Scryfall, Wizards, MTGJSON), tient
leurs caches dans scryfall_data/, lit les cartes maison de custom/ et connaît les dossiers decklist/ et rapports/.
Les modèles reçoivent ce qu'il charge : scryfall_bulk convertit les impressions du bulk en index, mtgjson fusionne
le complément, cartes_custom lit le texte d'une carte maison.

Entrée « Données Scryfall » (main) :

    lanceur.py scryfall              # télécharge si le cache est absent
    lanceur.py scryfall --refresh    # met à jour seulement si Scryfall a du neuf
    lanceur.py scryfall --force      # retélécharge sans condition
    lanceur.py scryfall --info       # affiche l'emplacement et l'âge du cache
    lanceur.py scryfall --sans-index # télécharge sans préparer l'index partagé
    lanceur.py scryfall --diagnostic # vérifie que l'API Scryfall répond (code 1 sinon)

Sans --sans-index, l'entrée prépare AUSSI l'index partagé (lecture du fichier compressé, une seule fois) : les
autres outils n'ont plus à l'indexer.

Deux niveaux de cache évitent tout travail inutile :
  1. le fichier bulk lui-même : `--refresh` ne retélécharge QUE si Scryfall a
     publié une version plus récente (champ updated_at, mémorisé à côté) ;
     `--force` retélécharge sans condition ;
  2. l'INDEX PARTAGÉ (get_shared_index) : le bulk n'est parsé qu'une fois pour
     tous les outils ; tant qu'il n'a pas changé (ni le code qui le convertit), l'index est rechargé en
     une seconde. Chaque outil en tire ensuite sa propre vue en mémoire.

Depuis le 20 juillet 2026 Scryfall ne fournit plus que du JSONL compressé
(champ 'jsonl_download_uri'). Bibliothèque standard uniquement.
```

## Utilise

- [[Projet/Code/cartes_custom|cartes_custom]]
- [[Projet/Code/mtgjson|mtgjson]]
- [[Projet/Code/scryfall_bulk|scryfall_bulk]]
- [[Projet/Code/vues.messages|vues.messages]]

## Fonctions et classes

- `reports_dir` (ligne 65) : <racine>/rapports (créé au besoin).
- `decklist_dir` (ligne 72) : <racine>/decklist (créé au besoin).
- `deck_files` (ligne 79) : Decklists de decklist/ (les rapports sont dans rapports/).
- `find_deck` (ligne 84) : Deck d'après un chemin existant, sinon un nom exact puis un début de nom (sans casse) dans
- `get_bulk_info` (ligne 103) : Renvoie {'url', 'size', 'updated_at'} du fichier 'default_cards'.
- `_read_meta` (ligne 123)
- `download_bulk_file` (ligne 130) : Télécharge le bulk si absent.
- `art_search` (ligne 202) : (date, {(set, numéro)}) des impressions dont l'illustration porte l'étiquette Scryfall art:<mot>
- `scryfall_fuzzy_name` (ligne 244) : Dernier recours : demande à l'API Scryfall (1 requête, uniquement pour
- `download_comp_rules` (ligne 263) : Texte des Comprehensive Rules (fichier TXT de Wizards), en cache dans scryfall_data/.
- `download_rulings` (ligne 302) : Télécharge le bulk « rulings » de Scryfall (UN seul fichier pour toutes les cartes)
- `lire_historique` (ligne 387) : Lancements historisés d'un fichier .historique.jsonl (un objet JSON par ligne), lus par la chaîne et le vault.
- `ecrire_texte` (ligne 414) : Écrit text (UTF-8) dans path sans jamais laisser un fichier vide ou coupé (Ctrl+C, plantage, disque plein) :
- `_bulk_fingerprint` (ligne 431)
- `_index_path` (ligne 436)
- `load_index` (ligne 440) : Renvoie l'index mis en cache, ou None s'il est absent / périmé (bulk modifié, ou code/réglages différents).
- `save_index` (ligne 464)
- `bulk_cards` (ligne 477) : Impressions du bulk (dict Scryfall), une par ligne du fichier JSONL gzippé (ou d'un tableau JSON écrit
- `_shared_raw` (ligne 496)
- `load_custom_cards` (ligne 513) : ({clé: info}, [erreurs]) des cartes maison : tous les .txt du dossier (hors _*.txt), relus à chaque
- `shared_signature` (ligne 531) : Signature de l'index partagé : le code qui le construit (un changement de ce code le rend périmé).
- `_index_key` (ligne 542) : Tout ce dont dépend l'index rendu : bulk, code, complément MTGJSON et fichiers de custom/.
- `get_shared_index` (ligne 554) : Renvoie (oracle, alias) + complément MTGJSON + cartes personnalisées. Reconstruit seulement si le bulk a
- `get_token_index` (ligne 611) : (links, prints) des jetons, voir scryfall_bulk.build_tokens. Reconstruit seulement si le bulk a changé.
- `get_print_index` (ligne 624) : Index de scryfall_bulk.build_prints. Reconstruit seulement si le bulk a changé.
- `_mtgjson_get` (ligne 647)
- `_mtgjson_get_json` (ligne 655)
- `load_complement` (ligne 660) : Le complément {"version", "cartes"}, ou None s'il n'a jamais été construit.
- `ensure_complement` (ligne 671) : Construit le complément s'il est absent ; avec refresh, le reconstruit si MTGJSON a une nouvelle version ;
- `diagnostic` (ligne 704) : Vérifie, sans rien télécharger, que tout ce que le projet utilise chez Scryfall répond.
- `scryfall_parser` (ligne 787) : Options de l'entrée « scryfall » (leur aide est aussi celle du menu du lanceur).
- `main` (ligne 809) : Entrée « Données Scryfall » du lanceur : téléchargement (--refresh, --force), --info, --diagnostic.

## Tests

- `tests/test_apercu.py`
- `tests/test_atelier.py`
- `tests/test_cartes_custom.py`
- `tests/test_chaine.py`
- `tests/test_donnees.py`
- `tests/test_equilibrage.py`
- `tests/test_fiche.py`
- `tests/test_illustration.py`
- `tests/test_impressions.py`
- `tests/test_mtgjson.py`
- `tests/test_relance.py`
- `tests/test_tts.py`
- `tests/test_vault.py`
- `tests/test_vault_reset.py`
- `tests/test_web.py`
