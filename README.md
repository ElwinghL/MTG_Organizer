---
tags: [code, readme]
commit: "4319bfe2313c7e5260a35ad886752e0a1a9f7508"
date: 2026-12-31
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# README du projet

# MTG_Organizer

[![CI](https://github.com/ElwinghL/MTG_Organizer/actions/workflows/ci.yml/badge.svg)](https://github.com/ElwinghL/MTG_Organizer/actions/workflows/ci.yml)
![Couverture](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/ElwinghL/MTG_Organizer/badges/couverture.json)
![ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/ElwinghL/MTG_Organizer/badges/ruff.json)

Outils Python (Linux) pour optimiser et documenter des decks **Magic: The Gathering – Commander** au format texte Moxfield (`1 Sol Ring (CMM) 400`).

Ce que fait le projet, à partir d'une decklist :

1. **optimise la base de mana** : choisit les terrains qui maximisent la probabilité de jouer ses sorts dans les temps (simulation), puis **équilibre** le deck (ramp, pioche, removal...) ;
2. **harmonise les impressions** : choisit un set cohérent pour chaque carte, selon tes préférences ;
3. **génère un vault Obsidian** : une note par deck (présentation, rapport), par carte, par mot-clé, par type de carte, avec les rulings ;
4. **prépare l'import dans Tabletop Simulator** : chaque note de deck donne le dos de carte et le playmat associés à son identité de couleur ou au deck lui-même (`config/tts.json`), la commande `playmat` prête à coller dans le chat de TTS, et le lien Moxfield ou la liste à donner à l'importeur (commandant, deck, sideboard et jetons, dans le format vérifié par des imports réels : `tests/tts/FORMAT.md`). L'entrée `tts` copie ces éléments un par un.

Tout se pilote depuis le **lanceur** ; chaque script reste utilisable seul en ligne de commande.

## Installation

Il faut Python 3. Depuis la racine du dépôt :
- Linux, macOS : `sh installer.sh`
- Windows (PowerShell) : `powershell -ExecutionPolicy Bypass -File installer.ps1`

Le script crée un environnement virtuel `.venv/` et y installe les paquets de `requirements.txt`. On peut le relancer pour mettre les paquets à jour. Sur Debian / Ubuntu, s'il signale que le module venv manque : `sudo apt install python3-venv`.

Lancement : `.venv/bin/python lanceur.py` (Windows : `.venv\Scripts\python.exe lanceur.py`).

## Premier lancement

1. Lance le lanceur (voir ci-dessus) : il ouvre l'atelier (voir plus bas). Il ne tourne que dans `.venv/` : lancé avec un autre Python, il s'y relance ; sans `.venv/`, ou s'il y manque un paquet de `requirements.txt`, il renvoie vers le script d'installation.
2. Outil **Données Scryfall** (menu Outils de l'atelier) : télécharge le fichier de cartes et prépare l'index (quelques minutes la première fois, ~8 s ensuite). Sans lui, rien d'autre ne fonctionne (autocomplétion des noms comprise).
3. Mets une decklist dans `originaux/` : l'atelier la montre à l'accueil.

Les scripts de `src/` n'utilisent que la bibliothèque standard. Chaque entrée se lance aussi sans l'atelier, par `lanceur.py <entrée> [options]` (`lanceur.py <entrée> --help` liste ses options) :
`python3 lanceur.py chaine originaux/MonDeck.txt --commander "Nom du commandant"` (chaîne complète) ou `python3 lanceur.py manabase ...` (terrains seulement)

## Organisation des dossiers

| Dossier | Contenu |
|---|---|
| `originaux/` | decks d'origine (exports Moxfield bruts, un `.txt` par deck), jamais modifiés ; c'est là que le lanceur va chercher les decks |
| `decklist/` | decks modifiés par les outils : la version de référence, lue par le vault |
| `rapports/` | rapports générés (base de mana, sets choisis, aperçu des impressions) |
| `scryfall_data/` | données Scryfall : cartes, rulings, index et caches |
| `config/` | préférences : sets favoris / interdits / bannis, impressions choisies et réglages esthétiques (`sets_config.json`), choix de cartes : terrains et suggestions bannis, cœur, exclus, planchers (`choix_cartes.json`, déplacés automatiquement depuis `sets_config.json` au premier lancement), mémoire de l'ancien menu (`lanceur.json`, lue une seule fois pour créer `decks.json`, plus écrite), notes de présentation des decks (`presentations/`), commandant et son impression par deck (`commandants.json` ; un 4e élément optionnel, ex. `"custom/Chat_Plot_de_Paille.png"`, donne l'image d'un commandant maison dans la page d'aperçu ; deux partenaires, `--commander "A ; B"`, s'y notent en deux entrées `[[carte, set, numéro], [carte, set, numéro]]`, pas encore lues par le vault, l'export TTS ni la page d'aperçu), dos et playmats TTS par identité ou par deck (`tts.json`), liens Moxfield des decks (`moxfield.json`), fiche de chaque deck : commandant, buts, options (`decks.json`, réglée dans l'atelier ; lue par la relance, le vault, TTS et l'aperçu pour le commandant) |
| `custom/` | cartes maison (une par `.txt`, modèle : `custom/_modele.txt`) |
| `vault/` | vault Obsidian généré (`./obsidian.sh` l'ouvre) |
| `src/` | les scripts ; `lanceur.py` est à la racine |

Format d'une decklist : une carte par ligne, `1 Sol Ring (CMM) 400` (le set et le numéro sont facultatifs). Le commandant n'est pas dans la liste : on le donne avec `--commander`.

Les decks d'origine vont dans `originaux/` : les scripts écrivent la version modifiée dans `decklist/`, `originaux/` garde la trace de départ. Aucun `.txt` ne doit traîner à la racine.

## L'atelier

`lanceur.py` sans argument ouvre l'atelier. Au premier lancement, s'il n'y a pas encore de `config/decks.json`, il crée la fiche de chaque deck d'après les options mémorisées par l'ancien menu (entrée `fiches`).

- **Accueil** : à gauche les decks de `decklist/` et de `originaux/` (`*` : pas encore dans `decklist/`), puis **Outils** ; à droite le résumé du deck choisi (commandant, buts, cartes, terrains, MV moyenne, dernier passage d'après `rapports/`). ↑ ↓ choisir, Entrée ouvrir, **o** outils, **w** atelier dans le navigateur, Échap quitter.
- **Fiche de deck** : commandant (Tab complète, « A ; B » pour deux partenaires), buts (« tribal Elf », « mot-cle mutate », « style flash », « style landfall » ; Tab complète, avec le libellé des styles ; Suppr retire le but choisi dans la liste), autres options de la chaîne (Tab complète). Entrée enregistre le champ dans `config/decks.json` ; une valeur refusée (commandant qui ne peut pas l'être, couple non permis, style inconnu) est expliquée et rien n'est écrit. Courbe de mana des sorts en bas. Touches des actions, depuis la zone Actions : **c** chaîne complète et **m** manabase (depuis `originaux/`), **e** équilibrage, **v** valider (impressions, `decklist/`, vault, presse-papier : la liste la plus récente du deck, la proposition de `rapports/` laissée par **m** ou **e** si elle est plus récente que `decklist/`, son chemin est affiché sous la touche), **t** TTS (depuis `decklist/`). Les écrans des terrains et de l'équilibrage s'ouvrent toujours. Tab passe d'une zone à l'autre hors des champs, ↑ ↓ entre les champs, Échap revient à l'accueil.
- **Nouveau deck** (**n** à l'accueil) : un nom (refusé s'il existe déjà) et un commandant (Tab complète) ; l'atelier crée `originaux/<nom>.txt`, vide, et sa fiche, puis ouvre l'ajout de cartes.
  - **Générer le deck** : remplis aussi **Mécanique** (ce que le deck cherche à faire, en français ou en anglais : « des ours, des jetons et du blink ») et/ou **Essentielles** (cartes à garder, « A ; B », nom anglais ou français : « Anneau solaire »). Les types de créature se tapent aussi en français (« des baleines », « des crabes »). L'atelier en tire les buts de la fiche (tribal, mot-clé, style), puis propose les sorts : les essentielles, 20 cartes choisies par synergie, et de quoi remplir les autres places des sorts (ramp, pioche, removal...). Tu relis la proposition : **Entrée** crée le deck et ouvre l'ajout de cartes (retirer, ajouter), **Échap** revient au formulaire sans rien écrire. Les terrains viennent ensuite de la chaîne (**c** dans la fiche). Un mot non reconnu est ignoré : ajoute le but qui manque dans la fiche.
- **Ajout de cartes** (**a** dans la fiche) : à gauche les cartes jouables dans l'identité du commandant, par rang EDHREC (✔ : déjà au deck), filtrées en tapant leur nom ; à droite les cartes qui synergisent avec le deck, recalculées après chaque ajout. Tab change de liste, Entrée ajoute (plusieurs exemplaires pour un basique), Suppr retire, Échap revient à la fiche. Chaque changement réécrit `originaux/<nom>.txt` (le deck en construction) en gardant ses autres lignes telles quelles ; la chaîne (**c**) en tire ensuite `decklist/`. La courbe de mana et le compte de cartes suivent.
- **Outils** : les outils qui ne portent pas sur un deck (Données Scryfall, sets, cartes personnalisées, vault `--scan` / `--reset`, aperçu des impressions, relance de tous les decks, fiches) avec leurs options et leur aide ; **F5** ou Entrée dans les options lance, Échap revient à l'accueil.
- Chaque exécution est historisée dans `vault/.historique.jsonl` (sert à documenter le deck).

### L'atelier dans le navigateur

`lanceur.py web` (ou **w** à l'accueil de l'atelier) ouvre la même chose dans une page locale (serveur sur `127.0.0.1`, port 8766 par défaut, `--port N` ; Ctrl+C l'arrête) :

- **Accueil** : les decks (état, dernier passage) et le formulaire **Nouveau deck**. Avec **Mécanique** et/ou **Essentielles** remplis, il génère le deck comme dans le terminal : la proposition (buts, cartes) s'affiche, **Créer le deck** l'écrit et ouvre la fiche, **Revenir** n'écrit rien.
- **Fiche** : commandant, buts, options, avec les mêmes propositions que dans le terminal à mesure qu'on tape ; chaque changement est vérifié puis enregistré dans `config/decks.json`, ou expliqué s'il est refusé.
- **Ajouter des cartes** : cartes jouables (filtre par nom, rang EDHREC) et synergie avec le deck, boutons + et − ; chaque changement réécrit `originaux/<nom>.txt`. Une liste changée ailleurs entre-temps (atelier du terminal, chaîne) est relue avant. En bas, les **commentaires** des cartes du deck : nom de la carte et texte (1000 caractères au plus), × pour en retirer un ; ils sont gardés dans `config/commentaires.json`, même quand la carte sort du deck, et recopiés dans le vault.
- **Actions** (chaîne, manabase, équilibrage, valider, TTS) : sans les écrans à cocher (terrains, équilibrage), qui restent dans le terminal. La sortie s'affiche au fil de l'action ; une seule action à la fois par deck ; la case « presse-papier » (cochée par défaut) choisit si la liste est copiée. Chaque action est historisée comme dans le terminal.

Dans un terminal, les chemins affichés par les scripts (rapports, listes, notes du vault) sont cliquables (liens OSC 8 : terminal de VSCodium, GNOME Terminal, Konsole, kitty) ; ailleurs, ou en sortie redirigée, ils restent du texte simple.

## La chaîne principale

Entrée « Chaîne complète » du lanceur, ou `lanceur.py chaine` : `manabase.py` → `equilibrage.py` → (`manabase.py` à nouveau) → `homogeneise_sets.py` → vault (`controleurs/vault.py`).
L'entrée « Mana base » (`manabase.py` seul) ne fait que l'étape 1 : rapport et liste proposée dans `rapports/`. Lancés seuls, `manabase.py` et `equilibrage.py` laissent la liste choisie dans `rapports/` et `decklist/` intact ; la fin donne son chemin complet et comment la valider : touche **v** de l'atelier, ou `lanceur.py homogeneise <chemin> --nom <deck>` (impressions, `decklist/`, vault, comme la chaîne).

1. **Mana base** : optimise les terrains (recuit simulé + simulation Monte Carlo), ajoute des utilitaires de mana si le deck a de la place, écrit `rapports/<deck>.manabase.txt`, les mêmes données en JSON (`rapports/<deck>.manabase.json`, avec les options du lancement et leur empreinte) et une liste proposée. Depuis le lanceur, les changements passent par l'[écran des terrains](#écran-des-terrains).
2. **Équilibrage** : compte les cartes par fonction et propose des retraits / ajouts (voir [Équilibrage du deck](#équilibrage-du-deck)). Depuis le lanceur, les changements cochés sont appliqués ; si des cartes ont changé, la manabase est refaite une fois sur la liste modifiée, avec son écran des terrains.
3. **Homogénéiser les sets** : choisit les impressions pour minimiser le nombre de sets différents (set des terrains, réglages esthétiques, sets favoris/interdits respectés). Une carte déjà dans le set retenu garde son numéro s'il est lisible (une autre illustration choisie exprès) ; une impression que les réglages esthétiques ne retiennent pas passe à une impression retenue du même set, et une impression imposée dans la page d'aperçu est toujours appliquée. La liste finale va dans `decklist/` et dans le presse-papier : colle-la dans Moxfield. L'impression du commandant est notée à part, dans `config/commandants.json`. Rapports : `rapports/<entrée>.sets_choisis.txt` (sets retenus), `rapports/<entrée>.rapport.txt` (carte par carte) et les mêmes données en JSON (`rapports/<entrée>.homogeneisation.json`), où `<entrée>` est le nom de la liste traitée (`<deck>.manabase_proposee` dans la chaîne).
4. **Vault Obsidian** : met à jour les notes du deck (voir [Vault Obsidian](#vault-obsidian)).

Options de `chaine.py` : `--no-homogeneise` coupe après l'étape 2, `--sans-equilibrage` saute l'étape 2, `--no-vault` saute l'étape 4, `--no-clipboard` évite la copie, `--interactif` ouvre les écrans à cocher (ajouté par le lanceur). Ses autres options sont celles de la manabase (ci-dessous), passées telles quelles, plus `--type` et `--cout-min` / `--cout-max` pour l'équilibrage.

`homogeneise_sets.py --illustration MOT` (ex. `cat`) privilégie les illustrations portant l'étiquette Scryfall `art:MOT` : chaque carte qui existe avec ce motif ne garde que ces impressions (mêmes critères que d'habitude : sets bannis, réglages esthétiques), puis les sets sont réduits comme d'habitude ; une impression forcée reste prioritaire. La recherche se fait en ligne une seule fois par mot (cache `scryfall_data/illustrations.json`, `--refresh` pour la refaire). Le rapport `rapports/<deck>.illustration.txt` donne le coût en sets, pour chaque carte l'impression retenue et celle qu'elle aurait eue sans le motif, et les impressions avec motif écartées avec la raison : pour revenir sur un choix, force l'impression voulue (page d'aperçu). Les étiquettes Scryfall sont saisies par des bénévoles : une illustration peut montrer le motif sans être étiquetée.

### Options de la manabase (principales, aussi acceptées par la chaîne)

| Option | Effet |
|---|---|
| `--commander NOM` | Fixe l'identité couleur (cartes personnalisées comprises) ; deux partenaires : `"A ; B"` (Partner, Partner with, Friends forever, Background, Doctor), identité réunie, couple non permis refusé |
| `--taille N` | Taille du deck sans commandant (défaut 99 ; la taille de la liste à partir de 150 cartes, grand format) |
| `--gate` `--cave` `--lair` `--desert` `--planet` `--town` | Maximise une famille de terrains. Avec `--gate` : Maze's End et Gond Gate sont imposés à partir de 10 Gates, et tous les terrains de type Gate sont acceptés |
| `--style landfall` `--style lifeloss` `--style lifegain` | Force une synergie (sinon détectée automatiquement) ; les autres styles ne changent rien à la manabase. Les anciennes options `--landfall`, `--perte-vie`, `--gain-vie` sont encore lues (mêmes styles) |
| `--no-auto` | Désactive la détection automatique |
| `--tribal TYPE` / `--no-tribal` | Autorise / interdit les terrains liés à un type de créature |
| `--mot-cle "M1>M2"` | Favorise les terrains qui citent un mot-clé (`devotion`, `energy`, `instant`…), dans l'ordre de préférence : le premier mot donne le bonus entier, le n-ième (n − position) / n du bonus (`--mot-cle "token>graveyard"` : un terrain à jetons vaut le bonus, un terrain de cimetière la moitié ; un terrain qui cite les deux prend le meilleur). Répétable, les valeurs s'ajoutent dans l'ordre. Dans l'équilibrage, l'ordre ne change rien. Avec `--tribal`, `--mot-cle token` ne retient que les terrains qui créent un jeton de ce type, un changelin ou la copie d'une de tes créatures (pas Treasure, Food, Zombie...) ; les types que les sorts du deck soutiennent comptent aussi (« Saprolings you control », « other Merfolk » : Sporecrown Thallid fait compter Saproling), annoncés au lancement |
| `--sans-degats` | Exclut (et retire du deck) les terrains qui infligent des dégâts ou font perdre de la vie : painlands (Caves of Koilos…), Horizon lands, Ancient Tomb, City of Brass, Mana Confluence. Les shocklands (payer 2 vies à l'entrée) ne sont pas touchés |
| `--sans-basiques` / `--avec-basiques` | Aucun terrain de base (exclut aussi les terrains qui cherchent des basiques : Evolving Wilds, Landscapes…) et favorise duals / triomes / shocks, cibles du ramp « par type » (Farseek, Nature's Lore, Three Visits). Activé **automatiquement** quand le ramp cherche par type et pas « basic land » et que le deck n'a pas de basiques ; `--avec-basiques` l'empêche |
| `--bilands-engages [PRIX]` | Exclut (et retire du deck) les terrains de 2+ couleurs qui entrent **non engagés** et dont l'impression la moins chère coûte au moins PRIX $ (défaut 10 $ : duals d'origine, Mana Confluence, City of Brass…). L'optimiseur les remplace par des terrains qui entrent engagés ou moins chers (prix Scryfall) |
| `--biland "Nom" "Nom"…` | Impose ces terrains, même avec `--bilands-engages` (exceptions) |
| `--libre` | Ne verrouille aucun terrain, sauf basiques, Temple of the False God, Reliquary Tower |
| `--allow-game-changers` | Autorise les Game Changers dans les propositions |
| `--type "T1>T2"` | Chaîne seulement, équilibrage : types de carte préférés dans les ajouts (`creature`, `instant`, `sorcery`, `artifact`, `enchantment`, `planeswalker`, `battle`), le premier d'abord (`--type "instant>sorcery>enchantment"`, entre guillemets : sinon le shell lit `>` comme une redirection). Une carte d'un type absent de la liste n'est proposée que si son rang EDHREC est au moins 4 fois meilleur que celui de la meilleure carte d'un type de la liste encore disponible (Sol Ring garde sa place dans un deck `--type enchantment`). Répétable, les valeurs s'ajoutent dans l'ordre ; l'ancien nom `--favoriser-type` est encore lu. Dans le lanceur, la complétion ouvre les guillemets et enchaîne les valeurs avec `>` ; Espace termine la liste. Ne vaut pas `--mot-cle` : sans effet sur les terrains de la manabase ni sur le thème (Utilitaire) ; pour cela, ajoute `--mot-cle TYPE` |
| `--cout-min N` / `--cout-max N` | Chaîne seulement, équilibrage : valeur de mana minimale / maximale des ajouts proposés, pour tous les ajouts, ramp compris (ex. `--cout-min 5` pour un deck qui veut des cartes chères) |
| `--sims N` `--iterations N` `--restarts N` `--seed N` | Réglages de précision / reproductibilité (défauts : 10000 itérations, 8 essais lancés en parallèle sur les processeurs ; même graine, même résultat) |
| `--bonus-multi X` | Poids des terrains multicolores |
| `--refresh` | Met à jour les données Scryfall |
| `--interactif` | Écran des terrains (et, dans la chaîne, de l'équilibrage) : retraits / ajouts à cocher, ajouté automatiquement par le lanceur ; voir [Écran des terrains](#écran-des-terrains). Sans lui : changements de terrains appliqués d'office, rapport d'équilibrage seulement |

Exemple :
```bash
python3 lanceur.py chaine originaux/MonDeck.txt --commander "Chat Plot de Paille" \
    --gate --style landfall --libre --mot-cle devotion --tribal Shapeshifter
```

### Écran des terrains

Avec `--interactif` (lanceur, `lanceur.py relance --interactif`, à chaque passage de la manabase), les changements de terrains et d'utilitaires de mana proposés par la manabase passent par une liste à cocher avant l'équilibrage, **tout coché au départ**. Sections : Retirer, Ajouter (avec la quantité et la description du terrain), Imposés (Urborg, Bojuka Bog, Yavimaya, Maze's End, Gond Gate, `--biland`), Verrouillés (terrains du deck gardés par prudence, avec la raison), Basiques (une ligne par couleur : nombre voulu, nombre au deck, proposé, plancher), puis Terrains utilitaires. L'écran s'ouvre toujours, même sans proposition. En tête : cartes du deck / taille visée, **nombre de terrains courant** (il suit les cases cochées et les basiques + / -), et terrains conseillés.
- Terrains utilitaires : tous les terrains de l'identité que la manabase ne propose pas, parce qu'elle ne chiffre que les couleurs (effets comme Arena ou Rogue's Passage, une seule couleur, game changers, double face sort / terrain), avec la raison, ce qui leur répond dans le deck et le rang EDHREC. N'y sont pas : les « interdit », les terrains qui ne font que du mana (fetch d'un seul terrain, mana seul : c'est le rôle de l'optimiseur ; une fetch de deux terrains comme Blighted Woodland, de la rampe, y reste) et ceux auxquels rien ne répond dans le deck. Avec `--tribal`, un terrain qui nomme un type de créature (Cavern of Souls, Path of Ancestry) compte comme le type du deck ; « non-Human » exclut un type, il ne le cite pas. Un terrain qui sert les créatures ou permanents d'une couleur hors de l'identité (Mountain Stronghold, « Red legendary creatures » pour un deck vert) n'y est pas ; la raison « sans mana » signale un terrain qui n'en produit aucun (Arena). Ordre : pertinence pour ce deck (type de créature du deck cité, Forests comptées, combat, marqueurs +1/+1, recherche de terrains, jetons Food / Treasure..., d'autant plus que le deck en a ; un effet que le commandant fait lui-même compte double), puis rang EDHREC. Rien n'est coché au départ : un terrain coché est ajouté sans prendre la place d'un autre, puis l'écran revient avec des retraits proposés jusqu'à la taille du deck. Page précédente / suivante saute de 20 lignes. **f** cherche par nom dans tout l'écran : tape le début ou un morceau du nom, la liste ne garde que les lignes trouvées (Correction efface une lettre ; pendant la saisie, b, e, r... s'écrivent au lieu d'agir) ; Entrée garde le filtre, Échap l'efface.

- Espace décoche / recoche, → ouvre Scryfall, **b** bannit le terrain pour tous les decks (`terrains_bannis` de `config/choix_cartes.json`), **e** sur un ajout ne le propose plus jamais pour ce deck, sans le bannir des autres (`terrains_exclus`, par deck), **r** sur un imposé le retire de ce deck, et du deck s'il y est (mémorisé dans `terrains_retires`, par deck), **d** sur un verrouillé le rend remplaçable dans ce deck, comme `--libre` pour ce seul terrain : l'optimiseur le garde ou propose mieux (`terrains_deverrouilles`, par deck). Entrée valide, Échap garde la liste telle qu'avant l'écran.
- Basiques : **+** / **-** règlent le nombre voulu, même sous le plancher (pour cet écran). À Entrée, le deck reçoit ce nombre exact et l'optimisation est refaite avec lui : une Forest de moins libère une place, proposée à un autre terrain ; une Forest de plus ne prend la place de rien, le deck dépasse sa taille et l'écran revient avec des retraits de terrains proposés jusqu'à la bonne taille (Échap pour sortir quand même). **p** fait du nombre voulu le plancher de ce deck, plus haut ou plus bas que le calculé (`planchers` de `config/choix_cartes.json`, par deck).
- Les changements cochés sont appliqués. L'écran suit le **plafond de terrains** (conseillés + 3, aucun avec la synergie landfall), pas la taille du deck : une place libre (ajout décoché) ou en trop (retrait décoché) est laissée à l'équilibrage, qui comble ou retire des sorts.
- Plus de terrains que le plafond : une case « J'accepte plus de N terrains » apparaît en tête (Espace la coche). Décochée, Entrée relance l'optimisation pour retirer le surplus (choix cochés et terrains gardés conservés, ajouts décochés et terrains retirés plus proposés pendant cette session) et l'écran revient, jusqu'au plafond. Si rien d'autre ne peut partir, un basique sort quand même, le plus nombreux d'abord, même sous le plancher ou une quantité gardée (3 Plains passent à 2) ; s'il ne reste plus rien de retirable d'office, tous les terrains du deck sont proposés, décochés. On ne sort au-dessus du plafond qu'avec la case cochée ou Échap.
- Deck plus long que sa taille après un basique monté ou un terrain utilitaire ajouté : l'écran revient avec des retraits de terrains jusqu'à la taille du deck, et la case « Garder ces terrains : N cartes pour T, sorts à retirer ensuite (équilibrage) ». Cochée, Entrée garde les terrains tels quels (et vaut aussi pour le plafond) ; l'équilibrage retire ensuite des sorts.
- En haut de l'écran, et dans le rapport (« Avant → après »), les couleurs sous-alimentées et sur-alimentées après les changements proposés.
- Seuls les changements retenus vont dans `rapports/<deck>.manabase_proposee.txt` ; dans la chaîne, l'équilibrage suit.

### Règles appliquées automatiquement

- **Plancher de basiques** (sauf mode sans basiques) : au moins 3 par couleur (plus s'il y a beaucoup de cartes qui cherchent des basiques), même si la liste n'a aucun terrain ; réglable par deck avec la touche **p** de l'écran des terrains.
- **Pentacolore** : les terrains incolores sont pénalisés, les bi/trilands favorisés (surtout sans ramp de basiques), les Thriving légèrement pénalisés.
- **Imposés** : Urborg et Bojuka Bog si noir, Yavimaya, Cradle of Growth si vert.
- **Fetchs** : une fetch compte comme source de chaque couleur qu'elle peut aller chercher, mais ne crée pas de terrain : un sort à deux symboles d'une couleur demande deux terrains (ou cailloux) distincts de cette couleur, hors fetchs. Utile quand une couleur ne vient que de basiques (commandant Rulebreaker). Pour un sort de plusieurs de ses couleurs, une fetch est partagée entre elles (elle ne pose qu'un terrain). Pas de bonus « terrain multicolore » à 4-5 couleurs pour une fetch, et jamais plus de fetchs qui ne cherchent que des basiques que de basiques dans la liste.
- **Commandant source de mana** : un commandant qui produit du mana (The Unluckiest Planeswalker, +1 : un mana de n'importe quelle couleur) paie un symbole des sorts joués après son tour de lancement, dans le score et dans la simulation. Un commandant sans effet de mana ne compte pas.
- **Simulation** : une fetch posée va chercher un terrain de ses couleurs dans la bibliothèque (un basique pour celles qui ne cherchent que des basiques) et le retire ; sans cible, elle ne donne rien. Elle donne donc une seule couleur, pas toutes celles qu'elle peut chercher.
- Les terrains qui copient l'effet du commandant sont écartés ; Solar Transformer et les cartes d'énergie ne sont proposés qu'avec `--mot-cle energy`.
- **Terrains interdits** : un terrain interdit déjà présent est retiré du deck.
- **Suggestions bannies** : `suggestions_bannies` dans `config/choix_cartes.json`, une liste par deck (`{"<deck>": ["Carte", …]}`, nom du fichier sans `.txt`, noms anglais), remplie par la touche **e** de l'écran d'équilibrage ou à la main : ces cartes ne sont plus jamais suggérées pour ce deck. `suggestions_bannies_partout` (une seule liste, touche **b**) : jamais suggérées, pour aucun deck. Dans les deux écrans (équilibrage, terrains), **b** vaut pour tous les decks et **e** pour ce deck seulement.
- **Cœur des decks** : `coeur` dans `config/choix_cartes.json`, `{"<deck>": ["Carte", …]}` (nom du fichier sans `.txt`), rempli par la touche **c** de l'écran d'équilibrage ou à la main : ces cartes ne sont jamais proposées au retrait dans ce deck. Pour en retirer une, enlève-la de la liste.
- **Terrains bannis pour tous les decks** : liste `terrains_bannis` (noms anglais) dans `config/choix_cartes.json`, par exemple `"terrains_bannis": ["Tarnished Citadel"]`. Ces terrains ne sont jamais proposés et sont retirés d'un deck qui les contient. Un nom qui ne correspond à aucune carte est signalé au lancement.
- **Impressions** : les impressions imposées (`impressions` de `config/sets_config.json`, choisies dans la page d'aperçu) passent d'abord ; les préférences de `config/sets_config.json` fixent l'ordre ; une carte va de préférence dans un set déjà utilisé par le deck ; ce que les réglages esthétiques écartent et les sets bannis ne servent qu'en dernier recours (voir [Réglages esthétiques](#réglages-esthétiques-des-impressions)).
- **Impression jamais utilisée** : une carte qui n'existe que sous des impressions réglées « jamais » (par défaut le numérique et le cadre futuriste de Future Sight, ex. Spellwild Ouphe FUT 151) est écrite sans set (`1 Spellwild Ouphe`) et signalée dans le rapport.

#### Réglages esthétiques des impressions

Clé `esthetique` de `config/sets_config.json`, réglée dans la page d'aperçu (entrée `apercu`, choix « Réglages esthétiques » dans la liste des decks : une liste déroulante par valeur connue de chaque critère, par famille) ou à la main ; `favoris` et `sets` des familles se règlent seulement à la main (un JSON invalide, une famille, un critère ou un niveau inconnu arrête les scripts avec un message). Pour chaque **critère**, une liste de valeurs par **niveau** ; une valeur non citée est acceptée, `"*"` vaut pour toutes les valeurs non citées :

| Niveau | Effet |
| --- | --- |
| `favoriser` | accepté, et préféré dans l'ordre de la liste : départage deux sets qui couvrent autant de cartes, et choisit l'impression dans un set ; ne coûte jamais un set de plus |
| `accepter` | retenu |
| `second` | second choix : seulement si la carte n'a aucune impression retenue |
| `ecarter` | dernier recours (après les sets bannis) |
| `dernier` | tout dernier recours |
| `jamais` | jamais utilisé |

Sans fichier `config/sets_config.json`, aucun goût n'est imposé (seuls le numérique et le cadre `future` sont `jamais`). Un fichier écrit avant ces réglages (sans clé `esthetique`) garde les goûts que le code imposait alors : bordure noire, cadre 2015, promos et effets écartés, impressions imposées des cailloux et des terrains LTC… ; ses decks ne changent pas, et la première sauvegarde (aperçu, entrée `sets`) écrit ces valeurs dans le fichier, à régler ensuite comme les autres.

Critères : `bordure` (`black`, `white`, `borderless`, `silver`, `gold`), `cadre` (`1993`, `1997`, `2003`, `2015`, `future`), `effets` (effets de cadre : `showcase`, `inverted`, `extendedart`, `legendary`…), `promos` (types de promo Scryfall), `full_art`, `textless`, `foil_seul` (aucune version non foil), `numerique` (ces quatre-là : `oui` / `non`), `types_de_set` (`memorabilia`, `alchemy`…). Le niveau d'une impression est celui de son pire critère.

Les réglages se donnent par **famille** : `cartes` (toutes), `terrains`, `basiques`, `artefacts` (artéfacts et enchantements non-créatures), `cailloux` (artéfacts qui produisent du mana). Une famille ne donne que ce qu'elle change, valeur par valeur, par rapport à sa parente (`basiques` < `terrains` < `cartes`, `cailloux` < `artefacts` < `cartes`). Une famille peut aussi avoir `sets` (réglages propres aux impressions d'un set), `favoris` (sets privilégiés pour la famille, dans l'ordre ; `"*"` marque la place des favoris globaux ; une entrée `{"sets": [...], "si": {critère: valeur}}` impose les impressions de ces sets qui ont ces valeurs, quels que soient les autres critères) et `favoris_acceptent_tout` (vrai par défaut : un set favori global prend toutes les impressions sauf `dernier` et `jamais`). Exemple :

```json
"esthetique": {
  "cartes": {
    "bordure": {"accepter": ["black"], "second": ["*"], "ecarter": ["borderless"]},
    "cadre": {"accepter": ["2015"], "second": ["*"], "jamais": ["future"]},
    "foil_seul": {"dernier": ["oui"]}
  },
  "terrains": {"effets": {"ecarter": ["*"]}, "favoris_acceptent_tout": false},
  "basiques": {"full_art": {"accepter": ["oui"]}},
  "cailloux": {"favoris": [{"sets": ["cmm"], "si": {"bordure": "borderless", "effets": "inverted"}}, "plst", "*"]}
}
```

Sans clé `esthetique`, tout est accepté sauf le numérique et le cadre futuriste (`jamais`). Les mêmes réglages colorent les impressions de la page d'aperçu (vert retenu, orange second choix, rouge à éviter, avec la raison) et choisissent l'impression des jetons (le meilleur niveau d'abord, puis le set de jetons d'un set du deck).

- **Présentation d'un deck** : générée automatiquement (archétype, conditions de victoire). Un fichier `config/presentations/<deck>.md` s'y ajoute en « Notes personnelles », ou remplace le texte généré s'il commence par `mode: remplace`.

## Équilibrage du deck

`equilibrage.py` compte les cartes (hors commandant) par fonction et les compare à des fourchettes, données ici pour 99 cartes et multipliées par taille / 99 avec `--taille` (arrondies, jamais sous 1 ; les planchers de retrait aussi) :

| Catégorie | Fourchette | Remarque |
|---|---|---|
| Terrains | 36 à 40 | signalé seulement : la manabase s'en charge |
| Ramp | 10 à 12 | |
| Pioche | 10 à 12 | un commandant qui pioche compte pour 1 |
| Removal ciblé | 5 à 8 | |
| Mass removal | 1 à 3 | |
| Protection, Tutor, Recursion, Sélection (regarder le dessus, prendre en main), Impulse draw, Jetons (de créature), Compteurs +1/+1, Clones, Réduction de coût, Lancement gratuit, Anthem, Mots-clés donnés (à toutes tes créatures), Copie de sort, Blink, Tour supplémentaire, Combat supplémentaire, Drain (perte de vie ou dégâts à chaque adversaire), Gain de vie, Aristocrates (sacrifice, morts), Mill, Self-mill, Exil du cimetière, Stax, Équipements et Auras, Vol de contrôle, Doubleurs (déclenchements, jetons, marqueurs), Déclencheurs de sorts, Imblocable, Fling, Attaque forcée (goad, créatures adverses forcées d'attaquer) | pas de fourchette | comptent comme des fonctions, mais aucun ajout ni retrait pour les remplir ; une carte qui n'a que celles-là compte aussi dans le cœur. Avec un commandant qui joue des cartes hors de la main (exil, cimetière, dessus de la bibliothèque), l'impulse draw compte en Pioche. Les catégories vides ne sont pas affichées |
| Utilitaire | 4 minimum, pas de maximum | cartes du thème donné par les options : `--tribal TYPE` (cartes qui renforcent ce type ou « le type choisi »), `--style` (dont `landfall` : landfall, terrains en plus par tour, terrains depuis le cimetière, fetchs : deux poses de terrain pour une carte ; `lifegain`, `lifeloss`), `--mot-cle` ; sans option de thème, pas de fourchette |
| Cœur du deck | 25 minimum, pas de maximum | cartes sans aucune de ces fonctions |

Les fonctions sont repérées sur le texte des cartes. Une carte peut en avoir plusieurs et compte alors dans chacune.

- **Cartes qui synergisent** : avant les ajouts, les 10 cartes hors deck les plus liées au deck, classées par synergie puis rang EDHREC ; les cartes maison (`custom/`), sans rang, y ont leur place. Une carte n'est que dans une des deux listes. La synergie (`src/synergie.py`, la même que pour les terrains utilitaires) se lit dans les deux sens : ce que la carte demande et que le deck a (créatures, marqueurs +1/+1, cimetière, jetons...), ce qu'elle est ou fait et que le deck demande ; un signal ne compte que si au moins 15 % du deck y répond. S'y ajoutent le type tribal (`--tribal`, poids plein), un type cité par au moins 2 cartes du deck (pesé selon les cartes de ce type), le plan déclaré (`--mot-cle`, `--style`) et l'effet du commandant. Un changelin (commandant maison compris) ne fait d'aucun type un thème. La raison s'affiche sur la ligne (« synergie : bear, marqueurs +1/+1 (commandant) »).
- **Ajouts proposés** : pour chaque catégorie sous son minimum, le manque + 2 cartes, légales, dans l'identité du commandant, classées par rang EDHREC (données Scryfall), les cartes polyvalentes favorisées, ainsi que les types donnés par `--type`, dans l'ordre donné (un type absent ne passe que s'il vaut 4 fois mieux, voir les options de la manabase) : avec n types, le rang est divisé par 2 × n pour le premier, … , par 2 pour le dernier (un seul type : par 2). Les balayages **asymétriques** (qui épargnent ton camp : « you don't control », « your opponents control », « non-Dragon creatures », « aren't of the chosen type », dans la phrase même du balayage) ont leur rang divisé par 2 et s'affichent « Mass removal asymétrique » ; en retrait, les balayages symétriques partent avant eux. Chaque proposition affiche toutes ses fonctions (« Pioche, Removal ciblé ») et, après « · », ses types favorisés, puis « sel 1.9 » si sa **saltiness** EDHREC (à quel point elle frustre la table, de 0 à 3 environ, médiane 0.13 ; donnée MTGJSON) atteint 1. Affichage seulement : la saltiness ne change pas le classement. Jamais de Game Changer, de terrain ni de carte bannie pour ce deck (`suggestions_bannies`). `--cout-min` / `--cout-max` bornent la valeur de mana de tous les ajouts.
- **Retraits proposés** : l'excédent des fonctions au-dessus de leur maximum (le thème et le cœur n'en ont pas : beaucoup de cartes du plan du deck n'est pas un défaut), puis de quoi faire de la place sans faire passer une fonction sous son minimum, ni le thème sous 12 cartes, ni le cœur sous 30. Aucune catégorie de la carte ne doit passer sous son minimum (ou son plancher). Les cartes à une seule fonction d'abord (cœur en dernier), puis celles à plusieurs fonctions, les moins bien classées d'abord ; jamais le commandant, un terrain ni une carte maison.
- **Deck trop long** (plus de cartes que la cible) : autant de retraits en plus que de cartes en trop.
- **Sort qui cherche un basique absent** : un sort qui cherche un basique nommé (« basic Plains », « basic Forest or Plains ») alors que le deck a moins de 2 de chacun de ces basiques est proposé au retrait en premier, et sa place sert aux ajouts (sauf carte du cœur ; « basic land » n'est jamais concerné).
- **Rapport** : `rapports/<deck>.equilibrage.txt`, toujours écrit, et les mêmes données en JSON (`rapports/<deck>.equilibrage.json`, avec les options du lancement et leur empreinte).
- **Journal des choix** : les écrans d'équilibrage et des terrains notent chaque décision dans `config/journal_choix.jsonl` : une ligne par session (jour, outil, deck, commandant, couleurs, options), puis une ligne par carte (écran, ajout ou retrait, cochée, ignorée, bannie, mise au cœur ou sortie, exclue, retirée). Échap ne note que les touches b, c, e, r, déjà appliquées. Le fichier n'est jamais réécrit : il servira à affiner les suggestions d'après tes choix passés.
- **Écran des catégories** (`--interactif`), avant le rapport et l'écran à cocher (après celui des terrains dans la chaîne) : Ramp, Pioche, Removal ciblé, Mass removal, Utilitaire et Cœur du deck, avec leur compte et leur fourchette. Espace décoche une catégorie que le deck ignore volontairement (un deck stax sans pioche, un deck sans balayage) : elle n'a plus de fourchette, ni ajout pour un manque, ni retrait pour un excédent, ni plancher qui protège ses cartes ; le rapport l'affiche « désactivée ». Entrée valide : le choix va dans la fiche du deck (`config/decks.json`, option `--sans-categorie CAT`, répétable, aussi utilisable en ligne de commande) et vaut pour les lancements suivants (atelier, relance) ; un deck sans fiche le garde pour ce lancement seulement. Échap garde le choix actuel. Les fourchettes elles-mêmes se règlent avec `--bracket`.
- **Écran à cocher** (`--interactif`, depuis le lanceur ou `lanceur.py relance --interactif`) : ↑ ↓ pour naviguer, Espace pour cocher, → pour ouvrir la carte sur Scryfall dans le navigateur (le terminal garde le focus sous X11 si `xdotool` est installé), **f** pour chercher une carte par nom (comme à l'écran des terrains), **b** pour bannir la carte des suggestions de tous les decks (`suggestions_bannies_partout`), **e** sur un ajout pour l'écarter de ce deck seulement (`suggestions_bannies`, dans `config/choix_cartes.json`), **c** sur une carte à retirer pour la déclarer du cœur de ce deck (plus jamais proposée au retrait ; mémorisée dans `coeur` de `config/choix_cartes.json`, par deck), Entrée pour valider et passer à l'écran suivant ; si le deck n'a pas sa taille (par exemple des ajouts bannis), les choix cochés sont appliqués et l'écran revient avec de nouvelles propositions pour combler, cartes bannies exclues. Échap pour sortir.
- **Écran « deck complet »**, toujours après le premier : toutes les cartes comptées, par catégorie comme dans le rapport (hors terrains, commandant et cartes maison ; une carte à plusieurs fonctions apparaît dans chacune ; une carte protégée avec **c** apparaît aussi sous « Cœur du deck »). « Pioche* » signale une pioche qui n'est pas forcément la tienne (« each player draws », « target player draws »... ; liste dans `src/roles.py`). Espace marque une carte à retirer (partout où elle apparaît) ; sur une carte du cœur, Espace la sort seulement du cœur, sans la retirer du deck : le bilan suivant décide s'il faut la proposer au retrait. **c** protège ou déprotège (cœur du deck, marqué « (cœur) »), → ouvre Scryfall. Entrée : des cartes marquées sont retirées ou sorties du cœur, le bilan est refait et l'écran des suggestions revient (les places libres passent avant tout retrait, et assez d'ajouts sont proposés pour les remplir) ; ni l'un ni l'autre, c'est fini. La liste défile avec la ligne choisie, le rappel des touches reste en bas.
- **Courbe de mana**, en tête de l'écran des terrains (fixe : les terrains n'y comptent pas) et des deux écrans d'équilibrage : histogramme des sorts (hors terrains et commandant) par valeur de mana, 0 à 7+, compte sous chaque colonne. Elle suit les cases cochées (écran des suggestions) ou les cartes marquées (deck complet) : écart par colonne en vert (+) ou rouge (-), MV moyenne avant → après. Le titre (avec le nom du deck, sur les trois écrans : utile avec `lanceur.py relance --interactif`), le bilan et la courbe restent en haut quand la liste défile, les touches en bas.
- **La boucle** : suggestions → deck complet → suggestions… jusqu'à un écran « deck complet » validé sans retrait. Un écran de suggestions validé avec un compte faux revient avec de quoi combler ; s'il est validé une deuxième fois avec encore trop de cartes, c'est l'écran « deck complet » qui s'ouvre, pour trier dans tout le deck (son en-tête donne le compte : « deck 101 / 99 »). Échap, à n'importe quel écran, sort de la boucle en gardant ce qui a été validé par Entrée (le deck peut alors rester sous sa taille). Les changements sont écrits dans `rapports/<deck>.equilibrage_propose.txt` ; dans la chaîne, la manabase est ensuite relancée une seule fois sur cette liste, sans nouvel équilibrage, **seulement si la courbe a changé ce qu'elle en lit** : nombre de terrains conseillés différent, ou sources visées d'une couleur qui bougent d'au moins 1 (la raison est affichée). Elle est aussi relancée quand la liste a plus de cartes que la taille visée, même après Échap sans rien valider : seul l'écran des terrains propose des retraits de terrains (une liste trop courte, elle, reste à combler). Sinon la chaîne affiche « Courbe presque inchangée » et la liste équilibrée devient la liste de référence telle quelle. Lancé seul, rien n'est relancé : la liste reste dans `rapports/`, la touche **v** de l'atelier la valide (`decklist/`).

Le deck peut venir de `decklist/` ou de `originaux/` (le lanceur propose les deux). Seul : `python3 lanceur.py equilibrage decklist/MonDeck.txt --commander "Nom" [--style landfall] [--tribal Merfolk]` écrit le rapport et ne modifie rien. Avec `--interactif` (entrée « Équilibrage du deck » du lanceur, ou le Python du venv), l'écran à cocher s'ouvre et la liste modifiée est écrite dans `rapports/<deck>.equilibrage_propose.txt`, sans toucher à `decklist/` ni rien relancer. En fin de script, la liste finale (la modifiée, sinon celle analysée) est copiée dans le presse-papier, sauf avec `--no-clipboard`.

## Cartes qui brisent les règles

Les decks servent entre amis : une carte hors règles n'est jamais refusée ni retirée, elle est seulement signalée dans la note du deck (encadré « Hors règles ») : carte non légale en Commander, hors de l'identité du commandant, ou en trop d'exemplaires (Relentless Rats, Seven Dwarves et les autres cartes qui le permettent sont reconnues d'après leur texte).

- **Couleurs servies par la manabase** : celles du commandant, plus celles des cartes (hors terrains) déjà dans le deck. Les terrains non basiques et les cailloux proposés restent dans l'identité du commandant ; les autres couleurs viennent des basiques. Command Tower, Arcane Signet et les autres cartes « commander's color identity » ne comptent que pour les couleurs du commandant.
- **Commandants Rulebreaker** (`src/regles_speciales.py`, table `RULEBREAKERS`) : The Unluckiest Planeswalker (Auras), Seluma (Angels), Maular (créatures de valeur de mana 7+), Hadran (créatures de force 4+), Byode (cartes Universes Beyond)... L'équilibrage peut proposer les cartes qu'ils autorisent hors identité, mais seulement dans les couleurs que le deck joue déjà ; Grizzlegom autorise tous les terrains. Alesha et Tolabow : leur règle ne se lit pas dans les données Scryfall, rien n'est proposé hors identité, les cartes déjà au deck sont acceptées. La note du deck recopie le texte officiel de la règle.
- **Note de carte** : encadré « Brise une règle » (construction : Rulebreaker, exemplaires multiples, deux commandants, compagnon ; jeu : Platinum Angel, Reliquary Tower, Paradox Haze...).

## Relancer tous les decks d'un coup

Outil « Relancer tous les decks » de l'atelier, ou `python3 lanceur.py relance`.
Pour chaque `decklist/*.txt`, rejoue la chaîne complète avec les options de sa fiche (`config/decks.json` : commandant, buts, options). Un deck sans fiche reprend les options de son dernier lancement (`vault/.historique.jsonl`), sinon aucune (signalé). Sans `config/decks.json` (atelier jamais ouvert), la relance s'arrête : ouvre l'atelier ou lance `lanceur.py fiches` d'abord. Le presse-papier n'est pas touché ; un récapitulatif (✔/✘, durée) clôt le run.

Par défaut, sans écrans et plusieurs decks à la fois : autant que de processeurs, dans la limite de la mémoire libre (1 Go par deck, 1 Go laissé au reste du PC ; un seul deck à la fois hors Linux), nombre annoncé au départ. La manabase applique ses changements d'office, l'équilibrage écrit son rapport sans rien changer. La sortie de chaque deck va dans `rapports/<deck>.relance.log`, une ligne s'affiche quand il finit. Les impressions (`decklist/`) puis le vault suivent, un deck après l'autre ; un deck en échec n'y passe pas. Ctrl+C arrête tous les decks en cours.

| Option | Effet |
|---|---|
| `--dry` | Affiche les decks et options sans rien lancer |
| `--seulement NOM...` / `--sauf NOM...` | Filtre sur le nom du deck |
| `--opts "--sans-degats"` | Ajoute des options à tous les decks |
| `--stop` | S'arrête au premier échec |
| `--sans-equilibrage` | Saute l'équilibrage |
| `--interactif` | Un deck après l'autre, avec les écrans : terrains, puis catégories et cartes à cocher (Échap passe au suivant) |
| `--impressions` | Impressions seules : chaque liste de `decklist/` réharmonisée sur place (après un changement des réglages de sets), puis le vault ; ni manabase ni équilibrage |

## Cartes personnalisées

Un fichier `.txt` par carte dans `custom/` (voir `custom/_modele.txt`). Entrée **Cartes personnalisées** du lanceur : liste et valide. Elles sont rajoutées à l'index à **chaque chargement / refresh**, donc utilisables comme commandant ou dans une decklist. Elles ne sont jamais modifiées par l'homogénéisation. Un changeling est automatiquement de tous les types de créature. Relis leurs textes : ce sont des traductions saisies à la main.

## Vault Obsidian

Ouvre le dossier `vault/` comme vault dans Obsidian, ou lance `./obsidian.sh` : il enregistre le vault dans la configuration d'Obsidian si besoin (Obsidian doit alors être fermé) puis l'ouvre. Le vault s'ouvre sur la vue graphique globale (Ctrl+G pour y revenir).

- `Decks/<deck>.md` : commandant, identité, **options utilisées** (dernière commande rejouable de chaque script, avec sa date), **présentation générée automatiquement** (archétype, plan de jeu, condition de victoire, type de jeu, points d'attention ; tes notes dans `config/presentations/<deck>.md` y sont ajoutées), liste par type avec liens **Scryfall** (rulings en bas de page) et **EDHREC**. Sans `--commander`, le commandant est lu dans l'historique, le rapport de manabase ou `config/commandants.json`.
- `Decks/Rapports/<deck> - rapport.md` : **synthèse** des rapports (manabase, lue dans `rapports/<deck>.manabase.json` : couleurs avant / après, synergies, échanges, terrains exclus, simulation ; sets : lus dans `rapports/<deck>.manabase_proposee.homogeneisation.json`, sets retenus, cartes en set banni). Un deck dont la manabase ou l'homogénéisation n'a pas été relancée depuis l'arrivée du JSON affiche « à régénérer » dans la section concernée : relance la chaîne sur ce deck. Les fichiers de `rapports/` ne sont jamais traités comme des decks.
- Section **Tabletop Simulator** de chaque note de deck : le dos de carte et le playmat du deck, la commande `playmat <url>` à coller dans le chat de TTS, puis le lien Moxfield ou la liste à coller dans l'importeur (commandant en premier, cartes triées par type, cartes maison exclues et signalées). `python3 lanceur.py tts` copie ces éléments un par un. Les URL se règlent dans `config/tts.json` :
  - une entrée par identité, lettres dans l'ordre WUBRG (`"WBG"` pour Abzan, `"C"` pour incolore) : `"WBG": {"dos": "https://…/dos.png", "playmat": "https://…/playmat.png"}` ;
  - une entrée au nom d'un deck (`"Karador_Landfall": {"playmat": "https://…"}`) remplace celle de son identité, pour un playmat ou un dos propre à ce deck ;
  - une URL vide est ignorée. L'URL doit être l'adresse directe de l'image (clic droit sur l'image, « Copier l'adresse de l'image »), publique pour que les autres joueurs la voient : une image que tu crées doit donc être hébergée en ligne.
- `Cartes/<carte>.md` (option `--cartes`, activée dans la chaîne) : texte, liens, type, decks qui l'utilisent → graphe Obsidian ; rulings recopiés (option `--rulings`, activée dans la chaîne et avec `--reset`) ; pour chaque deck, l'impression jouée (set et numéro, lien Scryfall), et en tête les illustrations de ces impressions, face par face, une même illustration n'apparaissant qu'une fois. Les images sont chargées depuis Scryfall par Obsidian : sans réseau, elles ne s'affichent pas. Section « Dans le code » : les endroits du code qui traitent la carte à part (terrain imposé ou interdit, règle de construction brisée...), avec un lien vers la note `Projet/Code/<module>.md` ; une carte traitée à part a sa note même si aucun deck ne la joue. Section « Commentaires » : ceux de `config/commentaires.json`, deck par deck ; une carte commentée sortie du deck est listée dans la note du deck, avec ses commentaires. Données MTGJSON : saltiness EDHREC, et section « Decks Commander officiels » (les decks préconstruits qui la contiennent ; au-delà de 10, leur nombre et les 5 plus récents).
- `Mots-cles/<mot-clé>.md` : une note par mot-clé présent dans tes decks (Landfall, Flying, Ward…), avec le **texte de sa règle** recopié des règles complètes de Wizards (sa règle 701 / 702, sinon son entrée du glossaire, sinon la mention « mot de capacité »), liens Scryfall et EDHREC, cartes et decks concernés. Le fichier des règles est mis en cache dans `scryfall_data/MagicCompRules.txt` et retéléchargé quand Wizards en publie une nouvelle version. Les mots-clés viennent de Scryfall ; ceux des cartes personnalisées sont repérés dans leur texte.
- `Types/<type>.md` : une fiche par type de carte (Créatures, Terrains…), avec les decks et les cartes de ce type.
- `Types-creatures/<type>.md` : une fiche par type de créature présent dans tes decks (Merfolk, Time Lord…), reliée aux cartes de ce type (couleur unique dans le graphe). Les notes de carte portent aussi ces types en tags (`merfolk`, `time-lord`) ; un changelin maison n'a que les types écrits sur sa carte.
- `Projet/` : la documentation du projet, refaite par la CI GitHub après chaque push dans main (une fois les tests passés) et publiée dans la branche `doc` ; chaque passage de l'entrée `vault` la recopie ici en entier. `README.md` (ce fichier), `Code/` (une note par module, lue dans le source ; point d'entrée : « Index du code » ; section « Cartes particulières » : un titre par carte traitée à part dans le module, avec les lignes concernées), `Couverture.md` (taux des tests par module, le moins couvert d'abord) et `Qualite.md` (avertissements de `ruff check`). Chaque note porte en tête le commit et la date du relevé. Partie en lecture seule : une note modifiée ici est perdue à la recopie suivante. Sans réseau (ou avant la première publication), la recopie est sautée avec un message et la doc déjà présente reste.
- **Graphe** : chaque note porte un tag (`deck`, `card`, `keyword`, `type`, `report`, `code`, et un par type de carte : `creature`, `land`, `artifact`…), chacun avec sa couleur. Le code forme un îlot à part. Génère le vault avec Obsidian fermé : en se fermant, Obsidian réécrit `.obsidian/graph.json` et `workspace.json`.

Options de l'entrée `vault` :
- `--rulings` (avec `--cartes`) : recopie les rulings officiels. Un seul fichier bulk est téléchargé (`scryfall_data/scryfall_rulings.json`, mis à jour seulement si Scryfall a une nouvelle version) ; repli sur l'API carte par carte (5 requêtes en parallèle) si le bulk est indisponible.
- `--scan [DOSSIER]` : documente d'un coup tous les `.txt` de `decklist/` (jamais ceux de `originaux/`), ou du dossier indiqué. Le commandant vient de la fiche du deck (`config/decks.json`), sinon de l'historique, sinon du rapport de manabase ; les options affichées viennent de l'historique.
- `--reset` : efface tout ce que le script a généré (`Decks/`, `Cartes/`, `Mots-cles/`, `Types/`, `Types-creatures/`) puis reconstruit tout de zéro depuis `decklist/` (confirmation demandée, `--oui` pour la sauter). Tes autres notes (ex. `Notes/`), `Projet/` (recopié à chaque passage), `.obsidian/` et l'historique des options ne sont pas touchés ; `--reset-historique` efface aussi l'historique.
- `--moxfield URL` (un seul deck) : associe la decklist à son deck Moxfield, enregistré dans `config/moxfield.json` (`{"Karador_Landfall": "https://moxfield.com/decks/…"}`, modifiable à la main). Le lien s'affiche en tête de la note et devient, dans la section Tabletop Simulator, la première chose à coller dans l'importeur. Moxfield n'a pas d'API publique pour modifier un deck : la liste à jour se recopie toujours à la main sur Moxfield.

Ne modifie pas les notes générées à la main : elles sont réécrites à chaque génération. Mets tes notes perso dans un autre dossier du vault (ex. `Notes/`), jamais écrasé.

### Liens du vault dans le code (extension VSCodium)

`outils/vscode-liens-vault/` rend cliquables, dans les fichiers Python, les liens `# [[Cartes/Nom]]` des commentaires : clic, la note `vault/Cartes/<Nom>.md` s'ouvre dans l'éditeur ; survol, le début de la note et un lien « Aperçu Obsidian » (extension *Obsidian Preview*, px39n) ; après `[[Cartes/`, complétion des noms des notes existantes. Le vault est celui du réglage `obsidianPreview.vaultPath`, sinon `vault/` du dossier ouvert. Une carte sans note (pas encore dans le vault) est signalée au survol : relancer le vault.

Installation, sans dépendance : un lien vers le dossier, puis « Developer: Reload Window » dans VSCodium.

```
ln -s "$PWD/outils/vscode-liens-vault" ~/.vscode-oss/extensions/local.liens-vault-0.1.0
```

Le dossier est lu en place : une modification de l'extension s'applique au rechargement suivant. Pour VS Code, le dossier est `~/.vscode/extensions/`.

## Autres entrées

| Entrée | Rôle |
|---|---|
| `apercu` | Page locale des impressions d'un deck, en deux colonnes (deck à gauche, choix à droite) : origine de chaque impression (choisie, forcée, préférée, algo), choix d'une autre impression pour tous les decks (celle du commandant va dans `config/commandants.json`), ★ favori / neutre / ⚠ déconseillé / ⛔ banni par set. Mode « Jetons » : forcer l'impression d'un jeton sur tous les decks, ou laisser le choix automatique. Mode « Réglages esthétiques » : niveau de chaque valeur des critères, par famille (voir [Réglages esthétiques](#réglages-esthétiques-des-impressions)) |
| `chaine` | Enchaîne manabase, équilibrage, impressions et vault (voir [La chaîne principale](#la-chaîne-principale)) |
| `equilibrage` | Comptes par fonction et retraits / ajouts proposés (voir [Équilibrage du deck](#équilibrage-du-deck)) |
| `tts` | Copie le dos de carte d'un deck, puis, à chaque Entrée, sa liste pour l'importeur de Tabletop Simulator et la commande `playmat` |
| `sets` | Sets favoris / déconseillés / bannis, set des basiques (`liste`, `favori ajouter CODE`, `interdit ajouter CODE`, `banni ajouter CODE`, `terrains CODE`, `reinitialiser`) |
| `scryfall` | Télécharge / met à jour les données (`--info`, `--refresh`, `--force`, `--diagnostic`) |
| `cartes-custom` | Liste et vérifie `custom/` |
| `doc` | Écrit la documentation du projet (README, notes du code, couverture, qualité) dans un dossier, depuis les rapports JSON de coverage et de ruff (`--sortie`, `--coverage`, `--ruff`, `--commit`) ; lancée par la CI, qui publie le résultat dans la branche `doc` |
| `fiches` | Crée une fois `config/decks.json`, la fiche de chaque deck de `decklist/` (commandant, buts : tribal, mot-clé, style ; autres options), d'après les options mémorisées par l'ancien menu, sinon l'historique ; `--dry` affiche sans écrire. Une fiche existante n'est jamais remplacée. L'atelier la lance seul au premier démarrage |

Modules sans entrée : `src/manabase_optim.py` (moteur d'optimisation de la manabase), `.claude/maj_claude_md.py` (régénère `CLAUDE.md`, voir plus bas).

## Dépendance à Scryfall

Le projet dépend entièrement de [Scryfall](https://scryfall.com) : toutes les données de cartes (textes, légalités, impressions, prix, rulings) viennent de ses fichiers bulk, et sans elles aucun script ne fonctionne. Accès utilisés :

- `api.scryfall.com/bulk-data` : liste des fichiers bulk ;
- fichiers bulk `default_cards` (environ 80 Mo) et `rulings`, téléchargés dans `scryfall_data/` ;
- `cards/search` avec `art:MOT`, seulement pour `--illustration MOT` (résultat gardé dans `scryfall_data/illustrations.json`) ;
- images `cards.scryfall.io` (illustrations `art_crop`), chargées par Obsidian à l'ouverture d'une note de carte, jamais téléchargées par les scripts ;
- en repli seulement : `cards/named` (nom introuvable localement) et `cards/{set}/{numéro}/rulings` (si le bulk des rulings échoue).

En complément, [MTGJSON](https://mtgjson.com) (licence MIT) donne ce que Scryfall n'a pas : la saltiness EDHREC, les 206 decks Commander officiels et les noms français (cartes et types de créature des lignes de type imprimées). `Meta.json`, `AtomicCards.json.xz` (26 Mo, gardé le temps de la lecture) et un fichier par deck (environ 135 Ko) servent à construire `scryfall_data/mtgjson_complement.json` (3,5 Mo) au téléchargement du bulk Scryfall ou avec `--refresh` (reconstruit seulement si MTGJSON annonce une nouvelle version, ou si le fichier vient d'une version plus ancienne des outils ; `--force` sans condition). Un nom français trouve la carte partout (decklists, essentielles) ; la complétion du commandant le cherche aussi et insère toujours le nom anglais. Un nom français porté par deux cartes, ou déjà nom anglais d'une autre carte, ne désigne rien de plus. Sans ce fichier, les scripts tournent et le signalent ; MTGJSON injoignable pendant sa construction arrête le script.

Une fois le bulk téléchargé, les scripts fonctionnent hors ligne avec ce cache. Si Scryfall change d'URL ou de format, l'index peut se construire avec des champs vides sans erreur visible. Pour vérifier :

```bash
python3 lanceur.py scryfall --diagnostic
```

Il teste chaque accès sans rien télécharger, vérifie que les champs de carte lus par le projet existent toujours, signale un cache local périmé, et renvoie le code 1 en cas d'échec (utilisable dans un script ou une tâche planifiée).

## Dépannage

- *« Index introuvable »* : lance **Données Scryfall**.
- *Téléchargement ou rulings en échec* : lance **Données Scryfall** avec `--diagnostic` (voir ci-dessus).
- *Carte introuvable* : vérifie l'orthographe anglaise ; les cartes custom doivent être dans `custom/`.
- *Moxfield refuse la liste* : n'y mets pas de lignes de commentaire (`//` est rejeté) ; utilise la note du vault pour documenter.
- *Le vault n'a pas les options d'un ancien deck* : relance la chaîne complète une fois depuis le lanceur, ou complète la note à la main.

## Tests

Outils de développement (`coverage`, `ruff`) : installés dans `.venv/` par le script d'installation (`requirements.txt`).
- Tests : `python3 -m unittest discover -s tests -t tests` (hors ligne, bibliothèque standard).
- Couverture : `.venv/bin/coverage run -m unittest discover -s tests -t tests`, puis `.venv/bin/coverage report` (ou `coverage html`, rapport dans htmlcov/).
- Propreté : `.venv/bin/ruff check --ignore-noqa src lanceur.py tests` (les `# noqa` sont interdits et sans effet) ; formatage : `.venv/bin/ruff format src lanceur.py tests`.

La CI GitHub (Actions) lance ces trois vérifications à chaque push ; les badges ci-dessus en donnent l'état sur main. Sur main, elle publie aussi la documentation du projet dans la branche `doc` (voir `Projet/` dans [Vault Obsidian](#vault-obsidian)), avec sous `html/` les mêmes pages en HTML, à ouvrir dans un navigateur sans Obsidian (`html/index.html` : ce README ; les liens entre notes sont des liens entre pages, ceux des cartes mènent à Scryfall). Pour les écrire en local : `lanceur.py doc --sortie <dossier> --html <dossier> --coverage <coverage.json> --ruff <ruff.json> --commit <sha>`, avec deux dossiers absents ou vides hors du dépôt (`coverage json` et `ruff check --output-format json` donnent les deux rapports).

Les tests : bibliothèque standard uniquement, sans réseau ; ta configuration n'est jamais modifiée. Les cas limites de lecture des decklists sont dans `tests/fixtures/`. `tests/test_couleurs.py` vérifie aussi, sur l'index Scryfall local s'il existe (sinon ce test est sauté), que les cartes proposées sont légales et dans l'identité couleur, pour les 32 identités possibles.

## CLAUDE.md (consignes pour Claude Code)

`CLAUDE.md` est généré à partir de deux sources, à modifier à la main : les règles génériques dans `.claude/regles_generiques.md` et les règles propres au projet dans `.claude/regles_projet.md`. Pour le mettre à jour :

```bash
python3 .claude/maj_claude_md.py         # montre le diff, écrit après confirmation
```

Le diff est toujours affiché avant l'écriture : toute modification devient une consigne pour Claude, elle doit être relue.

## Données personnelles et git

Decks, préférences, vault, rapports, données Scryfall et cartes maison (sauf le modèle) sont exclus par `.gitignore` : seul le code est versionné. Du vault, seul le dossier vide `vault/` est publié ; ses sous-dossiers sont recréés par l'entrée `vault`.

## Crédits

- [claude-token-efficient](https://github.com/drona23/claude-token-efficient) (drona23, licence MIT) : règles génériques de `CLAUDE.md`, copiées de son `CLAUDE.md` (version du 2026-06-15, commit 0d30a6d) dans `.claude/regles_generiques.md` ; sa licence est dans `.claude/regles_generiques.LICENSE`.
- [awesome-claude-md](https://github.com/josix/awesome-claude-md) (josix) : recueil d'exemples de `CLAUDE.md` ; l'analyse de [BEDROT Data Ecosystem](https://github.com/blakedemarest/bedrot-data-ecosystem) a inspiré les sections « Data flow », « Known pitfalls » et « Checks » de `.claude/regles_projet.md`.
  L'analyse de [basic-memory](https://github.com/basicmachines-co/basic-memory) (Basic Machines, licence MIT, [fiche](https://github.com/josix/awesome-claude-md/blob/main/scenarios/complex-projects/basicmachines-co_basic-memory/README.md)) et son `AGENTS.md` ont inspiré la section « Code changes » (enquêter d'abord, échouer franchement, commentaires sur le pourquoi, consignes de développement séparées du mode d'emploi).
- [user-3417 sur Printing Proxies](https://www.printingproxies.com/mtg-proxy-custom-card/?id=user-3417) : dos de carte en vitrail par identité de couleur, utilisés dans `config/tts.json`.
- [ponytail](https://github.com/DietrichGebert/ponytail) (Dietrich Gebert) : plugin Claude Code utilisé pour les revues, l'audit et la recherche de la solution la plus simple pendant le développement.

## Licence

Code sous licence [MIT](LICENSE).

Projet non officiel, ni approuvé ni soutenu par Wizards of the Coast. Magic: The Gathering et les noms de cartes sont la propriété de Wizards of the Coast. Les données de cartes viennent de l'API [Scryfall](https://scryfall.com) et ne sont pas redistribuées par ce dépôt.
