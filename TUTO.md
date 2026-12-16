# MTG_Organizer : tutoriel

Outils Python pour construire et documenter des decks **Commander** au format Moxfield.
Tout se pilote depuis le **lanceur** (`python3 lanceur.py`) ; chaque script reste utilisable seul en ligne de commande.

## 1. Arborescence

```
MTG_Organizer/
├── lanceur.py            menu interactif (point d'entrée)
├── src/                  les scripts
├── originaux/            tes decks d'origine (exports Moxfield bruts, un .txt par deck)
├── decklist/             decks modifiés par les scripts (version de référence, lue par le vault)
├── rapports/             rapports générés (manabase, sets choisis, aperçu des impressions)
├── scryfall_data/        données Scryfall (bulk, index partagé, cache des rulings)
├── config/               sets_config.json (sets favoris / interdits / bannis), lanceur.json, presentations/
├── custom/               cartes personnalisées (un .txt par carte, modèle : _modele.txt)
└── vault/                vault Obsidian généré (Decks/, Cartes/, Mots-cles/, .historique.jsonl)
```

Sur git, seul le code est publié : decks, `config/`, `rapports/`, `scryfall_data/`, le contenu du vault et les cartes de `custom/` (sauf `_modele.txt`) restent en local.

Format d'une decklist : une carte par ligne, `1 Sol Ring (CMM) 400` (le set et le numéro sont facultatifs).
Le commandant n'est pas dans la liste : on le donne avec `--commander`.

## 2. Premier lancement

1. `python3 lanceur.py` : crée si besoin un `.venv` local et y installe `prompt_toolkit`.
2. Entrée **Données Scryfall** : télécharge le fichier de cartes et prépare l'index (quelques minutes la première fois, ~8 s ensuite). Sans lui, rien d'autre ne fonctionne (autocomplétion des noms comprise).
3. Mets une decklist dans `originaux/` (seul dossier proposé par le lanceur).

## 3. Utiliser le lanceur

