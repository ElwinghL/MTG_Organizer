"""mtgjson.py — complément MTGJSON de l'index Scryfall : ce que Scryfall ne donne pas.

  - saltiness EDHREC (edhrecSaltiness d'AtomicCards : à quel point la carte frustre la table, 0 à ~3) ;
  - decks Commander officiels où la carte apparaît (DeckList + un fichier par deck) ;
  - nom français de la carte et sous-types de créature français de sa ligne de type imprimée (foreignData) : le
    joueur peut taper « Anneau solaire » ou « des ours », les outils gardent le nom Scryfall.

Le complément tient dans scryfall_data/mtgjson_complement.json (clé = nom Scryfall en minuscules) ; il est
téléchargé et lu par controleurs/donnees.py (ensure_complement, load_complement). Ce module le construit
(build_complement) et le fusionne à l'oracle (merge) : les outils trouvent c["salt"], c["decks_officiels"],
c["nom_fr"] et c["types_fr"] dans l'oracle, et les noms français parmi les alias.
Source : https://mtgjson.com/api/v5/ (licence MIT).
"""

import re

FORMAT = 2  # 2 : noms et sous-types français ; un complément d'un format plus ancien est reconstruit
PART_MIN = 0.9  # part des cartes où un sous-type français traduit le même type anglais pour qu'il compte


def _francais(face):
    return next((x for x in face.get("foreignData", ()) if x.get("language") == "French"), None)


def _sous_types_fr(face, fr):
    """[[type français, type anglais]] de la ligne de type d'une créature, appariés dans l'ordre ; [] si les deux
    lignes n'ont pas autant de sous-types (« Créature : elfe druide » ancien, texte rangé dans le type...)."""
    if "Creature" not in face.get("type", "") or "—" not in face["type"] or ":" not in fr.get("type", ""):
        return []
    en = face["type"].split("—", 1)[1].split()
    # « Créature : humain et sorcier » ; « - humain » : tiret parasite de certaines impressions
    frs = [w.strip(" -").lower() for w in re.split(r"\s+et\s+|,", fr["type"].split(":", 1)[1]) if w.strip(" -")]
    return [list(p) for p in zip(frs, en, strict=True)] if len(frs) == len(en) else []


def build_complement(atomic, decks):
    """atomic : data d'AtomicCards {nom: [faces]} ; decks : [(entrée de DeckList, data du deck)].
    Renvoie {nom en minuscules: {"salt": float, "decks": [[nom, code, date]], "fr": nom français, "types_fr":
    [[fr, en]]}} (clés absentes si inconnues)."""
    out = {}
    for name, faces in atomic.items():
        e = {}
        if faces[0].get("edhrecSaltiness") is not None:
            e["salt"] = faces[0]["edhrecSaltiness"]
        fr = _francais(faces[0])
        if fr:
            e["fr"] = fr["name"]
            if paires := [p for f in faces if (x := _francais(f)) for p in _sous_types_fr(f, x)]:
                e["types_fr"] = paires
        if e:
            out[name.lower()] = e
    for meta, deck in sorted(decks, key=lambda d: d[0]["releaseDate"]):
        names = {c["name"].lower() for part in ("commander", "mainBoard") for c in deck.get(part, ())}
        for n in names:
            out.setdefault(n, {}).setdefault("decks", []).append([meta["name"], meta["code"], meta["releaseDate"]])
    return out


def merge(oracle, data, alias=None):
    """Ajoute c["salt"], c["decks_officiels"], c["nom_fr"] et c["types_fr"] aux cartes de l'oracle ; data : le
    complément {"version", "cartes"} (lu par controleurs/donnees.py). alias : les noms français y sont ajoutés (nom
    entier et face avant), sauf un nom déjà carte ou alias (« Dragon » français d'une carte, nom anglais d'une
    autre) et un nom porté par deux cartes : find ne doit jamais rendre une autre carte que celle qu'il rendait."""
    front = {k.split(" // ")[0]: c for k, c in oracle.items()}
    noms_fr = {}
    for key, extra in data["cartes"].items():
        # meld (« Bruna, the Fading Light // Brisela... »), Omen, noms doublés : MTGJSON joint des faces que
        # Scryfall n'a pas dans le nom ; la face avant désigne la carte
        c = oracle.get(key) or front.get(key.split(" // ")[0])
        if c is not None:
            if "salt" in extra:
                c["salt"] = extra["salt"]
            if "decks" in extra:
                c["decks_officiels"] = extra["decks"]
            if "fr" in extra:
                c["nom_fr"] = extra["fr"]
                fr = extra["fr"].lower()
                for n in {fr, fr.split(" // ")[0]}:
                    noms_fr.setdefault(n, set()).add(c["name"].lower())
            if "types_fr" in extra:
                c["types_fr"] = extra["types_fr"]
    if alias is not None:
        for n, cles in noms_fr.items():
            if len(cles) == 1 and n not in oracle and n not in alias:
                alias[n] = next(iter(cles))


def types_fr(oracle):
    """{type de créature français : type anglais} tiré des c["types_fr"] de l'oracle ; gardé seulement si au moins
    PART_MIN des cartes le traduisent ainsi (« elfe » : Elf 411 fois, Barbarian une fois ; « légende » : dix types,
    écarté)."""
    vus = {}
    for c in oracle.values():
        for fr, en in c.get("types_fr", ()):
            vus.setdefault(fr, {}).setdefault(en, 0)
            vus[fr][en] += 1
    out = {}
    for fr, compte in vus.items():
        en, n = max(compte.items(), key=lambda x: x[1])
        if n >= PART_MIN * sum(compte.values()):
            out[fr] = en
    return out
