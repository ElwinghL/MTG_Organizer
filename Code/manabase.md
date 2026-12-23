---
tags: [code, module]
fichier: "src/manabase.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# manabase

`src/manabase.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
manabase.py — optimise la mana base d'un deck Commander, et rien d'autre.

Données Scryfall (scryfall_bulk.py, téléchargées dans scryfall_data/) -> analyse + optimisation
-> rapports/<deck>.manabase.txt et rapports/<deck>.manabase_proposee.txt. Équilibrage,
homogénéisation des impressions et vault : entrée chaine (controleurs/deck.py), qui enchaîne
toutes les étapes.

Utilisation :
    lanceur.py manabase deck.txt
    lanceur.py manabase deck.txt --commander "Atraxa, Praetors' Voice" --gate --style landfall

Familles de terrains qui ne marchent qu'avec leurs semblables (cumulables) :
    --gate  --cave  --lair  --desert  --planet  --town
  Sans option, ces terrains ne sont jamais proposés. Avec l'option (ou si le
  deck les favorise déjà : cartes qui les citent / terrains déjà présents),
  l'algo en MAXIMISE le nombre (bonus d'optimisation), y compris les terrains
  mono-couleur de la famille, et lève les restrictions qui les bloquaient.

Synergies détectées automatiquement dans le texte du deck (désactivables avec
--no-auto, forçables avec --style, anciennes options --landfall, --perte-vie, --gain-vie encore lues) :
    --style landfall   beaucoup de landfall            -> fetchlands, karoos favorisés
    --style lifeloss   déclencheurs « perd des PV »    -> terrains qui font perdre des PV
                  (shocks, pain, fetchs...) favorisés. Sans cette synergie, ces terrains restent
                  autorisés (même à 3+ couleurs) mais subissent un malus (sauf les shocks :
                  perte de PV optionnelle)
    --style lifegain   déclencheurs « gagne des PV »   -> terrains qui font gagner des PV

Autres options :
    --commander NOM   fixe l'identité couleur (sinon : union des cartes du deck)
    --taille N        taille cible du deck sans le commandant (défaut 99, ou la taille
                      du fichier à partir de 150 cartes). Tout est proportionnel à
                      cette taille : terrains conseillés, sources par couleur, seuils ; des
                      terrains sont ajoutés s'il manque des cartes, au plus jusqu'à
                      « conseillés + 3 » (plafond levé avec la synergie landfall)
    --tribal TYPE     autorise les terrains liés à un type de créature (répétable)
    --no-tribal       force la NON-tribalisation : aucun terrain lié à un type de
                      créature n'est gardé ni proposé (prime sur --tribal)
    --mot-cle "M1>M2" types / mots-clés non tribaux (instant, sorcery, prepared...) : les
                      terrains dont le texte en cite un sont autorisés (même mono-couleur,
                      même à mana restreint) et favorisés, le premier mot plus que les
                      suivants (répétable)
    --allow-game-changers    autorise les Game Changers
    --libre           ne verrouille aucun terrain sauf les basiques, Temple of the False God
                      et Reliquary Tower : tous les autres peuvent être remplacés
    --sans-basiques   aucun terrain de base ; exclut aussi les terrains qui cherchent des
                      basiques (Evolving Wilds...) ; favorise duals/triomes/shocks cherchables
                      par type. Automatique si le ramp du deck cherche par type
    --avec-basiques   empêche ce mode sans basiques automatique
    --sans-degats     exclut les terrains qui infligent des dégâts ou font perdre de la vie
                      (painlands, Horizon lands, Ancient Tomb, City of Brass...) ; les
                      shocklands ne sont pas touchés
    --bilands-engages [PRIX]  exclut (et retire du deck) les bi-lands qui entrent non engagés
                      et coûtent au moins PRIX $ (défaut 10) ; remplacés par des versions
                      engagées ou moins chères
    --biland NOM...   impose ces terrains : toujours dans le deck, même avec --bilands-engages
    --sans-dependance-types  exclut les terrains dépendant des types de base
    --sims N          parties simulées (défaut 5000, 0 = aucune)
    --iterations N    itérations du recuit simulé par essai (défaut 10000)
    --restarts N      essais indépendants, en parallèle sur les processeurs (défaut 8)
    --seed N          graine aléatoire
    --bonus-multi X   bonus par couleur supplémentaire d'un terrain (défaut 0.100)
    --refresh         retélécharge le bulk Scryfall
    --interactif      écran des terrains : retraits / ajouts à cocher (ajouté par le lanceur) ;
                      sans lui, les changements proposés sont appliqués d'office
    --nom FICHIER     nom du deck quand l'entrée est une liste intermédiaire (chaîne,
                      relance après équilibrage)

Fichiers (à la racine du projet, le parent de src/) : les rapports et la liste proposée
vont dans rapports/ ; les données Scryfall dans scryfall_data/.
Terrains bannis pour tous les decks : liste « terrains_bannis » (noms) de
config/choix_cartes.json ; jamais proposés, retirés du deck s'ils y sont.

Bibliothèque standard uniquement. Les tableaux Karsten et la formule du nombre de
terrains sont des repères approchés pour du Commander à 99 cartes.
```

