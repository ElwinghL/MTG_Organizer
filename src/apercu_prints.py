"""Données de la page d'aperçu des impressions (src/vues/web/apercu/) : classement et origine d'une
impression, impressions d'une carte ou d'un jeton, page d'un deck et mode Jetons. Le contrôleur
controleurs/apercu.py lit les fichiers, sert la page et enregistre les choix."""

import re
from collections import Counter

import homogeneise_sets as hs
import sets_config as sc
import vault_obsidian as vo


def classify(p, card_type, name):
    """(classe CSS, libellé) d'une impression, selon les règles de homogeneise_sets.py."""
    c = dict(p, type_line=card_type)
    is_land = "Land" in card_type
    if "Basic" in card_type:
        c = hs.basic_relaxed(c)  # full art autorisé pour les basiques
    if c.get("digital"):
        return "bad", "numérique"
    if hs.is_foil_only(c):
        return "bad", "foil seulement"
    if is_land:
        if hs.is_readable_land_print(c):
            return "ok", "lisible"
        if hs.is_ugly_land_print(c):
            return "bad", "à éviter (scène / promo / effet de cadre...)"
        return "mid", "second choix (cadre ancien / bordure blanche)"
    if name.lower() in hs.ROCK_NAMES:
        return ("ok", "lisible") if hs.is_rock_print_ok(c) else ("bad", "à éviter")
    if hs.is_visually_coherent(c):
        return "ok", "lisible"
    return "mid", "second choix (cadre ancien / bordure / effet)"


def origin(key, set_code, num, cfg):
    """Origine de l'impression actuelle d'une carte (clé = nom Scryfall en minuscules)."""
    if not set_code:
        return "aucune"
    s, n = set_code.lower(), str(num or "")
    if cfg.get("impressions", {}).get(key) == [s, n]:
        return "choisi"
    fp = hs.FORCED_PRINTS.get(key)
    if (fp and fp[0] == s and fp[1] in (None, n)) or (key in hs.SKIP_NAMES and s == cfg["terrains"]):
        return "force"
    if s in cfg["favoris"]:
        return "prefere"
    return "algo"


def card_prints(card, pindex, cfg):
    """Impressions d'une carte groupées par set, du plus récent au plus ancien (pour la page)."""
    sets = {}
    for p in card["prints"]:
        set_name, rel, img = pindex.get((p["set"], p["num"]), ("", "", ""))[:3]
        cls, lbl = classify(p, card["type"], card["name"])
        s = sets.setdefault(
            p["set"],
            {
                "code": p["set"],
                "name": set_name or p["set"].upper(),
                "rel": rel,
                "state": sc.state_of(cfg, p["set"]),
                "prints": [],
            },
        )
        s["prints"].append({"num": p["num"], "img": img, "cls": cls, "lbl": lbl})
    for s in sets.values():
        s["prints"].sort(key=lambda x: (int(re.sub(r"\D", "", x["num"]) or 0), x["num"]))
    return sorted(sets.values(), key=lambda s: (s["rel"], s["code"]), reverse=True)


def tokens_page(tokens, prints, cfg):
    """Mode Jetons, en données : un jeton par tuile, impression forcée (config) ou la plus choisie par l'algo."""
    forced = cfg.get("jetons", {})
    out = []
    for key, tk in sorted(tokens.items(), key=lambda kv: kv[1]["name"]):
        picks = Counter(tk["decks"].values())
        if key in forced:
            (s, n), o, variantes = forced[key][:2], "choisi", 0
        else:
            (s, n), o, variantes = picks.most_common(1)[0][0], "algo", len(picks)
        out.append(
            {
                "key": key,
                "name": tk["name"],
                "set": s,
                "num": n,
                "img": prints[key].get("img", {}).get((s, n), ""),
                "origine": o,
                "decks": sorted(tk["decks"]),
                "variantes": variantes if variantes > 1 else 0,
            }
        )
    return out


def token_prints(key, prints):
    """Impressions d'un jeton groupées par set (même forme que card_prints, sans état de set)."""
    sets = {}
    for s, n in prints[key]["prints"]:
        sets.setdefault(s, {"code": s, "name": s.upper(), "rel": "", "state": None, "prints": []})["prints"].append(
            {"num": n, "img": prints[key].get("img", {}).get((s, n), ""), "cls": "ok", "lbl": ""}
        )
    return sorted(sets.values(), key=lambda x: x["code"])


def deck_page(deck, cards, pindex, cfg, commanders=(), side=frozenset(), tokens=(), tprints=None, commander_imgs=None):
    """Page d'un deck, en données : sections commandant, types (vo.SORT_ORDER), sideboard (side : noms en minuscules
    des cartes hors du deck), puis les jetons du deck [(clé, nom, set, num)].
    commanders : noms (un, ou deux partenaires) ; commander_imgs : {nom en minuscules : URL de son image
    (config/commandants.json)}, prioritaire sur Scryfall."""
    lows = {n.lower() for n in commanders}
    imgs = commander_imgs or {}

    def section(e):
        name = e[1].lower()
        if name in lows:
            return 0, 0, "Commandant"
        if name in side:
            return 2, 0, "Sideboard"
        r = vo.type_rank(e[4])
        return 1, r, (vo.SORT_ORDER[r][1] if r < len(vo.SORT_ORDER) else "Autres")

    sections = []
    for e in sorted(cards, key=lambda e: section(e)[:2]):
        q, name, set_code, num, card = e
        sec = section(e)
        if not sections or sections[-1]["titre"] != sec[2]:
            sections.append({"titre": sec[2], "cartes": []})
        key = card["name"].lower() if card else name.lower()
        img = pindex.get(((set_code or "").lower(), num or ""), ("", "", ""))[2]
        if sec[0] == 0:
            img = imgs.get(name.lower(), img)
        # carte maison ou absente de l'index : affichée, sans autres impressions à proposer
        hors = (
            None if card is not None and not card.get("custom") else ("carte personnalisée" if card else "introuvable")
        )
        sections[-1]["cartes"].append(
            {
                "qty": q,
                "name": name,
                "set": (set_code or "").lower(),
                "num": num or "",
                "img": img,
                "origine": origin(key, set_code, num, cfg),
                "hors": hors,
            }
        )
    forced = cfg.get("jetons", {})
    jetons = [
        {
            "key": key,
            "name": name,
            "set": s,
            "num": n,
            "img": tprints[key].get("img", {}).get((s, n), ""),
            "origine": "choisi" if key in forced else "algo",
        }
        for key, name, s, n in tokens
    ]
    return {"deck": deck.stem, "sections": sections, "jetons": jetons}
