"""Vue console des messages que les modèles rendent par la fonction dire(niveau, texte) que le contrôleur leur passe :
couleur de chaque niveau, seulement si la sortie est un terminal et que NO_COLOR n'est pas défini ; chemins
cliquables (lien) pour les contrôleurs."""

import os
import sys
from collections.abc import Callable
from pathlib import Path

USE_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
# niveau -> (code ANSI, préfixe) ; un style par script d'origine, gardés pour que les sorties ne changent pas ;
# « texte » : ligne sans couleur (séparateurs, messages ordinaires).
STYLES = {
    "manabase": {
        "info": ("36", ""),
        "warn": ("33", ""),
        "error": ("31;1", ""),
        "success": ("32", ""),
        "muted": ("90", ""),
        "texte": ("", ""),
    },
    "impressions": {
        "info": ("36", ""),
        "warn": ("33", "⚠ "),
        "error": ("31", "✗ "),
        "success": ("1;32", ""),
        "muted": ("2", ""),
        "texte": ("", ""),
    },
}


def couleur(code: str, s: str) -> str:
    """Texte entouré de la séquence ANSI code (« 36 », « 31;1 »...) si la sortie le permet, sinon tel quel."""
    return f"\033[{code}m{s}\033[0m" if USE_COLOR else s


def parleur(style: str) -> Callable[[str, str], None]:
    """Fonction dire(niveau, texte) qui affiche dans le style donné (clé de STYLES) ; niveau inconnu : KeyError
    (faute de frappe dans le modèle)."""
    table = STYLES[style]

    def dire(niveau: str, texte: str) -> None:
        code, prefixe = table[niveau]
        print(couleur(code, prefixe + texte) if code else prefixe + texte, flush=True)

    return dire


dire = parleur("manabase")


def ecrire(texte: str = "", fin: str = "\n") -> None:
    """Ligne déjà mise en forme par un contrôleur (plusieurs couleurs, progression sur place avec fin="") ;
    avec dire, seule sortie console du programme."""
    print(texte, end=fin, flush=True)


def erreur(texte: str) -> None:
    """Message d'arrêt ou d'échec sur la sortie d'erreur (trace d'exception, environnement absent)."""
    print(texte, file=sys.stderr, flush=True)


def lien(chemin: str | Path) -> str:
    """Chemin cliquable (lien OSC 8 vers file://) si la sortie est un terminal, sinon le texte seul :
    rapports, presse-papier et sorties redirigées restent sans séquence d'échappement."""
    if not sys.stdout.isatty():
        return str(chemin)
    return f"\033]8;;{Path(chemin).resolve().as_uri()}\033\\{chemin}\033]8;;\033\\"