- Choisis un script, saisis le fichier du deck (Tab complète), puis les options (Tab complète aussi).
- **F5** lance. **F2** active la mémoire des options : elles sont retenues **par fichier de deck**, puis par script, dans `config/lanceur.json` (l'ancien `~/.mtg_lanceur.json` est repris automatiquement).
- Chaque exécution est historisée dans `vault/.historique.jsonl` (sert à documenter le deck).

## 4. La chaîne principale

`manabase.py` → `homogeneise_sets.py` → `vault_obsidian.py`

1. **Mana base** : optimise les terrains (recuit simulé + simulation Monte Carlo), ajoute des utilitaires de mana si le deck a de la place, écrit `rapports/<deck>.manabase.txt` et une liste proposée.
2. **Homogénéiser les sets** : choisit les impressions pour minimiser le nombre de sets différents (basiques SOS, foils évités, sets favoris/interdits respectés). La liste finale va dans `decklist/` et dans le presse-papier : colle-la dans Moxfield.
3. **Vault Obsidian** : met à jour les notes du deck (voir §6).

`homogeneise_sets.py --tous` (ou l'option dans le lanceur) refait **seulement** l'homogénéisation de tous les decks de `decklist/`, sur place : ni rapports, ni vault, ni presse-papier. Utile après un changement de sets favoris ou d'impressions forcées (sauvegarde `decklist/` avant si besoin : les fichiers sont réécrits).

`--no-homogeneise` coupe après l'étape 1, `--no-vault` saute l'étape 3, `--no-clipboard` évite la copie.

### Options de la manabase (principales)

| Option | Effet |
|---|---|
| `--commander NOM` | Fixe l'identité couleur (cartes personnalisées comprises) |
| `--taille N` | Taille du deck sans commandant (défaut 99) |
| `--gate` `--cave` `--lair` `--desert` `--planet` `--town` | Maximise une famille de terrains. Avec `--gate` : Maze's End et Gond Gate sont imposés, et tous les terrains de type Gate sont acceptés |
| `--landfall` `--perte-vie` `--gain-vie` | Force une synergie (sinon détectée automatiquement) |
| `--no-auto` | Désactive la détection automatique |
| `--tribal TYPE` / `--no-tribal` | Autorise / interdit les terrains liés à un type de créature |
| `--mot-cle MOT` | Favorise les terrains qui citent un mot-clé (`devotion`, `energy`, `instant`…) |
| `--sans-degats` | Exclut (et retire du deck) les terrains qui infligent des dégâts ou font perdre de la vie : painlands (Caves of Koilos…), Horizon lands, Ancient Tomb, City of Brass, Mana Confluence. Les shocklands (payer 2 vies à l'entrée) ne sont pas touchés |
| `--sans-basiques` / `--avec-basiques` | Aucun terrain de base (exclut aussi les terrains qui cherchent des basiques : Evolving Wilds, Landscapes…) et favorise duals / triomes / shocks, cibles du ramp « par type » (Farseek, Nature's Lore, Three Visits). Activé **automatiquement** quand le ramp cherche par type et pas « basic land » ; `--avec-basiques` l'empêche |
| `--libre` | Ne verrouille aucun terrain, sauf basiques, Temple of the False God, Reliquary Tower |
| `--allow-game-changers` | Autorise les Game Changers dans les propositions |
| `--sims N` `--iterations N` `--restarts N` `--seed N` | Réglages de précision / reproductibilité |
| `--bonus-multi X` | Poids des terrains multicolores |
| `--refresh` | Met à jour les données Scryfall |

Règles utiles à connaître :
- **Plancher de basiques** (sauf mode sans basiques) : au moins 3 par couleur (plus s'il y a beaucoup de cartes qui cherchent des basiques), même si la liste n'a aucun terrain.
- **Pentacolore** : les terrains incolores sont pénalisés, les bi/trilands favorisés (surtout sans ramp de basiques), les Thriving légèrement pénalisés.
- **Imposés** : Urborg et Bojuka Bog si noir, Yavimaya, Cradle of Growth si vert.
- Les terrains qui copient l'effet du commandant sont écartés ; Solar Transformer et les cartes d'énergie ne sont proposés qu'avec `--mot-cle energy`.

Exemple :
```bash
python3 src/manabase.py originaux/MonDeck.txt --commander "Chat Plot de Paille" \
    --gate --landfall --libre --mot-cle devotion --tribal Shapeshifter
```

## 5. Cartes personnalisées

Un fichier `.txt` par carte dans `custom/` (voir `custom/_modele.txt`). Entrée **Cartes personnalisées** du lanceur : liste et valide. Elles sont rajoutées à l'index à **chaque chargement / refresh**, donc utilisables comme commandant ou dans une decklist. Elles ne sont jamais modifiées par l'homogénéisation. Un changeling est automatiquement de tous les types de créature.

## 6. Vault Obsidian

Ouvre le dossier `vault/` comme vault dans Obsidian, ou lance `./obsidian.sh` : il enregistre le vault dans la configuration d'Obsidian si besoin (Obsidian doit alors être fermé) puis l'ouvre.

- `Decks/<deck>.md` : commandant, identité, **options utilisées** (tableau + commande rejouable + historique), **présentation générée automatiquement** (archétype, plan de jeu, condition de victoire, type de jeu, points d'attention, analyse chiffrée ; tes notes dans `config/presentations/<deck>.md` y sont ajoutées), liste par type avec liens **Scryfall** (rulings en bas de page) et **EDHREC**.
- `Decks/Rapports/<deck> - rapport.md` : **synthèse** des rapports (manabase : couleurs, synergies, résultat, terrains ajoutés ; sets : sets retenus, cartes en set banni). Les fichiers de `rapports/` ne sont jamais traités comme des decks.
- Section **Tabletop Simulator** de chaque note de deck : le dos de carte et le playmat du deck, la commande `playmat <url>` à coller dans le chat de TTS, puis le lien Moxfield ou la liste à coller dans l'importeur (commandant en premier, cartes maison exclues et signalées). Les URL se règlent dans `config/tts.json` :
  - une entrée par identité, lettres dans l'ordre WUBRG (`"WBG"` pour Abzan, `"C"` pour incolore) : `"WBG": {"dos": "https://…/dos.png", "playmat": "https://…/playmat.png"}` ;
  - une entrée au nom d'un deck (`"Karador_Landfall": {"playmat": "https://…"}`) remplace celle de son identité, pour un playmat ou un dos propre à ce deck ;
  - une URL vide est ignorée. L'URL doit être l'adresse directe de l'image (clic droit sur l'image, « Copier l'adresse de l'image »), publique pour que les autres joueurs la voient : une image que tu crées doit donc être hébergée en ligne.
- `Cartes/<carte>.md` (option `--cartes`, activée dans la chaîne) : texte, liens, decks qui l'utilisent → graphe Obsidian.
- `Mots-cles/<mot-clé>.md` : une note par mot-clé présent dans tes decks (Landfall, Flying, Ward…), avec liens règle (MTG Wiki), recherche Scryfall, cartes et decks concernés. Les notes de decks et de cartes y renvoient par liens `[[ ]]` (la liste « Mots-clés du deck » donne le nombre de cartes par mot-clé). Les mots-clés viennent de Scryfall ; ceux des cartes personnalisées sont repérés dans leur texte.
- `--rulings` (avec `--cartes`) : recopie les rulings officiels. Un seul fichier bulk est téléchargé (`scryfall_data/scryfall_rulings.json`, mis à jour seulement si Scryfall a une nouvelle version) ; repli sur l'API carte par carte (5 requêtes en parallèle) si le bulk est indisponible.
- `--reset` : efface tout ce que le script a généré (`Decks/`, `Cartes/`, `Mots-cles/`, `Types/`, `Code/`) puis reconstruit tout de zéro depuis `decklist/` (confirmation demandée, `--oui` pour la sauter). Tes autres notes (ex. `Notes/`), `.obsidian/` et l'historique des options ne sont pas touchés ; `--reset-historique` efface aussi l'historique.
- `--moxfield URL` (un seul deck) : associe la decklist à son deck Moxfield, enregistré dans `config/moxfield.json` (`{"Karador_Landfall": "https://moxfield.com/decks/…"}`, modifiable à la main). Le lien s'affiche en tête de la note et devient, dans la section Tabletop Simulator, la première chose à coller dans l'importeur. Moxfield n'a pas d'API publique pour modifier un deck : la liste à jour se recopie toujours à la main sur Moxfield.
- `--scan [DOSSIER]` : documente d'un coup tous les `.txt` de `decklist/` (jamais ceux de `originaux/`), ou du dossier indiqué. Les options sont retrouvées dans l'historique du lanceur, sinon dans la mémoire F2 du lanceur, sinon seul le commandant est lu dans le rapport de manabase.

## 7. Autres scripts

| Script | Rôle |
|---|---|
| `sets_config.py` | Sets favoris / déconseillés / bannis, set des basiques (`liste`, `favori ajouter CODE`, `interdit ajouter CODE`, `banni ajouter CODE`, `terrains CODE`, `reinitialiser`) |
| `apercu_prints.py` | Page HTML interactive des impressions (★ favori / neutre / ⚠ déconseillé / ⛔ banni par set) |
| `scryfall_bulk.py` | Télécharge / met à jour les données (`--info`, `--refresh`, `--force`, `--diagnostic`) |
| `cartes_custom.py` | Liste et vérifie `custom/` |

## 8. Dépannage

- *« Index introuvable »* : lance **Données Scryfall**.
- *Téléchargement ou rulings en échec* : lance **Données Scryfall** avec `--diagnostic` (ou `python3 src/scryfall_bulk.py --diagnostic`). Il teste, sans rien télécharger, chaque accès Scryfall utilisé par le projet et signale un format de carte modifié.
- *Carte introuvable* : vérifie l'orthographe anglaise ; les cartes custom doivent être dans `custom/`.
- *Moxfield refuse la liste* : n'y mets pas de lignes de commentaire (`//` est rejeté) ; utilise la note du vault pour documenter.
- *Le vault n'a pas les options d'un ancien deck* : relance la manabase une fois depuis le lanceur, ou complète la note à la main.
- Vérifie la **relecture des textes** de tes cartes personnalisées : ce sont des traductions saisies à la main.


## Relancer tous les decks d'un coup

Entrée « Relancer tous les decks » du lanceur, ou `python3 src/relance_tous.py`.
Pour chaque `decklist/*.txt`, rejoue la chaîne **manabase → homogeneise_sets → vault** avec les options du dernier lancement de `manabase.py` (lues dans `vault/.historique.jsonl`). Un deck sans historique est relancé sans option (signalé). Le presse-papier n'est pas touché ; un récapitulatif (✔/✘, durée) clôt le run.

| Option | Effet |
|---|---|
| `--dry` | Affiche les decks et options sans rien lancer |
| `--seulement NOM...` / `--sauf NOM...` | Filtre sur le nom du deck |
| `--opts "--sans-degats"` | Ajoute des options à tous les decks |
| `--stop` | S'arrête au premier échec |

## Impressions jamais utilisées

Les impressions au **cadre futuriste** de Future Sight (frame `future`, ex. Spellwild Ouphe FUT 151) ne sont jamais choisies, même en dernier recours. Une carte qui n'existe que sous ce cadre est écrite sans set (`1 Spellwild Ouphe`) et signalée dans le rapport. La règle est `NEVER_FRAMES` dans `src/homogeneise_sets.py`.

## Bi-lands chers qui entrent non engagés

`--bilands-engages [PRIX]` : exclut (et retire du deck) les terrains de 2+ couleurs qui entrent **non engagés** et dont l'impression la moins chère coûte au moins PRIX $ (défaut 10 $ : duals d'origine, Mana Confluence, City of Brass…). L'optimiseur les remplace par des terrains qui entrent engagés ou moins chers. Les prix viennent de Scryfall (index reconstruit automatiquement au premier lancement).
`--biland "Nom" "Nom"…` : impose ces terrains, même avec `--bilands-engages` (exceptions).

## Terrains bannis pour tous les decks

Liste `terrains_bannis` (noms anglais) dans `config/sets_config.json`, par exemple `"terrains_bannis": ["Tarnished Citadel"]`. Ces terrains ne sont jamais proposés et sont retirés d'un deck qui les contient. Un nom qui ne correspond à aucune carte est signalé au lancement.


## Dossier `originaux/`

Dépose-y les decks **avant modification** (exports Moxfield bruts) : c'est le seul dossier proposé par le lanceur (Tab dans le champ du deck). Les scripts écrivent la version modifiée dans `decklist/` ; `originaux/` garde la trace de départ. Ses `.txt` sont ignorés par git. Aucun `.txt` ne doit rester à la racine.
