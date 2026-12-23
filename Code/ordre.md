---
tags: [code, module]
fichier: "src/ordre.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# ordre

`src/ordre.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Options à préférences ordonnées (--type, --mot-cle) : « a>b>c » ou option répétée, la première valeur est la
préférée. Les deux formes se cumulent dans l'ordre donné : une fiche (un but par mot-clé) ou un historique écrits
avant la forme « a>b>c » restent valides.
```

## Fonctions et classes

- `Ordre` (ligne 8) : Ajoute les valeurs de « a>b>c » (minuscules, sans doublon) à la liste de l'option. valeurs : valeurs
