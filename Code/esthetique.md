---
tags: [code, module]
fichier: "src/esthetique.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# esthetique

`src/esthetique.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Réglages esthétiques des impressions (clé « esthetique » de config/sets_config.json) : pour chaque critère
(bordure, cadre...), les valeurs que l'utilisateur favorise, accepte, prend en second choix, écarte (dernier
recours), prend en tout dernier recours ou n'utilise jamais. Le niveau d'une impression est le pire de ses
critères ; homogeneise_sets.py range les impressions par niveau, apercu_prints.py les colore, vault_obsidian.py
choisit les jetons avec.

Familles de cartes : « cartes » (toutes), « terrains », « basiques » (terrains de base), « artefacts » (artéfacts
et enchantements non-créatures), « cailloux » (artéfacts qui produisent du mana). Une famille ne donne que ce
qu'elle change par rapport à sa famille parente (basiques < terrains < cartes, cailloux < artefacts < cartes),
valeur par valeur. Clés d'une famille, en plus des critères :
  sets      : {set: {critère: niveaux}} : réglages propres aux impressions de ce set ;
  favoris   : sets privilégiés pour la famille, dans l'ordre ; « * » marque la place des favoris globaux ; une
              entrée {"sets": [...], "si": {critère: valeur}} ne vaut que pour les impressions qui ont ces valeurs,
              et ces impressions passent alors outre tous les critères (style imposé) ;
  favoris_acceptent_tout : les sets favoris globaux prennent toutes les impressions sauf « dernier » et « jamais ».
```

## Fonctions et classes

- `_oui` (ligne 31)
- `_foil_seul` (ligne 35)
- `_texte` (ligne 57)
- `_niveaux` (ligne 63) : {niveau: [valeurs]} validé ; une valeur citée à deux niveaux est une erreur (lequel garder ?).
- `_criteres` (ligne 83)
- `_favori` (ligne 95)
- `normalise` (ligne 106) : Bloc « esthetique » validé (valeurs en minuscules). Famille, critère ou niveau inconnu : ValueError,
- `famille` (ligne 133) : Famille d'une carte d'après sa ligne de type (face avant).
- `Regles` (ligne 142) : Réglages esthétiques appliqués : niveau d'une impression, favoris d'une famille.
- `regler` (ligne 201) : Copie de esth où la valeur du critère a ce niveau dans cette famille (niveau None : plus citée, elle hérite
- `valeurs_connues` (ligne 222) : {critère: valeurs triées} rencontrées dans les impressions de l'index (pour l'écran de réglage).

## Tests

- `tests/test_esthetique.py`
- `tests/test_vault.py`
