# Chance de payer les couleurs d'un sort

Deux questions : quelle formule donne la chance d'avoir les couleurs d'un coût, et combien de source vaut un terrain qui
fixe sa couleur en arrivant (Evolving Wilds, Thriving Heath) ?

## La formule

Un terrain ne paie qu'un symbole. Forest, Heap Gate, deux Plains et Mountain ont les cinq couleurs, mais ne paient pas
`{W}{U}{B}{R}{G}` : le bleu et le noir n'ont que Heap Gate. Les symboles sont payables ensemble si, et seulement si, chaque
groupe de couleurs a autant de sources que de symboles payables par lui seul (théorème de Hall).

La chance est calculée sachant qu'on a un terrain par tour : en manquer est une autre question, affichée à part.

Mains tirées (4000 par coût, 7 cartes et une par tour), couplage d'un terrain par symbole, 389 coûts de 13 listes. Écart
moyen absolu avec la formule, en points :

| Formule | Tous | 1 couleur | 2 | 3 | 5 |
|---|---|---|---|---|---|
| Avant : la plus basse des chances par couleur | 6,1 | 5,3 | 7,1 | 8,5 | 15,7 |
| Hall, sans supposer les terrains là | 5,8 | | | | |
| Hall, sachant un terrain par tour | 1,8 | | | | |
| Retenue : produit à taille de groupe égale, puis la taille la plus dure | 0,8 | 0,3 | 2,8 | 2,3 | 5,5 |

Sur quatre decks de référence qui n'ont pas servi à choisir (Sauron, Worf, Zimone, Kraum) : 6,6 avant, 0,6 après.

Dans ces mains, un terrain qui choisit sa couleur la choisit pour chaque sort. C'est trop généreux, d'où la suite.

## Le terrain qui fixe sa couleur

Parties simulées (5000 par deck), un terrain posé par tour ; un terrain dont la recherche se paie n'y donne pas de couleur. Le joueur pose le terrain, et choisit la couleur, qui laissent
le moins de symboles impayables dans sa main, le commandant comptant triple. La couleur ne change plus ensuite. Quinze listes
et les quatre decks de référence. Écart moyen absolu par nombre de couleurs du sort, dans les decks qui ont au moins trois
de ces terrains :

| Part d'une source | 1 couleur | 2 | 3 | 5 |
|---|---|---|---|---|
| Avant : partagée entre les couleurs du sort | 6,3 | 4,3 | 3,2 | 20,7 |
| 1 | 6,3 | 8,6 | 3,5 | 9,3 |
| 0,9 (retenue) | 5,2 | 7,5 | 2,8 | 12,1 |
| 0,8 | 4,2 | 6,4 | 2,2 | 15,0 |
| 0,7 | 3,6 | 5,3 | 1,6 | 17,6 |

Partagée, elle punissait deux fois le terrain pour un coût de cinq couleurs, puisque la formule compte déjà un symbole par
terrain. 0,9 est un compromis : plus haut, les coûts de une à trois couleurs sont surestimés ; plus bas, ceux de cinq sont
sous-estimés, donc les commandants de cinq couleurs. Par deck, 0,9 fait mieux que le partage, ou aussi bien à 0,1 point près.
Seuls les coûts de deux couleurs y perdent.

Même sans aucun de ces terrains, le calcul dépasse ces parties de 0,5 à 4 points : il compte tous les terrains vus, le joueur
n'en pose qu'un par tour.

## Le commandant de Chat Plot de Paille, `{W}{U}{B}{R}{G}`

Liste de decklist/, avant puis après les échanges, sachant un terrain par tour (10 000 parties) : simulé 41 % puis 68 %,
Blood 27 % puis 74 %. L'ancien calcul affichait 85 % puis 87 %.

## Effet sur les listes

Chaîne avant et après, jugée sur 10 000 parties par un simulateur à part : mana dépensé (erreur type) et commandant lancé à
temps. Les decks absents gardent leur liste, sauf Whtz (un terrain, pas jugé).

| Départ | Deck | Mana | Commandant à temps |
|---|---|---|---|
| originaux | Arzakon | +0,02 (0,08) | 25,4 -> 23,7 % |
| originaux | Go-Shintai | +0,27 (0,06) | 9,1 -> 9,2 % |
| originaux | Karador | +0,11 (0,06) | 20,1 -> 20,6 % |
| originaux et decklist | The Everforger | -0,02 (0,11) | 35,4 -> 35,1 % |
| decklist | Arzakon | -0,07 (0,08) | 27,3 -> 25,7 % |
| decklist | Chat Plot | +0,26 (0,09) | 12,0 -> 13,6 % |
| decklist | Codie | +0,02 (0,08) | 27,9 -> 27,7 % |
| decklist | Go-Shintai | +0,06 (0,07) | 13,2 -> 14,0 % |
| decklist | Karador | +0,02 (0,07) | 30,4 -> 30,3 % |

Arzakon est la seule perte : ses couleurs s'améliorent, mais deux ou trois terrains engagés de plus retardent son commandant.
Son mana total ne bouge pas.
