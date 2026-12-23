---
tags: [code, module]
fichier: "src/choix_cartes.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# choix_cartes

`src/choix_cartes.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
choix_cartes.py : tes choix de cartes, gardés d'un lancement à l'autre, dans config/choix_cartes.json.

Tous les decks :
  terrains_bannis              terrains jamais gardés ni proposés (écran des terrains, touche b)
  suggestions_bannies_partout  cartes jamais suggérées par l'équilibrage (écran d'équilibrage, touche b)
Par deck ({"<deck>": ...}, nom du fichier sans .txt) :
  suggestions_bannies     jamais suggérées pour ce deck (équilibrage, touche e)
  coeur                   jamais proposées au retrait (équilibrage, touche c)
  terrains_exclus         jamais proposés en ajout (terrains, touche e)
  terrains_retires        imposés retirés de ce deck (terrains, touche r)
  terrains_deverrouilles  terrains verrouillés rendus remplaçables (terrains, touche d)
  planchers               {basique : n}, plancher fixé à la main (terrains, touche p)

Les impressions (sets favoris, interdits, bannis, impressions et jetons choisis) restent dans sets_config.json.
Le fichier se trouve à côté de sets_config.json (même dossier config/), lu et écrit par controleurs/config.py ;
ce module travaille sur le dict des choix.
```

## Fonctions et classes

- `_textes` (ligne 24)
- `_planchers` (ligne 28)
- `normalise` (ligne 32) : {clé : valeur} pour toutes les clés de KEYS (listes ou dicts vides si absentes), depuis le JSON lu. Une valeur
- `_add` (ligne 70) : Ajoute name à la liste si absente (casse ignorée) ; True si la liste a changé.
- `ajouter_partout` (ligne 78) : Choix valable pour tous les decks ; True si les choix ont changé.
- `ajouter_au_deck` (ligne 83) : Choix de ce deck seulement ; True si les choix ont changé.
- `retirer_du_coeur` (ligne 88) : Sort une carte du cœur de ce deck (casse ignorée) ; True si les choix ont changé.
- `fixer_plancher` (ligne 98) : Plancher d'un basique pour ce deck ; toujours écrit (True), comme avant.

## Tests

- `tests/test_decks_reference.py`
