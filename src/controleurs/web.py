"""web — l'atelier dans le navigateur : page locale (127.0.0.1) des decks et de leur fiche.

Accueil : chaque deck de decklist/ et de originaux/, avec son état (en cours : pas encore dans decklist/) et son
dernier passage (date et étape du rapport le plus récent dans rapports/), et le formulaire « Nouveau deck » ;
mécanique ou cartes essentielles remplies, le deck est généré (controleurs/atelier.generer) et créé seulement après
validation de la proposition, que le serveur garde : la page n'envoie jamais de liste de cartes.
Fiche d'un deck : commandant, buts, options et résumé de la liste ; chaque changement est vérifié puis enregistré
dans config/decks.json, comme dans l'atelier du terminal.
Ajout de cartes : les cartes jouables (rang EDHREC, filtre par nom) et la synergie avec le deck ; chaque ajout ou
retrait réécrit originaux/<deck>.txt, comme dans l'atelier du terminal. Commentaires des cartes du deck
(config/commentaires.json), gardés même quand la carte sort du deck.
Actions de la fiche (chaîne, manabase, équilibrage, validation, TTS) : sans les écrans à cocher, chacune dans un
processus lanceur.py dont la page suit la sortie ; une action à la fois par deck ; copie dans le presse-papier au choix.
La page est faite de fichiers statiques (src/vues/web/atelier/) ; le serveur (controleurs/serveur.py) ne fournit
que des données JSON.

Utilisation :
    lanceur.py web                    ouvre la page ; Ctrl+C pour arrêter
    lanceur.py web --port 8800
"""

import argparse
import json
import os
import secrets
import shlex
import subprocess
import sys
import tempfile
import threading
from collections.abc import Callable
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any

import atelier as at
import equilibrage as eq
import generation as gen
import homogeneise_sets as hs
import manabase as mb
import vues.messages as vm
from controleurs import atelier as ca
from controleurs import config, deck, relance, serveur, tts

WEB = Path(__file__).resolve().parent.parent / "vues" / "web"
STATIC = {
    "/": WEB / "atelier" / "index.html",
    "/atelier.css": WEB / "atelier" / "atelier.css",
    "/atelier.js": WEB / "atelier" / "atelier.js",
    "/commun.js": WEB / "commun.js",
}
# parseur de l'entrée de chaque action de la fiche, comme controleurs/entrees.PARSEURS (qui importe ce module : le
# lire ici ferait une importation circulaire ; tests/test_web.py vérifie qu'ils sont les mêmes)
PARSEURS_ACTIONS = {
    "chaine": deck.chaine_parser,
    "manabase": mb.parser,
    "equilibrage": eq.parser,
    "homogeneise": hs.parser,
    "tts": tts.parser,
}
# entrées qui copient leur liste dans le presse-papier (option --no-clipboard) ; la manabase ne copie jamais
COPIENT = {"chaine", "equilibrage", "homogeneise", "tts"}
LANCER = [sys.executable, str(relance.LANCEUR)]  # une action : ce préfixe, puis sa ligne (atelier.commande)
# champ envoyé par la page -> méthode de atelier.FicheSession
CHAMPS = {"commandant": "commandant", "but": "ajouter_but", "retirer": "retirer_but", "options": "options"}

type Carte = dict[str, Any]
type Find = Callable[[str], Carte | None]
type Fiche = dict[str, Any]


def decks() -> list[dict[str, Any]]:
    """[{"nom", "en_cours", "passage": [date, étape] ou None}] de la page d'accueil."""
    return [{**d, "passage": ca.dernier_passage(d["nom"])} for d in ca.liste_decks()]


def deck_connu(nom: str) -> str:
    """nom, s'il est un deck de decklist/ ou de originaux/ ; il sert à construire des chemins de fichiers, un nom
    venu de la requête (../config/x) n'y passe donc jamais tel quel."""
    if nom not in {d["nom"] for d in ca.liste_decks()}:
        raise ValueError(f"deck inconnu : {nom}")
    return nom


def page_fiche(nom: str, f: Fiche, find: Find, message: str = "") -> dict[str, Any]:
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


def completer(aides: dict[str, Any], champ: str, texte: str) -> list[dict[str, str]]:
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


def page_ajout(s: at.AjoutSession) -> dict[str, Any]:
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


