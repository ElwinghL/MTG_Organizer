# Ce que coûte un terrain engagé (31 décembre 2026)

Un terrain engagé ne donne pas de mana le tour où il arrive. Le programme lui comptait 0,0015, une estimation. Mesuré sur
neuf decks, par des parties simulées : tours 1 à 8, 100 000 parties par deck, avec 0, 1, 2 ou 4 terrains du deck engagés et
les mêmes tirages. Unité : la chance moyenne d'avoir assez de mana pour un sort en main, au tour de son coût ; le commandant
compte cinq fois. C'est l'unité des échanges de terrains.

| Deck | Cartes | Terrains | Sorts de valeur 2 ou moins | Mesuré | Deux termes | Trois termes |
|---|---|---|---|---|---|---|
| Arzakon | 99 | 40 | 36 % | 0,0030 | 0,0037 | 0,0039 |
| Ayula | 99 | 37 | 26 % | 0,0041 | 0,0044 | 0,0040 |
| Chat Plot | 99 | 40 | 22 % | 0,0027 | 0,0037 | 0,0030 |
| Codie | 99 | 39 | 43 % | 0,0054 | 0,0039 | 0,0046 |
| Go-Shintai | 99 | 24 | 20 % | 0,0071 | 0,0070 | 0,0071 |
| Goby | 99 | 38 | 25 % | 0,0047 | 0,0041 | 0,0037 |
| Karador | 99 | 41 | 47 % | 0,0042 | 0,0035 | 0,0044 |
| Whtz | 399 | 126 | 62 % | 0,0022 | 0,0014 | 0,0020 |
| Everforger | 99 | 35 | 33 % | 0,0039 | 0,0048 | 0,0050 |

`N` : cartes du deck sans le commandant ; `part` : terrains / N ; `bas` : part des sorts de valeur 2 ou moins.

- Deux termes : `99 / N × (0,0119 − 0,0202 × part)`. Erreur sur un deck laissé de côté : 28 %.
- Trois termes, retenue : `99 / N × (0,0121 − 0,0262 × part + 0,0066 × bas)`. Erreur : 21 %, 32 % au pire. À deux termes,
  Whtz passerait sous l'ancienne valeur, alors que la mesure la dit déjà trop basse.

Limites :
- les couleurs sont ignorées ; ce qu'elles apportent est compté à part ;
- le joueur ne prévoit pas le tour suivant : un vrai joueur perd un peu moins ;
- les terrains engagés sous condition comptent pour moitié, sans mesure ;
- un terrain cherché qui arrive engagé n'est pas mesuré ;
- plusieurs terrains engagés coûtent un peu plus que leur somme (2,15 fois pour deux, 4,69 pour quatre) : négligé, la
  recherche en change un à la fois ;
- neuf decks pour trois coefficients, et des parts de terrains de 24 à 41 % : au-delà, le programme garde la plus proche.

## Effet sur les listes

Listes de la chaîne avant et après, jugées par une autre simulation, qui compte aussi les couleurs : part des sorts en main
qu'on peut payer au tour de leur coût avec les terrains déjà dégagés, le commandant comptant cinq fois. 30 000 parties par
liste ; les artefacts à mana ne comptent pas, d'où des chiffres bas. Quatre decks ne changent pas (Ayula, Chat Plot, Goby, Whtz).

| Deck | Jouables à temps | Couleurs payables | Terrains posés engagés |
|---|---|---|---|
| Arzakon | 35,1 → 39,6 % | 94,0 → 91,1 % | 51 → 39 % |
| Codie | 60,2 → 60,1 % | 81,3 → 80,9 % | 26 → 26 % |
| Go-Shintai | 51,2 → 56,8 % | 98,4 → 97,9 % | 55 → 47 % |
| Karador | 32,9 → 36,6 % | 95,5 → 95,4 % | 46 → 39 % |
| Everforger | 40,2 → 44,0 % | 82,2 → 75,8 % | 16 → 1 % |

Le prix : des couleurs un peu moins sûres. Le commandant d'Arzakon, cinq couleurs, a les siennes à son tour dans 74 % des
parties au lieu de 81 %.

Cette simulation reprend la définition de « à temps » de la mesure et ignore les artefacts à mana. Si les listes paraissent
moins bonnes en jeu, la mesure suivante est une vérification entièrement indépendante, artefacts compris.

Cette vérification est faite (2026-12-31) : autre programme, mana dépensé aux tours 1 à 8, couleurs exactes, artefacts,
terrains conditionnels et fetchs, 40 000 parties par liste. Le changement paie sur quatre des cinq decks touchés :
Go-Shintai +0,34 mana, Everforger +0,24, Karador +0,21, Arzakon +0,13 (son commandant à temps passe de 22,8 à 25,6 %).
Codie perd 0,11 sur son seul échange, Path of Ancestry contre Misty Rainforest : une source de cinq couleurs y vaut plus
que le tour gagné. Le changement est gardé.

Défaut connu de la simulation des tableaux ci-dessus : un terrain qui choisit sa couleur en arrivant (Thriving Bluff,
Cliffgate) y donne les cinq pendant toute la partie. Les parts de couleurs et de commandant y sont donc trop hautes, et
les listes qui ont plus de ces terrains, avantagées. La vérification indépendante leur fait choisir une couleur.

## Poids du commandant (2026-12-31)

`poids-commandant` vaut 5 au départ. Même programme que la vérification indépendante, 30 000 parties par liste, écart de
mana dépensé aux tours 1 à 8 contre les listes faites avec 5 (erreur type 0,03 à 0,05) ; les autres decks ne changent pas :

| Poids | Arzakon | Go-Shintai | Karador |
|---|---|---|---|
| 1 | même liste | -0,19 | +0,05 |
| 10 | 0,00 | -0,01 | même liste |
| 20 | +0,02 | +0,16 | -0,03 |

Le commandant d'Arzakon part à temps dans 27,0 % des parties avec 20, contre 25,4 % avec 5. Un seul deck sur neuf gagne
nettement à 20 : la valeur de départ reste 5, et se règle deck par deck.

## Terrains qui servent le style du deck (2026-12-31)

`style-terrains` vaut 0,3 point au départ, au lieu d'une estimation à 0,15. Seul Karador (landfall, 13 cartes qui
profitent d'une arrivée de terrain) change de liste. Même programme que la vérification indépendante, 30 000 parties,
deux tirages, tours 1 à 8, contre la liste faite avec 0,15 ; une fetch compte pour deux arrivées :

| Valeur | Arrivées de terrain | Mana dépensé | Mana perdu par arrivée gagnée |
|---|---|---|---|
| 0 | même liste | même liste | |
| 0,3 | +0,44 | -0,15 | 0,3 |
| 0,6 | +0,62 | -0,23 | 0,4 |
| 1,2 | +0,74 | -0,83 | 1,1 |

À 1,2, Command Tower, City of Brass et Mana Confluence partent pour des terrains engagés qui font gagner un point de vie,
et le commandant est à temps dans 17 % des parties au lieu de 20 %. Aucun deck n'a permis de mesurer le gain ou la perte de
vie seuls. Ce que vaut une arrivée dépend des cartes en jeu à ce moment : le choix entre 0,3 et 0,6 est affaire de goût.
