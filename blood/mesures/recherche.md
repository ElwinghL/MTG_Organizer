# Mesure de la recherche sans nom

Dans la page d'une liste, une recherche sans nom montre les 30 sorts qui vont le mieux au deck. Pour savoir si elle dit
vrai : chaque sort d'une liste réelle est caché à son tour, puis cherché. Sa place est comparée à celle qu'il aurait au
seul rang EDHREC, c'est-à-dire sans tenir compte des buts du deck. « Du thème » : sorts qui servent au moins un but.
Les sorts que la recherche ne propose jamais (Game Changers, bannis des propositions, sans rang) ne sont pas comptés.

```
mtg mesurer <base> --recherche > tableau.md
```

Cartes de Scryfall du 2026-12-21, listes du 2026-12-30 ; un peu plus de 2 minutes pour 8 decks.

| Deck | Sorts | Cartes | Place médiane | Au seul rang EDHREC | Dans les 30 montrées | Au seul rang EDHREC |
|---|---|---|---|---|---|---|
| Arzakon | du thème | 21 | 7 | 8258 | 21 | 0 |
| Arzakon | autres | 38 | 268 | 251 | 14 | 16 |
| Ayula, Queen Among Bears | du thème | 36 | 34 | 1206 | 18 | 4 |
| Ayula, Queen Among Bears | autres | 26 | 141 | 72 | 5 | 6 |
| Chat Plot de Paille | du thème | 37 | 39 | 2549 | 13 | 2 |
| Chat Plot de Paille | autres | 22 | 1244 | 749 | 4 | 6 |
| Codie, Ravenous Codex | autres | 58 | 5115 | 5115 | 10 | 10 |
| Go-Shintai of Life's Origin | du thème | 23 | 2 | 5051 | 23 | 0 |
| Go-Shintai of Life's Origin | autres | 34 | 1281 | 1279 | 5 | 5 |
| Grandmother Goby | du thème | 42 | 395 | 923 | 8 | 4 |
| Grandmother Goby | autres | 18 | 330 | 213 | 4 | 6 |
| Karador, Ghost Chieftain | du thème | 33 | 82 | 288 | 12 | 6 |
| Karador, Ghost Chieftain | autres | 25 | 669 | 316 | 5 | 6 |
| Whtz, the Bibliophile | autres | 181 | 454 | 454 | 37 | 37 |
| Tous | du thème | 192 | 32 | 1688 | 95 | 16 |
| Tous | autres | 402 | 513 | 473 | 84 | 92 |

## Ce que la mesure montre

- Le classement par buts fonctionne : la moitié des sorts du thème (95 sur 192) reviennent dans les 30 montrés, contre
  16 au seul rang EDHREC. Place médiane 32 au lieu de 1688.
- Il coûte peu aux autres sorts : 84 sur 402 dans les 30 montrés, au lieu de 92.
- Un but que peu de cartes servent est presque toujours bien rendu (Go-Shintai, Arzakon : tous les sorts du thème). Un but
  que beaucoup de cartes servent l'est mal (Grandmother Goby : 8 sur 42), car trop de cartes ont le même avantage.
- Sans but enregistré (Codie, Whtz), la recherche ne montre que les cartes les plus jouées.
- Limite : les listes ont servi à régler le poids des thèmes (tranche 8). Un deck nouveau peut donner un moins bon résultat.
