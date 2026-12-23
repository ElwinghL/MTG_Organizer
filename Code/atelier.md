---
tags: [code, module]
fichier: "src/atelier.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# atelier

`src/atelier.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Atelier : logique de l'accueil et de la fiche de deck, sans prompt_toolkit (vue : vues/atelier.py ; contrôleur :
controleurs/atelier.py, qui lit et écrit les fichiers). Les écrans ne font qu'afficher ces sessions et leur passer
les touches.
```

## Utilise

- [[Projet/Code/equilibrage|equilibrage]]
- [[Projet/Code/fiche|fiche]]
- [[Projet/Code/manabase|manabase]]
- [[Projet/Code/regles_speciales|regles_speciales]]
- [[Projet/Code/styles|styles]]
- [[Projet/Code/synergie|synergie]]

## Fonctions et classes

- `resume` (ligne 30) : {"cartes", "terrains", "mvs"} d'une liste (entrées de mb.parse_lines) : MV des sorts trouvés dans l'index.
- `mv_moyenne` (ligne 45)
- `but_texte` (ligne 49) : « style mutate « Mutation » », « tribal Bear ».
- `but_depuis_texte` (ligne 56) : But tapé dans la fiche (« tribal Elf », « style flash » ; « landfall » devient « style landfall ») ; ValueError
- `completions_but` (ligne 68) : [(texte inséré, libellé)] pour le champ des buts : la sorte, puis le nom (type de créature, mot-clé ou style
- `commander_completions` (ligne 85) : [(texte inséré, texte affiché)] après --commander « text » ; cards : {nom : carte} des commandants possibles.
- `option_values` (ligne 119) : (texte à remplacer, [(texte inséré, valeur affichée)]) quand le curseur suit une option à valeurs
- `fin_de_liste` (ligne 134) : Espace après une liste ordonnée en cours (« --type "instant>sorcery> ») : le texte qui la termine
- `_arg` (ligne 141) : Argument d'une option tel que l'affiche l'aide : « N », « [PRIX] », « NOM... ».
- `options_du_parseur` (ligne 149) : (option, argument, description, répétable) de chaque option visible. Une sous-commande sans sous-commandes
- `options_des_parseurs` (ligne 177) : options_du_parseur de chaque parseur à la suite, chaque option une seule fois (la première vue).
- `valeurs_des_options` (ligne 188) : {option : valeurs proposées} pour l'autocomplétion des options (outils et fiche de deck).
- `completions_options` (ligne 198) : (longueur du texte remplacé, [(texte inséré, affiché, description ou None)]) pour le champ des options ;
- `aides_cartes` (ligne 218) : ({nom : carte} des commandants possibles et des Backgrounds, types de créature, codes de set, mots-clés
- `pour_parseur` (ligne 235) : Les options de argv que le parseur ap connaît, avec leurs valeurs : la fiche porte celles de la chaîne,
- `commande` (ligne 242) : [entrée, deck, options...] lancée pour la touche action de la fiche ; ap : parseur de l'entrée ;
- `AccueilSession` (ligne 252) : Liste des decks, puis « Nouveau deck » et « Outils » ; decks : [{"nom", "en_cours"}] triés par le contrôleur.
- `nouveau_deck` (ligne 281) : (nom, fiche) d'un deck à créer ; ValueError si le nom n'est pas un nom de fichier simple, s'il est déjà pris
- `FicheSession` (ligne 296) : Fiche d'un deck en cours d'édition. Chaque changement est validé (fiche.valider) puis enregistré par
- `changer_quantite` (ligne 346) : Lignes de la liste avec delta exemplaire(s) de nom (nom Scryfall) : la ligne existante change de quantité
- `_meme_nom` (ligne 371)
- `contexte_synergie` (ligne 376) : Ce que l'ajout de cartes garde d'une carte ajoutée à l'autre pour la synergie (equilibrage.suggest_synergy) :
- `synergie` (ligne 397) : Suggestions par synergie pour le deck cartes ([(quantité, carte)]) : equilibrage.suggest_synergy.
- `jouables` (ligne 418) : Cartes légales dans l'identité, une fois chacune, triées par rang EDHREC (sans rang : à la fin, par nom).
- `AjoutSession` (ligne 434) : Ajout de cartes : à gauche les cartes jouables (rang EDHREC, filtre par nom, ✔ celles du deck), à droite la

## Tests

- `tests/test_atelier.py`
- `tests/test_fiche.py`
- `tests/test_lanceur_dossiers.py`
- `tests/test_ordre.py`
- `tests/test_web.py`
