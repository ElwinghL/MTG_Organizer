"""Outils communs aux tests : accès à src/ et fabrique de cartes au format de l'index Scryfall."""

import importlib.util
import sys
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(RACINE / "src"))

# config des tests dans un dossier temporaire : lire sets_config.json peut l'écrire (migration des choix de cartes
# vers choix_cartes.json, qui le suit) ; ta vraie config n'est jamais touchée
import atexit
import shutil
import tempfile

from controleurs import config

_CONFIG_TESTS = Path(tempfile.mkdtemp(prefix="mtg_tests_config_"))
atexit.register(shutil.rmtree, _CONFIG_TESTS, True)
config.CONFIG_FILE = _CONFIG_TESTS / "sets_config.json"
# fiches des decks et commandants : vault.deck_commander les lit sans patch (tests du vault, de tts, de l'aperçu) ;
# absents ici, la suite ne dépend jamais des vrais
config.DECKS_FILE = _CONFIG_TESTS / "decks.json"
config.COMMANDERS_FILE = _CONFIG_TESTS / "commandants.json"
# même raison : rapports/<deck>.manabase.json et l'historique du lanceur, lus par deck_commander et last_manabase_cmd
from controleurs import vault

vault.VAULT_DIR = _CONFIG_TESTS / "vault"
vault.RAPPORTS_DIRS = (_CONFIG_TESTS / "rapports",)
# doc du projet : récupérée depuis un dépôt absent, la recopie est sautée (jamais de réseau)
vault.DOC_DEPOT = _CONFIG_TESTS / "depot"
# historique du lanceur, aussi écrit par deck.log (relance, lanceur) : jamais le vrai
from controleurs import deck

deck.HISTORY_FILE = vault.VAULT_DIR / ".historique.jsonl"

# écrans interactifs : prompt_toolkit n'est installé que dans le venv du lanceur ; hors venv, ces tests sautent
PT = importlib.util.find_spec("prompt_toolkit") is not None
AVEC_PT = unittest.skipUnless(PT, "prompt_toolkit absent (venv du lanceur)")


def carte(name, type_line, text, produced="", identity=None, legal=True, gc=False, edhrec=None):
    return {
        "name": name,
        "type": type_line,
        "cost": "",
        "cmc": 0,
        "text": text,
        "produced": set(produced),
        "identity": set(identity if identity is not None else produced),
        "legal": legal,
        "gc": gc,
        "mdfc_land": False,
        "edhrec": edhrec,
    }


def index_reel():
    """(oracle, alias) de scryfall_data/ en lecture seule : les tests n'y écrivent ni ne téléchargent jamais ; le test
    est ignoré si l'index est absent ou périmé (le premier lancement de la chaîne le reconstruit)."""
    import unittest

    from controleurs import donnees

    idx = donnees.get_shared_index(lecture_seule=True)
    if idx is None:
        raise unittest.SkipTest(
            f"index Scryfall absent ou périmé ({donnees.CACHE_FILE.parent}) : "
            "lancer la chaîne une fois pour le reconstruire"
        )
    return idx
