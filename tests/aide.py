"""Outils communs aux tests : accès à src/ et fabrique de cartes au format de l'index Scryfall."""
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(RACINE / "src"))

# config des tests dans un dossier temporaire : lire sets_config.json peut l'écrire (migration des choix de cartes
# vers choix_cartes.json, qui le suit), et homogeneise_sets le lit dès son import ; ta vraie config n'est jamais touchée
import atexit  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402
import sets_config  # noqa: E402
_CONFIG_TESTS = Path(tempfile.mkdtemp(prefix="mtg_tests_config_"))
atexit.register(shutil.rmtree, _CONFIG_TESTS, True)
sets_config.CONFIG_FILE = _CONFIG_TESTS / "sets_config.json"


def carte(name, type_line, text, produced="", identity=None, legal=True, gc=False, edhrec=None):
    return {"name": name, "type": type_line, "cost": "", "cmc": 0, "text": text,
            "produced": set(produced), "identity": set(identity if identity is not None else produced),
            "legal": legal, "gc": gc, "mdfc_land": False, "edhrec": edhrec}


def index_reel():
    """(oracle, alias) de scryfall_data/ en lecture seule : les tests n'y écrivent ni ne téléchargent jamais ; le test
    est ignoré si l'index est absent ou périmé (le premier lancement de la chaîne le reconstruit)."""
    import unittest
    from controleurs import donnees
    idx = donnees.get_shared_index(lecture_seule=True)
    if idx is None:
        raise unittest.SkipTest(f"index Scryfall absent ou périmé ({donnees.CACHE_FILE.parent}) : "
                                "lancer la chaîne une fois pour le reconstruire")
    return idx
