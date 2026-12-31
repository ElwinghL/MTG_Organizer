---
tags: [code, module]
fichier: "src/controleurs/apercu.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.apercu

`src/controleurs/apercu.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
apercu — page locale qui montre les impressions des cartes d'un deck de decklist/.

Chaque carte du deck (sideboard compris) est affichée dans son impression actuelle, avec son origine :
    choisi  = impression choisie ici (config/sets_config.json, « impressions »)
    forcé   = impression imposée par homogeneise_sets.py (Sol Ring, terrains de base...)
    préféré = set favori
    algo    = choisie par l'homogénéisation
Un clic sur une carte affiche ses autres impressions, par set (bordure verte = lisible, orange = second
choix, rouge = évitée, selon les règles de homogeneise_sets.py), avec :
    « Choisir » : impose cette impression pour TOUS les decks et réécrit tout de suite la ligne de la
                  carte dans decklist/<deck>.txt ;
    ★ Favori / Neutre / ⚠ Déconseillé / ⛔ Banni : état du set, pris en compte à la prochaine
                  homogénéisation.

Le script lance un petit serveur local (127.0.0.1) et ouvre la page ; Ctrl+C pour arrêter. Les images
viennent du CDN de Scryfall (il faut une connexion). La page est faite de fichiers statiques
(src/vues/web/apercu/) ; le serveur ne fournit que des données JSON, que la page affiche.

Utilisation :
    lanceur.py apercu                 premier deck de decklist/ (un menu permet d'en changer)
    lanceur.py apercu Kenrith         nom (ou début de nom) d'un deck, ou chemin
    lanceur.py apercu --port 8800 --refresh
```

## Utilise

- [[Projet/Code/apercu_prints|apercu_prints]]
- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/controleurs.serveur|controleurs.serveur]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/esthetique|esthetique]]
- [[Projet/Code/scryfall_bulk|scryfall_bulk]]
- [[Projet/Code/sets_config|sets_config]]
- [[Projet/Code/vault_obsidian|vault_obsidian]]

## Utilisé par

- [[Projet/Code/controleurs.entrees|controleurs.entrees]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### deck_cards

```python
def deck_cards(path: Path | str, find: Find) -> list[tuple[int, str, str | None, str | None, Carte | None]]
```

Ligne : [src/controleurs/apercu.py:57](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/apercu.py#L57)

```text
[(qté, nom, set, num, carte)] du deck puis du sideboard, sans doublon de nom.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]]

### rewrite_line

```python
def rewrite_line(path: Path | str, key: str, set_code: str, num: str, find: Find) -> int
```

Ligne : [src/controleurs/apercu.py:69](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/apercu.py#L69)

```text
Réécrit dans la decklist chaque ligne de la carte (même nom Scryfall) avec (SET) num, en gardant les
marques de fin de ligne (*F*, *E*). Renvoie le nombre de lignes changées.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]]

### all_tokens

```python
def all_tokens(
    oracle: dict[str, Carte],
    find: Find,
    links: dict[tuple[str, str], Any],
    prints: dict[str, dict[str, Any]],
    regles: es.Regles,
) -> dict[str, dict[str, Any]]
```

Ligne : [src/controleurs/apercu.py:88](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/apercu.py#L88)

```text
{jeton: {"name", "decks": {deck: (set, num) choisi par l'algo}}} sur toutes les decklists
(deck, sideboard et commandant), sans tenir compte des jetons forcés ; regles : réglages esthétiques.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]]

### parser

```python
def parser() -> argparse.ArgumentParser
```

Ligne : [src/controleurs/apercu.py:106](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/apercu.py#L106)

```text
Options de l'entrée « apercu » (leur aide est aussi celle du menu du lanceur).
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#main|controleurs.apercu.main]], [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module)

### main

```python
def main(argv: list[str] | None = None) -> None
```

Ligne : [src/controleurs/apercu.py:117](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/apercu.py#L117)

```text
Entrée apercu : charge les index puis sert la page locale, ouverte sur le deck demandé (sinon le premier).
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#make_server|controleurs.apercu.make_server]], [[Projet/Code/controleurs.entrees|controleurs.entrees]] (niveau du module)

### make_server

```python
def make_server(
    first: Path,
    find: Find,
    pindex: IndexImpressions,
    port: int,
    tok: tuple[dict[str, Carte], dict[tuple[str, str], Any], dict[str, dict[str, Any]]],
) -> ThreadingHTTPServer
```

Ligne : [src/controleurs/apercu.py:135](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/apercu.py#L135)

```text
Serveur local (controleurs/serveur.py) : page du deck, impressions d'une carte, et enregistrement des choix.
Essaie port, port+1... ; renvoie le serveur, pas encore lancé.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#serve|controleurs.apercu.serve]]

### serve

```python
def serve(
    first: Path,
    find: Find,
    pindex: IndexImpressions,
    port: int,
    tok: tuple[dict[str, Carte], dict[tuple[str, str], Any], dict[str, dict[str, Any]]],
) -> None
```

Ligne : [src/controleurs/apercu.py:287](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/controleurs/apercu.py#L287)

```text
Lance le serveur de make_server, ouvre la page et tourne jusqu'à Ctrl+C.
```

**Utilisée par** : [[Projet/Code/controleurs.apercu#main|controleurs.apercu.main]]

## Tests

- `tests/test_apercu.py`
