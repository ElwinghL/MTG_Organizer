# MTG_Organizer

Outils Python (Linux) pour optimiser et documenter des decks **Magic: The Gathering – Commander** au format texte Moxfield (`1 Sol Ring (CMM) 400`).

Ce que fait le projet, à partir d'une decklist :

1. **optimise la base de mana** : choisit les terrains qui maximisent la probabilité de jouer ses sorts dans les temps (simulation) ;
2. **harmonise les impressions** : choisit un set cohérent pour chaque carte, selon tes préférences ;
3. **génère un vault Obsidian** : une note par deck (présentation, rapport), par carte, par mot-clé, avec les rulings.
4. **prépare l'import dans Tabletop Simulator** : chaque note de deck donne le dos de carte et le playmat associés à son identité de couleur ou au deck lui-même (`config/tts.json`), la commande `playmat` prête à coller dans le chat de TTS, et le lien Moxfield ou la liste à donner à l'importeur (commandant, deck, sideboard et jetons, dans le format vérifié par des imports réels : `tests/tts/FORMAT.md`). `tts.py` copie ces éléments un par un.

Le mode d'emploi détaillé (toutes les options) est dans [TUTO.md](TUTO.md).

## Démarrage

```bash
python3 lanceur.py
```

- Le lanceur est un menu interactif. Il a besoin de `prompt_toolkit` : s'il manque, il crée tout seul un venv `.venv/` et l'y installe.
- Les scripts de `src/` n'utilisent que la bibliothèque standard et se lancent aussi directement :
  `python3 src/manabase.py decklist/MonDeck.txt --commander "Nom du commandant"`
- Au premier lancement, télécharge les données Scryfall (entrée **Données Scryfall** du lanceur) : quelques minutes, puis l'index est réutilisé.

## Dépendance à Scryfall

