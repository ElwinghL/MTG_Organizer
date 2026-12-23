---
tags: [code, module]
fichier: "src/controleurs/serveur.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.serveur

`src/controleurs/serveur.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
serveur — serveur local commun aux pages web (127.0.0.1) : fichiers statiques d'une liste fermée, données JSON.

Sécurité, la même pour chaque page :
    Host exact (127.0.0.1:<port> ou localhost:<port>), sinon 403 : contre le DNS rebinding ;
    jeton lu par la page dans /api/session, exigé (en-tête X-Token) sur /api/* et sur tout POST ;
    aucun chemin de fichier construit à partir de l'URL.
```

## Fonctions et classes

- `creer` (ligne 23) : Serveur pas encore lancé, sur port, port+1... (20 essais).
- `servir` (ligne 103) : Ouvre la page du serveur (chemin : avec sa requête) dans le navigateur et le fait tourner jusqu'à Ctrl+C ;

## Tests

- `tests/test_web.py`
