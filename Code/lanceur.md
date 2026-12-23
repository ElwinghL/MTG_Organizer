---
tags: [code, module]
fichier: "lanceur.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# lanceur

`lanceur.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
lanceur.py — seule entrée du programme : l'atelier en terminal, ou une entrée lancée sans écran.

    python3 lanceur.py                                   atelier
    python3 lanceur.py <entrée> [options]                sans écran (entrées : controleurs/entrees.py)
    python3 lanceur.py chaine originaux/MonDeck.txt --no-clipboard
    python3 lanceur.py relance --dry

Atelier : accueil (decks de decklist/ et originaux/, puis Outils), fiche de chaque deck (commandant, buts,
options, actions : chaîne, manabase, équilibrage, validation, TTS), menu Outils (outils sans deck, chacun avec
son formulaire : options lues dans son parseur, aide à droite, autocomplétion). Logique : atelier.py ; écrans :
vues/atelier.py ; fichiers : controleurs/atelier.py.

Ne tourne que dans le venv du projet (.venv, créé par installer.sh / installer.ps1) : lancé avec un autre
Python, le lanceur se relance dans .venv ; sans .venv, ou s'il y manque un paquet, il renvoie vers le script
d'installation. Les noms de commandants viennent du cache Scryfall :
lance d'abord l'outil « Données Scryfall » (lanceur.py scryfall) si besoin.
```

## Utilise

- [[Projet/Code/atelier|atelier]]
- [[Projet/Code/controleurs.atelier|controleurs.atelier]]
- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.entrees|controleurs.entrees]]
- [[Projet/Code/vues.atelier|vues.atelier]]

## Fonctions et classes

- `split_args` (ligne 111)
- `options` (ligne 122) : Options affichées et complétées pour une entrée, lues dans son parseur (controleurs/entrees.py PARSEURS) :
- `build_command` (ligne 135) : [entrée, options...] d'un outil : lancée par controleurs/entrees.py dans ce processus.
- `preview` (ligne 140)
- `venv_python` (ligne 152)
- `_reexec` (ligne 156) : Relance le lanceur avec l'interpréteur du venv.
- `in_venv` (ligne 164)
- `paquets_manquants` (ligne 174) : Paquets de requirements.txt absents de l'interpréteur courant (nom de distribution, pas de module).
- `verifier_installation` (ligne 188) : Le projet ne tourne que dans son venv (.venv, créé par installer.sh / installer.ps1) : hors du venv, s'y
- `run_menu` (ligne 216) : Menu Outils de l'atelier : un outil (↑ ↓), ses options, son aide. Renvoie la commande à lancer (liste) ou
- `run_entry` (ligne 523) : Lance une entrée dans ce processus ; un arrêt (sys.exit avec message, Ctrl+C) ou une erreur inattendue
- `main` (ligne 543)
- `lancer` (ligne 557) : Lance une entrée depuis l'atelier, l'historise (vault, relance) et attend Entrée. Rend False si on quitte.
- `infos_deck` (ligne 570) : Lignes du résumé d'un deck à l'accueil, calculées une fois par passage sur l'accueil (cache).
- `atelier` (ligne 585) : Accueil (decks, nouveau deck, Outils) puis fiche du deck choisi ; chaque action revient à la fiche, Échap
- `nouveau_deck` (ligne 624) : Formulaire du nouveau deck jusqu'à un nom et un commandant acceptés (deck créé, nom rendu) ou Échap (None).
- `fiche_deck` (ligne 640) : Fiche du deck et ses actions (ajout de cartes compris) ; rend False si l'utilisateur quitte l'atelier.
