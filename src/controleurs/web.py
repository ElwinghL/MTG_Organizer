"""web — l'atelier dans le navigateur : page locale (127.0.0.1) qui liste les decks.

Chaque deck de decklist/ et de originaux/ est montré avec son état (en cours : pas encore dans decklist/) et son
dernier passage (date et étape du rapport le plus récent dans rapports/). La page est faite de fichiers statiques
(src/vues/web/atelier/) ; le serveur (controleurs/serveur.py) ne fournit que des données JSON.

Utilisation :
    lanceur.py web                    ouvre la page ; Ctrl+C pour arrêter
    lanceur.py web --port 8800
"""

import argparse
from pathlib import Path

from controleurs import atelier as ca
from controleurs import serveur

WEB = Path(__file__).resolve().parent.parent / "vues" / "web"
STATIC = {
    "/": WEB / "atelier" / "index.html",
    "/atelier.css": WEB / "atelier" / "atelier.css",
    "/atelier.js": WEB / "atelier" / "atelier.js",
    "/commun.js": WEB / "commun.js",
}


def decks():
    """[{"nom", "en_cours", "passage": [date, étape] ou None}] de la page d'accueil."""
    return [{**d, "passage": ca.dernier_passage(d["nom"])} for d in ca.liste_decks()]


def get(chemin, _q):
    if chemin == "/api/decks":
        return decks()
    return None


def make_server(port):
    """Serveur de la page, pas encore lancé (port libre à partir de port)."""
    return serveur.creer(port, STATIC, get)


def parser():
    """Options de l'entrée « web » (leur aide est aussi celle du menu du lanceur)."""
    ap = argparse.ArgumentParser(
        prog="lanceur.py web", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--port", type=int, default=8766, metavar="N", help="Port du serveur local (défaut 8766)")
    return ap


def main(argv=None):
    args = parser().parse_args(argv)
    serveur.servir(make_server(args.port), "Atelier")
