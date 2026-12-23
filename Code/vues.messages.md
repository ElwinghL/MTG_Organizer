---
tags: [code, module]
fichier: "src/vues/messages.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# vues.messages

`src/vues/messages.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Vue console des messages que les modèles rendent par la fonction dire(niveau, texte) que le contrôleur leur passe :
couleur de chaque niveau, seulement si la sortie est un terminal et que NO_COLOR n'est pas défini ; chemins
cliquables (lien) pour les contrôleurs.
```

## Fonctions et classes

- `couleur` (ligne 32) : Texte entouré de la séquence ANSI code (« 36 », « 31;1 »...) si la sortie le permet, sinon tel quel.
- `parleur` (ligne 37) : Fonction dire(niveau, texte) qui affiche dans le style donné (clé de STYLES) ; niveau inconnu : KeyError
- `lien` (ligne 52) : Chemin cliquable (lien OSC 8 vers file://) si la sortie est un terminal, sinon le texte seul :

## Tests

- `tests/test_liens.py`
- `tests/test_messages.py`
