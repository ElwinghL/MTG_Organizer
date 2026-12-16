"""Contrôle rapide : les tables par carte (FORCED_PRINTS...) sont cherchées sous le nom Scryfall.
Lancer : python3 src/test_homogeneise.py (aucune donnée Scryfall nécessaire)."""
import homogeneise_sets as h

assert h.oracle_key("Barrow-Downs") == "bojuka bog"          # RENAME_MAP
assert h.oracle_key("Barrow-Downs") in h.FORCED_PRINTS
assert h.oracle_key("Sol Ring") == "sol ring"
assert h.oracle_key("Fire / Ice") == "fire // ice"           # format decklist « A / B »
print("OK")