class Actions:
    """Actions de la fiche, chacune dans un processus lanceur.py dont la sortie va dans un journal par deck (dossier
    temporaire du serveur), relu par la page ; une action à la fois par deck."""

    def __init__(self) -> None:
        """Journaux dans un dossier temporaire, effacé à l'arrêt du serveur ; aucune action en cours."""
        self.dossier = tempfile.TemporaryDirectory(prefix="atelier-web-")
        self.en_cours: dict[str, tuple[list[str], subprocess.Popen[bytes]]] = {}  # deck -> (ligne lancée, processus)
        self.verrou = threading.Lock()

    def _journal(self, nom: str) -> Path:
        return Path(self.dossier.name) / f"{nom}.log"  # nom : deck de la liste (deck_connu), sans /

    def lancer(self, nom: str, cmd: list[str]) -> None:
        """Lance lanceur.py cmd pour le deck nom, sortie dans son journal ; ValueError si une action du deck tourne encore."""
        with self.verrou:
            if nom in self.en_cours and self.en_cours[nom][1].poll() is None:
                raise ValueError(f"une action tourne déjà pour {nom} : attends sa fin")
            # sortie non tamponnée : la page la voit au fil de l'action, pas seulement à la fin
            env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"}
            with self._journal(nom).open("w", encoding="utf-8") as out:
                proc = subprocess.Popen(  # ligne construite par atelier.commande, jamais par la page
                    [*LANCER, *cmd], stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, env=env
                )
            self.en_cours[nom] = (cmd, proc)

    def etat(self, nom: str) -> dict[str, Any]:
        """{"cmd", "texte", "fini", "code"} de la dernière action du deck ; {} s'il n'y en a pas eu."""
        if nom not in self.en_cours:
            return {}
        cmd, proc = self.en_cours[nom]
        code = proc.poll()
        texte = self._journal(nom).read_text(encoding="utf-8", errors="replace")
        return {"cmd": "lanceur.py " + shlex.join(cmd), "texte": texte, "fini": code is not None, "code": code}

    def arreter(self) -> None:
        """Arrête les actions encore en cours (arrêt du serveur) et efface les journaux."""
        procs = [p for _c, p in self.en_cours.values() if p.poll() is None]
        for p in procs:
            p.terminate()
        for p in procs:
            p.wait()
        self.dossier.cleanup()


def commande_action(action: str, nom: str, f: Fiche, presse_papier: object) -> list[str]:
    """Ligne de l'action de la fiche (atelier.commande), sans écrans à cocher ; sans presse-papier : --no-clipboard
    pour les entrées qui copient."""
    if action not in at.ACTIONS:
        raise ValueError(f"action inconnue : {action}")
    if not isinstance(presse_papier, bool):
        raise TypeError("presse_papier : true ou false")
    entree = at.ACTIONS[action][0]
    ap = PARSEURS_ACTIONS[entree]()
    cmd = at.commande(action, nom, f, ca.chemin(nom, entree), ap, interactif=False)
    if not presse_papier and entree in COPIENT:
        cmd.append("--no-clipboard")
    return cmd


