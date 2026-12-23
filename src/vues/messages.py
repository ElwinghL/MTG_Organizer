"""Vue console des messages que les modèles rendent par la fonction dire(niveau, texte) que le contrôleur leur passe :
couleur de chaque niveau, seulement si la sortie est un terminal et que NO_COLOR n'est pas défini ; chemins
cliquables (lien) pour les contrôleurs."""

import os
import sys
from pathlib import Path

USE_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
COULEUR = {"info": "36", "warn": "33", "error": "31;1", "success": "32", "muted": "90"}


def couleur(code, s):
    """Texte entouré de la séquence ANSI code (« 36 », « 31;1 »...) si la sortie le permet, sinon tel quel."""
    return f"\033[{code}m{s}\033[0m" if USE_COLOR else s


def dire(niveau, texte):
    """Affiche un message d'un modèle ; niveau hors de COULEUR : KeyError (faute de frappe dans le modèle)."""
    print(couleur(COULEUR[niveau], texte), flush=True)


def lien(chemin):
    """Chemin cliquable (lien OSC 8 vers file://) si la sortie est un terminal, sinon le texte seul :
    rapports, presse-papier et sorties redirigées restent sans séquence d'échappement."""
    if not sys.stdout.isatty():
        return str(chemin)
    return f"\033]8;;{Path(chemin).resolve().as_uri()}\033\\{chemin}\033]8;;\033\\"
