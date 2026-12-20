"""Régénère oracle.json.gz, l'index Scryfall figé des tests sur decks de référence (test_decks_reference.py).

Mise à jour volontaire, quand on veut suivre un nouveau bulk Scryfall :
    .venv/bin/python tests/decks_reference/generer_oracle.py
Il lit l'index partagé de scryfall_data/ (à télécharger d'abord avec le lanceur) ; les tests, eux, ne lisent que
l'extrait, hors ligne. Les résultats des tests peuvent changer avec le nouvel index : à relire avant de commiter.
"""
import gzip
import json
import sys
from datetime import date
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent.parent / "src"))

from controleurs import donnees as dn  # noqa: E402

SORTIE = ICI / "oracle.json.gz"
# champs que les modèles ne lisent pas (rulings, vault) : retirés pour alléger l'extrait
SANS = ("oid", "decks_officiels", "prints")


def allege(c):
    """Fiche sans les champs inutiles ; des impressions, ne restent que le prix le plus bas (manabase) et la marque
    Universes Beyond (regles_speciales), seuls lus par la manabase et l'équilibrage."""
    d = {k: (sorted(v) if isinstance(v, (set, frozenset)) else v) for k, v in c.items() if k not in SANS}
    prints = c.get("prints", [])
    usd = [p["usd"] for p in prints if p.get("usd") and not p.get("digital")]
    d["prints"] = [{"usd": min(usd, key=float)}] if usd else []
    if any("universesbeyond" in p.get("promo_types", ()) for p in prints):
        d["prints"].append({"digital": True, "promo_types": ["universesbeyond"]})
    return d


def main():
    oracle, alias = dn.get_shared_index()
    # cartes maison (custom/) : données privées, hors du dépôt
    perso = {k for k, c in oracle.items() if c.get("custom")}
    data = {"releve": date.today().isoformat(),
            "oracle": {k: allege(c) for k, c in oracle.items() if k not in perso},
            "alias": {a: n for a, n in alias.items() if n.lower() not in perso}}
    with gzip.open(SORTIE, "wt", encoding="utf-8", compresslevel=9) as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    print(f"{SORTIE} : {len(data['oracle'])} cartes, {SORTIE.stat().st_size // 1024} Kio")


if __name__ == "__main__":
    main()
