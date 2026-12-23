---
tags: [code, module]
fichier: "src/controleurs/config.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.config

`src/controleurs/config.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Préférences de l'utilisateur dans config/ : sets_config.json (sets, impressions, jetons), choix_cartes.json (choix de
cartes), commandants.json (impression du commandant de chaque deck), decks.json (fiche de chaque deck, fiche.py) et
journal_choix.jsonl. Seul code qui lit ou
écrit ces fichiers ; les modèles sets_config, choix_cartes et journal_choix travaillent sur les données.

Un JSON invalide arrête les scripts : repartir des valeurs par défaut écraserait les choix à la sauvegarde suivante.
```

## Utilise

- [[Projet/Code/choix_cartes|choix_cartes]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/fiche|fiche]]
- [[Projet/Code/sets_config|sets_config]]

## Fonctions et classes

- `_read` (ligne 22)
- `_write` (ligne 31)
- `load_config` (ligne 40) : Réglages des sets (sets_config.normalise) ; valeurs par défaut si le fichier est absent.
- `save_config` (ligne 50)
- `_raw_commanders` (ligne 59)
- `_double` (ligne 63) : Forme des partenaires : [[carte, set, numéro, image?], [carte, set, numéro, image?]].
- `_entries` (ligne 68) : Les entrées [carte, set, numéro, image?] d'un deck, forme plate ou double.
- `load_commanders` (ligne 73) : {deck : [[carte, set, numéro]]} : impression de chaque commandant (un, ou deux partenaires), gardée hors de
- `commander_image` (ligne 80) : Chemin de l'image du commandant name du deck (4e élément, relatif à la racine du projet), ou None.
- `set_commander` (ligne 88) : prints : [(carte, set, numéro)], un commandant (forme plate) ou deux partenaires (forme double). L'image
- `load_decks` (ligne 106) : {deck sans .txt : fiche} ; vide si le fichier est absent (JSON invalide : arrêt, comme les autres). Anciens
- `save_decks` (ligne 113)
- `memo_decks` (ligne 117) : Options mémorisées par le menu pour chaque deck (config/lanceur.json, clé memo_decks), lues pour la
- `choix_file` (ligne 128) : config/choix_cartes.json, à côté de sets_config.json : un test qui déplace l'un déplace l'autre.
- `migrate` (ligne 133) : Déplace une fois les choix rangés autrefois dans sets_config.json vers choix_cartes.json. Une même clé
- `load_choix` (ligne 152) : {clé : valeur} pour toutes les clés de choix_cartes.KEYS (choix_cartes.normalise).
- `save_choix` (ligne 162)
- `_modifier` (ligne 166) : Lecture, modification par le modèle, écriture seulement si les choix ont changé.
- `ban_land` (ligne 173) : Terrain banni de la manabase, pour tous les decks (touche b de l'écran des terrains).
- `ban_suggestion_all` (ligne 178) : Carte bannie des suggestions de l'équilibrage, pour tous les decks (touche b).
- `ban_suggestion` (ligne 183) : Carte bannie des suggestions de l'équilibrage, pour ce deck seulement (touche e).
- `exclude_land` (ligne 188) : Terrain plus jamais proposé en ajout pour ce deck, sans être banni des autres (touche e).
- `unlock_land` (ligne 193) : Terrain du deck verrouillé (règle de prudence) rendu remplaçable pour ce deck (touche d).
- `retire_land` (ligne 198) : Terrain imposé (Urborg, Gond Gate..., ou plancher d'un basique) retiré de ce deck (touche r).
- `mark_core` (ligne 203) : Carte du cœur de ce deck : jamais proposée au retrait par l'équilibrage (touche c).
- `unmark_core` (ligne 208) : Retire une carte du cœur de ce deck (touche c de l'écran « deck complet »).
- `set_floor` (ligne 213) : Plancher d'un basique fixé à la main pour ce deck (touche p de l'écran des terrains).
- `ecrire_journal` (ligne 223) : Ajoute des lignes au journal, jamais réécrit.
- `lire_journal` (ligne 229) : Lignes du journal (dicts), [] s'il n'existe pas encore ; une ligne illisible arrête avec son numéro.

## Tests

- `tests/test_apercu.py`
- `tests/test_atelier.py`
- `tests/test_categories_equilibrage.py`
- `tests/test_choix_cartes.py`
- `tests/test_ecran_terrains.py`
- `tests/test_equilibrage.py`
- `tests/test_fiche.py`
- `tests/test_historique.py`
- `tests/test_impressions.py`
- `tests/test_isolation.py`
- `tests/test_preferences.py`
- `tests/test_relance.py`
- `tests/test_tts.py`
- `tests/test_vault.py`
- `tests/test_vault_reset.py`
- `tests/test_web.py`
