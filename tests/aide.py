"""Outils communs aux tests : accès à src/ et fabrique de cartes au format de l'index Scryfall."""
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(RACINE / "src"))


def carte(name, type_line, text, produced="", identity=None, legal=True, gc=False, edhrec=None):
    return {"name": name, "type": type_line, "cost": "", "cmc": 0, "text": text,
            "produced": set(produced), "identity": set(identity if identity is not None else produced),
            "legal": legal, "gc": gc, "mdfc_land": False, "edhrec": edhrec}
