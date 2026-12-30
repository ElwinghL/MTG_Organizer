"""Atelier : lit et écrit ce que montrent l'accueil et la fiche de deck (decklist/, originaux/, rapports/,
config/decks.json) ; la logique est dans atelier.py, l'affichage dans vues/atelier.py."""

import contextlib
import datetime as dt
import io
import zlib
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import atelier as at
import equilibrage as eq
import fiche as fi
import generation as gen
import manabase as mb
import mtgjson as mj
import regles_speciales as rs
import vault_obsidian as vo
import vues.messages as vm
from controleurs import config, deck, donnees, outils, vault

type Carte = dict[str, Any]
type Find = Callable[[str], Carte | None]
type Fiche = dict[str, Any]
# atelier.aides_cartes : {nom : carte} des commandants, types de créature, codes de set, mots-clés
type DonneesCartes = tuple[dict[str, Carte], list[str], list[str], list[str]]

ORIGINAUX_DIRNAME = "originaux"
# rapports/<deck>.<suffixe> -> étape affichée dans « Dernier passage »
PASSAGES = {"manabase.json": "manabase", "equilibrage.json": "équilibrage", "homogeneisation.json": "validation"}


def index() -> tuple[dict[str, Carte], dict[str, str], Find]:
    """(oracle, alias, find) de l'index partagé, sans ses messages (l'écran plein terminal les recouvrirait)."""
    with contextlib.redirect_stdout(io.StringIO()):
        oracle, alias = donnees.get_shared_index()
    return oracle, alias, lambda n: vo.lookup(oracle, alias, n)


def load_card_data() -> DonneesCartes:
    """atelier.aides_cartes de l'index partagé ; vides si pas de cache ou s'il est illisible."""
    try:
        if not donnees.CACHE_FILE.exists():
            return {}, [], [], []
        with contextlib.redirect_stdout(io.StringIO()):
            oracle, _alias = donnees.get_shared_index()
    # bulk illisible (gzip tronqué : EOFError, corrompu : zlib.error) : l'atelier démarre sans complétion
    except (OSError, ValueError, EOFError, zlib.error):
        return {}, [], [], []
    return at.aides_cartes(oracle)


def aides(cartes: DonneesCartes) -> dict[str, Any]:
    """Aides des champs de la fiche : {"commandants", "types", "mots", "options", "valeurs"} ; cartes :
    atelier.aides_cartes (ou load_card_data)."""
    names, ctypes, _sets, kws = cartes
    # options de la fiche : celles de la chaîne (manabase comprise), sans celles d'un seul lancement, ni le
    # commandant ni les buts (champs à part) ; --interactif : l'atelier l'ajoute lui-même
    sauf = fi.EXECUTION | {"--commander", "--interactif", *fi.AVEC_NOM.values(), *(f"--{k}" for k in fi.ANCIENS)}
    return {
        "commandants": names,
        "types": ctypes,
        "mots": sorted(set(kws)),
        "options": at.options_des_parseurs([mb.parser(), deck.chaine_parser()], sauf),
        "valeurs": at.valeurs_des_options(ctypes, kws),
    }


def migrer_si_absent() -> bool:
    """Premier lancement de l'atelier : config/decks.json absent, les fiches sont tirées de la mémoire de l'ancien
    menu (entrée fiches), sinon cette mémoire serait perdue. Rend True si la migration a eu lieu."""
    if config.DECKS_FILE.exists():
        return False
    vm.ecrire("Première ouverture de l'atelier : création des fiches de deck (config/decks.json)...")
    outils.fiches([])
    return True


def _dossier(nom: str) -> Path:
    return donnees.ROOT / nom


def liste_decks() -> list[dict[str, Any]]:
    """[{"nom", "en_cours"}] : decks de decklist/ et de originaux/ (même nom = même deck), triés ; en cours = pas
    encore dans decklist/."""
    finals = {p.stem for p in _dossier(donnees.DECKLIST_DIRNAME).glob("*.txt")}
    origs = {p.stem for p in _dossier(ORIGINAUX_DIRNAME).glob("*.txt")}
    return [{"nom": n, "en_cours": n not in finals} for n in sorted(finals | origs, key=str.lower)]


def chemin(nom: str, entree: str) -> Path:
    """Liste lue par l'entrée : la liste d'origine pour la chaîne et la manabase, la liste finale sinon ; l'autre
    dossier si le deck n'y est pas."""
    ordre = (
        [ORIGINAUX_DIRNAME, donnees.DECKLIST_DIRNAME]
        if entree in at.DEPUIS_ORIGINAUX
        else [donnees.DECKLIST_DIRNAME, ORIGINAUX_DIRNAME]
    )
    for d in ordre:
        p = _dossier(d) / f"{nom}.txt"
        if p.exists():
            if entree != "homogeneise":
                return p
            rap = _dossier(donnees.REPORTS_DIRNAME)
            props = [rap / f"{nom}.{s}" for s in ("equilibrage_propose.txt", "manabase_proposee.txt")]
            return at.liste_a_valider((p, p.stat().st_mtime), [(x, x.stat().st_mtime) for x in props if x.exists()])
    raise ValueError(f"deck {nom} : ni dans decklist/ ni dans originaux/")


