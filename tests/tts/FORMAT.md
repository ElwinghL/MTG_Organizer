# Import dans Tabletop Simulator : format constaté

Tests manuels de l'importeur de decks MTG de Tabletop Simulator. Chaque fichier change une seule chose
par rapport au test 1. Les résultats viennent d'imports réels, pas de la documentation.

## Formats annoncés par l'aide de l'importeur

- `.dec` : `1 [9ED] Storm Crow`
- MTG Arena : `1 Storm Crow (9ED) 100`. Le numéro final est le numéro de collection : il choisit l'impression.
- MTG Online (simple) : `1 Storm Crow`
- Carte double face : nom de la face avant, ou les deux faces séparées par `//` (`Treasure Map // Treasure Cove`).
- Les lignes qui commencent par `//` sont ignorées.

## Résultats

| Test | Fichier | Résultat |
|---|---|---|
| 1 | `1_commandant_deck_sideboard.txt` : commandant en première ligne, 99 cartes, ligne vide, `SIDEBOARD:`, 3 cartes | 3 piles : « deck » de 100 cartes dans l'ordre du fichier, commandant en première carte ; sideboard de 3 ; 7 jetons créés par l'importeur sans qu'on les liste : Bear, Beast, Citizen, Clue, Soldier, Treasure (un seul, alors que 5 cartes en créent), et Titania, Gaea Incarnate (carte meld d'Argoth, rangée avec les jetons). Pas de The Ring. |
| 2 | `2_commandant_ligne_vide_deck_sideboard_jetons.txt` : commandant, ligne vide, 99 cartes, ligne vide, `SIDEBOARD:`, 3 cartes, ligne vide, `TOKENS:`, 7 jetons (5 dans une autre impression que celle liée par Scryfall) | 3 piles : « deck » = Kenrith seul ; « sideboard » de 102 cartes (les 99 + les 3) ; 9 jetons : Bear, Beast, Citizen, Clue, Soldier ×2, The Ring, Titania, Treasure. Beast, Citizen, Clue et Treasure ont une autre illustration qu'au test 1 : les impressions listées remplacent celles de l'importeur. Le second Soldier vient d'une erreur de choix : TLTC 5 est un Soldier avec Lifelink, donc un autre jeton (autre `oracle_id` Scryfall) que le Soldier 1/1 de Lieutenants of the Guard. |
| 3 | `3_deck_sideboard_jetons_commandant.txt` : 99 cartes, ligne vide, `SIDEBOARD:`, 3 cartes, ligne vide, `TOKENS:`, 7 jetons (Soldier corrigé en TCMM 9, même jeton que celui de l'importeur), ligne vide, commandant | Kenrith arrive dans le sideboard. Erreur « There is an issue with your deck: failed to find card "TOKENS:" » : `TOKENS:` est lu comme un nom de carte. Les jetons vont quand même dans leur pile. |
| 4 | `4_commandant_deck_sideboard_jetons_sans_entete.txt` : test 1 (commandant en première ligne, 99 cartes, ligne vide, `SIDEBOARD:`, 3 cartes) suivi directement des 7 jetons, sans en-tête | Deck de 100, commandant en première carte ; sideboard de 3 ; 8 jetons (un seul Soldier, impressions demandées) ; aucune erreur. |
| 5 | `5_entetes_arena.txt` : en-têtes Arena `Commander`, `Deck`, `Sideboard` (sans deux-points), un bloc chacun ; jetons dans le bloc `Sideboard` | **Réussi.** Commandant dans une pile à part, aucune erreur. **Format retenu.** |
| 6 | `6_entete_commander_moxfield.txt` : `COMMANDER:` + commandant, ligne vide, deck, ligne vide, `SIDEBOARD:` + sideboard et jetons | Échec : « failed to find card "COMMANDER:" ». |
| 7 | lien Moxfield du deck collé dans le champ URL de l'importeur | à faire |
| 8 | `8_genere_par_le_vault.txt` : liste générée par `vault_obsidian.py` (format du test 5, jetons choisis par le vault sous `// Jetons` dans le bloc `Sideboard`) | à faire |

## Ce qu'on en déduit

- Les en-têtes Arena `Commander`, `Deck` et `Sideboard` (sans deux-points) sont reconnus : chacun ouvre une pile (test 5).
- Sans en-tête, les lignes vides séparent les piles : le premier bloc est le deck, tout ce qui suit va dans le sideboard (tests 1 à 3).
- `SIDEBOARD:` est toléré (pas d'erreur), mais `TOKENS:` et `COMMANDER:` ne le sont pas : « failed to find card » (tests 3 et 6).
- Les jetons vont dans leur pile d'après leur type, quel que soit le bloc où ils sont listés (test 4).
- L'importeur crée de lui-même un exemplaire de chaque jeton des cartes importées, et les cartes meld (Titania, Gaea Incarnate). Un jeton listé remplace le sien quand c'est le même jeton (même `oracle_id` Scryfall), avec l'impression demandée ; un jeton différent (Soldier avec Lifelink) s'ajoute (tests 2 et 4).
- Le numéro de collection choisit l'impression, y compris pour The List (`(PLST) ELD-303`).

## Format retenu (test 5)

```
Commander
1 Kenrith, the Returned King (PLST) ELD-303

Deck
1 Abandoned Campground (DSK) 255
...

Sideboard
1 Regna's Sanction (BBD) 30
// Jetons
1 Treasure (TKHM) 19
```

C'est ce que génère `vault_obsidian.py` dans la section « Tabletop Simulator » de chaque note de deck. La ligne `// Jetons` est ignorée par l'importeur (aide : « All lines beginning with // are ignored ») et sert seulement à séparer les jetons à l'œil.

Choix des jetons par le vault :
- les jetons et emblèmes liés par Scryfall (`all_parts`) aux impressions du deck, sideboard et commandant compris, un exemplaire chacun ;
- impression : le set de jetons d'un set du deck (`tkhm` pour KHM), le plus utilisé d'abord ; sinon l'impression liée par Scryfall ;
- Scryfall range aussi parmi les jetons des cartes aide-mémoire (`Start Your Engines! // Max Speed`), que l'importeur ne crée pas de lui-même.
