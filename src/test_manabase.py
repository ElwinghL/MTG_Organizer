"""Contrôle rapide du classement shocks / terrains dépendant des basiques en mode sans basiques.
Lancer : python3 src/test_manabase.py (aucune donnée Scryfall nécessaire)."""
import manabase as m


def land(name, types, cols, text):
    return {"name": name, "type": f"Land — {types}", "cost": "", "cmc": 0, "text": text,
            "produced": set(cols), "identity": set(cols), "legal": True, "gc": False, "mdfc_land": False}


SHOCK = land("Hallowed Fountain", "Plains Island", "WU",
             "({T}: Add {W} or {U}.)\nAs this land enters, you may pay 2 life. If you don't, it enters tapped.")
TANGO = land("Prairie Stream", "Plains Island", "WU",
             "({T}: Add {W} or {U}.)\nThis land enters tapped unless you control two or more basic lands.")
TURBULENT = land("Turbulent Shore", "Plains Island", "WU",
                 "({T}: Add {W} or {U}.)\nThis land enters tapped unless your opponents control eight or more lands.")

m.IDENTITY |= set("WUBRG")
m.NO_BASICS[0] = True
assert m.land_status(TANGO) == "tapped"
assert m.land_status(SHOCK) == "conditional"
assert m.land_status(TURBULENT) == "conditional"

syn = {"fam": {}, "landfall": None, "lifeloss": None, "lifegain": None}
assert m.land_bonus(SHOCK, syn) >= m.land_bonus(TURBULENT, syn)

m.NO_BASICS[0] = False
assert m.land_status(TANGO) == "conditional"
print("OK")
