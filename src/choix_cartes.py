"""choix_cartes.py : tes choix de cartes, gardés d'un lancement à l'autre, dans config/choix_cartes.json.

Tous les decks :
  terrains_bannis              terrains jamais gardés ni proposés (écran des terrains, touche b)
  suggestions_bannies_partout  cartes jamais suggérées par l'équilibrage (écran d'équilibrage, touche b)
Par deck ({"<deck>": ...}, nom du fichier sans .txt) :
  suggestions_bannies     jamais suggérées pour ce deck (équilibrage, touche e)
  coeur                   jamais proposées au retrait (équilibrage, touche c)
  terrains_exclus         jamais proposés en ajout (terrains, touche e)
  terrains_retires        imposés retirés de ce deck (terrains, touche r)
  terrains_deverrouilles  terrains verrouillés rendus remplaçables (terrains, touche d)
  planchers               {basique : n}, plancher fixé à la main (terrains, touche p)

Les impressions (sets favoris, interdits, bannis, impressions et jetons choisis) restent dans sets_config.json.
Le fichier se trouve à côté de sets_config.json (même dossier config/), lu et écrit par controleurs/config.py ;
ce module travaille sur le dict des choix.
"""

from typing import Any

# les choix lus par normalise : clés de KEYS et clés inconnues gardées
type Choix = dict[str, Any]

ALL_DECKS = ("terrains_bannis", "suggestions_bannies_partout")
PER_DECK = ("suggestions_bannies", "coeur", "terrains_exclus", "terrains_retires", "terrains_deverrouilles")
KEYS = ALL_DECKS + PER_DECK + ("planchers",)


def _textes(v: object) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def _planchers(v: object) -> bool:
    return isinstance(v, dict) and all(type(n) is int for n in v.values())  # bool exclu (True vaut 1)


def normalise(data: object) -> Choix:
    """{clé : valeur} pour toutes les clés de KEYS (listes ou dicts vides si absentes), depuis le JSON lu. Une valeur
    mal typée lève ValueError (l'ignorer la ferait effacer par la sauvegarde suivante), comme l'ancien format liste de
    « suggestions_bannies » (impossible de savoir à quels decks). Les clés inconnues sont gardées telles quelles."""
    if not isinstance(data, dict):
        raise ValueError("le fichier doit contenir un objet JSON {...}")
    c = {k: v for k, v in data.items() if k not in KEYS}
    c.update({k: [] for k in ALL_DECKS})
    c.update({k: {} for k in PER_DECK + ("planchers",)})
    for k in ALL_DECKS:
        if k in data:
            if not _textes(data[k]):
                raise ValueError(f'« {k} » doit être une liste de noms de cartes : ["Carte", ...]')
            c[k] = list(data[k])
    if data.get("suggestions_bannies") == []:  # ancien format, vide : rien à ranger
        data = {k: v for k, v in data.items() if k != "suggestions_bannies"}
    if isinstance(data.get("suggestions_bannies"), list):
        raise ValueError(
            '« suggestions_bannies » est par deck : {"<deck>": ["Carte", ...]} ; range ces noms sous les decks voulus'
        )
    for k in PER_DECK:
        if k in data:
            v = data[k]
            bad = [d for d, x in v.items() if not _textes(x)] if isinstance(v, dict) else [k]
            if bad:
                raise ValueError(
                    f'« {k} » : {bad[0]} doit valoir une liste de noms de cartes ({{"<deck>": ["Carte", ...]}})'
                )
            c[k] = {d: list(x) for d, x in v.items()}
    if "planchers" in data:
        v = data["planchers"]
        bad = [d for d, x in v.items() if not _planchers(x)] if isinstance(v, dict) else ["planchers"]
        if bad:
            raise ValueError(f'« planchers » : {bad[0]} doit valoir {{"<basique>": nombre entier}}')
        c["planchers"] = {d: dict(x) for d, x in v.items()}
    return c


def _add(names: list[str], name: str) -> bool:
    """Ajoute name à la liste si absente (casse ignorée) ; True si la liste a changé."""
    if name.lower() in {n.lower() for n in names}:
        return False
    names.append(name)
    return True


def ajouter_partout(c: Choix, key: str, name: str) -> bool:
    """Choix valable pour tous les decks ; True si les choix ont changé."""
    return _add(c[key], name)


def ajouter_au_deck(c: Choix, key: str, deck: str, name: str) -> bool:
    """Choix de ce deck seulement ; True si les choix ont changé."""
    return _add(c[key].setdefault(deck, []), name)


def retirer_du_coeur(c: Choix, deck: str, name: str) -> bool:
    """Sort une carte du cœur de ce deck (casse ignorée) ; True si les choix ont changé."""
    names = c["coeur"].get(deck, [])
    keep = [n for n in names if n.lower() != name.lower()]
    if keep == names:
        return False
    c["coeur"][deck] = keep
    return True


def fixer_plancher(c: Choix, deck: str, name: str, n: int) -> bool:
    """Plancher d'un basique pour ce deck ; toujours écrit (True), comme avant."""
    c["planchers"].setdefault(deck, {})[name] = n
    return True
