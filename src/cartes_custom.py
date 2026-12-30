"""cartes_custom.py — cartes personnalisées (hors Scryfall).

Dépose un fichier .txt par carte dans le dossier « custom/ » (à la racine du projet).
Ces cartes sont ajoutées automatiquement à l'index partagé : tu peux ensuite les
utiliser comme commandant (manabase.py --commander "Chat Pelle") ou les mettre dans
une decklist. L'index Scryfall n'a PAS besoin d'être reconstruit.

Format d'un fichier (voir custom/_modele.txt ; les fichiers commençant par _ sont ignorés) :

    Nom: Chat Pelle
    Coût: {1}{R}{G}
    Type: Legendary Creature — Human Berserker
    FE: 3/2
    Identité: R G          (facultatif : déduite du coût et du texte sinon)
    Produit: C             (facultatif, terrains / sources : couleurs produites)
    Texte:
    Initiative
    Whenever ... (une ligne par capacité, EN ANGLAIS comme le texte Oracle,
    pour que les détections de synergie — Gate, landfall, Add {C}... — fonctionnent)

Une image du même nom (Chat Pelle.png) peut rester à côté : elle est simplement ignorée.

Utilisation en ligne de commande :
    lanceur.py cartes-custom            liste et vérifie les cartes du dossier custom/
"""

import re
from typing import Any

COLORS = "WUBRG"
_FIELDS = {
    "nom": "name",
    "name": "name",
    "cout": "cost",
    "coût": "cost",
    "cost": "cost",
    "type": "type",
    "fe": "pt",
    "f/e": "pt",
    "pt": "pt",
    "force/endurance": "pt",
    "identite": "identity",
    "identité": "identity",
    "identity": "identity",
    "produit": "produced",
    "produced": "produced",
    "texte": "text",
    "text": "text",
}


def _cmc(cost: str) -> int:
    total = 0
    for sym in re.findall(r"\{([^}]+)\}", cost or ""):
        if sym.isdigit():
            total += int(sym)
        elif sym.upper() == "X":
            continue
        else:
            total += 1
    return total


def _symbol_colors(text: str) -> set[str]:
    cols = set()
    for sym in re.findall(r"\{([^}]+)\}", text or ""):
        cols |= {ch for ch in sym.upper() if ch in COLORS}
    return cols


def parse_card(raw: str) -> tuple[str, dict[str, Any]]:
    """Carte maison d'après le texte de son fichier (lu par controleurs/donnees.py). Renvoie (clé, info) ou lève
    ValueError."""
    fields, text_lines, in_text = {}, [], False
    for line in raw.splitlines():
        if in_text:
            text_lines.append(line)
            continue
        m = re.match(r"^\s*([^:]{1,20}?)\s*:\s*(.*)$", line)
        if not m:
            continue
        key = _FIELDS.get(m.group(1).strip().lower())
        if key is None:
            continue
        if key == "text":
            in_text = True
            if m.group(2).strip():
                text_lines.append(m.group(2))
        else:
            fields[key] = m.group(2).strip()
    name, ctype = fields.get("name"), fields.get("type")
    if not name or not ctype:
        raise ValueError("champs « Nom » et « Type » obligatoires")
    cost = fields.get("cost", "")
    text = "\n".join(text_lines).strip()
    ident = _symbol_colors(cost) | _symbol_colors(text)
    if fields.get("identity"):
        ident = {ch for ch in fields["identity"].upper() if ch in COLORS}
    produced = {ch for ch in fields.get("produced", "").upper() if ch in COLORS + "C"}
    if not produced and "Land" in ctype:
        for m in re.finditer(r"\{T\}[^:\n]*:\s*Add ([^.\n]*)", text):
            produced |= set(re.findall(r"\{([WUBRGC])\}", m.group(1).upper()))  # symboles seuls : pas le R de « or »
            if re.search(r"any (?:one )?color", m.group(1)):
                produced |= set(COLORS)
    info: dict[str, Any] = {
        "name": name,
        "type": ctype,
        "cost": cost,
        "cmc": _cmc(cost),
        "text": text,
        "produced": produced,
        "identity": ident,
        "legal": True,
        "gc": False,
        "mdfc_land": False,
        "prints": [],
        "custom": True,
        "pt": fields.get("pt", ""),
    }
    return name.lower(), info
