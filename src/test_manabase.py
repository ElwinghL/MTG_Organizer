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

# Filtre des candidats : un terrain de terrains_bannis n'est jamais proposé.
ctx = {"cmd": None, "tribal": [], "no_tribal": True, "spells": [],
       "avail_types": set(m.BASIC_TYPE_COLOR), "families": set(), "lifeloss_on": False}
cards = {c["name"].lower(): c for c in (SHOCK, TURBULENT)}
m.BANNED_LANDS.add("turbulent shore")
cands, excl = m.candidate_lands(cards, set(), set("WUBRG"), ctx, syn, False, False)
assert [c["name"] for c in cands] == ["Hallowed Fountain"], cands
assert excl["interdit"] == 1, excl
print("OK")
