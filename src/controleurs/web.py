"""web — l'atelier dans le navigateur : page locale (127.0.0.1) des decks et de leur fiche.

Accueil : chaque deck de decklist/ et de originaux/, avec son état (en cours : pas encore dans decklist/) et son
dernier passage (date et étape du rapport le plus récent dans rapports/), et le formulaire « Nouveau deck ».
Fiche d'un deck : commandant, buts, options et résumé de la liste ; chaque changement est vérifié puis enregistré
dans config/decks.json, comme dans l'atelier du terminal.
Ajout de cartes : les cartes jouables (rang EDHREC, filtre par nom) et la synergie avec le deck ; chaque ajout ou
retrait réécrit originaux/<deck>.txt, comme dans l'atelier du terminal.
La page est faite de fichiers statiques (src/vues/web/atelier/) ; le serveur (controleurs/serveur.py) ne fournit
que des données JSON.

Utilisation :
    lanceur.py web                    ouvre la page ; Ctrl+C pour arrêter
    lanceur.py web --port 8800
"""

import argparse
import json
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


def completer(aides, champ, texte):
    """[{"valeur": texte complet du champ une fois la proposition prise, "vu": libellé}] pour un champ de la fiche
    (ou du nouveau deck) ; aides : controleurs.atelier.aides. Mêmes propositions que l'atelier du terminal."""
    if champ == "commandant":
        # sans les guillemets du terminal : la page n'a pas d'autres options sur la ligne
        n, hits = (
            len(texte),
            [(i.strip('"'), v, None) for i, v in at.commander_completions(texte.strip("\"'"), aides["commandants"])],
        )
    elif champ == "but":
        n, hits = len(texte), [(i, v, None) for i, v in at.completions_but(texte, aides["types"], aides["mots"])]
    elif champ == "options":
        n, hits = at.completions_options(texte, aides["options"], aides["valeurs"])
    else:
        raise ValueError(f"champ inconnu : {champ}")
    return [{"valeur": texte[: len(texte) - n] + i, "vu": v + (f"  {d}" if d else "")} for i, v, d in hits]


def page_ajout(s):
    """Écran d'ajout de cartes (atelier.AjoutSession) : compte, cartes jouables filtrées, synergie, courbe des MV
    (0 à 6, puis 7 et plus) et dernier message."""
    mvs = s.mvs()
    return {
        "nom": s.nom,
        "compte": s.compte(),
        "taille": s.taille,
        "gauche": [
            {
                "name": c["name"],
                "rang": c.get("edhrec"),
                "type": c["type"].split(" — ")[0],
                "au_deck": c["name"] in s.au_deck,
            }
            for c in s.gauche()
        ],
        "droite": [{"name": x["name"], "syn": list(x["syn"])} for x in s.droite],
        "courbe": [sum(1 for m in mvs if min(int(m), 7) == k) for k in range(8)],
        "message": s.message,
    }


def make_server(port, oracle, find, aides):
    """Serveur de la page, pas encore lancé (port libre à partir de port) ; oracle, find : index partagé ;
    aides : controleurs.atelier.aides (autocomplétion des champs)."""
    # config/decks.json est relu puis réécrit en entier à chaque changement : deux requêtes à la fois perdraient
    # l'une des deux fiches
    verrou = threading.Lock()
    # shortcut: une seule session d'ajout gardée (le dernier deck ouvert) : contexte_synergie règle des globales de
    # synergie (syn.TRIBAL) ; deux decks à la fois demanderaient de les rendre propres à chaque session
    ajout = {"cle": None, "session": None}
    verrou_ajout = threading.Lock()

    def session_ajout(nom, filtre):
        """Session d'ajout du deck, refaite si le deck ou sa fiche ont changé, relue si sa liste a changé hors de la
        page (atelier du terminal, chaîne) ; sous verrou_ajout."""
        f = ca.fiche(nom, oracle, find)
        cle = (nom, json.dumps(f, sort_keys=True))
        if cle != ajout["cle"]:
            ajout.update(cle=cle, session=ca.ajout(nom, f, oracle, find))
        s = ajout["session"]
        lignes = ca.lignes_ajout(nom)
        if lignes != s.lignes:
            s.relire(lignes)
        s.taper(filtre)
        return s

    def get(chemin, q):
        if chemin == "/api/decks":
            return decks()
        if chemin == "/api/completer":
            return completer(aides, q["champ"], q.get("texte", ""))
        if chemin == "/api/fiche":
            nom = deck_connu(q["deck"])
            return page_fiche(nom, ca.fiche(nom, oracle, find), find)
        if chemin == "/api/ajout":
            nom = deck_connu(q["deck"])
            with verrou_ajout:
                s = session_ajout(nom, q.get("filtre", ""))
                s.message = ""
                return page_ajout(s)
        return None

    def post(chemin, data):
        if chemin == "/api/fiche":
            nom, methode = deck_connu(str(data["deck"])), CHAMPS[data["champ"]]
            valeur = int(data["valeur"]) if methode == "retirer_but" else str(data["valeur"])
            with verrou:
                s = at.FicheSession(nom, ca.fiche(nom, oracle, find), find, lambda f: ca.enregistrer(nom, f))
                ok = getattr(s, methode)(valeur)
            return {**page_fiche(nom, s.fiche, find, s.message), "ok": ok}
        if chemin == "/api/ajout":
            nom, delta = deck_connu(str(data["deck"])), data["delta"]
            if isinstance(delta, bool) or delta not in (1, -1):  # True vaudrait 1
                raise ValueError("delta : 1 (ajout) ou -1 (retrait)")
            with verrou_ajout:
                s = session_ajout(nom, str(data.get("filtre", "")))
                ok = s.changer(str(data["carte"]), delta)
                return {**page_ajout(s), "ok": ok}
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
    serveur.servir(make_server(args.port, oracle, find, ca.aides(at.aides_cartes(oracle))), "Atelier")
