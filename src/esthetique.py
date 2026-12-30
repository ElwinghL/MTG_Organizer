"""Réglages esthétiques des impressions (clé « esthetique » de config/sets_config.json) : pour chaque critère
(bordure, cadre...), les valeurs que l'utilisateur favorise, accepte, prend en second choix, écarte (dernier
recours), prend en tout dernier recours ou n'utilise jamais. Le niveau d'une impression est le pire de ses
critères ; homogeneise_sets.py range les impressions par niveau, apercu_prints.py les colore, vault_obsidian.py
choisit les jetons avec.

Familles de cartes : « cartes » (toutes), « terrains », « basiques » (terrains de base), « artefacts » (artéfacts
et enchantements non-créatures), « cailloux » (artéfacts qui produisent du mana). Une famille ne donne que ce
qu'elle change par rapport à sa famille parente (basiques < terrains < cartes, cailloux < artefacts < cartes),
valeur par valeur. Clés d'une famille, en plus des critères :
  sets      : {set: {critère: niveaux}} : réglages propres aux impressions de ce set ;
  favoris   : sets privilégiés pour la famille, dans l'ordre ; « * » marque la place des favoris globaux ; une
              entrée {"sets": [...], "si": {critère: valeur}} ne vaut que pour les impressions qui ont ces valeurs,
              et ces impressions passent alors outre tous les critères (style imposé) ;
  favoris_acceptent_tout : les sets favoris globaux prennent toutes les impressions sauf « dernier » et « jamais ».
"""

from collections.abc import Callable, Iterable
from typing import Any

# impression (scryfall_bulk.build_shared), bloc « esthetique » validé ou un de ses réglages
type Dico = dict[str, Any]

NIVEAUX = ("favoriser", "accepter", "second", "ecarter", "dernier", "jamais")
# rang dans le classement : 2 est la place des sets bannis (entre second choix et dernier recours)
RANG = {"favoriser": 0, "accepter": 0, "second": 1, "ecarter": 3, "dernier": 4, "jamais": 5}
BANNI = 2
FAMILLES = {
    "cartes": None,
    "terrains": "cartes",
    "basiques": "terrains",
    "artefacts": "cartes",
    "cailloux": "artefacts",
}


def _oui(v: object) -> list[str]:
    return ["oui" if v else "non"]


def _foil_seul(p: Dico) -> bool:
    finishes = p.get("finishes") or []
    return bool(finishes) and "nonfoil" not in finishes


# critère -> valeurs d'une impression (champs de scryfall_bulk.build_shared)
CRITERES: dict[str, Callable[[Dico], list[Any]]] = {
    "bordure": lambda p: [p.get("border_color")],
    "cadre": lambda p: [p.get("frame")],
    "effets": lambda p: list(p.get("frame_effects") or ()),
    "promos": lambda p: list(p.get("promo_types") or ()),
    "full_art": lambda p: _oui(p.get("full_art")),
    "textless": lambda p: _oui(p.get("textless")),
    "foil_seul": lambda p: _oui(_foil_seul(p)),
    "numerique": lambda p: _oui(p.get("digital")),
    "types_de_set": lambda p: [p.get("set_type")],
}
# défauts d'un nouvel utilisateur : seulement ce qui n'est pas du papier (numérique) ou illisible pour tous (cadre
# futuriste de Future Sight, ex. Spellwild Ouphe FUT 151)
DEFAUTS = {"cartes": {"cadre": {"jamais": ["future"]}, "numerique": {"jamais": ["oui"]}}}


def _texte(v: object, quoi: str) -> str:
    if not isinstance(v, str) or not v:
        raise ValueError(f"{quoi} : texte attendu, trouvé {v!r}")
    return v.lower()


def _niveaux(data: object, quoi: str) -> dict[str, list[str]]:
    """{niveau: [valeurs]} validé ; une valeur citée à deux niveaux est une erreur (lequel garder ?)."""
    if not isinstance(data, dict):
        raise ValueError(f"{quoi} : objet {{niveau: [valeurs]}} attendu")
    out: dict[str, list[str]] = {}
    vu: dict[str, str] = {}
    for niv, vals in data.items():
        if niv not in NIVEAUX:
            raise ValueError(f"{quoi} : niveau inconnu « {niv} » (niveaux : {', '.join(NIVEAUX)})")
        if not isinstance(vals, list):
            raise ValueError(f"{quoi}.{niv} : liste de valeurs attendue")
        out[niv] = []
        for brut in vals:
            v = _texte(brut, f"{quoi}.{niv}")
            if v in vu:
                raise ValueError(f"{quoi} : « {v} » est à la fois {vu[v]} et {niv}")
            vu[v] = niv
            out[niv].append(v)
    return out


