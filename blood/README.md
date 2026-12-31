# MTG Organizer, version Blood

Gère des decks Magic Commander sur ton PC : cartes, base de mana, équilibre, impressions, jetons, vault Obsidian et liste pour Tabletop Simulator. Tout se fait dans une page web locale ou en ligne de commande.

Cette version est autonome : elle ne lit rien de la version Python, sauf quand tu importes tes anciens decks. Elle est écrite en [Blood](https://github.com/anomalyco/blood), un langage encore en préparation.

## Installer (Linux)

Il faut :
- **Blood 0.0.26**, exactement cette version : l'archive `blood-0.0.26-linux-x86_64.tar.gz` est dans les [versions publiées](https://github.com/anomalyco/blood/releases/tag/v0.0.26). Le reste de l'installation est plus bas ;
- **clang 19** (`sudo apt install clang-19` sur Debian et Ubuntu) ;
- **curl**, pour télécharger les cartes.

Pour Blood, dans le dossier où l'archive a été téléchargée :

```sh
mkdir -p ~/blood
tar -xzf blood-0.0.26-linux-x86_64.tar.gz -C ~/blood
export PATH="$HOME/blood:$PATH"
```

La dernière ligne ne vaut que pour ce terminal ; ajoutée à la fin de `~/.profile`, elle vaut pour les suivants, après une nouvelle ouverture de session.

Puis, depuis ce dossier `blood/` :

```sh
sh installer.sh ~/mtg-organizer
~/mtg-organizer/lancer.sh
```

La première compilation prend deux à quatre minutes et demande 2 Go de mémoire libre. Elle garde environ 320 Mo dans `~/.cache/blood`, pour que les suivantes aillent vite.

Le premier démarrage télécharge les cartes (de quelques secondes à quelques minutes selon ta connexion), puis la page s'ouvre sur `http://127.0.0.1:8790`. Elle n'est visible que depuis ce PC. Ctrl+C dans le terminal l'arrête.

Tes données sont dans `~/mtg-organizer/donnees/`. Pour mettre le programme à jour, récupère la nouvelle version du code et relance `installer.sh` sur le même dossier : `donnees/` n'est pas touché.

## Reprendre les decks de la version Python

Une seule fois, après le premier démarrage, depuis `~/mtg-organizer` et l'interface arrêtée :

```sh
./mtg importer donnees/mtg.db /chemin/vers/MTG_Organizer
./mtg importer-liste donnees/mtg.db /chemin/vers/MTG_Organizer/decklist
```

Relance ensuite `./lancer.sh`.

La première commande reprend les réglages, les choix de cartes, les cartes maison et les présentations ; la seconde, les listes. L'ancien dossier est lu, jamais modifié. `decklist` contient les listes déjà améliorées par la version Python. Pour repartir des listes d'origine, mets `originaux` à la place ; un deck qui n'y est pas se prend à part, par exemple avec `/chemin/vers/MTG_Organizer/decklist/Mon_Deck.txt`. Une liste déjà dans la base n'est remplacée qu'avec `--remplacer`. Si la base contient déjà des données, `importer` refuse ; `--remplacer` l'y autorise, après une sauvegarde.

## La page

- **Tous les decks** : réglages communs (cartes voulues par fonction, nombres des calculs comme la part des sorts à lancer à temps, éditions favorites ou bannies, cartes et terrains exclus, impressions imposées, cartes maison), et « Tout refaire ».
- **Nouveau deck** : propose 100 cartes pour un commandant et des buts, ou enregistre une liste au format Moxfield.
- **Un deck, Cartes** : ajouter, retirer, changer d'impression, commenter ; réglages, jetons, présentation, liste pour Tabletop Simulator.
- **Un deck, Propositions** : terrains à échanger, cartes à ajouter ou retirer, impressions à changer. Rien ne change avant que tu coches et appliques.

« Tout refaire » écrit dans `donnees/sortie/` les listes améliorées, un rapport par deck et le vault à ouvrir dans Obsidian. Les listes de la base ne changent pas.

**Pour compléter une note de ce vault, écris à la fin** : le reste est mis à jour à chaque passage, ton texte reste. Si tu modifies une note ailleurs qu'à la fin, elle n'est plus mise à jour, et le programme te le dit. Une note où tu as écrit n'est jamais supprimée, même si son deck n'existe plus. Les notes que tu crées toi-même ne sont jamais touchées. Cela ne vaut pas pour les fichiers `.txt` des listes et des rapports : ils sont réécrits. Dossier écrit par une version d'avant le 31 décembre 2026 : relance une fois « Tout refaire » avant d'écrire dans ses notes, car ce premier passage les refait en entier.

Le graphe d'Obsidian y a une couleur par sorte de note : decks, terrains, créatures, etc. Tes réglages et tes groupes de couleurs restent, et tu peux changer les couleurs proposées. Lance le premier passage avec ce vault fermé dans Obsidian, qui pourrait sinon remettre ses anciens réglages.

Les fichiers cachés `.mtg-blood-*` et `..mtg-blood-*.lock` des dossiers de sortie disent au programme lesquels de leurs fichiers sont à lui. Ne les efface pas : il refuserait ensuite de mettre à jour le dossier.

## La ligne de commande

`./mtg --help` donne toutes les commandes, `./mtg <commande> --help` leurs options. Les plus utiles :

| Pour | Commande |
|---|---|
| Mettre les cartes à jour | `./mtg telecharger donnees/mtg.db` |
| Savoir de quand datent les données | `./mtg donnees donnees/mtg.db` (`--diagnostic` : les sites répondent-ils ?) |
| Analyser un deck | `./mtg deck donnees/mtg.db <deck>` |
| Voir les échanges de terrains | `./mtg terrains donnees/mtg.db <deck>` |
| Voir l'équilibre | `./mtg equilibre donnees/mtg.db <deck>` |
| Changer le nombre de cartes voulu pour une fonction | `./mtg regler donnees/mtg.db "" --option "objectif pioche 8-14"` (tous les decks ; ou le nom d'un deck à la place de `""`) |
| Avoir plus ou moins de terrains conseillés | `./mtg regler donnees/mtg.db "" --option "terrains-a-temps 0,92"` (de 0,5 à 0,99, 0,89 au départ ; plus haut, plus de terrains ; virgule ou point) |
| Régler les autres calculs | même commande : `terrains-en-plus 3`, `basiques-par-couleur 3`, `echanges-max 10`, `gain-echange 0,05`, `poids-commandant 5`, `style-terrains 0,3`, `faveur 2`, `theme-min 6` (valeurs de départ ; la page « Tous les decks » les explique) |
| Renommer un deck | `./mtg renommer-deck donnees/mtg.db <deck> "<nouveau nom>"`, ou la page du deck |
| Tout refaire | `./mtg chaine donnees/mtg.db donnees/sortie` (`--seulement <deck>`) |
| Écrire le vault seul | `./mtg vault donnees/mtg.db <dossier>` |
| Récupérer les listes en `.txt` | `./mtg exporter donnees/mtg.db <dossier>` |

`<deck>` (`<LISTE>` dans `--help`) est le nom du deck, ou un fichier `.txt`. Le programme n'écrase jamais un fichier qu'il n'a pas créé.

## Sauvegardes

Chaque modification est précédée d'une sauvegarde dans `donnees/mtg.db.sauvegardes/`. Pour revenir en arrière, l'interface arrêtée :

```sh
./mtg restaurer donnees/mtg.db donnees/mtg.db.sauvegardes/<fichier> --remplacer
```

`--remplacer` accepte de remplacer les données actuelles ; elles sont sauvegardées avant, elles aussi.

Les images des cartes maison sont dans le dossier `images/`, à côté des sauvegardes : si tu copies une sauvegarde ailleurs, copie-le avec elle. Si des images manquent, `restaurer` le dit et ne change rien ; `--sans-images` reprend le reste.

Renommer un deck garde tout : liste, réglages, choix, commentaires, historique. Au passage suivant de la chaîne, ses fichiers prennent le nouveau nom ; si tu as écrit dans sa note du vault, l'ancienne note reste aussi, à recopier. Ton fichier `.txt` d'origine garde l'ancien nom : l'importer recréerait l'ancien deck.

Supprimer un deck efface aussi l'historique de tes choix pour ce deck. La sauvegarde faite juste avant les garde tous les deux.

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
- La chaîne fait 10 échanges de terrains au plus par deck ; `--max` change cette limite. Le rapport dit quand elle est atteinte.
- Certaines cartes changent les règles de construction d'un deck d'une façon que le programme ne sait pas lire. Il les signale « à vérifier ».

## Travailler sur le code

`blood check`, `blood test` et `blood lint`, depuis ce dossier. L'essai de la page demande Chrome et Node 22 : `node web_essai/essai.mjs <programme mtg>`. Avec Node 20, ajouter `--experimental-websocket` après `node`.
