---
tags: [code, module]
fichier: "src/controleurs/apercu.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.apercu

`src/controleurs/apercu.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
apercu — page locale qui montre les impressions des cartes d'un deck de decklist/.

Chaque carte du deck (sideboard compris) est affichée dans son impression actuelle, avec son origine :
    choisi  = impression choisie ici (config/sets_config.json, « impressions »)
    forcé   = impression imposée par homogeneise_sets.py (Sol Ring, terrains de base...)
    préféré = set favori
    algo    = choisie par l'homogénéisation
Un clic sur une carte affiche ses autres impressions, par set (bordure verte = lisible, orange = second
choix, rouge = évitée, selon les règles de homogeneise_sets.py), avec :
    « Choisir » : impose cette impression pour TOUS les decks et réécrit tout de suite la ligne de la
                  carte dans decklist/<deck>.txt ;
    ★ Favori / Neutre / ⚠ Déconseillé / ⛔ Banni : état du set, pris en compte à la prochaine
                  homogénéisation.

Le script lance un petit serveur local (127.0.0.1) et ouvre la page ; Ctrl+C pour arrêter. Les images
viennent du CDN de Scryfall (il faut une connexion). La page est faite de fichiers statiques
(src/vues/web/apercu/) ; le serveur ne fournit que des données JSON, que la page affiche.

Utilisation :
    lanceur.py apercu                 premier deck de decklist/ (un menu permet d'en changer)
    lanceur.py apercu Kenrith         nom (ou début de nom) d'un deck, ou chemin
    lanceur.py apercu --port 8800 --refresh
```

## Utilise

- [[Projet/Code/apercu_prints|apercu_prints]]
- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/controleurs.serveur|controleurs.serveur]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/esthetique|esthetique]]
- [[Projet/Code/homogeneise_sets|homogeneise_sets]]
- [[Projet/Code/scryfall_bulk|scryfall_bulk]]
- [[Projet/Code/sets_config|sets_config]]
- [[Projet/Code/vault_obsidian|vault_obsidian]]

## Fonctions et classes

- `deck_cards` (ligne 50) : [(qté, nom, set, num, carte)] du deck puis du sideboard, sans doublon de nom.
- `rewrite_line` (ligne 61) : Réécrit dans la decklist chaque ligne de la carte (même nom Scryfall) avec (SET) num, en gardant les
- `all_tokens` (ligne 80) : {jeton: {"name", "decks": {deck: (set, num) choisi par l'algo}}} sur toutes les decklists
- `parser` (ligne 92) : Options de l'entrée « apercu » (leur aide est aussi celle du menu du lanceur).
- `main` (ligne 103)
- `make_server` (ligne 121) : Serveur local (controleurs/serveur.py) : page du deck, impressions d'une carte, et enregistrement des choix.
- `serve` (ligne 269) : Lance le serveur de make_server, ouvre la page et tourne jusqu'à Ctrl+C.

## Tests

- `tests/test_apercu.py`
