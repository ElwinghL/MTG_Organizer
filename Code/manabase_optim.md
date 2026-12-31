---
tags: [code, module]
fichier: "src/manabase_optim.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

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

## Utilisé par

- [[Projet/Code/manabase|manabase]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### hyper_sf

```python
@cache
def hyper_sf(N, K, n, k)
```

Ligne : [src/manabase_optim.py:43](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L43)

```text
P(X >= k) pour X ~ Hypergéométrique(N cartes, K sources, n piochées).
```

**Utilisée par** : [[Projet/Code/manabase_optim#p_sources|manabase_optim.p_sources]]

### p_sources

```python
def p_sources(N, k_eff, n, k)
```

Ligne : [src/manabase_optim.py:58](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L58)

```text
Comme hyper_sf mais avec un nombre de sources fractionnaire
(interpolation linéaire entre deux entiers).
```

**Utilisée par** : [[Projet/Code/manabase_optim#group_p|manabase_optim.group_p]]

### build_groups

```python
def build_groups(spells)
```

Ligne : [src/manabase_optim.py:69](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L69)

```text
spells : liste de {"pips": [couleurs...], "cmc": int, "weight": float}.
Regroupe les sorts identiques. Renvoie une liste de groupes :
{"pips": [...], "req": ((couleur, k), ...), "cmc": int, "turn": int, "weight": w}.
```

**Utilisée par** : [[Projet/Code/manabase#spell_groups|manabase.spell_groups]]

### group_p

```python
def group_p(g, N, k_eff, caps=None, cmd_src=None, k_fetch=None)
```

Ligne : [src/manabase_optim.py:94](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L94)

```text
Probabilité de jouer le groupe g à sa courbe : produit des marginales par couleur.
k_fetch (fetch_k) : la part des fetchs dans k_eff, par ensemble de couleurs ; une fetch ne pose qu'un terrain,
donc pour un sort de plusieurs de ses couleurs elle est partagée entre elles au lieu de compter pour chacune.
caps (land_caps) : sources distinctes possibles par couleur ; au-delà, injouable (fetchs : un seul basique).
cmd_src : (couleurs, tour) du commandant qui produit du mana, en jeu après son tour (None : aucun) ; il
paie un symbole de la couleur goulot, ou le symbole qui manque au plafond.
```

**Utilisée par** : [[Projet/Code/manabase_optim#exact_score|manabase_optim.exact_score]]

### exact_score

```python
def exact_score(groups, N, k_eff, *, colors_only=True, caps=None, cmd_src=None, k_fetch=None)
```

Ligne : [src/manabase_optim.py:128](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L128)

```text
Score moyen pondéré (0..1) : probabilité de pouvoir jouer chaque sort coloré à sa courbe (group_p).
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]], [[Projet/Code/manabase_optim#_Etat.score|manabase_optim._Etat.score]]

### fetch_k

```python
def fetch_k(counts, opts)
```

Ligne : [src/manabase_optim.py:145](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L145)

```text
{couleurs: sources effectives} des fetchs (option "fetch") de la configuration, comptées dans k_eff.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]], [[Projet/Code/manabase_optim#_Etat.charger|manabase_optim._Etat.charger]]

### land_caps

```python
def land_caps(counts, opts, fixed_n)
```

Ligne : [src/manabase_optim.py:155](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L155)

```text
{couleur: sources distinctes possibles} : fixed_n + options qui ne sont pas des fetchs. Une fetch ne fait
qu'aller chercher un terrain du deck : 14 fetchs et un seul Swamp ne donnent qu'un symbole noir.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]], [[Projet/Code/manabase_optim#_Etat.charger|manabase_optim._Etat.charger]]

### optimize

```python
def optimize(
    opts,
    fixed_k,
    groups,
    N,
    init,
    min_counts,
    orig,
    iters=30000,
    churn=0.0005,
    seed=0,
    limits=None,
    multi_bonus=0.0,
    climb_steps=200,
    fixed_n=None,
    cmd_src=None,
)
```

Ligne : [src/manabase_optim.py:316](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L316)

```text
Cherche les N terrains (quantités par terrain) au meilleur score, par recuit simulé puis montée de colline.

opts       : liste de {"name", "colors": frozenset, "status", "max_qty"
             (None = illimité), "allowed_in": bool, "basic": bool,
             "bonus": float (énergie ajoutée par copie : synergies)}
fixed_k    : {couleur: sources effectives déjà fixes (terrains verrouillés,
             cailloux...)}
init       : {nom: qté} configuration de départ (somme = nombre de slots)
min_counts : {nom: qté minimale}
orig       : {nom: qté} configuration d'origine (pour pénaliser le churn)
limits     : liste de contraintes douces (pénalité LIB_FORCED_PENALTY par
             unité de dépassement) sur des groupes de terrains :
               {"names": set, "min": n}                plancher
               {"names": set, "max": n}                plafond
               {"names": set, "ratio": r, "base": set, "fixed_base": n}
                   nb(names) <= r * (fixed_base + nb(base))
             "weight" (défaut 1) multiplie la pénalité de la contrainte.
multi_bonus: bonus par "couleur supplémentaire" d'un terrain (pondéré par son
             statut tapped/untapped) : départage les plateaux de score.
fixed_n    : {couleur: terrains / cailloux fixes qui la produisent} : active le plafond land_caps
             (option "fetch": True = ne compte pas) ; None = pas de plafond.
cmd_src    : (couleurs, tour) du commandant qui produit du mana (group_p), ou None.
Renvoie (configuration {nom: qté}, score exact, nb d'itérations,
énergie finale incluant les bonus).
```

**Utilisée par** : [[Projet/Code/manabase_optim#best_of_restarts|manabase_optim.best_of_restarts]]

### best_of_restarts

```python
def best_of_restarts(kwargs, seeds, workers=None)
```

Ligne : [src/manabase_optim.py:379](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L379)

```text
optimize(**kwargs, seed=s) pour chaque graine, en parallèle (un processus par processeur par défaut).
Renvoie le meilleur résultat d'optimize (énergie) ; à égalité la première graine gagne, comme en série :
le résultat ne dépend pas du nombre de processus.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### effective_sources

```python
def effective_sources(counts, contrib_by_name, fixed_k)
```

Ligne : [src/manabase_optim.py:402](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L402)

```text
Sources effectives par couleur pour une configuration donnée.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]], [[Projet/Code/manabase_optim#_Etat.charger|manabase_optim._Etat.charger]]

### can_pay

```python
def can_pay(sources, pips, cmc)
```

Ligne : [src/manabase_optim.py:416](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L416)

```text
sources : liste de (frozenset couleurs, quantité de mana).
Vrai si on peut payer un coût de valeur de mana `cmc` avec les symboles
colorés `pips` (affectation par couplage, algorithme de Kuhn).
```

**Utilisée par** : [[Projet/Code/manabase_optim#_Partie.jouer|manabase_optim._Partie.jouer]], [[Projet/Code/manabase_optim#_Partie.mesurer|manabase_optim._Partie.mesurer]]

### commander_turn

```python
def commander_turn(pips, cmc, tmax=8)
```

Ligne : [src/manabase_optim.py:443](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L443)

```text
Tour où le commandant est lancé à sa courbe (simulation et cmd_src de exact_score).
```

**Utilisée par** : [[Projet/Code/manabase#simulated_commander|manabase.simulated_commander]], [[Projet/Code/manabase_optim#simulate|manabase_optim.simulate]]

### simulate

```python
def simulate(lib, groups, commander, demand_colors, sims=5000, seed=1, tmax=8)
```

Ligne : [src/manabase_optim.py:629](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L629)

```text
Simule `sims` parties en solitaire (Monte-Carlo) : sorts lancés à temps, commandant, terrains et mana au tour 4.

lib       : liste de cartes de la bibliothèque (99) :
            ("L", frozenset couleurs, statut, quantité de mana[, sorte, basiques seuls[, types, types cherchés]])
            terrain ; sorte "basic" / "fetch" / "other" (absente : terrain ordinaire) ; types : types de base
            du terrain (Island...). Une fetch posée va chercher dans la bibliothèque un terrain de ses couleurs
            (un basique si « basiques seuls » ; un terrain d'un des « types cherchés » s'ils sont donnés : fetch
            typée, Flooded Strand) et le retire ; sans cible, elle ne donne rien.
            ("R", frozenset couleurs, quantité de mana, cmc)      caillou
            ("X",)                                                 autre
groups    : build_groups(...) (tous les sorts, y compris sans couleur)
commander : {"pips": [...], "cmc": int, "produced": frozenset (couleurs de son mana, facultatif)} ou None ;
            s'il produit du mana, il en donne un de plus dès le tour qui suit celui où il a pu être lancé
demand_colors : couleurs réellement demandées par le deck
Renvoie des statistiques moyennes sur `sims` parties (jeu en solitaire).
```

**Utilisée par** : [[Projet/Code/manabase#simulation_report|manabase.simulation_report]], [[Projet/Code/manabase#run|manabase.run]]

## Tests

- `tests/test_optimiseur.py`

## Fonctions internes

### _Etat

```python
class _Etat
```

Ligne : [src/manabase_optim.py:167](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L167)

```text
Configuration en cours de la recherche et ce qui en découle (sources, plafonds, fetchs, pénalités), tenu à
jour copie par copie : l'énergie se réévalue sans tout recompter.
```

**Utilisée par** : [[Projet/Code/manabase_optim#optimize|manabase_optim.optimize]]

#### _Etat.__init__

```python
def __init__(
    self, opts, fixed_k, groups, N, orig, min_counts, *, churn, limits, multi_bonus, fixed_n, cmd_src
) -> None
```

Ligne : [src/manabase_optim.py:171](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L171)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Etat.charger

```python
def charger(self, counts)
```

Ligne : [src/manabase_optim.py:190](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L190)

```text
Repart de la configuration counts : tout est recompté.
```

_Aucune utilisation relevée dans le projet._

#### _Etat.violation

```python
def violation(self)
```

Ligne : [src/manabase_optim.py:203](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L203)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/manabase_optim#_Etat.energy|manabase_optim._Etat.energy]]

#### _Etat.score

```python
def score(self)
```

Ligne : [src/manabase_optim.py:217](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L217)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/manabase_optim#_Etat.energy|manabase_optim._Etat.energy]]

#### _Etat.energy

```python
def energy(self)
```

Ligne : [src/manabase_optim.py:220](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L220)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Etat.bump

```python
def bump(self, n, d)
```

Ligne : [src/manabase_optim.py:223](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L223)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/manabase_optim#_Etat.apply|manabase_optim._Etat.apply]]

#### _Etat.apply

```python
def apply(self, out_n, in_n)
```

Ligne : [src/manabase_optim.py:249](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L249)

```text
Remplace une copie de out_n par une copie de in_n.
```

_Aucune utilisation relevée dans le projet._

#### _Etat.can_out

```python
def can_out(self, n)
```

Ligne : [src/manabase_optim.py:254](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L254)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Etat.can_in

```python
def can_in(self, n)
```

Ligne : [src/manabase_optim.py:257](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L257)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

### _recuit

```python
def _recuit(e, rng, iters, pool, basics_pool)
```

Ligne : [src/manabase_optim.py:262](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L262)

```text
Recuit simulé depuis la configuration chargée dans e ; renvoie la meilleure configuration vue.
```

**Utilisée par** : [[Projet/Code/manabase_optim#optimize|manabase_optim.optimize]]

### _montee

```python
def _montee(e, pool, climb_steps)
```

Ligne : [src/manabase_optim.py:296](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L296)

```text
Montée de colline exhaustive : applique le meilleur échange d'une copie tant qu'il améliore l'énergie.
```

**Utilisée par** : [[Projet/Code/manabase_optim#optimize|manabase_optim.optimize]]

### _seeded

```python
def _seeded(run, seed):
    # fonction de module : ex.map doit pouvoir la transmettre aux processus (pickle)
```

Ligne : [src/manabase_optim.py:397](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L397)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/manabase_optim#best_of_restarts|manabase_optim.best_of_restarts]]

### _statut

```python
def _statut(st, t, rng)
```

Ligne : [src/manabase_optim.py:448](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L448)

```text
Statut d'entrée d'un terrain : « conditional » entre non engagé 70 % du temps dès le tour 2.
```

**Utilisée par** : [[Projet/Code/manabase_optim#_Partie.poser_terrain|manabase_optim._Partie.poser_terrain]], [[Projet/Code/manabase_optim#_Partie.chercher|manabase_optim._Partie.chercher]]

### _Table

```python
class _Table(NamedTuple)
```

Ligne : [src/manabase_optim.py:455](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L455)

```text
Ce qui ne change pas d'une partie à l'autre de simulate.
```

**Utilisée par** : [[Projet/Code/manabase_optim#simulate|manabase_optim.simulate]]

### _Partie

```python
class _Partie
```

Ligne : [src/manabase_optim.py:466](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L466)

```text
Une partie en solitaire : main, bibliothèque (cartes [pos, end) de idx ; une fetch en retire sa cible) et
sources en jeu.
```

**Utilisée par** : [[Projet/Code/manabase_optim#simulate|manabase_optim.simulate]]

#### _Partie.__init__

```python
def __init__(self, tb, idx, rng) -> None
```

Ligne : [src/manabase_optim.py:470](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L470)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

#### _Partie.jouer

```python
def jouer(self, tot)
```

Ligne : [src/manabase_optim.py:485](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L485)

```text
Joue les tours 1 à tmax et ajoute les mesures de la partie aux totaux tot.
```

_Aucune utilisation relevée dans le projet._

#### _Partie.poser_terrain

```python
def poser_terrain(self, t)
```

Ligne : [src/manabase_optim.py:513](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L513)

```text
Pose le meilleur terrain de la main. Renvoie (un terrain posé, source engagée qui servira au tour
suivant ou None) ; une source non engagée va directement dans bf_land.
```

**Utilisée par** : [[Projet/Code/manabase_optim#_Partie.jouer|manabase_optim._Partie.jouer]]

#### _Partie.chercher

```python
def chercher(self, fetch, st, have, t)
```

Ligne : [src/manabase_optim.py:550](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L550)

```text
Résout une fetch posée : renvoie (source du terrain cherché ou None sans cible, statut d'entrée).
```

**Utilisée par** : [[Projet/Code/manabase_optim#_Partie.poser_terrain|manabase_optim._Partie.poser_terrain]]

#### _Partie.fetch_target

```python
def fetch_target(self, fetch, have)
```

Ligne : [src/manabase_optim.py:572](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L572)

```text
Indice (dans idx) du terrain que la fetch va chercher : une couleur qui manque d'abord.
```

**Utilisée par** : [[Projet/Code/manabase_optim#_Partie.chercher|manabase_optim._Partie.chercher]]

#### _Partie.mesurer

```python
def mesurer(self, t, sources, pending, tot)
```

Ligne : [src/manabase_optim.py:594](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L594)

```text
Ajoute aux totaux ce qui se mesure au tour t.
```

**Utilisée par** : [[Projet/Code/manabase_optim#_Partie.jouer|manabase_optim._Partie.jouer]]

#### _Partie.poser_cailloux

```python
def poser_cailloux(self)
```

Ligne : [src/manabase_optim.py:618](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase_optim.py#L618)

```text
Pose les cailloux de la main, du moins cher au plus cher, avec le mana restant.
```

**Utilisée par** : [[Projet/Code/manabase_optim#_Partie.jouer|manabase_optim._Partie.jouer]]