Le projet dépend entièrement de [Scryfall](https://scryfall.com) : toutes les données de cartes (textes, légalités, impressions, prix, rulings) viennent de ses fichiers bulk, et sans elles aucun script ne fonctionne. Accès utilisés :

- `api.scryfall.com/bulk-data` : liste des fichiers bulk ;
- fichiers bulk `default_cards` (environ 80 Mo) et `rulings`, téléchargés dans `scryfall_data/` ;
- en repli seulement : `cards/named` (nom introuvable localement) et `cards/{set}/{numéro}/rulings` (si le bulk des rulings échoue).

Une fois le bulk téléchargé, les scripts fonctionnent hors ligne avec ce cache. Si Scryfall change d'URL ou de format, l'index peut se construire avec des champs vides sans erreur visible. Pour vérifier :

```bash
python3 src/scryfall_bulk.py --diagnostic
```

Il teste chaque accès sans rien télécharger, vérifie que les champs de carte lus par le projet existent toujours, signale un cache local périmé, et renvoie le code 1 en cas d'échec (utilisable dans un script ou une tâche planifiée).

## Organisation des dossiers

| Dossier | Contenu |
|---|---|
| `originaux/` | decks d'origine (exports Moxfield bruts), jamais modifiés ; c'est là que le lanceur va chercher les decks |
| `decklist/` | decks modifiés par les outils : la version de référence, lue par le vault |
| `rapports/` | rapports générés (base de mana, sets choisis, aperçu des impressions) |
| `scryfall_data/` | données Scryfall : cartes, rulings, index et caches |
| `config/` | préférences : sets favoris / interdits / bannis, mémoire du lanceur, notes de présentation des decks, dos et playmats TTS par identité ou par deck (`tts.json`), liens Moxfield des decks (`moxfield.json`) |
| `custom/` | cartes maison (une par `.txt`, modèle : `custom/_modele.txt`) |
| `vault/` | vault Obsidian généré (`./obsidian.sh` l'ouvre) |
| `src/` | les scripts |

Aucun `.txt` ne doit traîner à la racine : les decks vont dans `originaux/`.

## Les scripts

- `manabase.py` : optimise la base de mana, puis enchaîne automatiquement les deux suivants.
- `homogeneise_sets.py` : choisit les impressions ; `--tous` refait tous les decks de `decklist/`.
- `vault_obsidian.py` : construit le vault Obsidian.
- `relance_tous.py` : rejoue toute la chaîne sur tous les decks, avec les options déjà utilisées (`--dry` pour voir sans lancer).
- `apercu_prints.py` : page locale des impressions d'un deck : origine de chaque impression (choisie, forcée, préférée, algo), choix d'une autre impression pour tous les decks, favori / banni d'un set. Mode « Jetons » : forcer l'impression d'un jeton sur tous les decks, ou laisser le choix automatique.
- `tts.py` : copie la liste d'un deck pour l'importeur de Tabletop Simulator, puis, à chaque Entrée, le dos de carte et la commande `playmat`.
- `sets_config.py`, `cartes_custom.py`, `scryfall_bulk.py`, `manabase_optim.py` : configuration, cartes maison, données Scryfall, moteur d'optimisation.

## Tests

```bash
python3 -m unittest discover -s tests -t tests
```

Bibliothèque standard uniquement, sans réseau ; ta configuration n'est jamais modifiée. Les cas limites de lecture des decklists sont dans `tests/fixtures/`. `tests/test_couleurs.py` vérifie aussi, sur l'index Scryfall local s'il existe (sinon ce test est sauté), que les cartes proposées sont légales et dans l'identité couleur, pour les 32 identités possibles.

## CLAUDE.md (consignes pour Claude Code)

`CLAUDE.md` est généré à partir de deux sources, à modifier à la main : les règles génériques dans `.claude/regles_generiques.md` et les règles propres au projet dans `.claude/regles_projet.md`. Pour le mettre à jour :

```bash
python3 src/maj_claude_md.py         # montre le diff, écrit après confirmation
```

Le diff est toujours affiché avant l'écriture : toute modification devient une consigne pour Claude, elle doit être relue.

## Règles appliquées automatiquement

- **Impressions** : jamais de cadre « futuriste » ; certaines cartes ont une impression imposée (Sol Ring, Arcane Signet, Counterspell…) ; les préférences de `config/sets_config.json` fixent l'ordre ; une carte va de préférence dans un set déjà utilisé par le deck ; foil seul, art illisible et sets bannis ne servent qu'en dernier recours.
- **Base de mana** : un minimum de terrains de base par couleur, sauf avec `--sans-basiques`. Ce mode s'active seul si la ramp cherche des terrains par type et que le deck n'a pas de basiques. Les decks cinq couleurs favorisent les bi/tri-lands.
- **Terrains** : un terrain interdit déjà présent est retiré. Les options `--sans-degats`, `--bilands-engages [PRIX]` et `--biland NOM` affinent le choix, et `--gate` / `--town` gèrent les thèmes Gates / Towns (Gond Gate et Maze's End imposés à partir de 10 Gates).
- **Présentation d'un deck** : générée automatiquement (archétype, conditions de victoire). Un fichier `config/presentations/<deck>.md` s'y ajoute en « Notes personnelles », ou remplace le texte généré s'il commence par `mode: remplace`.

## Données personnelles et git

Decks, préférences, vault, rapports, données Scryfall et cartes maison (sauf le modèle) sont exclus par `.gitignore` : seul le code est versionné. Du vault, seul le dossier vide `vault/` est publié ; ses sous-dossiers sont recréés par `vault_obsidian.py`.


## Crédits

- [claude-token-efficient](https://github.com/drona23/claude-token-efficient) (drona23, licence MIT) : règles génériques de `CLAUDE.md`, copiées de son `CLAUDE.md` (version du 2026-06-15, commit 0d30a6d) dans `.claude/regles_generiques.md` ; sa licence est dans `.claude/regles_generiques.LICENSE`.
- [awesome-claude-md](https://github.com/josix/awesome-claude-md) (josix) : recueil d'exemples de `CLAUDE.md` ; l'analyse de [BEDROT Data Ecosystem](https://github.com/blakedemarest/bedrot-data-ecosystem) a inspiré les sections « Data flow », « Known pitfalls » et « Checks » de `.claude/regles_projet.md`.
  L'analyse de [basic-memory](https://github.com/basicmachines-co/basic-memory) (Basic Machines, licence MIT, [fiche](https://github.com/josix/awesome-claude-md/blob/main/scenarios/complex-projects/basicmachines-co_basic-memory/README.md)) et son `AGENTS.md` ont inspiré la section « Code changes » (enquêter d'abord, échouer franchement, commentaires sur le pourquoi, consignes de développement séparées du mode d'emploi).
- [ponytail](https://github.com/DietrichGebert/ponytail) (Dietrich Gebert) : plugin Claude Code utilisé pour les revues, l'audit et la recherche de la solution la plus simple pendant le développement.

## Licence

Code sous licence [MIT](LICENSE).

Projet non officiel, ni approuvé ni soutenu par Wizards of the Coast. Magic: The Gathering et les noms de cartes sont la propriété de Wizards of the Coast. Les données de cartes viennent de l'API [Scryfall](https://scryfall.com) et ne sont pas redistribuées par ce dépôt.
