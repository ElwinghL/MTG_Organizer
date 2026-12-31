---
tags: [code, module]
fichier: "src/vues/texte.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# vues.texte

`src/vues/texte.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Vue texte des rapports : données du cœur (dict) -> lignes. Manabase : (texte, couleur ANSI, où) ;
où : "tout" (console et fichier rapport), "console" (notes grises), "fichier" (détail trop long pour la console).
équilibrage : lignes de texte simples (fichier seulement) ; homogénéisation : texte des deux fichiers. Aucun
calcul de règle ici : verdicts, plafonds et totaux viennent du cœur.
```

## Utilisé par

- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/vues.notes|vues.notes]]
- [[Projet/Code/vues.terminal|vues.terminal]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### candidats_ligne

```python
def candidats_ligne(c: Dico) -> str
```

Ligne : [src/vues/texte.py:22](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L22)

```text
Terrains que l'optimiseur peut ajouter ; pour 0, la raison réelle et la section des terrains utilitaires
(l'optimiseur ne chiffre que les couleurs : les terrains à effet se cochent dans l'écran).
```

**Utilisée par** : [[Projet/Code/vues.texte#_vue|vues.texte._vue]]

### manabase_lignes

```python
def manabase_lignes(r: Dico) -> list[Ligne]
```

Ligne : [src/vues/texte.py:276](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L276)

```text
Lignes du rapport de manabase, section par section.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#afficher_manabase|controleurs.deck.afficher_manabase]], [[Projet/Code/controleurs.deck#write_manabase|controleurs.deck.write_manabase]]

### fonctions

```python
def fonctions(p: Dico) -> str
```

Ligne : [src/vues/texte.py:340](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L340)

```text
Toutes les catégories d'une proposition, puis ses types favorisés (--favoriser-type) ; « desc » si
donné (écran des terrains de manabase.py : description du terrain).
```

**Utilisée par** : [[Projet/Code/vues.terminal#_row_line|vues.terminal._row_line]], [[Projet/Code/vues.terminal#_Choix.text|vues.terminal._Choix.text]], [[Projet/Code/vues.terminal#_Deck.text|vues.terminal._Deck.text]], [[Projet/Code/vues.texte#ligne_proposition|vues.texte.ligne_proposition]]

### ligne_proposition

```python
def ligne_proposition(p: Dico) -> str
```

Ligne : [src/vues/texte.py:362](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L362)

```text
Ligne d'une carte proposée dans le rapport d'équilibrage : nom, fonctions, rang EDHREC.
```

**Utilisée par** : [[Projet/Code/vues.texte#equilibrage_lignes|vues.texte.equilibrage_lignes]]

### equilibrage_lignes

```python
def equilibrage_lignes(r: Dico) -> list[str]
```

Ligne : [src/vues/texte.py:367](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L367)

```text
Rapport d'équilibrage (equilibrage.report_data) -> lignes du fichier rapports/<deck>.equilibrage.txt.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#equilibrer|controleurs.deck.equilibrer]]

### sets_total

```python
def sets_total(r: Dico) -> str
```

Ligne : [src/vues/texte.py:400](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L400)

```text
Ligne « Total » des sets (fichier sets_choisis.txt et note du vault).
```

**Utilisée par** : [[Projet/Code/vues.notes#synth_sets|vues.notes.synth_sets]], [[Projet/Code/vues.texte#sets_choisis_texte|vues.texte.sets_choisis_texte]]

### sets_choisis_texte

```python
def sets_choisis_texte(r: Dico) -> str
```

Ligne : [src/vues/texte.py:409](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L409)

```text
Rapport d'homogénéisation (homogeneise_sets.report_data) -> texte de rapports/<entrée>.sets_choisis.txt.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#_rapports_homogeneisation|controleurs.deck._rapports_homogeneisation]]

### homogeneisation_texte

```python
def homogeneisation_texte(r: Dico) -> str
```

Ligne : [src/vues/texte.py:449](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L449)

```text
Rapport d'homogénéisation -> texte de rapports/<entrée>.rapport.txt (sans fin de ligne finale, comme avant).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#_rapports_homogeneisation|controleurs.deck._rapports_homogeneisation]]

## Tests

- `tests/test_categories_equilibrage.py`
- `tests/test_equilibrage.py`
- `tests/test_historique.py`
- `tests/test_mtgjson.py`
- `tests/test_rapport_texte.py`

## Fonctions internes

### _Lignes

```python
class _Lignes(list[Ligne])
```

Ligne : [src/vues/texte.py:44](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L44)

```text
Lignes (texte, couleur ANSI, où) du rapport de manabase.
```

**Utilisée par** : [[Projet/Code/vues.texte#_entete|vues.texte._entete]], [[Projet/Code/vues.texte#_vue|vues.texte._vue]], [[Projet/Code/vues.texte#_couleurs|vues.texte._couleurs]], [[Projet/Code/vues.texte#_synergies|vues.texte._synergies]], [[Projet/Code/vues.texte#_exclus|vues.texte._exclus]], [[Projet/Code/vues.texte#_echanges|vues.texte._echanges]], [[Projet/Code/vues.texte#_taille|vues.texte._taille]], [[Projet/Code/vues.texte#_utilitaires|vues.texte._utilitaires]], [[Projet/Code/vues.texte#_terrains_utilitaires|vues.texte._terrains_utilitaires]], [[Projet/Code/vues.texte#_basiques_finaux|vues.texte._basiques_finaux]], [[Projet/Code/vues.texte#_simulation|vues.texte._simulation]], [[Projet/Code/vues.texte#manabase_lignes|vues.texte.manabase_lignes]]

#### _Lignes.out

```python
def out(self, s: str = "", color: str | None = None, ou: str = "tout") -> None
```

Ligne : [src/vues/texte.py:47](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L47)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/vues.texte#_Lignes.title|vues.texte._Lignes.title]]

#### _Lignes.title

```python
def title(self, s: str) -> None
```

Ligne : [src/vues/texte.py:50](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L50)

_Pas de docstring._

_Aucune utilisation relevée dans le projet._

### _verdict_color

```python
def _verdict_color(v: str) -> str
```

Ligne : [src/vues/texte.py:56](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L56)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/vues.texte#_couleurs|vues.texte._couleurs]], [[Projet/Code/vues.texte#_echanges|vues.texte._echanges]]

### _entete

```python
def _entete(L: _Lignes, r: Dico) -> None
```

Ligne : [src/vues/texte.py:60](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L60)

```text
En-tête : deck et identité couleur.
```

**Utilisée par** : [[Projet/Code/vues.texte#manabase_lignes|vues.texte.manabase_lignes]]

### _vue

```python
def _vue(L: _Lignes, r: Dico) -> None
```

Ligne : [src/vues/texte.py:70](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L70)

```text
Vue d'ensemble : cartes, terrains, utilitaires, terrains conseillés, candidats.
```

**Utilisée par** : [[Projet/Code/vues.texte#manabase_lignes|vues.texte.manabase_lignes]]

### _couleurs

```python
def _couleurs(L: _Lignes, r: Dico) -> None
```

Ligne : [src/vues/texte.py:91](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L91)

```text
Besoin et sources par couleur.
```

**Utilisée par** : [[Projet/Code/vues.texte#manabase_lignes|vues.texte.manabase_lignes]]

### _synergies

```python
def _synergies(L: _Lignes, r: Dico) -> None
```

Ligne : [src/vues/texte.py:108](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L108)

```text
Synergies retenues, terrains retirés ou remplaçables.
```

**Utilisée par** : [[Projet/Code/vues.texte#manabase_lignes|vues.texte.manabase_lignes]]

### _exclus

```python
def _exclus(L: _Lignes, r: Dico) -> None
```

Ligne : [src/vues/texte.py:136](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L136)

```text
Terrains exclus de l'optimisation (le détail par raison va au fichier seulement).
```

**Utilisée par** : [[Projet/Code/vues.texte#manabase_lignes|vues.texte.manabase_lignes]]

### _echanges

```python
def _echanges(L: _Lignes, r: Dico) -> None
```

Ligne : [src/vues/texte.py:153](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L153)

```text
Échanges proposés et sources avant / après.
```

**Utilisée par** : [[Projet/Code/vues.texte#manabase_lignes|vues.texte.manabase_lignes]]

### _taille

```python
def _taille(L: _Lignes, r: Dico) -> None
```

Ligne : [src/vues/texte.py:186](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L186)

```text
Taille du deck : terrains en trop ou manquants, plafond.
```

**Utilisée par** : [[Projet/Code/vues.texte#manabase_lignes|vues.texte.manabase_lignes]]

### _utilitaires

```python
def _utilitaires(L: _Lignes, r: Dico) -> None
```

Ligne : [src/vues/texte.py:220](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L220)

```text
Utilitaires de mana ajoutés aux places restantes.
```

**Utilisée par** : [[Projet/Code/vues.texte#manabase_lignes|vues.texte.manabase_lignes]]

### _terrains_utilitaires

```python
def _terrains_utilitaires(L: _Lignes, r: Dico) -> None
```

Ligne : [src/vues/texte.py:235](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L235)

```text
Terrains utilitaires à choisir (fichier seulement).
```

**Utilisée par** : [[Projet/Code/vues.texte#manabase_lignes|vues.texte.manabase_lignes]]

### _basiques_finaux

```python
def _basiques_finaux(L: _Lignes, r: Dico) -> None
```

Ligne : [src/vues/texte.py:250](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L250)

```text
Basiques finaux.
```

**Utilisée par** : [[Projet/Code/vues.texte#manabase_lignes|vues.texte.manabase_lignes]]

### _simulation

```python
def _simulation(L: _Lignes, r: Dico) -> None
```

Ligne : [src/vues/texte.py:257](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L257)

```text
Validation par simulation, avant / après.
```

**Utilisée par** : [[Projet/Code/vues.texte#manabase_lignes|vues.texte.manabase_lignes]]

### _avant_apres

```python
def _avant_apres(e: Dico) -> str
```

Ligne : [src/vues/texte.py:423](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/texte.py#L423)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/vues.texte|vues.texte]] (niveau du module)
