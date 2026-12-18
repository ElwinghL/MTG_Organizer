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
Le fichier se trouve à côté de sets_config.json (même dossier config/). Un JSON invalide arrête les scripts.
"""
import json
import sys

import sets_config as sc

ALL_DECKS = ("terrains_bannis", "suggestions_bannies_partout")
PER_DECK = ("suggestions_bannies", "coeur", "terrains_exclus", "terrains_retires", "terrains_deverrouilles")
KEYS = ALL_DECKS + PER_DECK + ("planchers",)


def choix_file():
    """config/choix_cartes.json, à côté de sets_config.json : un test qui déplace l'un déplace l'autre."""
    return sc.CONFIG_FILE.with_name("choix_cartes.json")


def _read(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError:
        return {}                  # fichier absent
    except ValueError as e:        # ne jamais repartir de listes vides : une sauvegarde les écraserait
        sys.exit(f"{path} invalide ({e}) : corrige le fichier puis relance.")


def migrate():
    """Déplace une fois les choix rangés autrefois dans sets_config.json vers choix_cartes.json. Une même clé
    dans les deux fichiers : arrêt, sans rien toucher (à trancher à la main)."""
    old = _read(sc.CONFIG_FILE)
    moved = {k: old[k] for k in KEYS if k in old}
    if not moved:
        return
    new = _read(choix_file())
    both = sorted(set(moved) & set(new))
    if both:
        sys.exit(f"{', '.join(both)} : à la fois dans {sc.CONFIG_FILE} et {choix_file()} ; garde une seule "
                 f"version (dans {choix_file().name}), puis relance.")
    _write(choix_file(), {**new, **moved})
    _write(sc.CONFIG_FILE, {k: v for k, v in old.items() if k not in moved})
    print(f"Choix de cartes ({', '.join(moved)}) déplacés de {sc.CONFIG_FILE.name} vers {choix_file().name}.",
          flush=True)


def load_choix():
    """{clé : valeur} pour toutes les clés de KEYS (listes ou dicts vides si absentes). Entrées de mauvais type
    ignorées ; l'ancien format liste de « suggestions_bannies » arrête (impossible de savoir à quels decks)."""
    migrate()
    data = _read(choix_file())
    c = {k: [] for k in ALL_DECKS}
    c.update({k: {} for k in PER_DECK + ("planchers",)})
    try:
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
    except ValueError as e:
        sys.exit(f"{choix_file()} invalide ({e}) : corrige le fichier puis relance.")
    return c


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def save_choix(c):
    _write(choix_file(), c)


def _add(names, name):
    """Ajoute name à la liste si absente (casse ignorée) ; True si la liste a changé."""
    if name.lower() in {n.lower() for n in names}:
        return False
    names.append(name)
    return True


def _add_all(key, name):
    c = load_choix()
    if _add(c[key], name):
        save_choix(c)


def _add_deck(key, deck, name):
    c = load_choix()
    if _add(c[key].setdefault(deck, []), name):
        save_choix(c)


def ban_land(name):
    """Terrain banni de la manabase, pour tous les decks (touche b de l'écran des terrains)."""
    _add_all("terrains_bannis", name)


def ban_suggestion_all(name):
    """Carte bannie des suggestions de l'équilibrage, pour tous les decks (touche b)."""
    _add_all("suggestions_bannies_partout", name)


def ban_suggestion(deck, name):
    """Carte bannie des suggestions de l'équilibrage, pour ce deck seulement (touche e)."""
    _add_deck("suggestions_bannies", deck, name)


def exclude_land(deck, name):
    """Terrain plus jamais proposé en ajout pour ce deck, sans être banni des autres (touche e)."""
    _add_deck("terrains_exclus", deck, name)


def unlock_land(deck, name):
    """Terrain du deck verrouillé (règle de prudence) rendu remplaçable pour ce deck (touche d)."""
    _add_deck("terrains_deverrouilles", deck, name)


def retire_land(deck, name):
    """Terrain imposé (Urborg, Gond Gate..., ou plancher d'un basique) retiré de ce deck (touche r)."""
    _add_deck("terrains_retires", deck, name)


def mark_core(deck, name):
    """Carte du cœur de ce deck : jamais proposée au retrait par l'équilibrage (touche c)."""
    _add_deck("coeur", deck, name)


def unmark_core(deck, name):
    """Retire une carte du cœur de ce deck (touche c de l'écran « deck complet »)."""
    c = load_choix()
    names = c["coeur"].get(deck, [])
    keep = [n for n in names if n.lower() != name.lower()]
    if keep != names:
        c["coeur"][deck] = keep
        save_choix(c)


def set_floor(deck, name, n):
    """Plancher d'un basique fixé à la main pour ce deck (touche p de l'écran des terrains)."""
    c = load_choix()
    c["planchers"].setdefault(deck, {})[name] = n
    save_choix(c)