def _criteres(data: object, quoi: str, autres: Iterable[str] = ()) -> Dico:
    if not isinstance(data, dict):
        raise ValueError(f"{quoi} : objet attendu")
    out: Dico = {}
    for k, v in data.items():
        if k in CRITERES:
            out[k] = _niveaux(v, f"{quoi}.{k}")
        elif k not in autres:
            raise ValueError(f"{quoi} : clé inconnue « {k} » (critères : {', '.join(CRITERES)})")
    return out


def _favori(e: object, quoi: str) -> str | Dico:
    if isinstance(e, str):
        return _texte(e, quoi)
    if not isinstance(e, dict) or set(e) != {"sets", "si"} or not isinstance(e["sets"], list) or not e["sets"]:
        raise ValueError(f'{quoi} : code de set, ou {{"sets": [...], "si": {{critère: valeur}}}}')
    si = e["si"]
    if not isinstance(si, dict) or not si or set(si) - set(CRITERES):
        raise ValueError(f"{quoi}.si : {{critère: valeur}} attendu (critères : {', '.join(CRITERES)})")
    return {"sets": [_texte(s, f"{quoi}.sets") for s in e["sets"]], "si": {k: _texte(v, quoi) for k, v in si.items()}}


def normalise(data: object) -> Dico:
    """Bloc « esthetique » validé (valeurs en minuscules). Famille, critère ou niveau inconnu : ValueError,
    comme le reste de la config (un réglage ignoré en silence serait perdu à la sauvegarde suivante)."""
    if not isinstance(data, dict):
        raise ValueError("« esthetique » doit être un objet {famille: réglages}")
    out: Dico = {}
    for fam, regl in data.items():
        if fam not in FAMILLES:
            raise ValueError(f"esthetique : famille inconnue « {fam} » (familles : {', '.join(FAMILLES)})")
        quoi = f"esthetique.{fam}"
        f = _criteres(regl, quoi, ("sets", "favoris", "favoris_acceptent_tout"))
        if "sets" in regl:
            if not isinstance(regl["sets"], dict):
                raise ValueError(f"{quoi}.sets : objet {{set: critères}} attendu")
            f["sets"] = {_texte(s, f"{quoi}.sets"): _criteres(c, f"{quoi}.sets.{s}") for s, c in regl["sets"].items()}
        if "favoris" in regl:
            if not isinstance(regl["favoris"], list):
                raise ValueError(f"{quoi}.favoris : liste attendue")
            f["favoris"] = [_favori(e, f"{quoi}.favoris") for e in regl["favoris"]]
        if "favoris_acceptent_tout" in regl:
            if not isinstance(regl["favoris_acceptent_tout"], bool):
                raise ValueError(f"{quoi}.favoris_acceptent_tout : true ou false")
            f["favoris_acceptent_tout"] = regl["favoris_acceptent_tout"]
        out[fam] = f
    return out


def famille(type_line: str, *, produit_du_mana: bool = False) -> str:
    """Famille d'une carte d'après sa ligne de type (face avant)."""
    if "Land" in type_line:
        return "basiques" if "Basic" in type_line else "terrains"
    if "Creature" not in type_line and ("Artifact" in type_line or "Enchantment" in type_line):
        return "cailloux" if produit_du_mana and "Artifact" in type_line else "artefacts"
    return "cartes"


