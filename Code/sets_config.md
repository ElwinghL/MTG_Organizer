---
tags: [code, module]
fichier: "src/sets_config.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# sets_config

`src/sets_config.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
sets_config.py — gère les sets FAVORIS, DÉCONSEILLÉS (« interdits ») et BANNIS de l'homogénéisation.

Fichier de configuration : <racine>/config/sets_config.json (créé au premier usage),
lu par homogeneise_sets.py à chaque lancement.

  favoris   : sets privilégiés (le premier de la liste gagne). Leurs impressions
              passent avant le set-cover, même si leur cadre est « spécial ».
  interdits : sets déconseillés, utilisés en tout dernier recours seulement.
  bannis    : sets évités plus encore que les « interdits » : utilisés seulement
              si une carte n'existe NULLE PART ailleurs (dernier recours absolu).
  terrains  : set imposé pour les terrains de base (et prioritaire pour les autres).
  esthetique : réglages esthétiques des impressions (bordure, cadre...), voir esthetique.py.

Utilisation :
    lanceur.py sets liste
    lanceur.py sets favori ajouter sos sta [--position 1]
    lanceur.py sets favori retirer sta
    lanceur.py sets interdit ajouter tmc msc
    lanceur.py sets interdit retirer tmc
    lanceur.py sets banni ajouter sld
    lanceur.py sets banni retirer sld
    lanceur.py sets terrains sos
    lanceur.py sets reinitialiser

Les choix de cartes (terrains bannis, cœur, exclus...) sont dans config/choix_cartes.json (choix_cartes.py).

Un set ajouté à une liste est retiré des deux autres. Les codes sont
ceux de Scryfall (sos, sta, plst...), insensibles à la casse ; un code inconnu du
cache Scryfall est signalé (mais accepté).
```

## Utilise

- [[Projet/Code/esthetique|esthetique]]

## Fonctions et classes

- `_textes` (ligne 134) : v est une liste de textes (de n éléments si n est donné).
- `normalise` (ligne 139) : {"favoris", "interdits", "bannis", "terrains", "esthetique"[, "impressions", "jetons"]} depuis le JSON lu, défauts pour les
- `state_of` (ligne 173)
- `set_state` (ligne 181) : Met un set dans l'état donné (favori / neutre / deconseille / banni) en le
- `set_print` (ligne 195) : Impose une impression à une carte (nom Scryfall en minuscules), pour tous les decks.
- `set_token` (ligne 201) : Force l'impression d'un jeton (clé = oracle_id) pour tous les decks ; sans set_code : retire le
- `normalise_codes` (ligne 212) : Codes de set en minuscules, sans vide ni doublon, dans l'ordre donné.
- `ajouter_sets` (ligne 222) : Ajoute codes à la liste key (favoris, interdits, bannis) : en fin, ou à partir du rang position (1 = premier).
- `retirer_sets` (ligne 242) : Retire codes de la liste key ; rend (cfg modifiée, [codes qui y étaient]).
- `reinitialiser` (ligne 250) : Seules les listes de sets et le set des terrains reviennent aux défauts : réglages esthétiques, impressions,

## Tests

- `tests/test_apercu.py`
- `tests/test_choix_cartes.py`
- `tests/test_esthetique.py`
- `tests/test_esthetique_reference.py`
- `tests/test_illustration.py`
- `tests/test_impressions.py`
- `tests/test_preferences.py`
