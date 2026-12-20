"""
mtgjson.py — complément MTGJSON de l'index Scryfall : ce que Scryfall ne donne pas.

  - saltiness EDHREC (edhrecSaltiness d'AtomicCards : à quel point la carte frustre la table, 0 à ~3) ;
  - decks Commander officiels où la carte apparaît (DeckList + un fichier par deck).

Le complément tient dans scryfall_data/mtgjson_complement.json (clé = nom Scryfall en minuscules) ; il est
téléchargé et lu par controleurs/donnees.py (ensure_complement, load_complement). Ce module le construit
(build_complement) et le fusionne à l'oracle (merge) : les outils trouvent c["salt"] et c["decks_officiels"]
dans l'oracle.
Source : https://mtgjson.com/api/v5/ (licence MIT).
"""


def build_complement(atomic, decks):
    """atomic : data d'AtomicCards {nom: [faces]} ; decks : [(entrée de DeckList, data du deck)].
    Renvoie {nom en minuscules: {"salt": float, "decks": [[nom, code, date]]}} (clés absentes si inconnues)."""
    out = {}
    for name, faces in atomic.items():
        salt = faces[0].get("edhrecSaltiness")
        if salt is not None:
            out[name.lower()] = {"salt": salt}
    for meta, deck in sorted(decks, key=lambda d: d[0]["releaseDate"]):
        names = {c["name"].lower() for part in ("commander", "mainBoard") for c in deck.get(part, ())}
        for n in names:
            out.setdefault(n, {}).setdefault("decks", []).append([meta["name"], meta["code"], meta["releaseDate"]])
    return out


def merge(oracle, data):
    """Ajoute c["salt"] et c["decks_officiels"] aux cartes de l'oracle ; data : le complément {"version", "cartes"}
    (lu par controleurs/donnees.py)."""
    front = {k.split(" // ")[0]: c for k, c in oracle.items()}
    for key, extra in data["cartes"].items():
        # meld (« Bruna, the Fading Light // Brisela... »), Omen, noms doublés : MTGJSON joint des faces que
        # Scryfall n'a pas dans le nom ; la face avant désigne la carte
        c = oracle.get(key) or front.get(key.split(" // ")[0])
        if c is not None:
            if "salt" in extra:
                c["salt"] = extra["salt"]
            if "decks" in extra:
                c["decks_officiels"] = extra["decks"]