## Utilise

- [[Projet/Code/erreurs|erreurs]]
- [[Projet/Code/manabase_optim|manabase_optim]]
- [[Projet/Code/ordre|ordre]]
- [[Projet/Code/regles_speciales|regles_speciales]]
- [[Projet/Code/scryfall_bulk|scryfall_bulk]]
- [[Projet/Code/styles|styles]]
- [[Projet/Code/synergie|synergie]]

## Fonctions et classes

- `leaves_board_for_nothing` (ligne 169) : Terrain qui QUITTE le champ de bataille de force (rebond sur soi-même à l'entretien,
- `options_hash` (ligne 262) : Empreinte des options d'un lancement : mêmes options (dans n'importe quel ordre) = même empreinte.
- `parse_lines` (ligne 274) : Entrées d'une decklist (texte déjà lu par le contrôleur).
- `can_command` (ligne 295) : Carte qui peut être commandant : créature légendaire, ou texte « can be your commander ».
- `find_commanders` (ligne 300) : --commander « A », ou « A ; B » pour des partenaires (décision de l'utilisateur) -> [cartes]. EntreeInvalideError si
- `commander_in_list` (ligne 318) : --commander écrit dans la liste (« A » ou « A ; B »), ou None : dernier bloc (après une ligne vide) d'une
- `_set_qty` (ligne 337) : Remplace la quantité en tête de ligne, en gardant le format « 2x » s'il y est.
- `build_proposed_lines` (ligne 342) : Lignes de la liste proposée : retraits appliqués, ajouts fusionnés.
- `find_card` (ligne 383)
- `is_land` (ligne 398)
- `is_basic` (ligne 402)
- `basic_color` (ligne 406)
- `is_snow` (ligne 410)
- `pips` (ligne 414)
- `hard_pips` (ligne 427)
- `apply_deck_scale` (ligne 434) : Adapte les repères (sources, terrains de base mini, plafonds, seuils de
- `karsten_need` (ligne 457)
- `tapped_status` (ligne 463)
- `make_basic_card` (ligne 474)
- `is_vanilla_colorless` (ligne 490)
- `is_mana_rock` (ligne 494)
- `is_leyline_guildpact` (ligne 509)
- `medallion_color` (ligne 513) : Couleur d'un médaillon (réducteur de coût de sorts d'une couleur), sinon None.
- `is_cheap_ramp_or_draw` (ligne 521)
- `fetch_spec` (ligne 537) : Terrain qui se sacrifie pour chercher un terrain : renvoie
- `produced_colors` (ligne 571) : Couleurs utiles que la carte produit. « any color in your commander's color identity » (Command Tower,
- `land_colors` (ligne 580)
- `land_status` (ligne 594)
- `source_mult` (ligne 614) : Facteur de fiabilité des sources d'un terrain (1.0 sauf fetchlands).
- `is_bounce` (ligne 623)
- `loses_life` (ligne 631)
- `gains_life` (ligne 639)
- `family_of` (ligne 646) : Famille d'un terrain : par sous-type (Gate, Cave...) OU parce que son propre
- `keyword_hit` (ligne 678) : Mots-clés (--mot-cle) cités par le texte du terrain (nom retiré).
- `is_pure_fixing` (ligne 706) : Terrain dont le seul rôle est de produire du mana (éventuellement engagé,
- `is_fixing` (ligne 738)
- `source_amount` (ligne 742)
- `type_dependent` (ligne 751)
- `off_identity_mana` (ligne 759)
- `count_sources` (ligne 768)
- `color_verdict` (ligne 782) : Verdict d'une couleur selon sources / cible (couleur d'affichage : vues/texte.py).
- `ideal_sources` (ligne 793) : Sources visées par couleur : moyenne des TOP_N_NEEDS besoins de Karsten les plus forts.
- `targets` (ligne 802)
- `mana_needs` (ligne 810) : Ce que la manabase lit de la courbe (DECK_SCALE déjà réglé) : terrains conseillés, sources visées par
- `list_needs` (ligne 836) : mana_needs d'une liste, sans optimisation (chaîne : comparer avant / après l'équilibrage). Mêmes cartes
- `needs_change` (ligne 848) : Raisons de refaire la manabase après l'équilibrage (vide : la courbe n'a pas assez changé) : terrains
- `build_library` (ligne 861)
- `pays_mana_to_produce` (ligne 891)
- `count_matching` (ligne 901)
- `effect_sigs` (ligne 929) : Familles d'effets d'un texte (hors capacités de mana et recherche de terrain).
- `copies_commander_effect` (ligne 935) : Terrain non basique à effet annexe (Channel, face de sort de MDFC...) qui refait,
- `land_price` (ligne 943) : Prix USD de l'impression la moins chère (papier), ou None si inconnu.
- `is_strong_untapped_bi` (ligne 949) : Bi-land (2+ couleurs) qui entre non engagé et dont la version la moins chère dépasse `seuil` USD
- `deals_damage_to_you` (ligne 960) : Painlands, Horizon lands, Ancient Tomb, City of Brass, Mana Confluence… : dégâts ou perte de vie en produisant du mana.
- `land_exclusion` (ligne 972) : Raison d'exclusion d'un terrain, ou None. `proposal` : le terrain est
- `proposal_rejection` (ligne 1096) : Pour les ajouts : du vrai fixing (bilands, trilands, karoos, fetchs, Command
- `count_refs` (ligne 1117)
- `detect_synergies` (ligne 1122)
- `colorless_in_5c` (ligne 1148) : Terrain sans mana coloré dans un deck pentacolore (à minimiser, même pour ses autres effets).
- `basic_specific_searcher` (ligne 1163) : Sort qui cherche explicitement des « basic land » (Cultivate, Kodama's Reach...).
- `typed_search_types` (ligne 1168) : Types de terrain cherchés PAR TYPE (Farseek, Nature's Lore, Three Visits...) : un terrain
- `searches_basic_only` (ligne 1177) : Terrain qui cherche UNIQUEMENT des terrains de base (Evolving Wilds, Terramorphic...) :
- `land_basic_types` (ligne 1187)
- `basics_searched` (ligne 1198) : Basiques qu'un sort de ramp va chercher dans la bibliothèque (Cultivate : 2, Rampant Growth : 1).
- `basic_fetch_limits` (ligne 1206) : Contrainte de l'optimiseur : une fetch qui ne cherche que des basiques ne donne rien quand ils manquent, donc
- `typed_fetch_limits` (ligne 1229) : Contraintes de l'optimiseur sur les fetchs typées (Flooded Strand : Plains ou Island) : une fetch ne prend
- `land_bonus` (ligne 1256)
- `land_tags` (ligne 1309)
- `describe` (ligne 1326)
- `utility_label` (ligne 1344)
- `identity_ok` (ligne 1354) : Utilitaire permis : dans l'identité permise, ou autorisé par le Rulebreaker et dans les couleurs servies.
- `propose_utilities` (ligne 1359) : Propose jusqu'à `room` utilitaires de mana pertinents (cailloux, médaillons, Leyline).
- `candidate_lands` (ligne 1429) : Terrains proposables à l'ajout, et Counter des raisons d'exclusion.
- `utility_lands` (ligne 1475) : Terrains de l'identité permise que candidate_lands ne propose pas, l'optimiseur ne sachant chiffrer que les
- `default_size` (ligne 1529) : Taille visée sans --taille : 99, ou n pour un grand format (n >= LARGE_DECK). Une liste de 102
- `guard_start` (ligne 1535) : Repli du garde-fou : les terrains du deck (sans ceux que l'optimisation refuse), complétés des minimums
- `trim_slots` (ligne 1565) : Retire `excess` places de init_cfg (deck trop long après l'écran des terrains), d'abord au-dessus
- `cap_basics` (ligne 1589) : Ramène chaque basique de basics ({nom : nombre exact}) à son nombre dans init_cfg : la copie en trop (place
- `deck_land_rules` (ligne 1614) : Terrains imposés (--biland) et bannis (config) de ce deck : vidés d'abord, sinon la relance de tous les decks
- `run` (ligne 1623) : Analyse + optimisation de la manabase d'une liste (entries : parse_lines) ; rend le rapport (texte et
- `LandSession` (ligne 2451) : Logique de l'écran des terrains, sans affichage (contrôleur terminal : controleurs/ecrans.terrains, plus tard le web) :
- `parser` (ligne 2690) : Options de la manabase (lues par controleurs/deck.py ; leur aide est aussi celle du menu du lanceur).

## Tests

- `tests/test_atelier.py`
- `tests/test_cartes_custom.py`
- `tests/test_commandant_liste.py`
- `tests/test_couleurs.py`
- `tests/test_couts_de_mana.py`
- `tests/test_decks_reference.py`
- `tests/test_ecran_terrains.py`
- `tests/test_equilibrage.py`
- `tests/test_fusion_lignes.py`
- `tests/test_optimiseur.py`
- `tests/test_ordre.py`
- `tests/test_rapport_texte.py`
- `tests/test_regles_speciales.py`
- `tests/test_styles.py`
- `tests/test_synergie.py`
- `tests/test_terrains.py`

## Cartes particulières

### Blighted Woodland

[[Cartes/Blighted Woodland|Blighted Woodland]]

- ligne 1493 : () est de la rampe : gardée

### Bojuka Bog

[[Cartes/Bojuka Bog|Bojuka Bog]]

- ligne 196 : toujours autorisés
- ligne 198 : imposés dans tout deck avec du noir

### Gingerbread Cabin

[[Cartes/Gingerbread Cabin|Gingerbread Cabin]]

- ligne 709 : le rappel du jeton Food (« You gain 3 life ») n'est pas un gain de vie du terrain

### Gond Gate

[[Cartes/Gond Gate|Gond Gate]]

- ligne 2063 : imposé dans tout deck Gate (Gates dégagées en entrant + toutes leurs couleurs)

### Maze's End

[[Cartes/Maze's End|Maze's End]]

- ligne 205 : famille Gate sans le type Gate
- ligne 2056 : imposé à partir de MAZE_MIN_GATES Gates (condition de victoire)

### Mountain Stronghold

[[Cartes/Mountain Stronghold|Mountain Stronghold]]

- ligne 1500 : identité incolore, mais ne sert que les créatures rouges

### Path of Ancestry

[[Cartes/Path of Ancestry|Path of Ancestry]]

- ligne 193 : fixing pur malgré le scry
- ligne 1258 : bonus avec un commandant changelin (tous les types de créature)

### Rainbow Vale

[[Cartes/Rainbow Vale|Rainbow Vale]]

- ligne 165 : interdits par nom (changent de contrôleur / reviennent en main)

### Temple of the False God

[[Cartes/Temple of the False God|Temple of the False God]]

- ligne 196 : toujours autorisés

### The World Tree

[[Cartes/The World Tree|The World Tree]]

- ligne 196 : toujours autorisés

### Undiscovered Paradise

[[Cartes/Undiscovered Paradise|Undiscovered Paradise]]

- ligne 165 : interdits par nom (changent de contrôleur / reviennent en main)

### Urborg, Tomb of Yawgmoth

[[Cartes/Urborg, Tomb of Yawgmoth|Urborg, Tomb of Yawgmoth]]

- ligne 198 : imposés dans tout deck avec du noir

### Yavimaya, Cradle of Growth

[[Cartes/Yavimaya, Cradle of Growth|Yavimaya, Cradle of Growth]]

- ligne 201 : imposé dans tout deck avec du vert
