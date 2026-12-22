"""Atelier : lit et écrit ce que montrent l'accueil et la fiche de deck (decklist/, originaux/, rapports/,
config/decks.json) ; la logique est dans atelier.py, l'affichage dans vues/atelier.py."""
import contextlib
import datetime
import io

import atelier as at
import manabase as mb
import vault_obsidian as vo
from controleurs import config, donnees, outils, vault

ORIGINAUX_DIRNAME = "originaux"
# rapports/<deck>.<suffixe> -> étape affichée dans « Dernier passage »
PASSAGES = {"manabase.json": "manabase", "equilibrage.json": "équilibrage", "homogeneisation.json": "validation"}


def index():
    """(oracle, alias, find) de l'index partagé, sans ses messages (l'écran plein terminal les recouvrirait)."""
    with contextlib.redirect_stdout(io.StringIO()):
        oracle, alias = donnees.get_shared_index()
    return oracle, alias, lambda n: vo.lookup(oracle, alias, n)


def migrer_si_absent():
    """Premier lancement de l'atelier : config/decks.json absent, les fiches sont tirées de la mémoire de l'ancien
    menu (entrée fiches), sinon cette mémoire serait perdue. Rend True si la migration a eu lieu."""
    if config.DECKS_FILE.exists():
        return False
    print("Première ouverture de l'atelier : création des fiches de deck (config/decks.json)...", flush=True)
    outils.fiches([])
    return True


def _dossier(nom):
    return donnees.ROOT / nom


def liste_decks():
    """[{"nom", "en_cours"}] : decks de decklist/ et de originaux/ (même nom = même deck), triés ; en cours = pas
    encore dans decklist/."""
    finals = {p.stem for p in _dossier(donnees.DECKLIST_DIRNAME).glob("*.txt")}
    origs = {p.stem for p in _dossier(ORIGINAUX_DIRNAME).glob("*.txt")}
    return [{"nom": n, "en_cours": n not in finals} for n in sorted(finals | origs, key=str.lower)]


def chemin(nom, entree):
    """Liste lue par l'entrée : la liste d'origine pour la chaîne et la manabase, la liste finale sinon ; l'autre
    dossier si le deck n'y est pas."""
    ordre = ([ORIGINAUX_DIRNAME, donnees.DECKLIST_DIRNAME] if entree in at.DEPUIS_ORIGINAUX
             else [donnees.DECKLIST_DIRNAME, ORIGINAUX_DIRNAME])
    for d in ordre:
        p = _dossier(d) / f"{nom}.txt"
        if p.exists():
            return p
    raise ValueError(f"deck {nom} : ni dans decklist/ ni dans originaux/")


def dernier_passage(nom):
    """(date AAAA-MM-JJ, étape) du rapport JSON le plus récent du deck, ou None."""
    rap = _dossier(donnees.REPORTS_DIRNAME)
    vus = [(p.stat().st_mtime, etape) for suf, etape in PASSAGES.items()
           for p in [rap / f"{nom}.{suf}"] if p.exists()]
    if not vus:
        return None
    t, etape = max(vus)
    return datetime.date.fromtimestamp(t).isoformat(), etape


def resume(nom, find):
    """atelier.resume de la liste du deck (decklist/, sinon originaux/)."""
    p = chemin(nom, "equilibrage")
    return at.resume(mb.parse_lines(p.read_text(encoding="utf-8")), find)


def fiche(nom, oracle, find):
    """Fiche du deck dans decks.json ; absente (deck arrivé après la migration) : commandant déduit comme le vault
    (rapports/, config/commandants.json), sans but ni option, enregistrée au premier changement."""
    f = config.load_decks().get(nom)
    if f is not None:
        return f
    noms, cartes = vault.deck_commander(nom, None, None, oracle, find)
    return {"commandant": [c["name"] for c in cartes] if len(cartes) == len(noms) else noms,
            "buts": [], "options": []}


def enregistrer(nom, f):
    """Fiche du deck écrite dans decks.json, les autres fiches relues juste avant (rien d'écrasé)."""
    decks = config.load_decks()
    decks[nom] = f
    config.save_decks(decks)
