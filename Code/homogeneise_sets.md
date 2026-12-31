---
tags: [code, module]
fichier: "src/homogeneise_sets.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# homogeneise_sets

`src/homogeneise_sets.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Homogénéise les extensions (sets) d'une decklist Magic en utilisant le
"Bulk Data" de Scryfall : un unique fichier JSONL compressé en gzip
contenant TOUTES les impressions de TOUTES les cartes. Un seul
téléchargement, puis tout le calcul (recherche des impressions, set-cover)
se fait en local, sans aucune autre requête API -> plus aucun risque de
rate-limit (HTTP 429).

Depuis le 20 juillet 2026, Scryfall ne distribue plus ses bulk data qu'au
format JSONL gzippé (via le champ 'jsonl_download_uri'), le script est
adapté en conséquence : décompression + parsing en streaming, ligne par
ligne, sans jamais charger tout le fichier en mémoire d'un coup.

Principe (set-cover glouton) :
  1. Télécharge (une fois, puis cache sur disque) le fichier "default_cards"
     de Scryfall : une entrée par impression de chaque carte existante.
  2. Indexe localement, par nom de carte, toutes les impressions disponibles.
  3. Sépare pour chaque carte : impressions "autorisées" (hors sets déconseillés)
     et impressions "de repli" (sets déconseillés, utilisées SEULEMENT si
     aucune impression autorisée n'existe pour cette carte).
  4. Set-cover glouton sur les sets autorisés : à chaque étape, choisit le
     set qui couvre le plus de cartes encore non couvertes, jusqu'à épuisement.
  5. Pour les cartes restées non couvertes : second set-cover glouton, mais
     cette fois sur leurs impressions "de repli" uniquement (donc le moins
     de sets bannis possible, et seulement quand il n'y a pas le choix).

USAGE
-----
    lanceur.py homogeneise deck_filtre.txt

Fichiers écrits par controleurs/deck.py à partir de ce que rend homogenise() :
    - rapports/deck_filtre.sets_choisis.txt: sets retenus (autorisés + repli), et
      combien de cartes chacun couvre
    - rapports/deck_filtre.rapport.txt      : détail carte par carte
    - rapports/deck_filtre.homogeneisation.json : mêmes données en JSON (lu par le vault)
    - decklist/<même nom que l'entrée> : decklist mise à jour, prête pour Moxfield

Le fichier bulk (~400-600 Mo, ~100k+ cartes) est mis en cache dans
./scryfall_default_cards.json après le premier téléchargement — les lancements
suivants sont donc quasi instantanés (pas de retéléchargement, sauf --refresh).

Aucune dépendance externe (urllib + json suffisent).
```

## Utilise

- [[Projet/Code/esthetique|esthetique]]
- [[Projet/Code/scryfall_bulk|scryfall_bulk]]
- [[Projet/Code/sets_config|sets_config]]

## Utilisé par

