# Nombre d'échanges de terrains par passage

Question : la chaîne s'arrête à `echanges-max` échanges par deck et par passage. Combien en faut-il pour que le reste ne
vaille plus la peine d'attendre un second passage ? Un nombre plus petit fait une liste plus courte à relire.

Un passage de la chaîne à 10, 15, 20 et 30, jugé par deux simulateurs différents. À 20, plus aucun deck de 100 cartes n'est
arrêté par la limite : 30 leur donne les mêmes listes.

## Mana dépensé et commandant à temps

10 000 parties par liste. Erreur type du mana : 0,04 à 0,08 ; du commandant : 0,3 à 0,5 point.

| Départ | Deck | Mana à 10 | 15 | 20 | Commandant à temps à 10 | 15 | 20 | Engagés à 10 | 15 | 20 |
|---|---|---|---|---|---|---|---|---|---|---|
| originaux | Arzakon | 25,70 | 25,89 | 25,89 | 24,4 % | 26,4 % | 26,4 % | 17 | 14 | 14 |
| originaux | Go-Shintai | 25,35 | 25,37 | 25,37 | 9,1 % | 9,2 % | 9,2 % | 16 | 15 | 15 |
| originaux | Karador | 20,55 | 20,70 | 20,70 | 20,6 % | 21,2 % | 21,2 % | 14 | 12 | 12 |
| decklist | Arzakon | 25,80 | 26,01 | 26,01 | 26,0 % | 27,4 % | 27,4 % | 17 | 14 | 14 |
| decklist | Go-Shintai | 24,99 | 25,25 | 25,32 | 14,0 % | 15,7 % | 15,9 % | 19 | 15 | 13 |
| decklist | Karador | 21,97 | 22,34 | 22,36 | 30,3 % | 31,9 % | 31,9 % | 10 | 8 | 7 |
| les deux | The Everforger | 22,77 | 22,70 | 22,70 | 35,4 % | 35,3 % | 35,3 % | 1 | 2 | 2 |
| essai | Karador à huit créatures à mana | 20,53 | 20,60 | 20,60 | 20,6 % | 20,6 % | 20,6 % | 14 | 12 | 12 |
| essai | Sauron | 28,33 | 28,39 | 28,65 | 44,3 % | 44,5 % | 44,4 % | 5 | 3 | 4 |
| essai | Worf | 28,08 | 28,22 | 28,26 | 43,9 % | 44,4 % | 45,4 % | 9 | 4 | 3 |

Ayula, Chat Plot de Paille, Codie et Grandmother Goby ont la même liste à toutes ces limites. Whtz n'a pas été jugé : avec ses 400
cartes, il irait jusqu'à 27 ou 30 échanges, et la limite l'arrête donc encore.

## Part des cartes lançables à leur tour

Second simulateur, 20 000 parties par liste, depuis decklist/ et les decks d'essai : assez de sources dégagées, et les
bonnes couleurs, au tour que dit le coût. Le commandant compte comme cinq sorts. L'erreur n'a pas été mesurée ; un écart de
moins d'un point ne veut rien dire.

| Deck | 10 | 15 | 20 et plus |
|---|---|---|---|
| Arzakon | 57,4 % | 61,8 % | 61,8 % |
| Karador | 54,3 % | 60,0 % | 62,0 % |
| Sauron | 66,9 % | 69,2 % | 67,0 % |
| Worf | 74,2 % | 78,5 % | 79,8 % |

Chat Plot, Codie, Zimone et Kraum n'y changent pas.

## Choix

**15.** Les deux simulateurs y trouvent l'essentiel du gain. Au-delà, il reste peu : un peu pour Worf, Karador et Go-Shintai,
et pour Sauron les deux ne sont pas d'accord. Seul The Everforger n'y gagne rien, un écart qui tient dans l'erreur.
Un deck créé par le programme garde sa propre limite de 30 : il part de terrains de base.
