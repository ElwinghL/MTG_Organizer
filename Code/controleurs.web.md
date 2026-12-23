---
tags: [code, module]
fichier: "src/controleurs/web.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.web

`src/controleurs/web.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
web — l'atelier dans le navigateur : page locale (127.0.0.1) des decks et de leur fiche.

Accueil : chaque deck de decklist/ et de originaux/, avec son état (en cours : pas encore dans decklist/) et son
dernier passage (date et étape du rapport le plus récent dans rapports/), et le formulaire « Nouveau deck ».
Fiche d'un deck : commandant, buts, options et résumé de la liste ; chaque changement est vérifié puis enregistré
dans config/decks.json, comme dans l'atelier du terminal.
Ajout de cartes : les cartes jouables (rang EDHREC, filtre par nom) et la synergie avec le deck ; chaque ajout ou
retrait réécrit originaux/<deck>.txt, comme dans l'atelier du terminal.
Actions de la fiche (chaîne, manabase, équilibrage, validation, TTS) : sans les écrans à cocher, chacune dans un
processus lanceur.py dont la page suit la sortie ; une action à la fois par deck ; copie dans le presse-papier au choix.
La page est faite de fichiers statiques (src/vues/web/atelier/) ; le serveur (controleurs/serveur.py) ne fournit
que des données JSON.

Utilisation :
    lanceur.py web                    ouvre la page ; Ctrl+C pour arrêter
    lanceur.py web --port 8800
```

## Utilise

- [[Projet/Code/atelier|atelier]]
- [[Projet/Code/controleurs.atelier|controleurs.atelier]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.relance|controleurs.relance]]
- [[Projet/Code/controleurs.serveur|controleurs.serveur]]
- [[Projet/Code/controleurs.tts|controleurs.tts]]
- [[Projet/Code/equilibrage|equilibrage]]
- [[Projet/Code/homogeneise_sets|homogeneise_sets]]
- [[Projet/Code/manabase|manabase]]

## Fonctions et classes

- `decks` (ligne 59) : [{"nom", "en_cours", "passage": [date, étape] ou None}] de la page d'accueil.
- `deck_connu` (ligne 64) : nom, s'il est un deck de decklist/ ou de originaux/ ; il sert à construire des chemins de fichiers, un nom
- `page_fiche` (ligne 72) : Fiche affichée : buts en texte (atelier.but_texte), résumé de la liste et dernier passage.
- `completer` (ligne 86) : [{"valeur": texte complet du champ une fois la proposition prise, "vu": libellé}] pour un champ de la fiche
- `page_ajout` (ligne 104) : Écran d'ajout de cartes (atelier.AjoutSession) : compte, cartes jouables filtrées, synergie, courbe des MV
- `Actions` (ligne 127) : Actions de la fiche, chacune dans un processus lanceur.py dont la sortie va dans un journal par deck (dossier
- `commande_action` (ligne 170) : Ligne de l'action de la fiche (atelier.commande), sans écrans à cocher ; sans presse-papier : --no-clipboard
- `make_server` (ligne 185) : Serveur de la page, pas encore lancé (port libre à partir de port) ; oracle, find : index partagé ;
- `parser` (ligne 267) : Options de l'entrée « web » (leur aide est aussi celle du menu du lanceur).
- `main` (ligne 276)

## Tests

- `tests/test_web.py`
