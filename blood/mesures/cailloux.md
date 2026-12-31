# Artefacts à mana comme sources de couleur

Question : jusqu'à quel coût un artefact à mana donne-t-il ses couleurs à temps ?

Parties simulées (4000 par cas, tours 1 à 8), sur cinq decks de 3 à 5 couleurs privés de leurs artefacts à mana de
couleur. Cinq cartes y sont remplacées par cinq artefacts qui donnent toutes les couleurs, comparés à cinq artefacts sans
mana. Un sort de coût T compte s'il a ses couleurs au tour T, avec les terrains en jeu et les artefacts lancés avant ;
le commandant compte comme cinq sorts. Gains en points :

| Coût | Simulé, lancé dès que possible | Simulé, lancé une fois sur deux | Calculé par Blood |
|---|---|---|---|
| 2 | 4,0 à 8,8 | 2,6 à 6,3 | 3,3 à 8,1 |
| 3 | 2,2 à 4,8 | 1,4 à 2,9 | 2,3 à 5,1 |
| 4 | 0,3 à 1,9 | 0,3 à 1,0 | 0,7 à 3,0 |

À 2 et 3, le calcul suit la simulation d'un joueur qui lance ses artefacts dès que possible. À 4, le gain est petit et le
calcul le surestime, jusqu'à quatre fois : la limite est donc 3.

Le modèle compte l'artefact comme un terrain de sa couleur, pour les sorts plus chers que lui. Il ne compte ni le mana à
usage unique, ni le mana réservé, ni celui qui dépend de ce qu'on a en jeu.

Effet sur les listes de la chaîne pour les neuf decks : trois changent (Arzakon, Go-Shintai, The Everforger), et la part
simulée des sorts payables à temps ne bouge pas de plus de 0,3 point. Ces decks ont au plus deux artefacts à mana de
couleur, sauf Whtz, dont la liste ne change pas.
