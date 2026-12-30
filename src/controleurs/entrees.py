"""Entrées du programme : seule porte vers les outils (menu de lanceur.py, ou `lanceur.py <entrée> [options]`).
Aucun fichier de src/ ne se lance seul ; chaque entrée prend la liste des options (argv) et rend un code de sortie
(None vaut 0)."""

import argparse
from collections.abc import Callable

import equilibrage as eq
import homogeneise_sets as hs
import manabase as mb
from controleurs import apercu, deck, doc, donnees, outils, relance, tts, vault, web

ENTREES: dict[str, Callable[[list[str]], int | None]] = {
    "chaine": deck.chaine,
    "manabase": deck.manabase,
    "equilibrage": deck.equilibrage,
    "homogeneise": deck.homogeneisation,
    "relance": relance.relance,
    "vault": vault.main,
    "tts": tts.main,
    "sets": outils.sets,
    "fiches": outils.fiches,
    "cartes-custom": outils.cartes_custom,
    "apercu": apercu.main,
    "web": web.main,
    "scryfall": donnees.main,
    "doc": doc.main,
}

# Parseur argparse de chaque entrée, construit sans le lancer : le menu du lanceur y lit options et aides
# (None : l'entrée n'a pas d'option).
PARSEURS: dict[str, Callable[[], argparse.ArgumentParser] | None] = {
    "chaine": deck.chaine_parser,
    "manabase": mb.parser,
    "equilibrage": eq.parser,
    "homogeneise": hs.parser,
    "relance": relance.parser,
    "vault": vault.parser,
    "tts": tts.parser,
    "sets": outils.sets_parser,
    "fiches": outils.fiches_parser,
    "cartes-custom": None,
    "apercu": apercu.parser,
    "web": web.parser,
    "scryfall": donnees.scryfall_parser,
    "doc": doc.parser,
}
