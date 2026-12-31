---
tags: [code, index]
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# Code du projet

| Module | Rôle | Docstrings |
|---|---|---|
| [[Projet/Code/apercu_prints\|apercu_prints]] | Données de la page d'aperçu des impressions (src/vues/web/apercu/) : classement et origine d'une | 7/7 |
| [[Projet/Code/atelier\|atelier]] | Atelier : logique de l'accueil et de la fiche de deck, sans prompt_toolkit (vue : vues/atelier.py ; contrôleur : | 47/47 |
| [[Projet/Code/cartes_custom\|cartes_custom]] | cartes personnalisées (hors Scryfall). | 1/1 |
| [[Projet/Code/choix_cartes\|choix_cartes]] | tes choix de cartes, gardés d'un lancement à l'autre, dans config/choix_cartes.json. | 5/5 |
| [[Projet/Code/commentaires\|commentaires]] | commentaires sur une carte au sein d'un deck, gardés hors des listes (config/commentaires.json) | 6/6 |
| [[Projet/Code/controleurs.apercu\|controleurs.apercu]] | apercu — page locale qui montre les impressions des cartes d'un deck de decklist/. | 7/7 |
| [[Projet/Code/controleurs.atelier\|controleurs.atelier]] | Atelier : lit et écrit ce que montrent l'accueil et la fiche de deck (decklist/, originaux/, rapports/, | 14/14 |
| [[Projet/Code/controleurs.config\|controleurs.config]] | Préférences de l'utilisateur dans config/ : sets_config.json (sets, impressions, jetons), choix_cartes.json (choix de | 26/26 |
| [[Projet/Code/controleurs.deck\|controleurs.deck]] | Contrôleur de deck : seul à enchaîner les étapes d'un deck, dans ce processus (plus de script lancé à part). | 31/31 |
| [[Projet/Code/controleurs.doc\|controleurs.doc]] | Entrée « doc » : écrit la documentation du projet (README, notes du code, couverture des tests, qualité du code) | 3/3 |
| [[Projet/Code/controleurs.donnees\|controleurs.donnees]] | Contrôleur des données : seul code qui télécharge ou lit les données externes (Scryfall, Wizards, MTGJSON), tient | 25/27 |
| [[Projet/Code/controleurs.ecrans\|controleurs.ecrans]] | Contrôleurs des écrans à cocher en terminal : modèle (LandSession, EquilibrageSession) <-> vue (vues/terminal.py). | 3/3 |
| [[Projet/Code/controleurs.entrees\|controleurs.entrees]] | Entrées du programme : seule porte vers les outils (menu de lanceur.py, ou `lanceur.py <entrée> [options]`). | 0/0 |
| [[Projet/Code/controleurs.memoire\|controleurs.memoire]] | Mémoire du PC : combien de processus lancer sans la saturer (relance des decks, optimiseur de la manabase). | 2/2 |
| [[Projet/Code/controleurs.outils\|controleurs.outils]] | Entrées des petits outils du menu : cartes personnalisées (custom/), préférences de sets (config/sets_config.json) | 8/8 |
| [[Projet/Code/controleurs.presse_papier\|controleurs.presse_papier]] | Presse-papier : copie d'une liste (decklist finale, liste équilibrée, liste Tabletop Simulator). | 1/1 |
| [[Projet/Code/controleurs.relance\|controleurs.relance]] | Relance de tous les decks de decklist/ (entrée relance) : la chaîne de chaque deck, en parallèle sans écrans. | 9/9 |
| [[Projet/Code/controleurs.serveur\|controleurs.serveur]] | serveur — serveur local commun aux pages web (127.0.0.1) : fichiers statiques d'une liste fermée, données JSON. | 2/2 |
| [[Projet/Code/controleurs.tts\|controleurs.tts]] | prépare l'import d'un deck dans Tabletop Simulator, une étape à la fois. | 4/4 |
| [[Projet/Code/controleurs.vault\|controleurs.vault]] | Vault Obsidian (entrée « vault », usage : docstring de vault_obsidian.py) : lit les decklists, l'historique des | 24/24 |
| [[Projet/Code/controleurs.web\|controleurs.web]] | web — l'atelier dans le navigateur : page locale (127.0.0.1) des decks et de leur fiche. | 14/14 |
| [[Projet/Code/doc_code\|doc_code]] | Documentation du code lue dans le source (ast) : pour chaque module, sa docstring, les modules du projet qu'il | 6/6 |
| [[Projet/Code/doc_html\|doc_html]] | Version HTML de la doc du projet : lit le Markdown des notes de la CI (README, Code/, Couverture, Qualite) et | 4/4 |
| [[Projet/Code/doc_projet\|doc_projet]] | Notes de la documentation du projet (README, couverture des tests, qualité du code) pour le dossier Projet/ du | 5/5 |
| [[Projet/Code/equilibrage\|equilibrage]] | compte les cartes d'un deck Commander par fonction et propose des retraits / ajouts. | 42/42 |
| [[Projet/Code/erreurs\|erreurs]] | Erreurs d'entrée de l'utilisateur levées par les modèles (option impossible, commandant introuvable...) : seules | 1/1 |
| [[Projet/Code/esthetique\|esthetique]] | Réglages esthétiques des impressions (clé « esthetique » de config/sets_config.json) : pour chaque critère | 11/11 |
| [[Projet/Code/fiche\|fiche]] | Fiche d'un deck (config/decks.json) : ce qui le décrit d'un lancement à l'autre, à la place des options retenues | 6/6 |
| [[Projet/Code/generation\|generation]] | deck généré à partir de zéro : un commandant, une mécanique décrite en texte libre (français ou | 5/5 |
| [[Projet/Code/historique\|historique]] | ce que les choix passés (journal des choix, journal_choix.py) disent d'une carte pour un deck. | 1/1 |
| [[Projet/Code/homogeneise_sets\|homogeneise_sets]] | Homogénéise les extensions (sets) d'une decklist Magic en utilisant le | 31/31 |
| [[Projet/Code/journal_choix\|journal_choix]] | Journal des choix faits aux écrans (équilibrage, terrains) : config/journal_choix.jsonl, une ligne JSON par | 3/3 |
| [[Projet/Code/manabase\|manabase]] | optimise la mana base d'un deck Commander, et rien d'autre. | 110/110 |
| [[Projet/Code/manabase_optim\|manabase_optim]] | moteur d'optimisation de mana base (module partagé). | 13/13 |
| [[Projet/Code/mtgjson\|mtgjson]] | complément MTGJSON de l'index Scryfall : ce que Scryfall ne donne pas. | 3/3 |
| [[Projet/Code/ordre\|ordre]] | Options à préférences ordonnées (--type, --mot-cle) : « a>b>c » ou option répétée, la première valeur est la | 3/3 |
| [[Projet/Code/regles_speciales\|regles_speciales]] | cartes qui brisent les règles de construction (Rulebreaker, exemplaires multiples, deux | 12/12 |
| [[Projet/Code/roles\|roles]] | fonctions d'une carte (ramp, pioche, removal...) repérées sur son texte Oracle. | 2/2 |
| [[Projet/Code/scryfall_bulk\|scryfall_bulk]] | modèle de l'index Scryfall : lecteur de ligne de decklist (LINE_RE) et conversion des | 8/8 |
| [[Projet/Code/sets_config\|sets_config]] | gère les sets FAVORIS, DÉCONSEILLÉS (« interdits ») et BANNIS de l'homogénéisation. | 9/9 |
| [[Projet/Code/styles\|styles]] | styles de jeu d'un deck (--style NOM) : chacun est une recette de motifs qui repère ses cartes. | 4/4 |
| [[Projet/Code/synergie\|synergie]] | pertinence d'une carte pour un deck, commune aux terrains utilitaires (manabase.py, écran des terrains) | 9/9 |
| [[Projet/Code/vault_obsidian\|vault_obsidian]] | Génère / met à jour un vault Obsidian qui documente les decks. | 28/28 |
| [[Projet/Code/vues.atelier\|vues.atelier]] | Vue terminal (prompt_toolkit) de l'atelier : accueil (decks, Outils) et fiche de deck. Affichage et touches | 8/8 |
| [[Projet/Code/vues.doc_code\|vues.doc_code]] | Notes Projet/Code/ du vault, écrites d'après l'analyse du source (doc_code) : une note par module, avec une | 3/3 |
| [[Projet/Code/vues.doc_html\|vues.doc_html]] | Pages HTML de la doc du projet : remplit le gabarit src/vues/web/doc/page.html avec les données d'une page | 1/1 |
| [[Projet/Code/vues.messages\|vues.messages]] | Vue console des messages que les modèles rendent par la fonction dire(niveau, texte) que le contrôleur leur passe : | 5/5 |
| [[Projet/Code/vues.notes\|vues.notes]] | Vue markdown du vault Obsidian : notes de deck, de carte, de rapport, de mot-clé et de type, plan de jeu | 17/17 |
| [[Projet/Code/vues.terminal\|vues.terminal]] | Vue terminal (prompt_toolkit) : écrans à cocher de l'équilibrage (suggestions, deck complet) et des terrains | 6/6 |
| [[Projet/Code/vues.texte\|vues.texte]] | Vue texte des rapports : données du cœur (dict) -> lignes. Manabase : (texte, couleur ANSI, où) ; | 8/8 |
| [[Projet/Code/lanceur\|lanceur]] | seule entrée du programme : l'atelier en terminal, ou une entrée lancée sans écran. | 20/20 |
