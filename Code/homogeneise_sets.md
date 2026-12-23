---
tags: [code, module]
fichier: "src/homogeneise_sets.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# homogeneise_sets

`src/homogeneise_sets.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Homogénéise les extensions (sets) d'une decklist Magic en utilisant le
"Bulk Data" de Scryfall : un unique fichier JSONL compressé en gzip
contenant TOUTES les impressions de TOUTES les cartes. Un seul
téléchargement, puis tout le calcul (recherche des impressions, set-cover)
se fait en local, sans aucune autre requête API -> plus aucun risque de
rate-limit (HTTP 429).

Depuis le 20 juillet 2026, Scryfall ne distribue plus ses bulk data qu'au
format JSONL gzippé (via le champ 'jsonl_download_uri'), le script est
adapté en conséquence : décompression + parsing en streaming, ligne par
ligne, sans jamais charger tout le fichier en mémoire d'un coup.

Principe (set-cover glouton) :
  1. Télécharge (une fois, puis cache sur disque) le fichier "default_cards"
     de Scryfall : une entrée par impression de chaque carte existante.
  2. Indexe localement, par nom de carte, toutes les impressions disponibles.
  3. Sépare pour chaque carte : impressions "autorisées" (hors BANNED_SETS)
     et impressions "de repli" (dans BANNED_SETS, utilisées SEULEMENT si
     aucune impression autorisée n'existe pour cette carte).
  4. Set-cover glouton sur les sets autorisés : à chaque étape, choisit le
     set qui couvre le plus de cartes encore non couvertes, jusqu'à épuisement.
  5. Pour les cartes restées non couvertes : second set-cover glouton, mais
     cette fois sur leurs impressions "de repli" uniquement (donc le moins
     de sets bannis possible, et seulement quand il n'y a pas le choix).

USAGE
-----
    lanceur.py homogeneise deck_filtre.txt

Fichiers écrits par controleurs/deck.py à partir de ce que rend homogenise() :
    - rapports/deck_filtre.sets_choisis.txt: sets retenus (autorisés + repli), et
      combien de cartes chacun couvre
    - rapports/deck_filtre.rapport.txt      : détail carte par carte
    - rapports/deck_filtre.homogeneisation.json : mêmes données en JSON (lu par le vault)
    - decklist/<même nom que l'entrée> : decklist mise à jour, prête pour Moxfield

Le fichier bulk (~400-600 Mo, ~100k+ cartes) est mis en cache dans
./scryfall_default_cards.json après le premier téléchargement — les lancements
suivants sont donc quasi instantanés (pas de retéléchargement, sauf --refresh).

Aucune dépendance externe (urllib + json suffisent).
```

## Utilise

- [[Projet/Code/esthetique|esthetique]]
- [[Projet/Code/scryfall_bulk|scryfall_bulk]]
- [[Projet/Code/sets_config|sets_config]]

## Fonctions et classes

- `is_foil_only` (ligne 87)
- `classement` (ligne 92) : (rang, faveur, raison) d'une impression : rang du pool (0 retenue, 1 second choix, 2 set banni, 3 dernier
- `apply_config` (ligne 122) : Sets, impressions et réglages esthétiques de config/sets_config.json dans les réglages du module. Relue à
- `build_index` (ligne 158) : Vue 'impressions' de l'index partagé (le bulk n'est parsé qu'une fois,
- `pick_forced_basic` (ligne 283) : Numéro de collection de l'impression de basique du set imposé
- `current_print_ok` (ligne 298) : Impression du deck déjà dans le set choisi : gardée si elle est retenue par les réglages de build_index
- `lookup_prints` (ligne 314) : Renvoie {set_code: collector_number} pour une carte de la decklist,
- `oracle_key` (ligne 341) : Clé des tables par carte (FORCED_PRINTS, LAND_NAMES...) : nom Scryfall en minuscules,
- `resolve_alias` (ligne 348) : Renvoie le nom Oracle actuel si card_name est un alias connu, sinon None.
- `suggest_similar_names` (ligne 357) : Suggère des noms proches dans l'index quand une carte est introuvable
- `_strip_markers` (ligne 370) : Retire les marqueurs Moxfield de fin de ligne (*F* foil, *E* etched...).
- `merge_duplicate_lines` (ligne 375) : Fusionne les lignes du deck principal qui désignent la même impression (même texte après
- `pop_commander` (ligne 399) : (ligne du commandant, autres lignes) : le commandant est homogénéisé avec le deck mais ne va pas
- `parse_lines` (ligne 412) : Lignes d'une decklist (texte déjà lu par le contrôleur).
- `reuse_sets` (ligne 435) : Cartes pas encore placées qui existent dans un set déjà utilisé (impressions imposées,
- `greedy_set_cover` (ligne 448) : Set-cover glouton : le set qui couvre le plus de cartes restantes d'abord ; à égalité, celui des impressions
- `get_shared_index_cached` (ligne 479) : Oracle déjà chargé par build_index() (évite de relire l'index).
- `choose_coverage` (ligne 484) : Choix du set de chaque carte : sets préférés, sets déjà utilisés, set-cover glouton, puis repli sur
- `restrict_to_motif` (ligne 558) : (candidates, cartes restreintes) : une carte qui a des impressions motif retenues (MOTIF_OK) ne garde
- `illustration_report` (ligne 570) : Lignes du rapport d'arbitrage de --illustration. with_m / without_m : résultats de choose_coverage
- `report_data` (ligne 626) : Rapport d'homogénéisation en données (sérialisable en JSON) : vues/texte.py en tire sets_choisis.txt et
- `parser` (ligne 650) : Options de l'homogénéisation (lues par controleurs/deck.py).
- `texte_config` (ligne 682) : Réglages des sets affichés en tête de l'homogénéisation (par controleurs/deck.py, config appliquée).
- `homogenise` (ligne 693) : Homogénéise une liste (text : contenu déjà lu, stem : nom du deck pour le rapport ; a : parser()). Rend un
- `bilan_final` (ligne 934) : Message de fin, en [(niveau, texte)] (décomptes, basiques) ; controleurs/deck.py l'affiche, puis les liens

## Tests

- `tests/test_apercu.py`
- `tests/test_esthetique.py`
- `tests/test_esthetique_reference.py`
- `tests/test_fusion_lignes.py`
- `tests/test_illustration.py`
- `tests/test_impressions.py`
- `tests/test_lecture_decklist.py`

## Cartes particulières

### Bojuka Bog

[[Cartes/Bojuka Bog|Bojuka Bog]]

- ligne 73 : noms alternatifs LTC (Fangorn Forest, Barrow-Downs, The Dead Marshes)

### Owlbear

[[Cartes/Owlbear|Owlbear]]

- ligne 845 : lisible ( : AFR 331 showcase de l'export Moxfield gardée au lieu d'AFR 198)

### Urborg, Tomb of Yawgmoth

[[Cartes/Urborg, Tomb of Yawgmoth|Urborg, Tomb of Yawgmoth]]

- ligne 73 : noms alternatifs LTC (Fangorn Forest, Barrow-Downs, The Dead Marshes)

### Yavimaya, Cradle of Growth

[[Cartes/Yavimaya, Cradle of Growth|Yavimaya, Cradle of Growth]]

- ligne 73 : noms alternatifs LTC (Fangorn Forest, Barrow-Downs, The Dead Marshes)
