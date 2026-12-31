---
tags: [code, module]
fichier: "src/controleurs/serveur.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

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

## Utilise

- [[Projet/Code/vues.messages|vues.messages]]

## Utilisé par

- [[Projet/Code/controleurs.apercu|controleurs.apercu]]
- [[Projet/Code/controleurs.web|controleurs.web]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### creer

```python
def creer(
    port: int,
    statique: dict[str, Path],
    get: Callable[[str, dict[str, str]], object],
    post: Callable[[str, Any], object] | None = None,
    session: Callable[[], dict[str, Any]] = dict,
) -> ThreadingHTTPServer
```

Ligne : [src/controleurs/serveur.py:28](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/serveur.py#L28)

```text
Serveur pas encore lancé, sur port, port+1... (20 essais).
statique : {chemin d'URL: fichier (Path)} ; get(chemin, {clé: valeur}) et post(chemin, données JSON) rendent
l'objet à envoyer en JSON, None (404), ou un tuple (code, corps[, type]) envoyé tel quel (refus avec son message,
image) ; get reçoit aussi les chemins hors de /api/ (sans jeton : une image affichée par la page n'envoie pas
d'en-tête) ; session() : données ajoutées au jeton dans /api/session.
ValueError, KeyError, TypeError (requête invalide) donnent 400 ; OSError, SystemExit (fichier illisible,
config invalide) 500 avec leur message ; toute autre exception reste un bug et garde sa trace.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]], [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]]

### servir

```python
def servir(server: ThreadingHTTPServer, titre: str, chemin: str = "/", details: str = "") -> None
```

Ligne : [src/controleurs/serveur.py:114](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/serveur.py#L114)

```text
Ouvre la page du serveur (chemin : avec sa requête) dans le navigateur et le fait tourner jusqu'à Ctrl+C ;
details : lignes affichées avant « Ctrl+C pour arrêter. ».
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#serve|controleurs.apercu.serve]], [[Projet/Code/controleurs.web#main|controleurs.web.main]]

## Tests

- `tests/test_web.py`
