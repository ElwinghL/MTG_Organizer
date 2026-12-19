"""Entrées du programme : seule porte vers les outils (menu de lanceur.py, ou `lanceur.py <entrée> [options]`).
Aucun fichier de src/ ne se lance seul ; chaque entrée prend la liste des options (argv) et rend un code de sortie
(None vaut 0)."""
import apercu_prints
import cartes_custom
from controleurs import deck
import scryfall_bulk
import sets_config
import tts
import vault_obsidian

ENTREES = {
    "chaine": deck.chaine,
    "manabase": deck.manabase,
    "equilibrage": deck.equilibrage,
    "homogeneise": deck.homogeneisation,
    "relance": deck.relance,
    "vault": vault_obsidian.main,
    "tts": tts.main,
    "sets": sets_config.main,
    "cartes-custom": cartes_custom.main,
    "apercu": apercu_prints.main,
    "scryfall": scryfall_bulk.main,
}
