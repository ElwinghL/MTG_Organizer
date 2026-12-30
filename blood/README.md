# MTG Organizer, version Blood

Gère des decks Magic Commander sur ton PC : cartes, base de mana, équilibre, impressions, jetons, vault Obsidian et liste pour Tabletop Simulator. Tout se fait dans une page web locale ou en ligne de commande.

Cette version est autonome : elle ne lit rien de la version Python, sauf quand tu importes tes anciens decks. Elle est écrite en [Blood](https://github.com/anomalyco/blood), un langage encore en préparation.

## Installer (Linux)

Il faut :
- **Blood 0.0.26**, exactement cette version : l'archive `blood-0.0.26-linux-x86_64.tar.gz` est dans les [versions publiées](https://github.com/anomalyco/blood/releases/tag/v0.0.26). La commande `blood` doit être dans le `PATH` ;
- **clang 19** (`sudo apt install clang-19` sur Debian et Ubuntu) ;
- **curl**, pour télécharger les cartes.

Depuis ce dossier `blood/` :

```sh
sh installer.sh ~/mtg-organizer
~/mtg-organizer/lancer.sh
```

Le premier démarrage télécharge les cartes (de quelques secondes à quelques minutes selon ta connexion), puis la page s'ouvre sur `http://127.0.0.1:8790`. Elle n'est visible que depuis ce PC. Ctrl+C dans le terminal l'arrête.

Tes données sont dans `~/mtg-organizer/donnees/`. Pour mettre le programme à jour, récupère la nouvelle version du code et relance `installer.sh` sur le même dossier : `donnees/` n'est pas touché.

## Reprendre les decks de la version Python

Une seule fois, après le premier démarrage, depuis `~/mtg-organizer` et l'interface arrêtée :

```sh
./mtg importer donnees/mtg.db /chemin/vers/MTG_Organizer
./mtg importer-liste donnees/mtg.db /chemin/vers/MTG_Organizer/decklist
```

La première commande reprend les réglages, les choix de cartes, les cartes maison et les présentations ; la seconde, les listes. L'ancien dossier est lu, jamais modifié. Si la base contient déjà des données, `importer` refuse ; `--remplacer` l'y autorise, après une sauvegarde.

## La page

- **Tous les decks** : réglages communs (éditions favorites ou bannies, cartes et terrains exclus, impressions imposées, cartes maison), et « Tout refaire ».
- **Nouveau deck** : propose 100 cartes pour un commandant et des buts, ou enregistre une liste au format Moxfield.
- **Un deck, Cartes** : ajouter, retirer, changer d'impression, commenter ; réglages, jetons, présentation, liste pour Tabletop Simulator.
- **Un deck, Propositions** : terrains à échanger, cartes à ajouter ou retirer, impressions à changer. Rien ne change avant que tu coches et appliques.

« Tout refaire » écrit dans `donnees/sortie/` les listes améliorées, un rapport par deck et le vault à ouvrir dans Obsidian. Les listes de la base ne changent pas.

## La ligne de commande

`./mtg --help` donne toutes les commandes, `./mtg <commande> --help` leurs options. Les plus utiles :

| Pour | Commande |
|---|---|
| Mettre les cartes à jour | `./mtg telecharger donnees/mtg.db` |
| Savoir de quand datent les données | `./mtg donnees donnees/mtg.db` (`--diagnostic` : les sites répondent-ils ?) |
| Analyser un deck | `./mtg deck donnees/mtg.db <deck>` |
| Voir les échanges de terrains | `./mtg terrains donnees/mtg.db <deck>` |
| Voir l'équilibre | `./mtg equilibre donnees/mtg.db <deck>` |
| Tout refaire | `./mtg chaine donnees/mtg.db donnees/sortie` (`--seulement <deck>`) |
| Écrire le vault seul | `./mtg vault donnees/mtg.db <dossier>` |
| Récupérer les listes en `.txt` | `./mtg exporter donnees/mtg.db <dossier>` |

`<deck>` est le nom du deck, ou un fichier `.txt`. Le programme n'écrase jamais un fichier qu'il n'a pas créé.

## Sauvegardes

Chaque modification est précédée d'une sauvegarde dans `donnees/mtg.db.sauvegardes/`. Pour revenir en arrière, l'interface arrêtée :

```sh
./mtg restaurer donnees/mtg.db donnees/mtg.db.sauvegardes/<fichier> --remplacer
```

`--remplacer` accepte de remplacer les données actuelles ; elles sont sauvegardées avant, elles aussi.

Les images des cartes maison sont dans le dossier `images/`, à côté des sauvegardes : si tu copies une sauvegarde ailleurs, copie-le avec elle. Si des images manquent, `restaurer` le dit et ne change rien ; `--sans-images` reprend le reste.

### Base perdue ou abîmée

L'interface arrêtée, mets tout le dossier de côté, puis refais la base avec la sauvegarde la plus récente (le nom des fichiers contient la date) :

```sh
mv donnees donnees-abimees
./mtg restaurer donnees/mtg.db donnees-abimees/mtg.db.sauvegardes/<fichier>
./mtg telecharger donnees/mtg.db
```

Une sauvegarde est écrite avant chaque modification : la toute dernière modification n'y est donc pas. Pour ne rien perdre si le disque lâche, écris de temps en temps une sauvegarde sur un autre disque : `./mtg sauvegarder donnees/mtg.db <dossier>`.

## Limites

- Linux seulement.
- Les combos ne sont pas reconnues, et le bracket affiché est un minimum : il ne compte que les Game Changers.
- La chaîne fait 10 échanges de terrains au plus par deck ; `--max` change cette limite. Le rapport dit quand elle est atteinte : relancer la chaîne sur la liste obtenue en proposera alors d'autres.
- Certaines cartes changent les règles de construction d'un deck d'une façon que le programme ne sait pas lire. Il les signale « à vérifier ».

## Travailler sur le code

`blood check`, `blood test` et `blood lint`, depuis ce dossier. L'essai de la page demande Node 22 et Chrome : `node web_essai/essai.mjs <programme mtg>`.
