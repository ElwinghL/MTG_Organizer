"""historique.py : ce que les choix passés (journal des choix, journal_choix.py) disent d'une carte pour un deck.

Les suggestions de l'équilibrage s'en servent pour monter ou descendre une carte, jamais pour l'exclure (seules les
bannies le sont). Decks semblables : le deck lui-même, ou un deck qui partage un style (--style) ou un type tribal
(--tribal). Les couleurs seules ne comptent pas : un deck rejoué souvent (vert) étendait ses choix à tous les decks
verts.
"""

import argparse
from collections import Counter
from typing import Any

SEUIL = 3  # décisions sur la carte dans des decks semblables avant d'agir, avec un solde net non nul

# (sens, action) -> +1 : la carte est voulue dans le deck ; -1 : refusée. Le sens compte : un retrait coché retire
# la carte (refusée), un retrait laissé décoché la garde (voulue)
SIGNE: dict[tuple[Any, Any], int] = {
    ("ajout", "cochee"): 1,
    ("ajout", "ignoree"): -1,
    ("ajout", "bannie"): -1,
    ("ajout", "exclue"): -1,
    ("retrait", "cochee"): -1,
    ("retrait", "retiree"): -1,
    ("retrait", "bannie"): -1,
    ("retrait", "ignoree"): 1,
    ("retrait", "coeur"): 1,
}
# sessions écrites avant --style : options booléennes, lues comme les styles qui les ont remplacées
ANCIENS_STYLES = {"landfall": "landfall", "perte_vie": "lifeloss", "gain_vie": "lifegain"}


def _profil(options: dict[str, Any] | None) -> tuple[set[str], set[str]]:
    o = options or {}
    styles = set(o.get("style") or []) | {s for k, s in ANCIENS_STYLES.items() if o.get(k)}
    return styles, {t.strip().lower() for t in o.get("tribal") or [] if t.strip()}


def _origine(session: dict[str, Any], deck: str, styles: set[str], tribal: set[str]) -> str | None:
    """D'où vient le signal d'une session pour ce deck (texte de la raison), ou None : deck pas semblable."""
    if session["deck"] == deck:
        return "ce deck"
    s, t = _profil(session.get("options"))
    if s & styles:
        return "les decks " + ", ".join(sorted(s & styles))
    if t & tribal:
        return "les decks tribal " + ", ".join(x.capitalize() for x in sorted(t & tribal))
    return None


def signaux(lignes: list[dict[str, Any]], deck: str, opts: argparse.Namespace) -> dict[str, tuple[int, str]]:
    """{nom de carte en minuscules : (+1 ou -1, raison)} pour le deck (son nom de fichier sans extension) et ses
    options (--style, --tribal). lignes : le journal lu (dicts, format de journal_choix.py)."""
    styles, tribal = _profil(vars(opts))
    origines: dict[str, str] = {}
    for x in lignes:
        if x["type"] == "session" and (o := _origine(x, deck, styles, tribal)):
            origines[x["id"]] = o
    votes: dict[str, list[tuple[int, str]]] = {}
    for x in lignes:
        signe = SIGNE.get((x.get("sens"), x.get("action")))
        if x["type"] == "choix" and signe and x["session"] in origines:
            votes.setdefault(x["carte"].lower(), []).append((signe, origines[x["session"]]))
    out: dict[str, tuple[int, str]] = {}
    for carte, v in votes.items():
        net = sum(s for s, _ in v)
        if len(v) >= SEUIL and net:
            signe = 1 if net > 0 else -1
            origine = Counter(o for s, o in v if s == signe).most_common(1)[0][0]
            out[carte] = (signe, f"souvent {'choisie' if signe > 0 else 'refusée'} pour {origine}")
    return out
