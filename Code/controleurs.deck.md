---
tags: [code, module]
fichier: "src/controleurs/deck.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.deck

`src/controleurs/deck.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Contrôleur de deck : seul à enchaîner les étapes d'un deck, dans ce processus (plus de script lancé à part) :

  manabase (terrains) -> équilibrage -> si l'équilibrage a changé ce que la manabase lit de la courbe (terrains
  conseillés, ou ±1 source visée d'une couleur), manabase refaite sur la liste équilibrée (ou si elle a plus de
  cartes que la taille visée, même après Échap) -> homogénéisation des impressions -> vault Obsidian -> decklist
  finale copiée dans le presse-papier.

Les modèles décrivent leurs options (manabase.parser(), equilibrage.parser()) et calculent ; les écrans passent par
controleurs/ecrans.py. Entrées : chaine, manabase, equilibrage, homogeneisation (lanceur.py, controleurs/entrees.py).

Options de la chaîne (toute option inconnue ici est passée à la manabase : --gate, --sans-degats, --biland...) :
    --interactif        écrans à cocher : terrains (à chaque passage de la manabase), puis équilibrage
                        (ajouté par le lanceur) ; sans lui, terrains appliqués d'office et rapport
                        d'équilibrage seulement
    --sans-equilibrage  saute l'équilibrage
    --no-homogeneise    s'arrête après la manabase et l'équilibrage (ni impressions, ni vault, ni copie)
    --no-vault          ne met pas à jour le vault Obsidian
    --no-clipboard      pas de copie dans le presse-papier
Options partagées avec la manabase (aussi lues par l'équilibrage) :
    --commander NOM, --taille N, --tribal TYPE, --mot-cle MOT, --style landfall / lifeloss / lifegain
Équilibrage seulement :
    --type "T1>T2"      types de carte préférés dans les ajouts (creature, instant, sorcery, artifact,
                        enchantment, planeswalker, battle), le premier d'abord ; un type absent n'est proposé
                        que si son rang EDHREC est 4 fois meilleur ; répétable (ancien nom : --favoriser-type) ;
                        ne vaut pas --mot-cle : sans effet sur les terrains ni sur le thème
    --cout-min N / --cout-max N  valeur de mana min / max des ajouts proposés (tous, ramp compris)
    --bracket N         bracket du deck (1 à 5) : fourchettes des fonctions plus larges en 4 et 5
    --style NOM         style de jeu (aristocrats, voltron, tokens...) : ses cartes comptent dans le thème ;
                        répétable, liste dans src/styles.py
    --sans-categorie CAT  catégorie ignorée (ramp, pioche, removal, mass, utilitaire, coeur ; répétable) ;
                        réglée par l'écran des catégories (--interactif), mémorisée dans la fiche du deck
```

## Utilise

- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/controleurs.ecrans|controleurs.ecrans]]
- [[Projet/Code/controleurs.presse_papier|controleurs.presse_papier]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/equilibrage|equilibrage]]
- [[Projet/Code/erreurs|erreurs]]
- [[Projet/Code/fiche|fiche]]
- [[Projet/Code/homogeneise_sets|homogeneise_sets]]
- [[Projet/Code/journal_choix|journal_choix]]
- [[Projet/Code/manabase|manabase]]
- [[Projet/Code/ordre|ordre]]
- [[Projet/Code/styles|styles]]
- [[Projet/Code/synergie|synergie]]
- [[Projet/Code/vues.messages|vues.messages]]
- [[Projet/Code/vues.texte|vues.texte]]

## Fonctions et classes

- `chaine_parser` (ligne 53)
- `manabase_args` (ligne 130) : Options passées à la manabase : les partagées, puis toutes celles que la chaîne ne connaît pas.
- `read_entries` (ligne 138) : Entrées d'une decklist : le contrôleur lit, le modèle analyse le texte.
- `commander_from_list` (ligne 143) : Commandant écrit dans la liste (dernier bloc, même après SIDEBOARD:), utilisé faute de --commander ; None
- `deck_count` (ligne 152) : Cartes de la liste, commandants exclus.
- `deck_size` (ligne 159) : Taille visée, comme la manabase : 99, ou la taille de la liste (sans commandants) à partir de 150.
- `commanders` (ligne 164) : Commandants de --commander (liste de cartes, vide sans option) ; arrêt sur un nom introuvable ou un couple
- `commandants_de_la_chaine` (ligne 173) : Commandants d'un deck comme la chaîne les lit (relance) : --commander des options, sinon celui de la liste.
- `commander_option` (ligne 181) : Valeur de --commandant (homogénéisation) : « A », ou « A ; B » pour des partenaires.
- `_cards` (ligne 186) : Index de la manabase : face avant des cartes doubles en plus.
- `unexpected_error` (ligne 195) : Erreur que le code ne prévoit pas (KeyError...) : diagnostic lisible, puis la trace complète à joindre au
- `valider` (ligne 208) : Manabase ou équilibrage seuls : propose d'écrire la liste choisie comme deck final, par l'homogénéisation
- `afficher_manabase` (ligne 223) : Rapport de la manabase dans la console (après chaque passage, relances de l'écran des terrains comprises).
- `LandStore` (ligne 231) : Écritures de l'écran des terrains (touches b, e, d, r, planchers, journal) et choix relus avant une relance :
- `write_manabase` (ligne 253) : Rapport (texte, JSON) et liste proposée du dernier passage de la manabase dans rapports/ ; rend
- `EqStore` (ligne 270) : Écritures des écrans d'équilibrage (touches b, e, c, journal) et choix relus à chaque bilan :
- `equilibrer` (ligne 301) : Étape d'équilibrage (entrée equilibrage et chaîne) : si interactive, écran des catégories ; rapport dans
- `manabase` (ligne 332) : Manabase seule (ou un passage de la chaîne, --chaine : la chaîne valide elle-même).
- `equilibrage` (ligne 366) : Équilibrage seul : rien n'est relancé ; la liste cochée reste dans rapports/, decklist/ seulement si elle
- `homogeneisation` (ligne 393) : Impressions harmonisées (homogeneise_sets) : rapports/, decklist/, impression du commandant
- `chaine` (ligne 477) : Chaîne complète sur un deck.
- `impressions` (ligne 526) : Dernière étape de la chaîne (et de la relance) : impressions de source vers decklist/<nom>, puis le vault sauf
- `load_history` (ligne 553) : Lancements historisés (vault/.historique.jsonl) : donnees.lire_historique (absent : vide ; ligne illisible :
- `last_manabase` (ligne 559) : Options (liste) du dernier lancement de la chaîne ou de la manabase pour ce deck, ou None.
- `merge_options` (ligne 573) : Options de l'historique complétées par --opts de la relance : chaque option est prise avec ses valeurs (mots
- `log` (ligne 592) : Historise un lancement dans vault/.historique.jsonl (lu par le vault et par la relance).

## Tests

- `tests/test_categories_equilibrage.py`
- `tests/test_chaine.py`
- `tests/test_commandant_liste.py`
- `tests/test_decks_reference.py`
- `tests/test_ecran_terrains.py`
- `tests/test_equilibrage.py`
- `tests/test_fiche.py`
- `tests/test_fusion_lignes.py`
- `tests/test_impressions.py`
- `tests/test_isolation.py`
- `tests/test_lecture_decklist.py`
- `tests/test_ordre.py`
- `tests/test_relance.py`
- `tests/test_styles.py`
- `tests/test_web.py`
