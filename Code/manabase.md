---
tags: [code, module]
fichier: "src/manabase.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# manabase

`src/manabase.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
manabase.py — optimise la mana base d'un deck Commander, et rien d'autre.

Données Scryfall (scryfall_bulk.py, téléchargées dans scryfall_data/) -> analyse + optimisation
-> rapports/<deck>.manabase.txt et rapports/<deck>.manabase_proposee.txt. Équilibrage,
homogénéisation des impressions et vault : entrée chaine (controleurs/deck.py), qui enchaîne
toutes les étapes.

Utilisation :
    lanceur.py manabase deck.txt
    lanceur.py manabase deck.txt --commander "Atraxa, Praetors' Voice" --gate --style landfall

Familles de terrains qui ne marchent qu'avec leurs semblables (cumulables) :
    --gate  --cave  --lair  --desert  --planet  --town
  Sans option, ces terrains ne sont jamais proposés. Avec l'option (ou si le
  deck les favorise déjà : cartes qui les citent / terrains déjà présents),
  l'algo en MAXIMISE le nombre (bonus d'optimisation), y compris les terrains
  mono-couleur de la famille, et lève les restrictions qui les bloquaient.

Synergies détectées automatiquement dans le texte du deck (désactivables avec
--no-auto, forçables avec --style, anciennes options --landfall, --perte-vie, --gain-vie encore lues) :
    --style landfall   beaucoup de landfall            -> fetchlands, karoos favorisés
    --style lifeloss   déclencheurs « perd des PV »    -> terrains qui font perdre des PV
                  (shocks, pain, fetchs...) favorisés. Sans cette synergie, ces terrains restent
                  autorisés (même à 3+ couleurs) mais subissent un malus (sauf les shocks :
                  perte de PV optionnelle)
    --style lifegain   déclencheurs « gagne des PV »   -> terrains qui font gagner des PV

Autres options :
    --commander NOM   fixe l'identité couleur (sinon : union des cartes du deck)
    --taille N        taille cible du deck sans le commandant (défaut 99, ou la taille
                      du fichier à partir de 150 cartes). Tout est proportionnel à
                      cette taille : terrains conseillés, sources par couleur, seuils ; des
                      terrains sont ajoutés s'il manque des cartes, au plus jusqu'à
                      « conseillés + 3 » (plafond levé avec la synergie landfall)
    --tribal TYPE     autorise les terrains liés à un type de créature (répétable)
    --no-tribal       force la NON-tribalisation : aucun terrain lié à un type de
                      créature n'est gardé ni proposé (prime sur --tribal)
    --mot-cle "M1>M2" types / mots-clés non tribaux (instant, sorcery, prepared...) : les
                      terrains dont le texte en cite un sont autorisés (même mono-couleur,
                      même à mana restreint) et favorisés, le premier mot plus que les
                      suivants (répétable)
    --allow-game-changers    autorise les Game Changers
    --libre           ne verrouille aucun terrain sauf les basiques, Temple of the False God
                      et Reliquary Tower : tous les autres peuvent être remplacés
    --sans-basiques   aucun terrain de base ; exclut aussi les terrains qui cherchent des
                      basiques (Evolving Wilds...) ; favorise duals/triomes/shocks cherchables
                      par type. Automatique si le ramp du deck cherche par type
    --avec-basiques   empêche ce mode sans basiques automatique
    --sans-degats     exclut les terrains qui infligent des dégâts ou font perdre de la vie
                      (painlands, Horizon lands, Ancient Tomb, City of Brass...) ; les
                      shocklands ne sont pas touchés
    --bilands-engages [PRIX]  exclut (et retire du deck) les bi-lands qui entrent non engagés
                      et coûtent au moins PRIX $ (défaut 10) ; remplacés par des versions
                      engagées ou moins chères
    --biland NOM...   impose ces terrains : toujours dans le deck, même avec --bilands-engages
    --sans-dependance-types  exclut les terrains dépendant des types de base
    --sims N          parties simulées (défaut 5000, 0 = aucune)
    --iterations N    itérations du recuit simulé par essai (défaut 10000)
    --restarts N      essais indépendants, en parallèle sur les processeurs (défaut 8)
    --seed N          graine aléatoire
    --bonus-multi X   bonus par couleur supplémentaire d'un terrain (défaut 0.100)
    --refresh         retélécharge le bulk Scryfall
    --interactif      écran des terrains : retraits / ajouts à cocher (ajouté par le lanceur) ;
                      sans lui, les changements proposés sont appliqués d'office
    --nom FICHIER     nom du deck quand l'entrée est une liste intermédiaire (chaîne,
                      relance après équilibrage)

Fichiers (à la racine du projet, le parent de src/) : les rapports et la liste proposée
vont dans rapports/ ; les données Scryfall dans scryfall_data/.
Terrains bannis pour tous les decks : liste « terrains_bannis » (noms) de
config/choix_cartes.json ; jamais proposés, retirés du deck s'ils y sont.

Bibliothèque standard uniquement. Les tableaux Karsten et la formule du nombre de
terrains sont des repères approchés pour du Commander à 99 cartes.
```

## Utilise

- [[Projet/Code/erreurs|erreurs]]
- [[Projet/Code/manabase_optim|manabase_optim]]
- [[Projet/Code/ordre|ordre]]
- [[Projet/Code/regles_speciales|regles_speciales]]
- [[Projet/Code/scryfall_bulk|scryfall_bulk]]
- [[Projet/Code/styles|styles]]
- [[Projet/Code/synergie|synergie]]

## Utilisé par