def make_server(
    port: int, oracle: dict[str, Carte], alias: dict[str, str], find: Find, aides: dict[str, Any]
) -> tuple[ThreadingHTTPServer, Actions]:
    """Serveur de la page, pas encore lancé (port libre à partir de port) ; oracle, alias, find : index partagé ;
    aides : controleurs.atelier.aides (autocomplétion des champs). Rend (serveur, actions) : les actions lancées
    (Actions), à arrêter avec le serveur."""
    # config/decks.json est relu puis réécrit en entier à chaque changement : deux requêtes à la fois perdraient
    # l'une des deux fiches
    verrou = threading.Lock()
    ajout: dict[str, Any] = {"cle": None, "session": None}
    verrou_ajout = threading.Lock()
    actions = Actions()
    # dernière proposition de deck généré : créée telle quelle sur son jeton, jamais d'après une liste envoyée par
    # la page ; une seule gardée, consommée à la création
    proposition: dict[str, Any] = {"jeton": None}

    def session_ajout(nom: str, filtre: str) -> at.AjoutSession:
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

    def get(chemin: str, q: dict[str, str]) -> object:
        if chemin == "/api/decks":
            return decks()
        if chemin == "/api/completer":
            return completer(aides, q["champ"], q.get("texte", ""))
        if chemin == "/api/fiche":
            nom = deck_connu(q["deck"])
            return page_fiche(nom, ca.fiche(nom, oracle, find), find)
        if chemin == "/api/journal":
            return actions.etat(deck_connu(q["deck"]))
        if chemin == "/api/commentaires":
            return {"commentaires": config.load_commentaires().get(deck_connu(q["deck"]), {})}
        if chemin == "/api/ajout":
            nom = deck_connu(q["deck"])
            with verrou_ajout:
                s = session_ajout(nom, q.get("filtre", ""))
                s.message = ""
                return page_ajout(s)
        return None

    def post(chemin: str, data: dict[str, Any]) -> object:
        if chemin == "/api/fiche":
            nom, methode = deck_connu(str(data["deck"])), CHAMPS[data["champ"]]
            valeur = int(data["valeur"]) if methode == "retirer_but" else str(data["valeur"])
            with verrou:
                fs = at.FicheSession(nom, ca.fiche(nom, oracle, find), find, lambda f: ca.enregistrer(nom, f))
                ok = getattr(fs, methode)(valeur)
            return {**page_fiche(nom, fs.fiche, find, fs.message), "ok": ok}
        if chemin == "/api/ajout":
            nom, delta = deck_connu(str(data["deck"])), data["delta"]
            if isinstance(delta, bool) or delta not in (1, -1):  # True vaudrait 1
                raise ValueError("delta : 1 (ajout) ou -1 (retrait)")
            with verrou_ajout:
                s = session_ajout(nom, str(data.get("filtre", "")))
                ok = s.changer(str(data["carte"]), delta)
                return {**page_ajout(s), "ok": ok}
        if chemin == "/api/commentaires":
            nom, c = deck_connu(str(data["deck"])), find(str(data["carte"]))
            if c is None:
                raise ValueError(f"carte inconnue : {data['carte']}")
            with verrou:  # relu puis réécrit en entier, comme decks.json
                tout = config.commenter(nom, c["name"], str(data["texte"]), retirer=data.get("retirer") is True)
            return {"commentaires": tout.get(nom, {})}
        if chemin == "/api/action":
            nom = deck_connu(str(data["deck"]))
            cmd = commande_action(data["action"], nom, ca.fiche(nom, oracle, find), data["presse_papier"])
            actions.lancer(nom, cmd)
            deck.log([x for x in cmd if x != "--no-clipboard"])  # historique (vault, relance), comme l'atelier
            return actions.etat(nom)
        if chemin == "/api/generer":
            with verrou:
                existants = [d["nom"] for d in ca.liste_decks()]
                nom, f = at.nouveau_deck(str(data["nom"]), str(data["commandant"]), existants, find)
            mecanique, essentielles = str(data.get("mecanique", "")), str(data.get("essentielles", ""))
            with verrou_ajout:  # generer règle les globales de synergie : la session d'ajout sera refaite
                f, cartes = ca.generer(nom, f, mecanique, essentielles, oracle, alias, find, aides)
                ajout["cle"] = None
            with verrou:
                proposition.update(jeton=secrets.token_hex(16), nom=nom, fiche=f, lignes=gen.lignes(cartes))
                return {
                    "jeton": proposition["jeton"],
                    "nom": nom,
                    "buts": [at.but_texte(b) for b in f["buts"]],
                    "cartes": [c["name"] for c in cartes],
                }
        if chemin == "/api/nouveau":
            with verrou:
                if "jeton" in data:
                    if proposition["jeton"] is None or data["jeton"] != proposition["jeton"]:
                        raise ValueError("proposition inconnue ou périmée : génère le deck de nouveau")
                    nom = proposition["nom"]
                    ca.creer(nom, proposition["fiche"], proposition["lignes"])  # refuse un fichier déjà là
                    proposition["jeton"] = None
                    return {"nom": nom}
                existants = [d["nom"] for d in ca.liste_decks()]
                nom, f = at.nouveau_deck(str(data["nom"]), str(data["commandant"]), existants, find)
                ca.creer(nom, f)
            return {"nom": nom}
        return None

    server = serveur.creer(
        port, STATIC, get, post, session=lambda: {"actions": [[t, lab] for t, (_e, lab) in at.ACTIONS.items()]}
    )
    return server, actions


def parser() -> argparse.ArgumentParser:
    """Options de l'entrée « web » (leur aide est aussi celle du menu du lanceur)."""
    ap = argparse.ArgumentParser(
        prog="lanceur.py web", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--port", type=int, default=8766, metavar="N", help="Port du serveur local (défaut 8766)")
    return ap


def main(argv: list[str] | None = None) -> None:
    """Entrée web : charge l'index puis sert l'atelier dans le navigateur ; les actions en cours sont arrêtées en sortant."""
    args = parser().parse_args(argv)
    ca.migrer_si_absent()
    vm.ecrire("Chargement de l'index (noms de cartes)...")
    oracle, alias, find = ca.index()
    server, actions = make_server(args.port, oracle, alias, find, ca.aides(at.aides_cartes(oracle)))
    try:
        serveur.servir(server, "Atelier")
    finally:
        actions.arreter()