class Regles:
    """Réglages esthétiques appliqués : niveau d'une impression, favoris d'une famille."""

    def __init__(self, esth: Dico) -> None:
        """esth : bloc « esthetique » de la config, déjà validé (normalise)."""
        self.esth = esth
        self._tables: dict[tuple[str, str | None], dict[str, dict[Any, tuple[int, int]]]] = {}

    def _chaine(self, fam: str | None) -> list[str]:
        out: list[str] = []
        while fam:
            out.insert(0, fam)
            fam = FAMILLES[fam]
        return out

    def table(self, fam: str, set_code: str | None) -> dict[str, dict[Any, tuple[int, int]]]:
        """{critère: {valeur: (rang, faveur)}} pour une impression de ce set dans cette famille."""
        cle = (fam, set_code)
        if cle not in self._tables:
            t: dict[str, dict[Any, tuple[int, int]]] = {c: {} for c in CRITERES}
            chaine = [self.esth.get(f, {}) for f in self._chaine(fam)]
            for regl in chaine + [f.get("sets", {}).get(set_code, {}) for f in chaine]:
                for crit in CRITERES:
                    for niv, vals in regl.get(crit, {}).items():
                        for i, v in enumerate(vals):
                            t[crit][v] = (RANG[niv], len(vals) - i if niv == "favoriser" else 0)
            self._tables[cle] = t
        return self._tables[cle]

    def niveau(self, p: Dico, fam: str) -> tuple[int, int, str | None]:
        """(rang, faveur, raison) : rang du pire critère (0 favorisé ou accepté ... 5 jamais), somme des faveurs
        (plus haut = mieux, pour départager), et « critère valeur » qui donne le rang (None si accepté)."""
        t = self.table(fam, p.get("set"))
        rang, faveur = 0, 0
        raison: str | None = None
        for crit, valeurs in CRITERES.items():
            for v in valeurs(p):
                r, f = t[crit].get(v) or t[crit].get("*") or (0, 0)
                faveur += f
                if r > rang:
                    rang, raison = r, f"{crit} {v}"
        return rang, faveur, raison

    def favoris(self, fam: str) -> list[str | Dico]:
        """Favoris de la famille (sans héritage : la famille donne sa liste entière), « * » par défaut."""
        return self.esth.get(fam, {}).get("favoris", ["*"])

    def favoris_acceptent_tout(self, fam: str) -> bool:
        """Les sets favoris globaux prennent-ils toute impression de la famille, sauf « dernier » et « jamais » ? Le
        réglage de la famille la plus proche décide (elle, puis ses parentes) ; aucun : oui."""
        for f in reversed(self._chaine(fam)):
            if "favoris_acceptent_tout" in self.esth.get(f, {}):
                return self.esth[f]["favoris_acceptent_tout"]
        return True

    def style(self, p: Dico, fam: str) -> bool:
        """L'impression répond à une entrée conditionnelle des favoris de la famille (style imposé)."""
        return any(
            isinstance(e, dict) and p.get("set") in e["sets"] and all(v in CRITERES[c](p) for c, v in e["si"].items())
            for e in self.favoris(fam)
        )


def regler(esth: Dico, fam: str, crit: str, valeur: str, niveau: str | None) -> Dico:
    """Copie de esth où la valeur du critère a ce niveau dans cette famille (niveau None : plus citée, elle hérite
    de la famille parente). Une liste ou un critère vidé disparaît. Résultat validé par normalise."""
    if fam not in FAMILLES or crit not in CRITERES or (niveau is not None and niveau not in NIVEAUX):
        raise ValueError(f"réglage inconnu : {fam} / {crit} / {niveau}")
    valeur = _texte(valeur, "valeur")
    out = {f: dict(r) for f, r in esth.items()}
    niveaux = {n: [v for v in vals if v != valeur] for n, vals in out.get(fam, {}).get(crit, {}).items()}
    if niveau:
        niveaux.setdefault(niveau, []).append(valeur)
    niveaux = {n: vals for n, vals in niveaux.items() if vals}
    famille_ = out.setdefault(fam, {})
    if niveaux:
        famille_[crit] = niveaux
    else:
        famille_.pop(crit, None)
    if not famille_:
        del out[fam]
    return normalise(out)


def valeurs_connues(oracle: dict[str, Dico]) -> dict[str, list[Any]]:
    """{critère: valeurs triées} rencontrées dans les impressions de l'index (pour l'écran de réglage)."""
    out: dict[str, set[Any]] = {c: set() for c in CRITERES}
    for info in oracle.values():
        for p in info.get("prints", ()):
            for c, f in CRITERES.items():
                out[c].update(v for v in f(p) if v)
    return {
        c: sorted(v | ({"oui", "non"} if c in ("full_art", "textless", "foil_seul", "numerique") else set()))
        for c, v in out.items()
    }
