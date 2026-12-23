"""web — l'atelier dans le navigateur : page locale (127.0.0.1) des decks et de leur fiche.

Accueil : chaque deck de decklist/ et de originaux/, avec son état (en cours : pas encore dans decklist/) et son
dernier passage (date et étape du rapport le plus récent dans rapports/), et le formulaire « Nouveau deck ».
Fiche d'un deck : commandant, buts, options et résumé de la liste ; chaque changement est vérifié puis enregistré
dans config/decks.json, comme dans l'atelier du terminal.
La page est faite de fichiers statiques (src/vues/web/atelier/) ; le serveur (controleurs/serveur.py) ne fournit
que des données JSON.

Utilisation :
    lanceur.py web                    ouvre la page ; Ctrl+C pour arrêter
    lanceur.py web --port 8800
"""

import argparse
import threading
from pathlib import Path

import atelier as at
from controleurs import atelier as ca
from controleurs import serveur

WEB = Path(__file__).resolve().parent.parent / "vues" / "web"
STATIC = {
    "/": WEB / "atelier" / "index.html",
    "/atelier.css": WEB / "atelier" / "atelier.css",
    "/atelier.js": WEB / "atelier" / "atelier.js",
    "/commun.js": WEB / "commun.js",
}
# champ envoyé par la page -> méthode de atelier.FicheSession
CHAMPS = {"commandant": "commandant", "but": "ajouter_but", "retirer": "retirer_but", "options": "options"}


def decks():
    """[{"nom", "en_cours", "passage": [date, étape] ou None}] de la page d'accueil."""
    return [{**d, "passage": ca.dernier_passage(d["nom"])} for d in ca.liste_decks()]


def deck_connu(nom):
    """nom, s'il est un deck de decklist/ ou de originaux/ ; il sert à construire des chemins de fichiers, un nom
    venu de la requête (../config/x) n'y passe donc jamais tel quel."""
    if nom not in {d["nom"] for d in ca.liste_decks()}:
        raise ValueError(f"deck inconnu : {nom}")
    return nom


def page_fiche(nom, f, find, message=""):
    """Fiche affichée : buts en texte (atelier.but_texte), résumé de la liste et dernier passage."""
    r = ca.resume(nom, find)
    return {
        "nom": nom,
        "commandant": f["commandant"],
        "buts": [at.but_texte(b) for b in f["buts"]],
        "options": f["options"],
        "resume": {"cartes": r["cartes"], "terrains": r["terrains"], "mv": round(at.mv_moyenne(r["mvs"]), 2)},
        "passage": ca.dernier_passage(nom),
        "message": message,
    }


def make_server(port, oracle, find):
    """Serveur de la page, pas encore lancé (port libre à partir de port) ; oracle, find : index partagé."""
    # config/decks.json est relu puis réécrit en entier à chaque changement : deux requêtes à la fois perdraient
    # l'une des deux fiches
    verrou = threading.Lock()

    def get(chemin, q):
        if chemin == "/api/decks":
            return decks()
        if chemin == "/api/fiche":
            nom = deck_connu(q["deck"])
            return page_fiche(nom, ca.fiche(nom, oracle, find), find)
        return None

    def post(chemin, data):
        if chemin == "/api/fiche":
            nom, methode = deck_connu(str(data["deck"])), CHAMPS[data["champ"]]
            valeur = int(data["valeur"]) if methode == "retirer_but" else str(data["valeur"])
            with verrou:
                s = at.FicheSession(nom, ca.fiche(nom, oracle, find), find, lambda f: ca.enregistrer(nom, f))
                ok = getattr(s, methode)(valeur)
            return {**page_fiche(nom, s.fiche, find, s.message), "ok": ok}
        if chemin == "/api/nouveau":
            with verrou:
                existants = [d["nom"] for d in ca.liste_decks()]
                nom, f = at.nouveau_deck(str(data["nom"]), str(data["commandant"]), existants, find)
                ca.creer(nom, f)
            return {"nom": nom}
        return None

    return serveur.creer(port, STATIC, get, post)


def parser():
    """Options de l'entrée « web » (leur aide est aussi celle du menu du lanceur)."""
    ap = argparse.ArgumentParser(
        prog="lanceur.py web", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--port", type=int, default=8766, metavar="N", help="Port du serveur local (défaut 8766)")
    return ap


def main(argv=None):
    args = parser().parse_args(argv)
    ca.migrer_si_absent()
    print("Chargement de l'index (noms de cartes)...", flush=True)
    oracle, _alias, find = ca.index()
    serveur.servir(make_server(args.port, oracle, find), "Atelier")
