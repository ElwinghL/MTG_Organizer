---
tags: [code, module]
fichier: "src/controleurs/relance.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.relance

`src/controleurs/relance.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Relance de tous les decks de decklist/ (entrée relance) : la chaîne de chaque deck, en parallèle sans écrans.

Les modèles gardent un état de module (identité couleur de la manabase, réglages des impressions) : chaque deck
tourne dans son propre processus (lanceur.py chaine). Ces processus n'écrivent que les fichiers de leur deck
(rapports/) ; ce qui est commun à plusieurs decks (config/commandants.json, notes de cartes du vault) est écrit
ensuite par ce processus, un deck après l'autre.
```

## Utilise

- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/fiche|fiche]]

## Fonctions et classes

- `parser` (ligne 47) : Options de l'entrée « relance » (leur aide est aussi celle du menu du lanceur).
- `deck_command` (ligne 72) : Options de la chaîne pour un deck : écrans seulement si interactif.
- `memoire_disponible` (ligne 83) : Mémoire disponible (octets) d'après /proc/meminfo ; None hors Linux.
- `degre` (ligne 95) : Decks lancés à la fois : un par processeur, 1 Go par chaîne (pic mesuré : 0,9 Go, optimiseur compris) en
- `planifier` (ligne 103) : [(deck, mention, options)] des decks de decklist/ retenus par --seulement / --sauf ; arrêt sans
- `lancer_deck` (ligne 133) : Chaîne d'un deck dans son propre processus, sortie dans journal ; rend le code de sortie.
- `en_parallele` (ligne 149) : Chaîne sans écrans ni impressions de chaque deck, plusieurs à la fois ; rend {deck: statut}.
- `relance` (ligne 185)
- `finir` (ligne 231) : Impressions de chaque deck réussi, l'un après l'autre (config/commandants.json est commun), puis le vault de
- `un_par_un` (ligne 268) : Relance avec écrans : chaque deck dans ce processus, l'un après l'autre (vault compris).

## Tests

- `tests/test_equilibrage.py`
- `tests/test_relance.py`
