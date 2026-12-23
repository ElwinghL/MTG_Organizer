---
tags: [code, module]
fichier: "src/manabase_optim.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# manabase_optim

`src/manabase_optim.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
manabase_optim.py — moteur d'optimisation de mana base (module partagé).

Mélange de deux approches :

  (3) PROBABILITÉS EXACTES : pour chaque sort du deck, on calcule avec la loi
      hypergéométrique la probabilité d'avoir assez de sources de chaque
      couleur au tour où on veut le jouer. Les terrains qui entrent engagés
      comptent un peu moins. C'est rapide (quelques dizaines de µs), donc on
      peut l'évaluer des dizaines de milliers de fois.

  (5) SIMULATION MONTE CARLO : on joue des milliers de débuts de partie
      (main de 7, mulligan gratuit, pioche, pose de terrain, cailloux,
      terrains engagés) et on mesure ce qu'on peut vraiment jouer à la courbe.
      Sert à VALIDER le résultat (avant / après) avec un modèle plus fidèle.

La recherche (recuit simulé + montée de colline exhaustive) utilise (3) comme
fonction objectif, et le résultat est ensuite comparé avec (5).

Bibliothèque standard uniquement. Ce module ne connaît pas Scryfall : il
travaille sur des structures simples construites par manabase.py.
```

## Fonctions et classes

- `hyper_sf` (ligne 42) : P(X >= k) pour X ~ Hypergéométrique(N cartes, K sources, n piochées).
- `p_sources` (ligne 57) : Comme hyper_sf mais avec un nombre de sources fractionnaire
- `build_groups` (ligne 68) : spells : liste de {"pips": [couleurs...], "cmc": int, "weight": float}.
- `group_p` (ligne 93) : Probabilité de jouer le groupe g à sa courbe : produit des marginales par couleur.
- `exact_score` (ligne 127) : Score moyen pondéré (0..1) : probabilité de pouvoir jouer chaque sort coloré à sa courbe (group_p).
- `fetch_k` (ligne 144) : {couleurs: sources effectives} des fetchs (option "fetch") de la configuration, comptées dans k_eff.
- `land_caps` (ligne 154) : {couleur: sources distinctes possibles} : fixed_n + options qui ne sont pas des fetchs. Une fetch ne fait
- `optimize` (ligne 166) : opts       : liste de {"name", "colors": frozenset, "status", "max_qty"
- `best_of_restarts` (ligne 369) : optimize(**kwargs, seed=s) pour chaque graine, en parallèle (un processus par processeur par défaut).
- `_seeded` (ligne 387)
- `effective_sources` (ligne 392) : Sources effectives par couleur pour une configuration donnée.
- `can_pay` (ligne 406) : sources : liste de (frozenset couleurs, quantité de mana).
- `commander_turn` (ligne 433) : Tour où le commandant est lancé à sa courbe (simulation et cmd_src de exact_score).
- `simulate` (ligne 438) : lib       : liste de cartes de la bibliothèque (99) :

## Tests

- `tests/test_optimiseur.py`