def dernier_passage(nom: str) -> tuple[str, str] | None:
    """(date AAAA-MM-JJ, étape) du rapport JSON le plus récent du deck, ou None."""
    rap = _dossier(donnees.REPORTS_DIRNAME)
    vus = [(p.stat().st_mtime, etape) for suf, etape in PASSAGES.items() for p in [rap / f"{nom}.{suf}"] if p.exists()]
    if not vus:
        return None
    t, etape = max(vus)
    return dt.date.fromtimestamp(t).isoformat(), etape


def resume(nom: str, find: Find) -> dict[str, Any]:
    """atelier.resume de la liste du deck (decklist/, sinon originaux/)."""
    p = chemin(nom, "equilibrage")
    return at.resume(mb.parse_lines(p.read_text(encoding="utf-8")), find)


def fiche(nom: str, oracle: dict[str, Carte], find: Find) -> Fiche:
    """Fiche du deck dans decks.json ; absente (deck arrivé après la migration) : commandant déduit comme le vault
    (rapports/, config/commandants.json), sans but ni option, enregistrée au premier changement."""
    f = config.load_decks().get(nom)
    if f is not None:
        return f
    noms, cartes = vault.deck_commander(nom, None, None, oracle, find)
    return {"commandant": [c["name"] for c in cartes] if len(cartes) == len(noms) else noms, "buts": [], "options": []}


def enregistrer(nom: str, f: Fiche) -> None:
    """Fiche du deck écrite dans decks.json, les autres fiches relues juste avant (rien d'écrasé)."""
    decks = config.load_decks()
    decks[nom] = f
    config.save_decks(decks)


def creer(nom: str, f: Fiche, lignes: Iterable[str] = ()) -> None:
    """Nouveau deck : originaux/<nom>.txt (vide, la liste se construit dans l'atelier, ou les lignes générées) et
    sa fiche dans decks.json."""
    p = _dossier(ORIGINAUX_DIRNAME) / f"{nom}.txt"
    if p.exists():  # nouveau_deck l'a vérifié ; un fichier apparu depuis ne doit pas être écrasé
        raise ValueError(f"{p} existe déjà")
    donnees.ecrire_texte(p, "".join(f"{x}\n" for x in lignes))
    enregistrer(nom, f)


def generer(
    nom: str,
    f: Fiche,
    texte: str,
    essentielles: str,
    oracle: dict[str, Carte],
    alias: dict[str, str],
    find: Find,
    aides: dict[str, Any],
) -> tuple[Fiche, list[Carte]]:
    """(fiche, cartes) d'un deck généré (generation.py) : buts tirés de texte, cartes essentielles (« A ; B »),
    cœur par synergie et complément des sorts ; rien n'est écrit (le joueur valide d'abord). ValueError (raison)
    pour une carte essentielle refusée. aides : controleurs.atelier.aides (types de créature, mots-clés)."""
    f = {**f, "buts": gen.mots_du_texte(texte, aides["types"], aides["mots"], mj.types_fr(oracle))}
    cmds: list[Carte] = []
    for n in f["commandant"]:
        c = find(n)
        if c is None:  # fiche vérifiée à la création (atelier.nouveau_deck) : ne devrait jamais arriver
            raise ValueError(f"commandant introuvable dans l'index : {n}")
        cmds.append(c)
    noms = [n.strip().strip("\"'") for n in essentielles.split(";") if n.strip().strip("\"'")]
    cartes = gen.cartes_essentielles(noms, find, rs.identity(cmds) & set("WUBRG"))
    ap = eq.parser()
    opts = ap.parse_args([f"{nom}.txt", *at.pour_parseur(fi.options(f), ap)])
    prefs = config.load_choix()
    ctx = at.contexte_synergie(opts, cmds, oracle, prefs, nom)
    cartes += gen.coeur(ctx, cartes, gen.TAILLE_COEUR, find)
    taille = opts.taille or 100 - len(cmds)
    return f, cartes + gen.complement(cartes, cmds, deck.avec_faces_avant(oracle), alias, opts, prefs, nom, taille)


def lignes_ajout(nom: str) -> list[str]:
    """Lignes de la liste que l'ajout de cartes modifie : originaux/, sinon decklist/."""
    return chemin(nom, "chaine").read_text(encoding="utf-8").splitlines()


def ajout(nom: str, f: Fiche, oracle: dict[str, Carte], find: Find) -> at.AjoutSession:
    """atelier.AjoutSession du deck : liste lue dans originaux/ (sinon decklist/), toujours réécrite dans
    originaux/<nom>.txt (le deck en construction ; decklist/ reste le résultat de la chaîne)."""
    source = chemin(nom, "chaine")
    cible = _dossier(ORIGINAUX_DIRNAME) / f"{nom}.txt"
    ap = eq.parser()
    opts = ap.parse_args([str(source), *at.pour_parseur(fi.options(f), ap)])
    cmds = [c for c in map(find, f["commandant"]) if c]
    ctx = at.contexte_synergie(opts, cmds, oracle, config.load_choix(), nom)
    return at.AjoutSession(
        nom,
        lignes_ajout(nom),
        at.jouables(oracle, ctx["identity"]),
        find,
        lambda cartes: at.synergie(ctx, cartes),
        opts.taille or 100 - len(cmds),
        lambda lignes: donnees.ecrire_texte(cible, "\n".join(lignes) + "\n"),
        [c["name"] for c in cmds],
    )
