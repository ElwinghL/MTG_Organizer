"""Vue console des messages que les modèles rendent par la fonction dire(niveau, texte) que le contrôleur leur passe :
couleur de chaque niveau, seulement si la sortie est un terminal et que NO_COLOR n'est pas défini."""

import os
import sys

USE_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
COULEUR = {"info": "36", "warn": "33", "error": "31;1", "success": "32", "muted": "90"}


def couleur(code, s):
    """Texte entouré de la séquence ANSI code (« 36 », « 31;1 »...) si la sortie le permet, sinon tel quel."""
    return f"\033[{code}m{s}\033[0m" if USE_COLOR else s


def dire(niveau, texte):
    """Affiche un message d'un modèle ; niveau hors de COULEUR : KeyError (faute de frappe dans le modèle)."""
    print(couleur(COULEUR[niveau], texte), flush=True)