- [[Projet/Code/apercu_prints|apercu_prints]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.entrees|controleurs.entrees]]
- [[Projet/Code/controleurs.web|controleurs.web]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### reglages

```python
def reglages(cfg)
```

Ligne : [src/homogeneise_sets.py:71](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L71)

```text
Réglages d'une config (sets_config.normalise). Construits à chaque homogénéisation et à chaque requête de
l'aperçu, jamais gardés dans le module : le lanceur et la relance enchaînent les entrées dans un seul processus
(un set passé en favori par l'entrée « sets » vaut pour la chaîne lancée ensuite), et l'aperçu sert des requêtes
en parallèle.
```

**Utilisée par** : [[Projet/Code/apercu_prints#card_prints|apercu_prints.card_prints]], [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]]

### is_foil_only

```python
def is_foil_only(card)
```

Ligne : [src/homogeneise_sets.py:103](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L103)

```text
Vrai si l'impression n'existe qu'en foil (finishes Scryfall sans « nonfoil »).
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#build_index|homogeneise_sets.build_index]]

### classement

```python
def classement(p, fam, rg)
```

Ligne : [src/homogeneise_sets.py:109](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L109)

```text
(rang, faveur, raison) d'une impression : rang du pool (0 retenue, 1 second choix, 2 set banni, 3 dernier
recours, 4 tout dernier recours, 5 jamais), faveur pour départager, raison du rang. Ajoute aux réglages
esthétiques les listes de sets (rg : Reglages) : un favori global accepte tout sauf « dernier » et « jamais »
(si la famille le veut), un set déconseillé passe en second choix (sauf s'il est favori de la famille), un set
banni après.
```

**Utilisée par** : [[Projet/Code/apercu_prints#classify|apercu_prints.classify]], [[Projet/Code/homogeneise_sets#build_index|homogeneise_sets.build_index]], [[Projet/Code/homogeneise_sets#current_print_ok|homogeneise_sets.current_print_ok]]

### motif_reason

```python
def motif_reason(rang, raison)
```

Ligne : [src/homogeneise_sets.py:154](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L154)

```text
Raison d'écarter une impression au motif de --illustration, ou None si elle est retenue (rang 0).
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#build_index|homogeneise_sets.build_index]]

### merge_fallback

```python
def merge_fallback(pools)
```

Ligne : [src/homogeneise_sets.py:163](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L163)

```text
Pool de repli : le second choix (pools[1]), puis les rangs suivants (set banni, dernier recours, tout dernier
recours) pour une carte sans aucune impression d'un rang meilleur. Rend [(noms du rang, gardés)] pour le
message de build_index ; complète pools[1].
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#build_index|homogeneise_sets.build_index]]

### build_index

```python
def build_index(oracle, alias, rg, motif=None, *, dire)
```

Ligne : [src/homogeneise_sets.py:179](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L179)

```text
Vue 'impressions' de l'index partagé (le bulk n'est parsé qu'une fois,
par scryfall_bulk.py, pour tous les scripts). Ici on applique seulement
NOS réglages (rg : Reglages ; sets bannis, set préféré, réglages esthétiques) : instantané.

Rend une Vue. Pour chaque carte : deux pools de {set_code: collector_number}.
  "primary"  : impressions retenues (rang 0 de classement) ;
  "fallback" : les autres, du meilleur rang au pire -> utilisé SEULEMENT si "primary" est vide pour cette
               carte (rang « jamais » : aucun pool).
motif : {(set, numéro)} de --illustration ; remplit motif_ok (impressions motif retenues par les
mêmes critères que primary) et motif_rejected (les autres, avec la raison).
oracle, alias : index partagé (controleurs/donnees.py, get_shared_index) ; dire(niveau, texte) : messages.
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#homogenise|homogeneise_sets.homogenise]]

### pick_forced_basic

```python
def pick_forced_basic(name, forced_basics)
```

Ligne : [src/homogeneise_sets.py:282](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L282)

```text
Numéro de collection de l'impression de basique du set imposé (forced_basics : Vue.forced_basics)
(la plus 'normale' : cohérente, sans full art, numéro le plus bas).
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#rewrite_basic|homogeneise_sets.rewrite_basic]]

### current_print_ok

```python
def current_print_ok(key, set_code, num, rg, oracle)
```

Ligne : [src/homogeneise_sets.py:297](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L297)

```text
Impression du deck déjà dans le set choisi : gardée si elle est retenue par les réglages de build_index
(une autre illustration du set, choisie exprès). Changée si elle ne l'est pas, si elle est inconnue, ou si une
impression précise est imposée (rg.forced_prints, page d'aperçu). oracle : index partagé.
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#rewrite_lines|homogeneise_sets.rewrite_lines]]

### lookup_prints

```python
def lookup_prints(index, card_name, aliases)
```

Ligne : [src/homogeneise_sets.py:313](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L313)

```text
Renvoie {set_code: collector_number} pour une carte de la decklist,
en gérant le format 'A / B' (slash simple) utilisé dans nos fichiers
alors que Scryfall utilise 'A // B' (double slash), et en vérifiant
d'abord la table RENAME_MAP pour les cartes renommées, puis les noms alternatifs (aliases : Vue.aliases).
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#restrict_to_motif|homogeneise_sets.restrict_to_motif]], [[Projet/Code/homogeneise_sets#illustration_report|homogeneise_sets.illustration_report]], [[Projet/Code/homogeneise_sets#find_prints|homogeneise_sets.find_prints]]

### oracle_key

```python
def oracle_key(card_name, aliases)
```

Ligne : [src/homogeneise_sets.py:340](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L340)

```text
Clé des tables par carte (forced_prints, land_names...) : nom Scryfall en minuscules,
après RENAME_MAP et les noms alternatifs (aliases : Vue.aliases ; Barrow-Downs -> bojuka bog).
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#choose_coverage|homogeneise_sets.choose_coverage]], [[Projet/Code/homogeneise_sets#restrict_to_motif|homogeneise_sets.restrict_to_motif]], [[Projet/Code/homogeneise_sets#rewrite_lines|homogeneise_sets.rewrite_lines]]

### resolve_alias

```python
def resolve_alias(card_name, aliases)
```

Ligne : [src/homogeneise_sets.py:347](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L347)

```text
Renvoie le nom Oracle actuel si card_name est un alias connu (aliases : Vue.aliases), sinon None.
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#find_prints|homogeneise_sets.find_prints]]

### suggest_similar_names

```python
def suggest_similar_names(index_keys, card_name, n=3, cutoff=0.72)
```

Ligne : [src/homogeneise_sets.py:356](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L356)

```text
Suggère des noms proches dans l'index quand une carte est introuvable
(utile quand une carte a été renommée par Wizards/Scryfall : errata,
changement de nom pour sensibilité, cartes Un-set, etc.).
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#find_prints|homogeneise_sets.find_prints]]

### merge_duplicate_lines

```python
def merge_duplicate_lines(lines)
```

Ligne : [src/homogeneise_sets.py:374](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L374)

```text
Fusionne les lignes du deck principal qui désignent la même impression (même texte après
la quantité, set compris) : quantités additionnées, à la place de la première. Les lignes
sans set (cartes personnalisées, introuvables), non parsées et celles du sideboard ou du
maybeboard ne sont jamais fusionnées.
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#homogenise|homogeneise_sets.homogenise]]

### pop_commander

```python
def pop_commander(lines, name)
```

Ligne : [src/homogeneise_sets.py:398](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L398)

```text
(ligne du commandant, autres lignes) : le commandant est homogénéisé avec le deck mais ne va pas
dans decklist/ (destinée au bulk edit de Moxfield). Première ligne du deck principal à son nom.
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#pop_commanders|homogeneise_sets.pop_commanders]]

### parse_lines

```python
def parse_lines(text)
```

Ligne : [src/homogeneise_sets.py:411](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L411)

```text
Lignes d'une decklist (texte déjà lu par le contrôleur).
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#homogenise|homogeneise_sets.homogenise]]

### reuse_sets

```python
def reuse_sets(card_sets, assigned)
```

Ligne : [src/homogeneise_sets.py:434](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L434)

```text
Cartes pas encore placées qui existent dans un set déjà utilisé (impressions imposées,
favoris) : placées dans le plus utilisé de ces sets, pour ne pas ajouter un set de plus.
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#choose_coverage|homogeneise_sets.choose_coverage]]

### greedy_set_cover

```python
def greedy_set_cover(card_sets, faveur=lambda _name, _set_code: 0)
```

Ligne : [src/homogeneise_sets.py:447](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L447)

```text
Set-cover glouton : le set qui couvre le plus de cartes restantes d'abord ; à égalité, celui des impressions
les plus favorisées (faveur(nom, set), réglages esthétiques), puis le code de set (choix stable).
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#choose_coverage|homogeneise_sets.choose_coverage]]

### choose_coverage

```python
def choose_coverage(card_allowed, card_banned, rg, vue, *, dire)
```

Ligne : [src/homogeneise_sets.py:476](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L476)

```text
Choix du set de chaque carte : sets préférés, sets déjà utilisés, set-cover glouton, puis repli sur
les sets bannis. rg : Reglages ; vue : build_index ; dire(niveau, texte) : messages (muet pour le 2e calcul
de --illustration, sans le motif).
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#homogenise|homogeneise_sets.homogenise]]

### restrict_to_motif

```python
def restrict_to_motif(card_allowed, rg, vue)
```

Ligne : [src/homogeneise_sets.py:551](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L551)

```text
(candidates, cartes restreintes) : une carte qui a des impressions motif retenues (vue.motif_ok) ne garde
qu'elles ; une carte à impression forcée (rg.forced_prints) garde toutes les siennes.
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#homogenise|homogeneise_sets.homogenise]]

### illustration_report

```python
def illustration_report(word, date, restricted, with_m, without_m, allowed_motif, allowed_full, card_banned, vue)
```

Ligne : [src/homogeneise_sets.py:563](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L563)

```text
Lignes du rapport d'arbitrage de --illustration. with_m / without_m : résultats de choose_coverage
avec et sans le motif ; vue : build_index (motif_ok, motif_rejected).
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#homogenise|homogeneise_sets.homogenise]]

### report_data

```python
def report_data(stem, entries, counts, res, covered, cards, preferred)
```

Ligne : [src/homogeneise_sets.py:618](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L618)

```text
Rapport d'homogénéisation en données (sérialisable en JSON) : vues/texte.py en tire sets_choisis.txt et
rapport.txt, le vault le lit dans rapports/<entrée>.homogeneisation.json. Sets en minuscules, comme Scryfall ;
entries : une entrée par ligne du deck (« etat » : change, optimal, introuvable...), valeurs telles qu'affichées ;
counts : décomptes de rewrite_lines ; res : choose_coverage ; preferred : Reglages.preferred.
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#homogenise|homogeneise_sets.homogenise]]

### parser

```python
def parser()
```

Ligne : [src/homogeneise_sets.py:641](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L641)

```text
Options de l'homogénéisation (lues par controleurs/deck.py).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]], [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module), [[Projet/Code/controleurs.web|controleurs.web]] (niveau du module)

### texte_config

```python
def texte_config(rg)
```

Ligne : [src/homogeneise_sets.py:671](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L671)

```text
Réglages des sets (rg : Reglages) affichés en tête de l'homogénéisation (par controleurs/deck.py).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]]

### find_prints

```python
def find_prints(to_query, vue, fuzzy, *, dire)
```

Ligne : [src/homogeneise_sets.py:682](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L682)

```text
(card_allowed, card_banned) : impressions retenues et de repli de chaque carte à traiter, avec les messages
des cartes trouvées par un alias et des introuvables (fuzzy(nom) : nom Scryfall le plus proche, ou None).
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#homogenise|homogeneise_sets.homogenise]]

### rewrite_basic

```python
def rewrite_basic(entry, rg, vue)
```

Ligne : [src/homogeneise_sets.py:725](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L725)

```text
(ligne, entrée du rapport) d'un terrain de base : l'impression du set imposé, ou la ligne telle quelle s'il
n'en a pas.
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#rewrite_lines|homogeneise_sets.rewrite_lines]]

### rewrite_lines

```python
def rewrite_lines(deck, custom_names, res, card_allowed, card_banned, rg, vue)
```

Ligne : [src/homogeneise_sets.py:744](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L744)

```text
(lignes de la decklist finale, entrées du rapport, décomptes) : chaque ligne du deck récrite dans le set
choisi (res : choose_coverage). Décomptes : changes, inchangees, introuvables, basiques_changes,
basiques_absents.
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#homogenise|homogeneise_sets.homogenise]]

### pop_commanders

```python
def pop_commanders(lines, commandant)
```

Ligne : [src/homogeneise_sets.py:836](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L836)

```text
(lignes sans les commandants, [(nom, set, numéro)]) : commandant « A ; B » pour deux partenaires. Leur
impression sert à la liste Tabletop Simulator du vault.
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#homogenise|homogeneise_sets.homogenise]]

### homogenise

```python
def homogenise(a, text, stem, oracle, alias, rg, motif=(None, None), fuzzy=lambda _name: None, *, dire)
```

Ligne : [src/homogeneise_sets.py:848](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L848)

```text
Homogénéise une liste (text : contenu déjà lu, stem : nom du deck pour le rapport ; a : parser()). Rend un
dict : lignes (decklist finale, commandants retirés), commandants ([(nom, set, numéro)], 0 à 2), rapport (données,
mis en forme par vues/texte.py dans le contrôleur), rapport_json, illustration (lignes ou None), et les décomptes du message de fin
(bilan_final). Rien n'est écrit : controleurs/deck.py écrit rapports/, decklist/ et config/commandants.json.
rg : Reglages de la config des sets. oracle, alias : index partagé ; motif :
(date, {(set, numéro)}) de --illustration (donnees.art_search) ; fuzzy(nom) : nom Scryfall le plus proche
d'une carte introuvable, ou None (donnees.scryfall_fuzzy_name) ; dire(niveau, texte) : messages de progression.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]]

### bilan_final

```python
def bilan_final(res, rg)
```

Ligne : [src/homogeneise_sets.py:924](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L924)

```text
Message de fin, en [(niveau, texte)] (décomptes, basiques ; rg : Reglages) ; controleurs/deck.py l'affiche,
puis les liens des fichiers écrits.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]]

## Classes

### Reglages

```python
class Reglages(NamedTuple)
```

Ligne : [src/homogeneise_sets.py:55](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L55)

```text
Réglages de l'utilisateur (config/sets_config.json), construits par reglages(cfg).
```

**Utilisée par** : [[Projet/Code/apercu_prints#classify|apercu_prints.classify]], [[Projet/Code/homogeneise_sets#reglages|homogeneise_sets.reglages]]

### Vue

```python
class Vue(NamedTuple)
```

Ligne : [src/homogeneise_sets.py:129](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L129)

```text
Ce que build_index tire de l'index partagé pour une homogénéisation, selon les réglages.
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#build_index|homogeneise_sets.build_index]]

## Tests

- `tests/test_apercu.py`
- `tests/test_esthetique.py`
- `tests/test_esthetique_reference.py`
- `tests/test_fusion_lignes.py`
- `tests/test_illustration.py`
- `tests/test_impressions.py`
- `tests/test_lecture_decklist.py`

## Cartes particulières

### Bojuka Bog

[[Cartes/Bojuka Bog|Bojuka Bog]]

- ligne 96 : noms alternatifs LTC (Fangorn Forest, Barrow-Downs, The Dead Marshes)

### Owlbear

[[Cartes/Owlbear|Owlbear]]

- ligne 799 : lisible ( : AFR 331 showcase de l'export Moxfield gardée au lieu d'AFR 198)

### Urborg, Tomb of Yawgmoth

[[Cartes/Urborg, Tomb of Yawgmoth|Urborg, Tomb of Yawgmoth]]

- ligne 96 : noms alternatifs LTC (Fangorn Forest, Barrow-Downs, The Dead Marshes)

### Yavimaya, Cradle of Growth

[[Cartes/Yavimaya, Cradle of Growth|Yavimaya, Cradle of Growth]]

- ligne 96 : noms alternatifs LTC (Fangorn Forest, Barrow-Downs, The Dead Marshes)

## Fonctions internes

### _strip_markers

```python
def _strip_markers(raw)
```

Ligne : [src/homogeneise_sets.py:369](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/homogeneise_sets.py#L369)

```text
Retire les marqueurs Moxfield de fin de ligne (*F* foil, *E* etched...).
```

**Utilisée par** : [[Projet/Code/homogeneise_sets#rewrite_lines|homogeneise_sets.rewrite_lines]]
