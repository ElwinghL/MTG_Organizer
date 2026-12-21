"""Entrées du programme : seule porte vers les outils (menu de lanceur.py, ou `lanceur.py <entrée> [options]`).
Aucun fichier de src/ ne se lance seul ; chaque entrée prend la liste des options (argv) et rend un code de sortie
(None vaut 0)."""
import apercu_prints
from controleurs import deck, donnees, outils, tts, vault
import sets_config

ENTREES = {
    "chaine": deck.chaine,
    "manabase": deck.manabase,
    "equilibrage": deck.equilibrage,
    "homogeneise": deck.homogeneisation,
    "relance": deck.relance,
    "vault": vault.main,
    "tts": tts.main,
    "sets": sets_config.main,
    "cartes-custom": outils.cartes_custom,
    "apercu": apercu_prints.main,
    "scryfall": donnees.main,
}
