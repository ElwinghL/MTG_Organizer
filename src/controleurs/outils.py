"""Entrées des petits outils du menu : cartes personnalisées (custom/) et préférences de sets (config/sets_config.json).
Lisent et écrivent les fichiers ; les modèles (cartes_custom, sets_config) ne font que calculer."""
from cartes_custom import COLORS
from controleurs import donnees


def cartes_custom(argv=()):
    """Entrée « Cartes personnalisées » du lanceur : liste et vérifie custom/ (aucune option)."""
    folder = donnees.ROOT / donnees.CUSTOM_DIRNAME
    cards, errors = donnees.load_custom_cards(folder)
    print(f"Dossier : {folder}")
    if not folder.is_dir():
        print("Le dossier custom/ n'existe pas : crée-le et ajoutes-y tes cartes (.txt).")
        return 1
    for info in cards.values():
        ident = "".join(c for c in COLORS if c in info["identity"]) or "incolore"
        print(f"  {info['name']:<24} {info['cost']:<14} MV {info['cmc']}  {ident:<6} {info['type']}")
    for e in errors:
        print(f"  ERREUR  {e}")
    print(f"{len(cards)} carte(s) personnalisée(s), {len(errors)} erreur(s).")
    return 1 if errors else 0
