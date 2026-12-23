---
tags: [code, module]
fichier: "src/scryfall_bulk.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# scryfall_bulk

`src/scryfall_bulk.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
scryfall_bulk.py — modèle de l'index Scryfall : lecteur de ligne de decklist (LINE_RE) et conversion des
impressions du bulk en index (oracle et alias, jetons, images). Rien n'est lu ni téléchargé ici :
controleurs/donnees.py lit le fichier, nourrit ces fonctions et met leur résultat en cache.

Index partagé, dont chaque outil tire sa propre vue en mémoire :
  oracle[nom_en_minuscules] = {champs Oracle..., "prints": [impressions]}
  alias[nom_alternatif]     = nom Oracle (noms de saveur / noms imprimés)
```

## Fonctions et classes

- `creature_subtypes` (ligne 23) : Types de créature d'une ligne de type (Merfolk, Time Lord), face avant ; vide hors créature / Kindred.
- `make_signature` (ligne 32) : Empreinte du code et des réglages qui déterminent le contenu d'un index.
- `_price` (ligne 50) : Prix USD (non-foil, sinon foil) d'une impression, ou None.
- `front_type` (ligne 65)
- `build_shared` (ligne 69) : (oracle, alias) à partir des impressions du bulk (dict Scryfall) : cartes anglaises seulement, sans
- `add_custom_cards` (ligne 142) : Ajoute les cartes personnalisées (lues par controleurs/donnees.py) à l'index (oracle, alias).
- `build_tokens` (ligne 181) : Jetons et emblèmes, à part de l'index partagé (qui les exclut) :
- `build_prints` (ligne 215) : {(set, numéro): (nom du set, date de sortie, URL de la petite image, [[illustration_id, URL art_crop]])}.
- `missing_fields` (ligne 262) : Champs de REQUIRED_FIELDS absents de la carte (format Scryfall modifié ?).

## Tests

- `tests/test_donnees.py`
- `tests/test_equilibrage.py`
- `tests/test_scryfall_bulk.py`
- `tests/test_vault.py`
