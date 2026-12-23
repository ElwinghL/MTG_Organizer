---
tags: [code, index]
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# Code du projet

| Module | Rôle |
|---|---|
| [[Projet/Code/apercu_prints\|apercu_prints]] | Données de la page d'aperçu des impressions (src/vues/web/apercu/) : classement et origine d'une |
| [[Projet/Code/atelier\|atelier]] | Atelier : logique de l'accueil et de la fiche de deck, sans prompt_toolkit (vue : vues/atelier.py ; contrôleur : |
| [[Projet/Code/cartes_custom\|cartes_custom]] | cartes personnalisées (hors Scryfall). |
| [[Projet/Code/choix_cartes\|choix_cartes]] | tes choix de cartes, gardés d'un lancement à l'autre, dans config/choix_cartes.json. |
| [[Projet/Code/commentaires\|commentaires]] | commentaires sur une carte au sein d'un deck, gardés hors des listes (config/commentaires.json) |
| [[Projet/Code/controleurs.apercu\|controleurs.apercu]] | apercu — page locale qui montre les impressions des cartes d'un deck de decklist/. |
| [[Projet/Code/controleurs.atelier\|controleurs.atelier]] | Atelier : lit et écrit ce que montrent l'accueil et la fiche de deck (decklist/, originaux/, rapports/, |
| [[Projet/Code/controleurs.config\|controleurs.config]] | Préférences de l'utilisateur dans config/ : sets_config.json (sets, impressions, jetons), choix_cartes.json (choix de |
| [[Projet/Code/controleurs.deck\|controleurs.deck]] | Contrôleur de deck : seul à enchaîner les étapes d'un deck, dans ce processus (plus de script lancé à part) : |
| [[Projet/Code/controleurs.doc\|controleurs.doc]] | Entrée « doc » : écrit la documentation du projet (README, notes du code, couverture des tests, qualité du code) |
| [[Projet/Code/controleurs.donnees\|controleurs.donnees]] | Contrôleur des données : seul code qui télécharge ou lit les données externes (Scryfall, Wizards, MTGJSON), tient |
| [[Projet/Code/controleurs.ecrans\|controleurs.ecrans]] | Contrôleurs des écrans à cocher en terminal : modèle (LandSession, EquilibrageSession) <-> vue (vues/terminal.py). |
| [[Projet/Code/controleurs.entrees\|controleurs.entrees]] | Entrées du programme : seule porte vers les outils (menu de lanceur.py, ou `lanceur.py <entrée> [options]`). |
| [[Projet/Code/controleurs.outils\|controleurs.outils]] | Entrées des petits outils du menu : cartes personnalisées (custom/), préférences de sets (config/sets_config.json) |
| [[Projet/Code/controleurs.presse_papier\|controleurs.presse_papier]] | Presse-papier : copie d'une liste (decklist finale, liste équilibrée, liste Tabletop Simulator). |
| [[Projet/Code/controleurs.relance\|controleurs.relance]] | Relance de tous les decks de decklist/ (entrée relance) : la chaîne de chaque deck, en parallèle sans écrans. |
| [[Projet/Code/controleurs.serveur\|controleurs.serveur]] | serveur — serveur local commun aux pages web (127.0.0.1) : fichiers statiques d'une liste fermée, données JSON. |
| [[Projet/Code/controleurs.tts\|controleurs.tts]] | prépare l'import d'un deck dans Tabletop Simulator, une étape à la fois. |
| [[Projet/Code/controleurs.vault\|controleurs.vault]] | Vault Obsidian (entrée « vault », usage : docstring de vault_obsidian.py) : lit les decklists, l'historique des |
| [[Projet/Code/controleurs.web\|controleurs.web]] | web — l'atelier dans le navigateur : page locale (127.0.0.1) des decks et de leur fiche. |
| [[Projet/Code/doc_projet\|doc_projet]] | Notes de la documentation du projet (README, couverture des tests, qualité du code) pour le dossier Projet/ du |
| [[Projet/Code/equilibrage\|equilibrage]] | compte les cartes d'un deck Commander par fonction et propose des retraits / ajouts. |
| [[Projet/Code/erreurs\|erreurs]] | Erreurs d'entrée de l'utilisateur levées par les modèles (option impossible, commandant introuvable...) : seules |
| [[Projet/Code/esthetique\|esthetique]] | Réglages esthétiques des impressions (clé « esthetique » de config/sets_config.json) : pour chaque critère |
| [[Projet/Code/fiche\|fiche]] | Fiche d'un deck (config/decks.json) : ce qui le décrit d'un lancement à l'autre, à la place des options retenues |
| [[Projet/Code/historique\|historique]] | ce que les choix passés (journal des choix, journal_choix.py) disent d'une carte pour un deck. |
| [[Projet/Code/homogeneise_sets\|homogeneise_sets]] | Homogénéise les extensions (sets) d'une decklist Magic en utilisant le |
| [[Projet/Code/journal_choix\|journal_choix]] | Journal des choix faits aux écrans (équilibrage, terrains) : config/journal_choix.jsonl, une ligne JSON par |
| [[Projet/Code/manabase\|manabase]] | optimise la mana base d'un deck Commander, et rien d'autre. |
| [[Projet/Code/manabase_optim\|manabase_optim]] | moteur d'optimisation de mana base (module partagé). |
| [[Projet/Code/mtgjson\|mtgjson]] | complément MTGJSON de l'index Scryfall : ce que Scryfall ne donne pas. |
| [[Projet/Code/ordre\|ordre]] | Options à préférences ordonnées (--type, --mot-cle) : « a>b>c » ou option répétée, la première valeur est la |
| [[Projet/Code/regles_speciales\|regles_speciales]] | cartes qui brisent les règles de construction (Rulebreaker, exemplaires multiples, deux |
| [[Projet/Code/roles\|roles]] | fonctions d'une carte (ramp, pioche, removal...) repérées sur son texte Oracle. |
| [[Projet/Code/scryfall_bulk\|scryfall_bulk]] | modèle de l'index Scryfall : lecteur de ligne de decklist (LINE_RE) et conversion des |
| [[Projet/Code/sets_config\|sets_config]] | gère les sets FAVORIS, DÉCONSEILLÉS (« interdits ») et BANNIS de l'homogénéisation. |
| [[Projet/Code/styles\|styles]] | styles de jeu d'un deck (--style NOM) : chacun est une recette de motifs qui repère ses cartes. |
| [[Projet/Code/synergie\|synergie]] | pertinence d'une carte pour un deck, commune aux terrains utilitaires (manabase.py, écran des terrains) |
| [[Projet/Code/vault_obsidian\|vault_obsidian]] | Génère / met à jour un vault Obsidian qui documente les decks. |
| [[Projet/Code/vues.atelier\|vues.atelier]] | Vue terminal (prompt_toolkit) de l'atelier : accueil (decks, Outils) et fiche de deck. Affichage et touches |
| [[Projet/Code/vues.messages\|vues.messages]] | Vue console des messages que les modèles rendent par la fonction dire(niveau, texte) que le contrôleur leur passe : |
| [[Projet/Code/vues.notes\|vues.notes]] | Vue markdown du vault Obsidian : notes de deck, de carte, de rapport, de mot-clé et de type, plan de jeu |
| [[Projet/Code/vues.terminal\|vues.terminal]] | Vue terminal (prompt_toolkit) : écrans à cocher de l'équilibrage (suggestions, deck complet) et des terrains |
| [[Projet/Code/vues.texte\|vues.texte]] | Vue texte des rapports : données du cœur (dict) -> lignes. Manabase : (texte, couleur ANSI, où) ; |
| [[Projet/Code/lanceur\|lanceur]] | seule entrée du programme : l'atelier en terminal, ou une entrée lancée sans écran. |
