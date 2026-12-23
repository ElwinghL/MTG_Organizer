---
tags: [code, module]
fichier: "src/equilibrage.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# equilibrage

`src/equilibrage.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
equilibrage.py — compte les cartes d'un deck Commander par fonction et propose des retraits / ajouts.

Catégories et fourchettes (cartes hors commandant), pour 99 cartes, multipliées par taille / 99 (--taille) :
  terrains 36-40 (rapport seulement : manabase.py s'en charge), ramp 10-12, pioche 10-12,
  removal ciblé 5-8, mass removal 1-3, utilitaire au moins 4 (cartes du thème donné par les options :
  --tribal, --mot-cle, --style ; sans thème, pas de
  fourchette), cœur au moins 25 (cartes sans aucune de ces fonctions). Thème et cœur n'ont pas de maximum.
Une carte compte dans chacune de ses fonctions. Un commandant qui pioche abaisse la pioche de 1.
Avec --style landfall, une fetch compte aussi dans l'utilitaire (deux déclencheurs pour une pose de terrain).

Ajouts : cartes légales, dans l'identité, classées par rang EDHREC (bulk Scryfall), les
polyvalentes favorisées ; valeur de mana bornée par --cout-min / --cout-max (tous les ajouts, ramp compris) ;
jamais de Game Changer ni de carte bannie pour ce deck
(touche e, « suggestions_bannies » de config/choix_cartes.json) ou pour tous les decks (touche b,
« suggestions_bannies_partout »). Retraits : cartes à une seule fonction ; jamais le commandant, un
terrain, une carte maison ni une carte du cœur du deck (touche c, « coeur » de config/choix_cartes.json).

L'entrée equilibrage (controleurs/deck.py) écrit rapports/<deck>.equilibrage.txt (et .json : données, options). Avec --interactif, deux écrans :
suggestions à cocher (↑ ↓, Espace, → Scryfall, b = bannir la suggestion pour ce deck, c = cœur du deck,
Entrée, Échap), puis tout le deck par catégorie (Espace = retirer, c = protéger / déprotéger) ; des cartes
retirées ramènent aux suggestions. Échap sort en gardant ce qui a été validé. La liste modifiée va dans
rapports/<deck>.equilibrage_propose.txt, sans toucher à decklist/ ni rien relancer. En fin d'entrée, la
liste finale (modifiée, sinon celle analysée) est copiée dans le presse-papier, sauf --no-clipboard.
Dans la chaîne, controleurs/deck.py l'appelle après la manabase, puis relance la manabase sur la liste modifiée.

Utilisation :
    lanceur.py equilibrage decklist/MonDeck.txt --commander "Nom" [--style landfall] [--tribal Merfolk]
    lanceur.py equilibrage decklist/MonDeck.txt --commander "Nom" --interactif
```

## Utilise

- [[Projet/Code/erreurs|erreurs]]
- [[Projet/Code/historique|historique]]
- [[Projet/Code/manabase|manabase]]
- [[Projet/Code/ordre|ordre]]
- [[Projet/Code/regles_speciales|regles_speciales]]
- [[Projet/Code/roles|roles]]
- [[Projet/Code/styles|styles]]
- [[Projet/Code/synergie|synergie]]

## Fonctions et classes

- `theme_patterns` (ligne 169) : Motifs des cartes « utilitaires » d'après les options de thème de la manabase.
- `is_land_card` (ligne 180) : Terrain, ou MDFC dont le verso est un terrain : compté avec les terrains (comme la manabase).
- `categories` (ligne 185) : impulse_draw : deck qui joue hors de la main (EXILE_DECK_RE), l'impulse draw compte en Pioche.
- `_counted` (ligne 202)
- `bilan` (ligne 206) : {catégorie: {"n", "min", "max", "floor", "cartes"}} ; deck : [(qté, carte)]. Cartes maison et
- `_deficits` (ligne 239)
- `_asym` (ligne 243) : Balayage asymétrique : l'épargne est dans la phrase même du balayage (The Meathook Massacre, symétrique,
- `_addable` (ligne 252) : Carte proposable en ajout : sort légal hors deck, ni game changer ni bannie, dans l'identité (ou hors identité
- `suggest_synergy` (ligne 277) : « Cartes qui synergisent » : les SYNERGY_SHOWN cartes hors deck les plus liées au deck (synergie.relevance, dans
- `suggest_adds` (ligne 333) : [{"name", "cats", "rank"}] : pour chaque catégorie sous son minimum, le manque + 2 cartes.
- `_worst_first` (ligne 430)
- `suggest_cuts` (ligne 435) : [{"name", "cats", "rank"}] : excédents d'abord, puis de quoi faire n_needed places sans faire
- `starved_searchers` (ligne 506) : [(carte, [types])] : sorts qui cherchent un basique nommé (« basic Plains », « basic Forest or
- `analyse` (ligne 525) : Tout le calcul, sans écran ni fichier : (bilan, ajouts, retraits, notes, entrées, total). cmds : commandants
- `report_data` (ligne 629) : Rapport d'équilibrage en données (sérialisable en JSON) : la vue texte (vues/texte.py) le met en forme.
- `report_json` (ligne 659) : Contenu de rapports/<deck>.equilibrage.json (écrit par controleurs/deck.py) : données, options, empreinte.
- `EquilibrageSession` (ligne 671) : Logique des deux écrans d'équilibrage, sans affichage (contrôleur terminal : controleurs/ecrans.py ; plus tard le web).
- `parser` (ligne 896) : Options de l'équilibrage lancé seul (lues par controleurs/deck.py).

## Tests

- `tests/test_atelier.py`
- `tests/test_categories_equilibrage.py`
- `tests/test_decks_reference.py`
- `tests/test_equilibrage.py`
- `tests/test_fiche.py`
- `tests/test_historique.py`
- `tests/test_ordre.py`
- `tests/test_regles_speciales.py`
- `tests/test_styles.py`
- `tests/test_synergie.py`
