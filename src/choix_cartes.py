"""
choix_cartes.py : tes choix de cartes, gardés d'un lancement à l'autre, dans config/choix_cartes.json.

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
ALL_DECKS = ("terrains_bannis", "suggestions_bannies_partout")
PER_DECK = ("suggestions_bannies", "coeur", "terrains_exclus", "terrains_retires", "terrains_deverrouilles")
KEYS = ALL_DECKS + PER_DECK + ("planchers",)


def normalise(data):
    """{clé : valeur} pour toutes les clés de KEYS (listes ou dicts vides si absentes), depuis le JSON lu. Entrées de
    mauvais type ignorées ; ValueError pour l'ancien format liste de « suggestions_bannies » (impossible de savoir à
    quels decks) ou un plancher non entier."""
    c = {k: [] for k in ALL_DECKS}
    c.update({k: {} for k in PER_DECK + ("planchers",)})
    for k in ALL_DECKS:
        if isinstance(data.get(k), list):
            c[k] = [str(x) for x in data[k]]
    if isinstance(data.get("suggestions_bannies"), list) and data["suggestions_bannies"]:
        raise ValueError("« suggestions_bannies » est par deck : {\"<deck>\": [\"Carte\", ...]} ; "
                         "range ces noms sous les decks voulus")
    for k in PER_DECK:
        if isinstance(data.get(k), dict):
            c[k] = {str(d): [str(x) for x in v] for d, v in data[k].items() if isinstance(v, list)}
    if isinstance(data.get("planchers"), dict):
        c["planchers"] = {str(d): {str(b): int(n) for b, n in v.items()} for d, v in data["planchers"].items()
                          if isinstance(v, dict)}
    return c


def _add(names, name):
    """Ajoute name à la liste si absente (casse ignorée) ; True si la liste a changé."""
    if name.lower() in {n.lower() for n in names}:
        return False
    names.append(name)
    return True


def ajouter_partout(c, key, name):
    """Choix valable pour tous les decks ; True si les choix ont changé."""
    return _add(c[key], name)


def ajouter_au_deck(c, key, deck, name):
    """Choix de ce deck seulement ; True si les choix ont changé."""
    return _add(c[key].setdefault(deck, []), name)


def retirer_du_coeur(c, deck, name):
    """Sort une carte du cœur de ce deck (casse ignorée) ; True si les choix ont changé."""
    names = c["coeur"].get(deck, [])
    keep = [n for n in names if n.lower() != name.lower()]
    if keep == names:
        return False
    c["coeur"][deck] = keep
    return True


def fixer_plancher(c, deck, name, n):
    """Plancher d'un basique pour ce deck ; toujours écrit (True), comme avant."""
    c["planchers"].setdefault(deck, {})[name] = n
    return True
