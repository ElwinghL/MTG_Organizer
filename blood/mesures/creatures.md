# Créatures à mana comme sources de couleur

Question : combien vaut une créature qui donne du mana (Birds of Paradise, Sylvan Caryatid), à côté d'un artefact ?

Parties simulées (3000 par cas, tours 1 à 8) sur les listes de cinq decks privées de leurs sources autres que les
terrains. Cinq créatures de toutes les couleurs y sont comparées à cinq cartes de même coût sans mana. Un sort de coût T
compte s'il a ses couleurs au tour T, quand il y a T manas en jeu ; la créature demande ses propres couleurs et sert au
tour qui suit son arrivée. Gains en points :

| Coût | Simulé, aucune ne meurt | Simulé, une sur dix meurt à chaque tour | Calculé par Blood |
|---|---|---|---|
| {G} | 3,1 à 8,4 | 2,8 à 8,2 | 2,2 à 7,1 |
| {2} | 2,4 à 9,3 | 2,2 à 8,9 | 2,0 à 7,7 |
| {1}{G} | 2,0 à 8,5 | 2,1 à 7,4 | 1,7 à 5,1 |
| {2}{G} | 1,6 à 5,5 | 1,0 à 5,5 | 1,0 à 4,5 |

Le calcul reste un peu sous la simulation, surtout pour Chat Plot de Paille et son commandant de cinq couleurs.

Ce que le calcul en retient :

- **Le mal d'invocation ne change rien ici** : une créature lancée au tour 2 paie dès le tour 3, comme un artefact, et
  seuls les sorts plus chers qu'elle comptent.
- **Ses propres couleurs comptent** : elle vaut la chance de les avoir à son tour. Une créature verte n'aide pas non
  plus à trouver le premier vert, puisqu'il a fallu en avoir pour la lancer. Un artefact qui coûte une couleur suit la
  même règle (The Beacon of Kahless).
- **La limite reste 3**, comme pour les artefacts : à 4, le gain mesuré à part (avant la correction de `couleurs.md`)
  tombe entre 0,6 et 2 points sur quatre decks (6 sur Chat Plot).
- La mort de la créature coûte peu dans ces parties. Elle n'est pas comptée, faute de savoir à quelle fréquence elle
  arrive à ta table.

Sont comptées les créatures qui ont elles-mêmes « {T}: Add ». Ne le sont pas : le mana d'un jeton, d'une attaque ou d'un
pouvoir prêté aux autres, le mana réservé, et celui qui ne reprend que des couleurs déjà en jeu (Faeburrow Elder).

Effet sur les listes de la chaîne, départ originaux/, plus Karador à huit créatures à mana, Sauron et Worf : trois
listes sur douze changent, d'un ou deux terrains. Part des sorts qui ont leurs couleurs (quatre tirages de 8000 parties)
et mana dépensé (10 000 parties d'un simulateur à part, qui ne compte pas le mana des créatures) :

| Deck | Couleurs | Mana (erreur type) | Commandant à temps |
|---|---|---|---|
| Arzakon | -0,23 point | +0,03 (0,08) | 23,7 -> 24,4 % |
| Go-Shintai | +0,18 point | +0,09 (0,06) | 9,2 -> 9,1 % |
| The Everforger | pas mesuré | +0,01 (0,11) | 35,1 -> 35,4 % |

Les listes ne changent donc presque pas ; ce sont les chances annoncées qui sont plus justes (Karador à huit créatures :
80,6 -> 83,1 % avant échanges). Sauron, sans créature à mana, ne bouge pas.
