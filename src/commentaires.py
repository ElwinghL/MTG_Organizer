"""
commentaires.py : commentaires sur une carte au sein d'un deck, gardés hors des listes (config/commentaires.json)
pour survivre aux régénérations de decklist/ et du vault.

Structure : {"<deck>": {"<Carte>": ["Commentaire", ...]}}, deck = nom du fichier sans .txt (comme choix_cartes.json),
carte = nom Scryfall, retrouvée sans casse : l'appelant résout d'abord les noms de la decklist (alias Universes
Beyond, faces) en noms Scryfall, sinon une carte présente sous un autre nom paraîtrait sortie du deck.
Une carte sortie du deck garde ses commentaires (hors_du_deck les signale).
Modèle pur : la lecture et l'écriture du fichier sont l'affaire des contrôleurs.
"""

from collections.abc import Iterable

# structure du fichier (docstring) : commentaires par carte, par deck
type Commentaires = dict[str, dict[str, list[str]]]

LONGUEUR_MAX = 1000  # un commentaire est une note sur la carte, pas un texte collé par erreur (page web)


def valider(data: object) -> None:
    """ValueError avec un message lisible si data n'a pas la structure attendue ; un fichier invalide arrête les
    scripts au lieu d'être réécrit."""
    if not isinstance(data, dict):
        raise ValueError('attendu un objet {"<deck>": {"<Carte>": ["commentaire", ...]}}')
    for deck, cartes in data.items():
        if not isinstance(cartes, dict):
            raise ValueError(f'deck « {deck} » : attendu un objet {{"<Carte>": [...]}}')
        vus: set[str] = set()
        for carte, textes in cartes.items():
            if carte.lower() in vus:  # deux clés au même nom (casse) : laquelle afficher ?
                raise ValueError(f"deck « {deck} » : carte « {carte} » en double (casse différente)")
            vus.add(carte.lower())
            if not isinstance(textes, list) or not all(isinstance(t, str) and t.strip() for t in textes):
                raise ValueError(f"deck « {deck} », carte « {carte} » : attendu une liste de textes non vides")


def _cle(cartes: dict[str, list[str]], carte: str) -> str:
    """Clé de la carte dans le deck telle qu'écrite dans le fichier, sinon le nom donné."""
    return next((k for k in cartes if k.lower() == carte.lower()), carte)


def de_la_carte(data: Commentaires, deck: str, carte: str) -> list[str]:
    """Commentaires d'une carte dans un deck (liste vide s'il n'y en a pas)."""
    cartes = data.get(deck, {})
    return list(cartes.get(_cle(cartes, carte), []))


def par_deck(data: Commentaires, carte: str) -> dict[str, list[str]]:
    """{deck : commentaires} d'une carte, pour sa note du vault."""
    return {d: c for d in sorted(data) if (c := de_la_carte(data, d, carte))}


def ajouter(data: Commentaires, deck: str, carte: str, texte: str) -> Commentaires:
    """Nouvelle structure avec le commentaire ajouté (data n'est pas modifié) ; un doublon n'est pas ajouté."""
    texte = texte.strip()
    if not texte:
        raise ValueError("commentaire vide")
    if len(texte) > LONGUEUR_MAX:
        raise ValueError(f"commentaire trop long ({len(texte)} caractères, {LONGUEUR_MAX} au plus)")
    cartes = dict(data.get(deck, {}))
    cle = _cle(cartes, carte)
    textes = cartes.get(cle, [])
    cartes[cle] = textes if texte in textes else textes + [texte]
    return {**data, deck: cartes}


def retirer(data: Commentaires, deck: str, carte: str, texte: str) -> Commentaires:
    """Nouvelle structure sans ce commentaire ; une carte ou un deck sans commentaire disparaît du fichier. L'ordre
    des decks est gardé : le fichier ne change que là où le commentaire est retiré."""
    texte = texte.strip()
    cartes = dict(data.get(deck, {}))
    cle = _cle(cartes, carte)
    if texte not in cartes.get(cle, []):
        raise ValueError(f"deck « {deck} », carte « {carte} » : commentaire introuvable")
    reste = [t for t in cartes[cle] if t != texte]
    if reste:
        cartes[cle] = reste
    else:
        del cartes[cle]
    return {d: (cartes if d == deck else c) for d, c in data.items() if d != deck or cartes}


def hors_du_deck(data: Commentaires, deck: str, noms: Iterable[str]) -> list[str]:
    """Cartes commentées du deck absentes de noms, les noms Scryfall des cartes du deck (cartes sorties du deck :
    commentaires gardés)."""
    presentes = {n.lower() for n in noms}
    return sorted(c for c in data.get(deck, {}) if c.lower() not in presentes)
