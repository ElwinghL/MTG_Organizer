# Mesure de la génération

Pour chaque liste réelle de 100 cartes, un deck généré avec le même commandant, les mêmes buts et les mêmes options,
sans carte imposée. Terrains et commandants sont comptés à part. « Thème » : sorts qui servent au moins un but.
« Sorts communs » : sorts du deck généré qui sont aussi dans la liste ; un repère, pas une note, car une liste contient
des choix personnels que rien ne laisse deviner.

À relancer ainsi (`<listes>` : un dossier de listes dont les decks sont réglés dans la base) :

```
mtg mesurer <base> > tableau.md
```

Cartes de Scryfall du 2026-12-21, listes du 2026-12-30.

## Après les règles de la tranche 12b

| Deck | Version | Terrains | Valeur de mana | Ramp | Pioche | Removal | Balayage | Thème | Changelins | Sorts communs |
|---|---|---|---|---|---|---|---|---|---|---|
| Arzakon | liste | 40 | 3,32 | 14 | 5 | 9 | 0 | 21 | 0 |  |
| Arzakon | généré | 38 | 3,16 | 11 | 11 | 8 | 1 | 31 | 0 | 31 |
| Ayula, Queen Among Bears | liste | 37 | 3,61 | 9 | 9 | 6 | 1 | 36 | 3 |  |
| Ayula, Queen Among Bears | généré | 39 | 3,48 | 12 | 11 | 7 | 2 | 37 | 2 | 24 |
| Chat Plot de Paille | liste | 40 | 3,49 | 18 | 7 | 0 | 2 | 37 | 0 |  |
| Chat Plot de Paille | généré | 37 | 3,18 | 11 | 12 | 5 | 2 | 42 | 0 | 20 |
| Codie, Ravenous Codex | liste | 41 | 3,02 | 13 | 14 | 6 | 2 | 0 | 0 |  |
| Codie, Ravenous Codex | généré | 35 | 2,95 | 12 | 12 | 8 | 3 | 0 | 0 | 8 |
| Go-Shintai of Life's Origin | liste | 42 | 3,42 | 11 | 13 | 6 | 2 | 23 | 0 |  |
| Go-Shintai of Life's Origin | généré | 35 | 2,80 | 12 | 12 | 8 | 3 | 22 | 0 | 25 |
| Grandmother Goby | liste | 38 | 3,67 | 11 | 12 | 5 | 3 | 42 | 0 |  |
| Grandmother Goby | généré | 36 | 2,83 | 12 | 12 | 5 | 2 | 49 | 2 | 9 |
| Karador, Ghost Chieftain | liste | 41 | 2,76 | 18 | 2 | 4 | 0 | 33 | 0 |  |
| Karador, Ghost Chieftain | généré | 36 | 3,00 | 12 | 12 | 8 | 1 | 46 | 1 | 13 |

## Avant (tranche 12a), decks générés seulement

| Deck | Version | Terrains | Valeur de mana | Ramp | Pioche | Removal | Balayage | Thème | Changelins | Sorts communs |
|---|---|---|---|---|---|---|---|---|---|---|
| Arzakon | généré | 38 | 3,16 | 11 | 11 | 8 | 1 | 31 | 0 | 31 |
| Ayula, Queen Among Bears | généré | 38 | 3,30 | 12 | 10 | 8 | 2 | 38 | 8 | 21 |
| Chat Plot de Paille | généré | 37 | 3,18 | 11 | 12 | 5 | 2 | 42 | 0 | 20 |
| Codie, Ravenous Codex | généré | 35 | 2,92 | 12 | 12 | 8 | 3 | 0 | 0 | 8 |
| Go-Shintai of Life's Origin | généré | 35 | 2,80 | 12 | 12 | 8 | 3 | 22 | 0 | 27 |
| Grandmother Goby | généré | 36 | 2,84 | 12 | 12 | 5 | 2 | 49 | 4 | 8 |
| Karador, Ghost Chieftain | généré | 36 | 2,92 | 12 | 11 | 8 | 1 | 46 | 13 | 14 |