- [[Projet/Code/atelier|atelier]]
- [[Projet/Code/controleurs.atelier|controleurs.atelier]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.ecrans|controleurs.ecrans]]
- [[Projet/Code/controleurs.entrees|controleurs.entrees]]
- [[Projet/Code/controleurs.web|controleurs.web]]
- [[Projet/Code/equilibrage|equilibrage]]
- [[Projet/Code/fiche|fiche]]
- [[Projet/Code/generation|generation]]
- [[Projet/Code/journal_choix|journal_choix]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### leaves_board_for_nothing

```python
def leaves_board_for_nothing(c: Carte, text: str) -> bool
```

Ligne : [src/manabase.py:176](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L176)

```text
Terrain qui QUITTE le champ de bataille de force (rebond sur soi-même à l'entretien,
sacrifice automatique, compteurs d'épuisement / vanishing / cumulative upkeep) sans rien
créer ni aller chercher de terrain. Ne sont PAS concernés : les fetchs (search your
library), les créateurs de jetons, les taxes d'arrivée (« sacrifice it unless you pay /
return / tap ») et les sacrifices OPTIONNELS en coût d'une capacité (Horizon Canopy...).
```

**Utilisée par** : [[Projet/Code/manabase#land_exclusion|manabase.land_exclusion]]

### options_hash

```python
def options_hash(options: object) -> str
```

Ligne : [src/manabase.py:270](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L270)

```text
Empreinte des options d'un lancement : mêmes options (dans n'importe quel ordre) = même empreinte.
```

**Utilisée par** : [[Projet/Code/equilibrage#report_json|equilibrage.report_json]], [[Projet/Code/journal_choix#Journal.choix|journal_choix.Journal.choix]], [[Projet/Code/manabase#run|manabase.run]]

### parse_lines

```python
def parse_lines(text: str) -> list[Entree]
```

Ligne : [src/manabase.py:282](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L282)

```text
Entrées d'une decklist (texte déjà lu par le contrôleur).
```

**Utilisée par** : [[Projet/Code/atelier#AjoutSession._maj|atelier.AjoutSession._maj]], [[Projet/Code/atelier#AjoutSession.compte|atelier.AjoutSession.compte]], [[Projet/Code/controleurs.atelier#resume|controleurs.atelier.resume]], [[Projet/Code/controleurs.deck#read_entries|controleurs.deck.read_entries]], [[Projet/Code/equilibrage#EquilibrageSession._analyse|equilibrage.EquilibrageSession._analyse]], [[Projet/Code/equilibrage#EquilibrageSession.curve|equilibrage.EquilibrageSession.curve]], [[Projet/Code/generation#complement|generation.complement]], [[Projet/Code/manabase#LandSession.deck_lands|manabase.LandSession.deck_lands]], [[Projet/Code/manabase#LandSession.curve|manabase.LandSession.curve]], [[Projet/Code/manabase#LandSession.submit|manabase.LandSession.submit]]

### can_command

```python
def can_command(c: Carte) -> bool
```

Ligne : [src/manabase.py:303](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L303)

```text
Carte qui peut être commandant : créature légendaire, ou texte « can be your commander ».
```

**Utilisée par** : [[Projet/Code/fiche#valider|fiche.valider]], [[Projet/Code/manabase#commander_in_list|manabase.commander_in_list]]

### find_commanders

```python
def find_commanders(cards: Index, alias: Alias, text: str) -> list[Carte]
```

Ligne : [src/manabase.py:308](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L308)

```text
--commander « A », ou « A ; B » pour des partenaires (décision de l'utilisateur) -> [cartes]. EntreeInvalideError si
un nom est introuvable, s'il y en a plus de deux, ou si le couple n'est pas permis (pas de repli sur un seul).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#commanders|controleurs.deck.commanders]], [[Projet/Code/manabase#deck_identity|manabase.deck_identity]]

### commander_in_list

```python
def commander_in_list(entries: Sequence[Entree], cards: Index, alias: Alias) -> str | None
```

Ligne : [src/manabase.py:326](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L326)

```text
--commander écrit dans la liste (« A » ou « A ; B »), ou None : dernier bloc (après une ligne vide) d'une
carte qui peut être commandant, ou de deux partenaires permis, à un exemplaire chacune. Place des commandants
dans les exports, même après SIDEBOARD: (ils y sont alors hors du deck). Une liste d'un seul bloc n'en a pas.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#commander_from_list|controleurs.deck.commander_from_list]]

### set_qty

```python
def set_qty(raw: str, qty: int) -> str
```

Ligne : [src/manabase.py:345](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L345)

```text
Remplace la quantité en tête de ligne, en gardant le format « 2x » s'il y est.
```

**Utilisée par** : [[Projet/Code/atelier#changer_quantite|atelier.changer_quantite]], [[Projet/Code/manabase#build_proposed_lines|manabase.build_proposed_lines]]

### build_proposed_lines

```python
def build_proposed_lines(
    entries: Iterable[Entree],
    resolve: Callable[[str], str | None],
    to_cut: Mapping[str, int],
    add_total: Mapping[str, int],
) -> list[str]
```

Ligne : [src/manabase.py:350](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L350)

```text
Lignes de la liste proposée : retraits appliqués, ajouts fusionnés.

entries : sortie de parse_lines ; resolve(nom) -> nom Scryfall en minuscules (ou None) ;
to_cut : {nom Scryfall minuscule: exemplaires à retirer} ; add_total : {nom Scryfall: nombre}.
Une carte ajoutée déjà présente dans le deck principal voit la quantité de sa première
ligne augmenter (set et numéro conservés) ; sinon elle va sur une nouvelle ligne avant le
sideboard, jamais dedans.
```

**Utilisée par** : [[Projet/Code/equilibrage#EquilibrageSession._apply|equilibrage.EquilibrageSession._apply]], [[Projet/Code/manabase#run|manabase.run]]

### find_card

```python
def find_card(cards: Index, alias: Alias, name: str) -> Carte | None
```

Ligne : [src/manabase.py:397](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L397)

```text
Carte de l'index pour un nom de decklist (minuscules, alias, face avant d'une carte double) ; None si absente.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#deck_count|controleurs.deck.deck_count]], [[Projet/Code/equilibrage#read_deck|equilibrage.read_deck]], [[Projet/Code/equilibrage#deck_choices|equilibrage.deck_choices]], [[Projet/Code/equilibrage#EquilibrageSession._resolve|equilibrage.EquilibrageSession._resolve]], [[Projet/Code/equilibrage#EquilibrageSession._info|equilibrage.EquilibrageSession._info]], [[Projet/Code/equilibrage#EquilibrageSession._deck_rows|equilibrage.EquilibrageSession._deck_rows]], [[Projet/Code/equilibrage#EquilibrageSession.curve|equilibrage.EquilibrageSession.curve]], [[Projet/Code/generation#complement|generation.complement]], [[Projet/Code/manabase#find_commanders|manabase.find_commanders]], [[Projet/Code/manabase#commander_in_list|manabase.commander_in_list]], [[Projet/Code/manabase#list_needs|manabase.list_needs]], [[Projet/Code/manabase#resolve_deck|manabase.resolve_deck]], [[Projet/Code/manabase#run|manabase.run]], [[Projet/Code/manabase#LandSession.deck_lands|manabase.LandSession.deck_lands]], [[Projet/Code/manabase#LandSession.curve|manabase.LandSession.curve]]

### is_land

```python
def is_land(c: Carte) -> bool
```

Ligne : [src/manabase.py:413](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L413)

```text
Vrai si le type de la carte contient Land.
```

**Utilisée par** : [[Projet/Code/atelier#resume|atelier.resume]], [[Projet/Code/equilibrage#is_land_card|equilibrage.is_land_card]], [[Projet/Code/equilibrage#EquilibrageSession.curve|equilibrage.EquilibrageSession.curve]], [[Projet/Code/manabase#is_mana_rock|manabase.is_mana_rock]], [[Projet/Code/manabase#medallion_color|manabase.medallion_color]], [[Projet/Code/manabase#is_cheap_ramp_or_draw|manabase.is_cheap_ramp_or_draw]], [[Projet/Code/manabase#fetch_spec|manabase.fetch_spec]], [[Projet/Code/manabase#list_needs|manabase.list_needs]], [[Projet/Code/manabase#count_refs|manabase.count_refs]], [[Projet/Code/manabase#propose_utilities|manabase.propose_utilities]], [[Projet/Code/manabase#candidate_lands|manabase.candidate_lands]], [[Projet/Code/manabase#utility_lands|manabase.utility_lands]], [[Projet/Code/manabase#deck_identity|manabase.deck_identity]], [[Projet/Code/manabase#classify_deck|manabase.classify_deck]], [[Projet/Code/manabase#LandSession.deck_lands|manabase.LandSession.deck_lands]], [[Projet/Code/manabase#LandSession.curve|manabase.LandSession.curve]]

### is_basic

```python
def is_basic(c: Carte) -> bool
```

Ligne : [src/manabase.py:418](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L418)

```text
Vrai pour un terrain de base, enneigé compris.
```

**Utilisée par** : [[Projet/Code/atelier#AjoutSession.changer|atelier.AjoutSession.changer]], [[Projet/Code/manabase#fetch_spec|manabase.fetch_spec]], [[Projet/Code/manabase#land_colors|manabase.land_colors]], [[Projet/Code/manabase#build_library|manabase.build_library]], [[Projet/Code/manabase#copies_commander_effect|manabase.copies_commander_effect]], [[Projet/Code/manabase#is_strong_untapped_bi|manabase.is_strong_untapped_bi]], [[Projet/Code/manabase#basic_fetch_limits|manabase.basic_fetch_limits]], [[Projet/Code/manabase#land_bonus|manabase.land_bonus]], [[Projet/Code/manabase#describe|manabase.describe]], [[Projet/Code/manabase#candidate_lands|manabase.candidate_lands]], [[Projet/Code/manabase#utility_lands|manabase.utility_lands]], [[Projet/Code/manabase#set_land_modes|manabase.set_land_modes]], [[Projet/Code/manabase#analysis_report|manabase.analysis_report]], [[Projet/Code/manabase#available_basic_types|manabase.available_basic_types]], [[Projet/Code/manabase#split_lands|manabase.split_lands]], [[Projet/Code/manabase#final_basics|manabase.final_basics]], [[Projet/Code/manabase#run|manabase.run]]

### basic_color

```python
def basic_color(c: Carte) -> str | None
```

Ligne : [src/manabase.py:423](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L423)

```text
Couleur produite par un terrain de base (W, U, B, R, G), None pour Wastes ou un autre terrain.
```

**Utilisée par** : [[Projet/Code/manabase#land_colors|manabase.land_colors]], [[Projet/Code/manabase#split_lands|manabase.split_lands]], [[Projet/Code/manabase#final_basics|manabase.final_basics]], [[Projet/Code/manabase#run|manabase.run]]

### is_snow

```python
def is_snow(c: Carte) -> bool
```

Ligne : [src/manabase.py:428](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L428)

```text
Vrai pour une carte de type Snow.
```

**Utilisée par** : [[Projet/Code/manabase#split_lands|manabase.split_lands]], [[Projet/Code/manabase#run|manabase.run]]

### pips

```python
def pips(cost: str | None) -> dict[str, float]
```

Ligne : [src/manabase.py:433](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L433)

```text
{couleur : symboles} d'un coût de mana ; un symbole hybride compte pour une fraction dans chacune de ses couleurs.
```

**Utilisée par** : [[Projet/Code/manabase#color_verdict|manabase.color_verdict]], [[Projet/Code/manabase#mana_needs|manabase.mana_needs]], [[Projet/Code/manabase#propose_utilities|manabase.propose_utilities]]

### hard_pips

```python
def hard_pips(cost: str | None, identity: Collection[str]) -> list[str]
```

Ligne : [src/manabase.py:447](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L447)

```text
Symboles monocolores du coût dans l'identité (les hybrides, plus faciles à payer, n'y sont pas).
```

**Utilisée par** : [[Projet/Code/manabase#spell_groups|manabase.spell_groups]], [[Projet/Code/manabase#simulated_commander|manabase.simulated_commander]], [[Projet/Code/manabase#run|manabase.run]]

### deck_scale

```python
def deck_scale(size: int) -> DeckScale
```

Ligne : [src/manabase.py:467](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L467)

```text
Repères (sources, terrains de base mini, plafonds, seuils de détection) pour une taille visée du deck
(sans le commandant) ; deck_scale(99) : les valeurs d'origine.
```

**Utilisée par** : [[Projet/Code/manabase#list_needs|manabase.list_needs]], [[Projet/Code/manabase#run|manabase.run]]

### karsten_need

```python
def karsten_need(p: float, cmc: float, factor: float) -> int
```

Ligne : [src/manabase.py:480](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L480)

```text
Sources de Karsten pour p symboles à ce MV, à l'échelle du deck (factor : DeckScale.factor).
```

**Utilisée par** : [[Projet/Code/manabase#mana_needs|manabase.mana_needs]]

### tapped_status

```python
def tapped_status(c: Carte) -> str
```

Ligne : [src/manabase.py:487](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L487)

```text
« tapped », « conditional » (engagé sauf si...) ou « untapped » d'après le texte de la carte.
```

**Utilisée par** : [[Projet/Code/manabase#land_status|manabase.land_status]]

### make_basic_card

```python
def make_basic_card(col: str) -> Carte
```

Ligne : [src/manabase.py:499](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L499)

```text
Carte de l'index pour le terrain de base de la couleur col (ajout de basiques aux propositions).
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### is_vanilla_colorless

```python
def is_vanilla_colorless(c: Carte) -> bool
```

Ligne : [src/manabase.py:516](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L516)

```text
Vrai pour une carte dont tout le texte est « {T}: Add {C} ».
```

**Utilisée par** : [[Projet/Code/manabase#split_lands|manabase.split_lands]]

### is_mana_rock

```python
def is_mana_rock(c: Carte) -> bool
```

Ligne : [src/manabase.py:521](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L521)

```text
Vrai pour un caillou : artefact ou créature à 4 ou moins qui s'engage pour produire du mana.
```

**Utilisée par** : [[Projet/Code/manabase#is_cheap_ramp_or_draw|manabase.is_cheap_ramp_or_draw]], [[Projet/Code/manabase#propose_utilities|manabase.propose_utilities]], [[Projet/Code/manabase#classify_deck|manabase.classify_deck]]

### is_leyline_guildpact

```python
def is_leyline_guildpact(c: Carte) -> bool
```

Ligne : [src/manabase.py:538](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L538)

```text
Vrai pour Leyline of the Guildpact (tous les terrains non basiques de toutes les couleurs).
```

**Utilisée par** : [[Projet/Code/manabase#utility_label|manabase.utility_label]], [[Projet/Code/manabase#propose_utilities|manabase.propose_utilities]], [[Projet/Code/manabase#classify_deck|manabase.classify_deck]], [[Projet/Code/manabase#analysis_report|manabase.analysis_report]], [[Projet/Code/manabase#run|manabase.run]]

### medallion_color

```python
def medallion_color(c: Carte) -> str | None
```

Ligne : [src/manabase.py:543](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L543)

```text
Couleur d'un médaillon (réducteur de coût de sorts d'une couleur), sinon None.
```

**Utilisée par** : [[Projet/Code/manabase#is_cheap_ramp_or_draw|manabase.is_cheap_ramp_or_draw]], [[Projet/Code/manabase#utility_label|manabase.utility_label]], [[Projet/Code/manabase#propose_utilities|manabase.propose_utilities]], [[Projet/Code/manabase#classify_deck|manabase.classify_deck]]

### is_cheap_ramp_or_draw

```python
def is_cheap_ramp_or_draw(c: Carte) -> bool
```

Ligne : [src/manabase.py:551](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L551)

```text
Vrai pour un sort à 3 ou moins qui accélère (caillou, médaillon, terrain cherché ou posé) ou pioche.
```

**Utilisée par** : [[Projet/Code/manabase#mana_needs|manabase.mana_needs]]

### fetch_spec

```python
def fetch_spec(c: Carte) -> dict[str, Any] | None
```

Ligne : [src/manabase.py:568](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L568)

```text
Terrain qui se sacrifie pour chercher un terrain : renvoie
{"colors", "typed", "types", "basic", "tapped", "slow"} ou None ("basic" : ne cherche que des basiques ; "types" :
types de base cités, la cible doit en avoir un si "typed"). Les couleurs = types de base cités
(ou toute l'identité pour « basic land card » / « land card »).
```

**Utilisée par** : [[Projet/Code/equilibrage#categories|equilibrage.categories]], [[Projet/Code/manabase#land_colors|manabase.land_colors]], [[Projet/Code/manabase#land_status|manabase.land_status]], [[Projet/Code/manabase#source_mult|manabase.source_mult]], [[Projet/Code/manabase#is_fixing|manabase.is_fixing]], [[Projet/Code/manabase#build_library|manabase.build_library]], [[Projet/Code/manabase#searches_basic_only|manabase.searches_basic_only]], [[Projet/Code/manabase#basic_fetch_limits|manabase.basic_fetch_limits]], [[Projet/Code/manabase#typed_fetch_limits|manabase.typed_fetch_limits]], [[Projet/Code/manabase#land_bonus|manabase.land_bonus]], [[Projet/Code/manabase#land_tags|manabase.land_tags]], [[Projet/Code/manabase#candidate_lands|manabase.candidate_lands]], [[Projet/Code/manabase#fixed_sources|manabase.fixed_sources]], [[Projet/Code/manabase#swaps_report|manabase.swaps_report]], [[Projet/Code/manabase#run|manabase.run]]

### produced_colors

```python
def produced_colors(c: Carte, identity: AbstractSet[str]) -> set[str]
```

Ligne : [src/manabase.py:604](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L604)

```text
Couleurs utiles que la carte produit. « any color in your commander's color identity » (Command Tower,
Arcane Signet...) : celles du commandant seulement, même si le deck sert d'autres couleurs (Rulebreaker).
```

**Utilisée par** : [[Projet/Code/manabase#land_colors|manabase.land_colors]], [[Projet/Code/manabase#count_sources|manabase.count_sources]], [[Projet/Code/manabase#build_library|manabase.build_library]], [[Projet/Code/manabase#utility_label|manabase.utility_label]], [[Projet/Code/manabase#propose_utilities|manabase.propose_utilities]], [[Projet/Code/manabase#fixed_sources|manabase.fixed_sources]], [[Projet/Code/manabase#simulated_commander|manabase.simulated_commander]], [[Projet/Code/manabase#run|manabase.run]]

### land_colors

```python
def land_colors(c: Carte, identity: AbstractSet[str]) -> set[str]
```

Ligne : [src/manabase.py:613](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L613)

```text
Couleurs de l'identité qu'un terrain apporte, couleurs atteintes par une fetch comprises.
```

**Utilisée par** : [[Projet/Code/manabase#off_identity_mana|manabase.off_identity_mana]], [[Projet/Code/manabase#count_sources|manabase.count_sources]], [[Projet/Code/manabase#build_library|manabase.build_library]], [[Projet/Code/manabase#copies_commander_effect|manabase.copies_commander_effect]], [[Projet/Code/manabase#colorless_in_5c|manabase.colorless_in_5c]], [[Projet/Code/manabase#land_bonus|manabase.land_bonus]], [[Projet/Code/manabase#describe|manabase.describe]], [[Projet/Code/manabase#candidate_lands|manabase.candidate_lands]], [[Projet/Code/manabase#utility_lands|manabase.utility_lands]], [[Projet/Code/manabase#set_typed_reach|manabase.set_typed_reach]], [[Projet/Code/manabase#split_lands|manabase.split_lands]], [[Projet/Code/manabase#fixed_sources|manabase.fixed_sources]], [[Projet/Code/manabase#swaps_report|manabase.swaps_report]], [[Projet/Code/manabase#run|manabase.run]]

### land_status

```python
def land_status(c: Carte) -> str
```

Ligne : [src/manabase.py:628](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L628)

```text
Statut d'entrée d'un terrain (« tapped », « conditional », « untapped ») ; une fetch n'est jamais untapped.
```

**Utilisée par** : [[Projet/Code/manabase#build_library|manabase.build_library]], [[Projet/Code/manabase#is_strong_untapped_bi|manabase.is_strong_untapped_bi]], [[Projet/Code/manabase#describe|manabase.describe]], [[Projet/Code/manabase#fixed_sources|manabase.fixed_sources]], [[Projet/Code/manabase#run|manabase.run]]

### source_mult

```python
def source_mult(c: Carte) -> float
```

Ligne : [src/manabase.py:649](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L649)

```text
Facteur de fiabilité des sources d'un terrain (1.0 sauf fetchlands).
```

**Utilisée par** : [[Projet/Code/manabase#fixed_sources|manabase.fixed_sources]], [[Projet/Code/manabase#run|manabase.run]]

### is_bounce

```python
def is_bounce(c: Carte) -> bool
```

Ligne : [src/manabase.py:658](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L658)

```text
Vrai pour un terrain rebond (renvoie un terrain que l'on contrôle dans la main).
```

**Utilisée par** : [[Projet/Code/manabase#land_bonus|manabase.land_bonus]], [[Projet/Code/manabase#land_tags|manabase.land_tags]]

### loses_life

```python
def loses_life(c: Carte) -> bool
```

Ligne : [src/manabase.py:667](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L667)

```text
Vrai si la carte fait perdre des PV à son contrôleur (blessures, paiement de PV).
```

**Utilisée par** : [[Projet/Code/manabase#land_bonus|manabase.land_bonus]], [[Projet/Code/manabase#land_tags|manabase.land_tags]], [[Projet/Code/manabase#swaps_report|manabase.swaps_report]]

### gains_life

```python
def gains_life(c: Carte) -> bool
```

Ligne : [src/manabase.py:676](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L676)

```text
Vrai si la carte fait gagner des PV.
```

**Utilisée par** : [[Projet/Code/manabase#land_bonus|manabase.land_bonus]], [[Projet/Code/manabase#land_tags|manabase.land_tags]]

### family_of

```python
def family_of(c: Carte) -> str | None
```

Ligne : [src/manabase.py:684](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L684)

```text
Famille d'un terrain : par sous-type (Gate, Cave...) OU parce que son propre
texte parle de la famille (« Gates you control », « Cave card »...).
```

**Utilisée par** : [[Projet/Code/manabase#land_exclusion|manabase.land_exclusion]], [[Projet/Code/manabase#proposal_rejection|manabase.proposal_rejection]], [[Projet/Code/manabase#detect_synergies|manabase.detect_synergies]], [[Projet/Code/manabase#land_bonus|manabase.land_bonus]], [[Projet/Code/manabase#land_tags|manabase.land_tags]], [[Projet/Code/manabase#candidate_lands|manabase.candidate_lands]], [[Projet/Code/manabase#swaps_report|manabase.swaps_report]], [[Projet/Code/manabase#run|manabase.run]]

### keyword_hit

```python
def keyword_hit(c: Carte) -> list[str]
```

Ligne : [src/manabase.py:718](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L718)

```text
Mots-clés (--mot-cle) cités par le texte du terrain (nom retiré).
```

**Utilisée par** : [[Projet/Code/manabase#land_exclusion|manabase.land_exclusion]], [[Projet/Code/manabase#proposal_rejection|manabase.proposal_rejection]], [[Projet/Code/manabase#land_bonus|manabase.land_bonus]], [[Projet/Code/manabase#land_tags|manabase.land_tags]], [[Projet/Code/manabase#candidate_lands|manabase.candidate_lands]], [[Projet/Code/manabase#run|manabase.run]]

### is_pure_fixing

```python
def is_pure_fixing(c: Carte) -> bool
```

Ligne : [src/manabase.py:746](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L746)

```text
Terrain dont le seul rôle est de produire du mana (éventuellement engagé,
avec PV, scry/surveil, cycling, rebond de terrain).
```

**Utilisée par** : [[Projet/Code/manabase#is_fixing|manabase.is_fixing]]

### is_fixing

```python
def is_fixing(c: Carte) -> bool
```

Ligne : [src/manabase.py:778](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L778)

```text
Vrai pour un terrain qui corrige les couleurs : fetch ou terrain de pure correction.
```

**Utilisée par** : [[Projet/Code/manabase#proposal_rejection|manabase.proposal_rejection]], [[Projet/Code/manabase#utility_lands|manabase.utility_lands]], [[Projet/Code/manabase#split_lands|manabase.split_lands]]

### source_amount

```python
def source_amount(c: Carte) -> int
```

Ligne : [src/manabase.py:783](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L783)

```text
Mana produit par activation (2 pour « Add {C}{C} »), 1 par défaut.
```

**Utilisée par** : [[Projet/Code/manabase#build_library|manabase.build_library]]

### type_dependent

```python
def type_dependent(c: Carte) -> bool
```

Ligne : [src/manabase.py:793](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L793)

```text
Vrai pour un terrain dont l'effet dépend des terrains de base ou de leurs types (check lands, Canopy Vista).
```

**Utilisée par** : [[Projet/Code/manabase#candidate_lands|manabase.candidate_lands]]

### off_identity_mana

```python
def off_identity_mana(c: Carte) -> bool
```

Ligne : [src/manabase.py:802](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L802)

```text
Vrai pour une carte qui produit du mana coloré, mais d'aucune couleur de l'identité.
```

**Utilisée par** : [[Projet/Code/manabase#split_lands|manabase.split_lands]]

### count_sources

```python
def count_sources(
    lands: Terrains, rocks: Iterable[Paire], mdfcs: Iterable[Paire], identity: AbstractSet[str]
) -> dict[str, float]
```

Ligne : [src/manabase.py:812](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L812)

```text
Sources par couleur : terrains, cailloux, et cartes doubles face terrain pour moitié.
```

**Utilisée par** : [[Projet/Code/manabase#sources_after|manabase.sources_after]], [[Projet/Code/manabase#run|manabase.run]]

### color_verdict

```python
def color_verdict(ratio: float, pips: float) -> str
```

Ligne : [src/manabase.py:829](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L829)

```text
Verdict d'une couleur selon sources / cible (couleur d'affichage : vues/texte.py).
```

**Utilisée par** : [[Projet/Code/manabase#analysis_report|manabase.analysis_report]], [[Projet/Code/manabase#sources_after|manabase.sources_after]]

### ideal_sources

```python
def ideal_sources(needs: Mapping[str, list[int]]) -> dict[str, float]
```

Ligne : [src/manabase.py:840](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L840)

```text
Sources visées par couleur : moyenne des TOP_N_NEEDS besoins de Karsten les plus forts.
```

**Utilisée par** : [[Projet/Code/manabase#targets|manabase.targets]], [[Projet/Code/manabase#mana_needs|manabase.mana_needs]]

### targets

```python
def targets(needs: Mapping[str, list[int]], src: Mapping[str, float]) -> tuple[dict[str, float], dict[str, float]]
```

Ligne : [src/manabase.py:849](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L849)

```text
(sources idéales, sources visées) par couleur ; les visées sont réduites quand le budget de sources ne suffit pas.
```

**Utilisée par** : [[Projet/Code/manabase#sources_after|manabase.sources_after]], [[Projet/Code/manabase#run|manabase.run]]

### mana_needs

```python
def mana_needs(spells: Sequence[Paire], identity: Collection[str], scale: DeckScale) -> Besoins
```

Ligne : [src/manabase.py:858](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L858)

```text
Ce que la manabase lit de la courbe, à l'échelle du deck (scale : deck_scale) : terrains conseillés, sources visées par
couleur (ideal), symboles par couleur, besoins de Karsten, MV moyenne, ramp. spells : [(carte, quantité)].
```

**Utilisée par** : [[Projet/Code/manabase#list_needs|manabase.list_needs]], [[Projet/Code/manabase#run|manabase.run]]

### list_needs

```python
def list_needs(entries: Iterable[Entree], cmds: Sequence[Carte], cards: Index, alias: Alias, taille: int) -> Besoins
```

Ligne : [src/manabase.py:884](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L884)

```text
mana_needs d'une liste, sans optimisation (chaîne : comparer avant / après l'équilibrage). Mêmes cartes
et même identité que run : cartes introuvables ignorées, couleurs servies = commandant + sorts du deck.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#chaine|controleurs.deck.chaine]], [[Projet/Code/generation#complement|generation.complement]]

### needs_change

```python
def needs_change(before: Besoins, after: Besoins) -> list[str]
```

Ligne : [src/manabase.py:895](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L895)

```text
Raisons de refaire la manabase après l'équilibrage (vide : la courbe n'a pas assez changé) : terrains
conseillés différents, ou sources visées d'une couleur qui bougent d'au moins 1.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#chaine|controleurs.deck.chaine]]

### build_library

```python
def build_library(
    lands_dict: Terrains, rocks: Iterable[Paire], identity: AbstractSet[str], size: int
) -> list[tuple[Any, ...]]
```

Ligne : [src/manabase.py:908](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L908)

```text
Bibliothèque de size cartes pour simulate : terrains, cailloux, puis autres cartes (format : docstring de simulate).
```

**Utilisée par** : [[Projet/Code/manabase#simulation_report|manabase.simulation_report]], [[Projet/Code/manabase#run|manabase.run]]

### pays_mana_to_produce

```python
def pays_mana_to_produce(c: Carte) -> bool
```

Ligne : [src/manabase.py:941](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L941)

```text
Vrai pour une carte dont une capacité de mana coûte du mana (terrain filtre).
```

**Utilisée par** : [[Projet/Code/manabase#land_exclusion|manabase.land_exclusion]]

### count_matching

```python
def count_matching(word: str, deck_spells: Iterable[Paire]) -> int
```

Ligne : [src/manabase.py:952](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L952)

```text
Exemplaires des sorts qui répondent à word : multicolore, incolore, historique, type de carte, ou mot du texte.
```

**Utilisée par** : [[Projet/Code/manabase#land_exclusion|manabase.land_exclusion]]

### effect_sigs

```python
def effect_sigs(text: str) -> set[str]
```

Ligne : [src/manabase.py:981](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L981)

```text
Familles d'effets d'un texte (hors capacités de mana et recherche de terrain).
```

**Utilisée par** : [[Projet/Code/manabase#copies_commander_effect|manabase.copies_commander_effect]]

### copies_commander_effect

```python
def copies_commander_effect(c: Carte, cmds: Sequence[Carte]) -> bool
```

Ligne : [src/manabase.py:987](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L987)

```text
Terrain non basique à effet annexe (Channel, face de sort de MDFC...) qui refait,
en moins bien, l'effet du commandant et n'apporte pas de grande diversité de couleurs.
```

**Utilisée par** : [[Projet/Code/manabase#land_exclusion|manabase.land_exclusion]]

### land_price

```python
def land_price(c: Carte) -> float | None
```

Ligne : [src/manabase.py:995](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L995)

```text
Prix USD de l'impression la moins chère (papier), ou None si inconnu.
```

**Utilisée par** : [[Projet/Code/manabase#is_strong_untapped_bi|manabase.is_strong_untapped_bi]]

### is_strong_untapped_bi

```python
def is_strong_untapped_bi(c: Carte, seuil: float) -> bool
```

Ligne : [src/manabase.py:1001](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1001)

```text
Bi-land (2+ couleurs) qui entre non engagé et dont la version la moins chère dépasse `seuil` USD
(duals d'origine, Mana Confluence, City of Brass...).
```

**Utilisée par** : [[Projet/Code/manabase#land_exclusion|manabase.land_exclusion]]

### deals_damage_to_you

```python
def deals_damage_to_you(text: str) -> bool
```

Ligne : [src/manabase.py:1012](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1012)

```text
Painlands, Horizon lands, Ancient Tomb, City of Brass, Mana Confluence… : dégâts ou perte de vie en produisant du mana.
Les shocklands / fastlands (payer 2 vies à l'entrée) ne sont pas concernés.
```

**Utilisée par** : [[Projet/Code/manabase#land_exclusion|manabase.land_exclusion]], [[Projet/Code/manabase#land_bonus|manabase.land_bonus]]

### land_exclusion

```python
def land_exclusion(c: Carte, ctx: Contexte, *, proposal: bool) -> str | None
```

Ligne : [src/manabase.py:1024](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1024)

```text
Raison d'exclusion d'un terrain, ou None. `proposal` : le terrain est
candidat à l'ajout (la règle « famille inactive » ne s'applique alors qu'à
lui ; un terrain déjà dans le deck n'est jamais verrouillé pour ça).
```

**Utilisée par** : [[Projet/Code/manabase#candidate_lands|manabase.candidate_lands]], [[Projet/Code/manabase#utility_lands|manabase.utility_lands]], [[Projet/Code/manabase#run|manabase.run]]

### proposal_rejection

```python
def proposal_rejection(c: Carte, ctx: Contexte) -> str | None
```

Ligne : [src/manabase.py:1150](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1150)

```text
Pour les ajouts : du vrai fixing (bilands, trilands, karoos, fetchs, Command
Tower...), ou un terrain d'une famille active.
```

**Utilisée par** : [[Projet/Code/manabase#candidate_lands|manabase.candidate_lands]], [[Projet/Code/manabase#utility_lands|manabase.utility_lands]]

### count_refs

```python
def count_refs(spells, pattern, flags=0)
```

Ligne : [src/manabase.py:1171](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1171)

```text
Exemplaires des sorts dont le type ou le texte (sans rappels) répond à pattern.
```

**Utilisée par** : [[Projet/Code/manabase#detect_synergies|manabase.detect_synergies]], [[Projet/Code/manabase#run|manabase.run]]

### detect_synergies

```python
def detect_synergies(args, lands, spells, scale)
```

Ligne : [src/manabase.py:1177](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1177)

```text
Synergies du deck : familles de terrains, landfall, perte et gain de PV, forcées par les options ou détectées.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### colorless_in_5c

```python
def colorless_in_5c(c)
```

Ligne : [src/manabase.py:1204](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1204)

```text
Terrain sans mana coloré dans un deck pentacolore (à minimiser, même pour ses autres effets).
```

**Utilisée par** : [[Projet/Code/manabase#land_bonus|manabase.land_bonus]]

### basic_specific_searcher

```python
def basic_specific_searcher(c)
```

Ligne : [src/manabase.py:1219](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1219)

```text
Sort qui cherche explicitement des « basic land » (Cultivate, Kodama's Reach...).
```

**Utilisée par** : [[Projet/Code/manabase#typed_search_types|manabase.typed_search_types]], [[Projet/Code/manabase#basics_searched|manabase.basics_searched]], [[Projet/Code/manabase#set_land_modes|manabase.set_land_modes]]

### typed_search_types

```python
def typed_search_types(c)
```

Ligne : [src/manabase.py:1224](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1224)

```text
Types de terrain cherchés PAR TYPE (Farseek, Nature's Lore, Three Visits...) : un terrain
non basique qui a ce type (dual, triome, shock...) est une cible valable.
```

**Utilisée par** : [[Projet/Code/manabase#set_land_modes|manabase.set_land_modes]]

### searches_basic_only

```python
def searches_basic_only(c)
```

Ligne : [src/manabase.py:1233](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1233)

```text
Terrain qui cherche UNIQUEMENT des terrains de base (Evolving Wilds, Terramorphic...) :
inutile dans un deck sans basiques.
```

**Utilisée par** : [[Projet/Code/manabase#land_exclusion|manabase.land_exclusion]]

### land_basic_types

```python
def land_basic_types(c)
```

Ligne : [src/manabase.py:1243](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1243)

```text
Types de base écrits sur un terrain (Plains, Island...).
```

**Utilisée par** : [[Projet/Code/manabase#build_library|manabase.build_library]], [[Projet/Code/manabase#typed_fetch_limits|manabase.typed_fetch_limits]], [[Projet/Code/manabase#land_bonus|manabase.land_bonus]], [[Projet/Code/manabase#set_typed_reach|manabase.set_typed_reach]]

### basics_searched

```python
def basics_searched(c)
```

Ligne : [src/manabase.py:1255](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1255)

```text
Basiques qu'un sort de ramp va chercher dans la bibliothèque (Cultivate : 2, Rampant Growth : 1).
```

**Utilisée par** : [[Projet/Code/manabase#basic_fetch_limits|manabase.basic_fetch_limits]]

### basic_fetch_limits

```python
def basic_fetch_limits(opts, card_of, locked, spells, weight_of)
```

Ligne : [src/manabase.py:1263](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1263)

```text
Contrainte de l'optimiseur : une fetch qui ne cherche que des basiques ne donne rien quand ils manquent, donc
pas plus de fetchs de basiques que de basiques. Verrouillés (basiques neige, fetchs gardées) comptés de chaque côté ;
les sorts qui cherchent des basiques (Cultivate...) en consomment aussi. [] sans fetch de basiques en option.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### typed_fetch_limits

```python
def typed_fetch_limits(opts, card_of, locked, weight_of)
```

Ligne : [src/manabase.py:1286](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1286)

```text
Contraintes de l'optimiseur sur les fetchs typées (Flooded Strand : Plains ou Island) : une fetch ne prend
qu'un terrain de ses types, et chaque cible ne sert qu'une fois. Condition de Hall : pour tout ensemble U de types
de base, les fetchs qui ne cherchent que dans U ne dépassent pas les terrains ayant un type de U (options et
terrains verrouillés). Sans elle, onze fetchs typées se partageaient quelques Plains (Karador) : le score les
comptait comme sources, la simulation les trouvait sans cible.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### land_bonus

```python
def land_bonus(c, syn)
```

Ligne : [src/manabase.py:1313](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1313)

```text
Bonus de score d'un terrain pour le deck : famille, mot-clé, synergies, ramp par type, nombre de couleurs.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### land_tags

```python
def land_tags(c, syn)
```

Ligne : [src/manabase.py:1367](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1367)

```text
Étiquettes d'un terrain pour les rapports : famille, mots-clés, fetch ou rebond, PV.
```

**Utilisée par** : [[Projet/Code/manabase#describe|manabase.describe]]

### describe

```python
def describe(c, syn)
```

Ligne : [src/manabase.py:1385](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1385)

```text
Description courte d'un terrain pour les rapports : couleurs, statut d'entrée, étiquettes.
```

**Utilisée par** : [[Projet/Code/manabase#swaps_report|manabase.swaps_report]], [[Projet/Code/manabase#run|manabase.run]]

### utility_label

```python
def utility_label(c, identity)
```

Ligne : [src/manabase.py:1404](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1404)

```text
Libellé d'une carte de mana non terrain : Leyline of the Guildpact, médaillon ou caillou de ses couleurs.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### identity_ok

```python
def identity_ok(c, identity, legal, rule)
```

Ligne : [src/manabase.py:1415](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1415)

```text
Utilitaire permis : dans l'identité permise, ou autorisé par le Rulebreaker et dans les couleurs servies.
```

**Utilisée par** : [[Projet/Code/manabase#propose_utilities|manabase.propose_utilities]]

### propose_utilities

```python
def propose_utilities(
    cards, deck_names, identity, spells, medallions, room, allow_gc, keywords=(), legal=None, rule=None
)
```

Ligne : [src/manabase.py:1420](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1420)

```text
Propose jusqu'à `room` utilitaires de mana pertinents (cailloux, médaillons, Leyline).
identity : couleurs servies ; legal : identité permise aux utilitaires (défaut : identity), élargie aux
cartes que le Rulebreaker du commandant (rule, regles_speciales.rule_of) autorise dans ces couleurs.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### candidate_lands

```python
def candidate_lands(cards, in_deck, identity, ctx, syn, allow_gc, no_type_dep, legal=None)
```

Ligne : [src/manabase.py:1490](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1490)

```text
Terrains proposables à l'ajout, et Counter des raisons d'exclusion.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### utility_lands

```python
def utility_lands(cards, skip, legal, ctx, basic_counts=None)
```

Ligne : [src/manabase.py:1536](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1536)

```text
Terrains de l'identité permise que candidate_lands ne propose pas, l'optimiseur ne sachant chiffrer que les
couleurs : effets (Arena, Rogue's Passage), une seule couleur, game changers, double face sort / terrain. Pour la
section « Terrains utilitaires » de l'écran, où le joueur choisit lui-même. skip : noms minuscules à ne pas lister
(deck, candidats, refusés). Exclus : les « interdit », le mana seul (fetchs, is_fixing) et les terrains auxquels rien
ne répond dans le deck. Renvoie [(nom, raison · ce qui répond dans le deck)],
du plus pertinent pour ce deck au moins pertinent (synergie.relevance), puis par rang EDHREC.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### default_size

```python
def default_size(n)
```

Ligne : [src/manabase.py:1590](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1590)

```text
Taille visée sans --taille : 99, ou n pour un grand format (n >= LARGE_DECK). Une liste de 102
cartes vise 99 : les cartes en trop sont à retirer, ce n'est pas un format à 102.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#deck_size|controleurs.deck.deck_size]], [[Projet/Code/manabase#run|manabase.run]]

### guard_start

```python
def guard_start(orig, hard_min, size, opts, score)
```

Ligne : [src/manabase.py:1596](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1596)

```text
Repli du garde-fou : les terrains du deck (sans ceux que l'optimisation refuse), complétés des minimums
imposés, puis ramenés à `size` places en retirant ou ajoutant à chaque pas le terrain qui garde le meilleur
score(cfg). None si les minimums imposés dépassent `size` ou si aucun terrain ne peut combler.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### trim_slots

```python
def trim_slots(init_cfg, min_cfg, excess, basics)
```

Ligne : [src/manabase.py:1626](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1626)

```text
Retire `excess` places de init_cfg (deck trop long après l'écran des terrains), d'abord au-dessus
des minimums, le terrain le plus nombreux d'abord. Si rien ne dépasse son minimum, un basique
(basics : noms en minuscules) passe quand même sous son minimum, plancher ou quantité gardée à
l'écran, le plus nombreux d'abord : 3 Plains passent à 2 plutôt que laisser le deck trop long.
Modifie init_cfg et min_cfg ; renvoie (places retirées, [basiques passés sous leur minimum]).
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### cap_basics

```python
def cap_basics(init_cfg, basics, opts)
```

Ligne : [src/manabase.py:1650](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1650)

```text
Ramène chaque basique de basics ({nom : nombre exact}) à son nombre dans init_cfg : la copie en trop (place
comblée au départ par ce basique) passe à un autre basique, sinon à un terrain absent du départ ; s'il n'y en a
aucun (deck monocolore sans candidat), la place est vidée. Modifie init_cfg ; renvoie le nombre de places vidées.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### deck_land_rules

```python
def deck_land_rules(args, prefs)
```

Ligne : [src/manabase.py:1675](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1675)

```text
Terrains imposés (--biland) et bannis (config) de ce deck : vidés d'abord, sinon la relance de tous les decks
(un seul processus) garderait les --biland d'un deck pour les suivants.
```

**Utilisée par** : [[Projet/Code/manabase#set_land_modes|manabase.set_land_modes]]

### take_one_from_donor

```python
def take_one_from_donor(init_cfg, min_cfg, nm)
```

Ligne : [src/manabase.py:1684](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1684)

```text
Retire de la configuration de départ un exemplaire du terrain le plus nombreux au-dessus de son minimum
(autre que nm), pour faire place à nm. False si aucun terrain ne peut céder sa place.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### resolve_deck

```python
def resolve_deck(entries, cards, alias, dire)
```

Ligne : [src/manabase.py:1697](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1697)

```text
[(entrée, carte)] des lignes de la liste trouvées dans l'index ; les autres sont signalées.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### deck_identity

```python
def deck_identity(args, cards, alias, deck, dire)
```

Ligne : [src/manabase.py:1713](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1713)

```text
(commandants, identité couleur, identité permise aux terrains) ; règle CMD_IDENTITY, CMD_CHANGELING et
IDENTITY. EntreeInvalideError si --commander ne désigne aucune carte.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### classify_deck

```python
def classify_deck(deck)
```

Ligne : [src/manabase.py:1742](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1742)

```text
Terrains ({nom : (carte, qté)}), cailloux, faces terrain des MDFC, sorts et médaillons de la liste.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### set_typed_reach

```python
def set_typed_reach(lands, identity)
```

Ligne : [src/manabase.py:1764](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1764)

```text
TYPED_REACH : couleurs atteintes par type de basique (Forest, Island...) dans les terrains du deck.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### set_land_modes

```python
def set_land_modes(args, prefs, cards, lands, spells, dire)
```

Ligne : [src/manabase.py:1776](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1776)

```text
Modes du deck (sans basiques, sans dégâts, bi-lands engagés) et règles de terrains (--biland, bannis).
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### analysis_report

```python
def analysis_report(deck_name, args, identity, lands, spells, rocks, medallions, mn, src, ideal, tgt, syn)
```

Ligne : [src/manabase.py:1803](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1803)

```text
Début du rapport (vue d'ensemble, couleurs, synergies) et {couleur : sources / cible}.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### available_basic_types

```python
def available_basic_types(lands, identity)
```

Ligne : [src/manabase.py:1861](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1861)

```text
Types de basiques (Forest, Island...) présents ou cherchables dans ce deck.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### split_lands

```python
def split_lands(lands, locked_excluded, libre_free, libre, snow_lock, identity)
```

Ligne : [src/manabase.py:1873](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1873)

```text
Terrains du deck verrouillés et déplaçables par l'optimisation, et basiques neige gardés par couleur.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### fixed_sources

```python
def fixed_sources(locked, rocks, mdfcs, identity)
```

Ligne : [src/manabase.py:1897](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1897)

```text
Sources fixes par couleur (pondérées) et sources distinctes possibles (fetchs exclues, mo.land_caps).
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### spell_groups

```python
def spell_groups(spells, cmds, identity)
```

Ligne : [src/manabase.py:1919](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1919)

```text
Groupes de sorts de la simulation (symboles exigés, MV, poids ; commandant pesé triple).
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### simulated_commander

```python
def simulated_commander(cmds, identity)
```

Ligne : [src/manabase.py:1931](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1931)

```text
Commandant lancé par la simulation, ses couleurs produites et sa source ((couleurs, tour) ou None).
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### basic_ramp_count

```python
def basic_ramp_count(spells)
```

Ligne : [src/manabase.py:1943](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1943)

```text
Sorts de ramp qui cherchent un terrain de base (ou un type de basique) dans la bibliothèque.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### swaps_report

```python
def swaps_report(lands, locked, cur, card_of, orig_cfg, final_cfg, cuts, adds, scores, syn, identity)
```

Ligne : [src/manabase.py:1956](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L1956)

```text
Section « échanges » du rapport : scores avant / après (scores), multicolores, familles, fetchs et PV,
retraits et ajouts.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### sources_after

```python
def sources_after(cur, rocks, mdfcs, identity, needs, status_col, src, pip_total)
```

Ligne : [src/manabase.py:2000](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L2000)

```text
Sources par couleur avant / après les échanges, et couleurs sous- ou sur-alimentées après.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### final_basics

```python
def final_basics(cur, identity, n_basics)
```

Ligne : [src/manabase.py:2022](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L2022)

```text
Terrains de base de la liste proposée par couleur de l'identité, ou None si le deck n'en a ni avant ni après.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### simulation_report

```python
def simulation_report(args, lands, cur, rocks, identity, groups, commander, demand, dire)
```

Ligne : [src/manabase.py:2038](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L2038)

```text
Section « simulation » du rapport : parties simulées avant / après (args.sims), ou None sans simulation.
```

**Utilisée par** : [[Projet/Code/manabase#run|manabase.run]]

### run

```python
def run(
    args,
    entries,
    deck_name,
    cards,
    alias,
    prefs,
    keep=None,
    refuse=frozenset(),
    trim=None,
    basics=None,
    *,
    dire,
    workers=None,
)
```

Ligne : [src/manabase.py:2080](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L2080)

```text
Analyse + optimisation de la manabase d'une liste (entries : parse_lines) ; rend le rapport (texte et
JSON) et la liste proposée, que le contrôleur écrit. prefs : choix de cartes (controleurs/config.load_choix).
dire(niveau, texte) : messages de progression et avertissements, affichés par la vue (vues/messages.py).
EntreeInvalideError (commandant introuvable, identité vide) : le contrôleur l'affiche et arrête.
Relançable dans le même processus (KEYWORDS repart de zéro) : l'écran des terrains
(LandSession) relance avec keep ({nom minuscule : quantité minimale} gardée), refuse (noms
minuscules jamais ajoutés pendant cette session) et trim (nombre de terrains à retirer, au-dessus du
plafond ; relance de l'écran : aucun terrain ajouté pour compléter le deck, c'est le rôle de l'équilibrage).
basics : {basique minuscule : nombre exact} réglé à l'écran (touches + / -), ni plus ni moins.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]], [[Projet/Code/manabase#LandSession.submit|manabase.LandSession.submit]]

### parser

```python
def parser()
```

Ligne : [src/manabase.py:2876](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L2876)

```text
Options de la manabase (lues par controleurs/deck.py ; leur aide est aussi celle du menu du lanceur).
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#aides|controleurs.atelier.aides]], [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]], [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module), [[Projet/Code/controleurs.web|controleurs.web]] (niveau du module)

## Classes

### DeckScale

```python
class DeckScale(NamedTuple)
```

Ligne : [src/manabase.py:452](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L452)

```text
Repères adaptés à la taille visée du deck (sans le commandant) ; ceux d'origine sont pour 99 cartes.
```

**Utilisée par** : [[Projet/Code/manabase#deck_scale|manabase.deck_scale]], [[Projet/Code/manabase#mana_needs|manabase.mana_needs]]

### LandSession

```python
class LandSession
```

Ligne : [src/manabase.py:2627](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L2627)

```text
Logique de l'écran des terrains, sans affichage (contrôleur terminal : controleurs/ecrans.terrains, plus tard le web) :
retraits / ajouts proposés par run, tout coché au départ ; les changements cochés sont appliqués. La boucle
suit le plafond de terrains (conseillés + 3), pas la taille du deck (les places libres ou en trop sont pour
l'équilibrage) : au-dessus du plafond, une case « J'accepte plus de N terrains » (décochée) ; tant qu'elle
l'est, run est relancé pour retirer le surplus (choix gardés en keep, ajouts décochés refusés pour la
session) et l'écran revient ; si plus rien n'est retirable d'office, tous les terrains du deck sont à cocher.
Seul Échap sort avant. ban (tous les decks), exclude (ce deck) et retire (un imposé, de ce deck et du deck :
propositions refaites) viennent des touches b, e et r. Chaque écran validé envoie ses choix au journal.
Aucun fichier : les touches, le journal et les choix relus avant une relance passent par store (fourni par le
contrôleur : ban_land(n), exclude_land(stem, n), unlock_land(stem, n), set_floor(stem, n, q),
retire_land(stem, n), journal(lignes), prefs()).
Usage : tant que not done, afficher screen(), puis submit(coches) ; res = dernier résultat de run,
res["proposal"] = liste choisie (lignes).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]], [[Projet/Code/controleurs.ecrans#terrains|controleurs.ecrans.terrains]]

#### LandSession.__init__

```python
def __init__(self, args, deck_name, cards, alias, res, store) -> None
```

Ligne : [src/manabase.py:2642](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L2642)

```text
args : options de la manabase ; cards, alias : index ; res : résultat du premier run ; store : voir la classe.
```

_Aucune utilisation relevée dans le projet._

#### LandSession.deck_lands

```python
def deck_lands(self, lines)
```

Ligne : [src/manabase.py:2662](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L2662)

```text
{nom : quantité} des terrains de la liste (commandant exclu : jamais un terrain).
```

**Utilisée par** : [[Projet/Code/manabase#LandSession.screen|manabase.LandSession.screen]], [[Projet/Code/manabase#LandSession.submit|manabase.LandSession.submit]]

#### LandSession.curve

```python
def curve(self)
```

Ligne : [src/manabase.py:2671](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L2671)

```text
Courbe de mana des sorts de la liste (ni terrains ni commandant), comme à l'équilibrage : les choix de
terrains ne la changent pas, elle sert à juger la manabase.
```

**Utilisée par** : [[Projet/Code/manabase#LandSession.screen|manabase.LandSession.screen]]

#### LandSession.screen

```python
def screen(self)
```

Ligne : [src/manabase.py:2682](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L2682)

```text
Ce que la vue affiche : lignes d'ajout / retrait, imposés, case, message, état, cochés au départ.
```

_Aucune utilisation relevée dans le projet._

#### LandSession.ban

```python
def ban(self, n)
```

Ligne : [src/manabase.py:2715](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L2715)

```text
Bannit le terrain n de la manabase pour tous les decks (touche b) ; renvoie le message à afficher.
```

_Aucune utilisation relevée dans le projet._

#### LandSession.exclude

```python
def exclude(self, n)
```

Ligne : [src/manabase.py:2721](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L2721)

```text
Le terrain n n'est plus proposé en ajout pour ce deck (touche e).
```

_Aucune utilisation relevée dans le projet._

#### LandSession.unlock

```python
def unlock(self, n)
```

Ligne : [src/manabase.py:2726](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L2726)

```text
Rend remplaçable pour ce deck le terrain n, verrouillé par prudence (touche d).
```

_Aucune utilisation relevée dans le projet._

#### LandSession.floor

```python
def floor(self, n, q)
```

Ligne : [src/manabase.py:2731](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L2731)

```text
Fixe à q le plancher du basique n pour ce deck (touche p).
```

_Aucune utilisation relevée dans le projet._

#### LandSession.retire

```python
def retire(self, n)
```

Ligne : [src/manabase.py:2735](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L2735)

```text
Retire de ce deck le terrain imposé n (touche r).
```

_Aucune utilisation relevée dans le projet._

#### LandSession._journal

```python
def _journal(self, picked, retired)
```

Ligne : [src/manabase.py:2740](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L2740)

```text
Choix de cet écran (Échap : seulement b, e et r, déjà écrits dans config/choix_cartes.json).
```

**Utilisée par** : [[Projet/Code/manabase#LandSession.submit|manabase.LandSession.submit]]

#### LandSession.submit

```python
def submit(self, picked)
```

Ligne : [src/manabase.py:2772](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/manabase.py#L2772)

```text
picked : (retraits cochés, ajouts cochés), ou None (Échap : la liste d'entrée de cet écran).
```

_Aucune utilisation relevée dans le projet._

## Tests

- `tests/test_atelier.py`
- `tests/test_cartes_custom.py`
- `tests/test_commandant_liste.py`
- `tests/test_couleurs.py`
- `tests/test_couts_de_mana.py`
- `tests/test_decks_reference.py`
- `tests/test_ecran_terrains.py`
- `tests/test_equilibrage.py`
- `tests/test_fusion_lignes.py`
- `tests/test_optimiseur.py`
- `tests/test_ordre.py`
- `tests/test_rapport_texte.py`
- `tests/test_regles_speciales.py`
- `tests/test_styles.py`
- `tests/test_synergie.py`
- `tests/test_terrains.py`

## Cartes particulières

### Blighted Woodland

[[Cartes/Blighted Woodland|Blighted Woodland]]

- ligne 1554 : () est de la rampe : gardée

### Bojuka Bog

[[Cartes/Bojuka Bog|Bojuka Bog]]

- ligne 204 : toujours autorisés
- ligne 206 : imposés dans tout deck avec du noir

### Gingerbread Cabin

[[Cartes/Gingerbread Cabin|Gingerbread Cabin]]

- ligne 749 : le rappel du jeton Food (« You gain 3 life ») n'est pas un gain de vie du terrain

### Gond Gate

[[Cartes/Gond Gate|Gond Gate]]

- ligne 2380 : imposé dans tout deck Gate (Gates dégagées en entrant + toutes leurs couleurs)

### Leyline of the Guildpact

[[Cartes/Leyline of the Guildpact|Leyline of the Guildpact]]

- ligne 537 : rend tous les terrains non basiques de toutes les couleurs

### Maze's End

[[Cartes/Maze's End|Maze's End]]

- ligne 213 : famille Gate sans le type Gate
- ligne 2373 : imposé à partir de MAZE_MIN_GATES Gates (condition de victoire)

### Mountain Stronghold

[[Cartes/Mountain Stronghold|Mountain Stronghold]]

- ligne 1561 : identité incolore, mais ne sert que les créatures rouges

### Path of Ancestry

[[Cartes/Path of Ancestry|Path of Ancestry]]

- ligne 200 : fixing pur malgré le scry
- ligne 1316 : bonus avec un commandant changelin (tous les types de créature)

### Rainbow Vale

[[Cartes/Rainbow Vale|Rainbow Vale]]

- ligne 172 : interdits par nom (changent de contrôleur / reviennent en main)

### Reliquary Tower

[[Cartes/Reliquary Tower|Reliquary Tower]]

- ligne 202 : seuls terrains gardés avec --libre

### Temple of the False God

[[Cartes/Temple of the False God|Temple of the False God]]

- ligne 202 : seuls terrains gardés avec --libre
- ligne 204 : toujours autorisés

### The World Tree

[[Cartes/The World Tree|The World Tree]]

- ligne 204 : toujours autorisés

### Undiscovered Paradise

[[Cartes/Undiscovered Paradise|Undiscovered Paradise]]

- ligne 172 : interdits par nom (changent de contrôleur / reviennent en main)

### Urborg, Tomb of Yawgmoth

[[Cartes/Urborg, Tomb of Yawgmoth|Urborg, Tomb of Yawgmoth]]

- ligne 206 : imposés dans tout deck avec du noir

### Yavimaya, Cradle of Growth

[[Cartes/Yavimaya, Cradle of Growth|Yavimaya, Cradle of Growth]]

- ligne 209 : imposé dans tout deck avec du vert