## Repère : générateur Python, sur Ayula

Liste de 59 sorts sans terrains, produite par `src/generation.py` (main, ca4a7c3) pour le texte « ours et jetons »,
sans carte essentielle. Elle remplace ici la liste réelle ; avant la tranche 12b, il y avait 35 sorts communs.

| Deck | Version | Terrains | Valeur de mana | Ramp | Pioche | Removal | Balayage | Thème | Changelins | Sorts communs |
|---|---|---|---|---|---|---|---|---|---|---|
| Ayula, Queen Among Bears | Python | 0 | 3,17 | 14 | 10 | 8 | 3 | 34 | 0 |  |
| Ayula, Queen Among Bears | généré | 39 | 3,48 | 12 | 11 | 7 | 2 | 37 | 2 | 39 |

## Ce que la mesure a changé

- Changelins : 25 en tout avant, 5 après. Un au plus pour 8 cartes du thème, tant que le type a d'autres cartes.
- Cartes sans effet utile (Medallion d'une autre couleur, Farseek en mono-vert, type au choix sans but tribal) : écartées.
- Seuil de terrains (0,78) gardé : de 35 à 39 terrains générés, de 37 à 42 dans les listes.

## Ce qui reste différent

- Les listes réelles jouent souvent plus de terrains (3 decks sur 7 en ont au moins 5 de plus que le deck généré).
- Sans but, le deck ne contient que les cartes les plus jouées : 8 sorts communs seulement pour Codie.

## Nombre de terrains conseillé : deux écarts avec l'ancien projet

| Deck | Blood | Ancien projet | Pourquoi |
|---|---|---|---|
| Karador | 35 | 38 | L'ancien projet part de la valeur de mana moyenne (2,76). Blood lit la courbe : 28 sorts à 0, 1 ou 2 manas. |
| Chat Plot de Paille | 40 | 38 | L'ancien projet retire 0,28 terrain par sort de rampe ou de pioche à 3 manas ou moins (16 ici). Blood ne le fait pas. |

Formule de l'ancien projet, pour 99 cartes : 31,42 + 3,13 x valeur de mana moyenne - 0,28 x sorts de rampe ou de pioche
bon marché, entre 30 et 40.

### Essai : moins de terrains avec de la rampe et de la pioche bon marché (non retenu)

Listes de `decklist/`. « Bon marché » : rampe ou pioche à 3 manas ou moins, selon les fonctions de Blood, dont le compte
diffère de celui de l'ancien projet (18 au lieu de 16 pour Chat Plot).
Terme complet : 0,28 terrain de moins par sort. Au-delà de 14 (la médiane des decks de 100 ; 56 pour Whtz) : seuls les sorts en plus comptent.

| Deck | Bon marché | Blood | Terme complet | Au-delà de 14 | Ancien projet |
|---|---|---|---|---|---|
| Arzakon | 15 | 38 | 34 | 38 | 38 |
| Ayula, Queen Among Bears | 7 | 40 | 38 | 40 | 40 |
| Chat Plot de Paille | 18 | 40 | 35 | 39 | 38 |
| Codie, Ravenous Codex | 20 | 36 | 30 | 34 | 36 |
| Go-Shintai of Life's Origin | 13 | 39 | 35 | 39 | 39 |
| Grandmother Goby | 12 | 40 | 37 | 40 | 40 |
| Karador, Ghost Chieftain | 14 | 35 | 31 | 35 | 38 |
| Whtz (400 cartes) | 57 | 136 | 120 | 136 | 145 |

- Le terme complet éloigne les huit decks de l'ancien projet : Chat Plot passe de 2 de trop à 3 de moins.
- Codie a plus de sorts bon marché que Chat Plot : ce qui baisse l'un baisse l'autre au moins autant, alors que Codie est
  déjà au bon nombre.
- Le nombre conseillé reste donc celui de la courbe. Dans la liste, la marge de 3 évite déjà de retirer des terrains pour
  un ou deux de trop.
