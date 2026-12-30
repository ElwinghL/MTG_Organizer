"""Données de la page d'aperçu des impressions (src/vues/web/apercu/) : classement et origine d'une
impression, impressions d'une carte ou d'un jeton, page d'un deck et mode Jetons. Le contrôleur
controleurs/apercu.py lit les fichiers, sert la page et enregistre les choix."""

import re
from collections import Counter
from collections.abc import Collection, Iterable
from pathlib import Path
from typing import Any

import esthetique as es
import homogeneise_sets as hs
import sets_config as sc
import vault_obsidian as vo

# dicts de l'index (carte, jetons), de la config des sets et de la page (JSON servi au navigateur)
type Dico = dict[str, Any]
# (set, numéro) -> (nom du set, date de sortie, petite image, illustrations) : scryfall_bulk.build_prints
type IndexImpressions = dict[tuple[str, str], tuple[Any, ...]]


def classify(p: Dico, card: Dico, rg: hs.Reglages) -> tuple[str, str]:
    """(classe CSS, libellé) d'une impression, selon les réglages de l'homogénéisation (rg : hs.reglages de la
    config, hs.classement)."""
    fam = es.famille(card["type"], produit_du_mana=bool(card.get("produced")))
    if rg.regles.style(p, fam):
        return "ok", "style favori"
    rang, _faveur, raison = hs.classement(p, fam, rg)
    if rang == 0:
        return "ok", "lisible"
    if rang == 1:
        return "mid", f"second choix ({raison})"
    return "bad", f"{'jamais' if rang == es.RANG['jamais'] else 'à éviter'} ({raison})"


def origin(key: str, set_code: str | None, num: str | None, cfg: Dico) -> str:
    """Origine de l'impression actuelle d'une carte (clé = nom Scryfall en minuscules)."""
    if not set_code:
        return "aucune"
    s, n = set_code.lower(), str(num or "")
    if cfg.get("impressions", {}).get(key) == [s, n]:
        return "choisi"
    if key in hs.SKIP_NAMES and s == cfg["terrains"]:
        return "force"
    if s in cfg["favoris"]:
        return "prefere"
    return "algo"


def card_prints(card: Dico, pindex: IndexImpressions, cfg: Dico) -> list[Dico]:
    """Impressions d'une carte groupées par set, du plus récent au plus ancien (pour la page)."""
    sets: dict[str, Dico] = {}
    rg = hs.reglages(cfg)
    for p in card["prints"]:
        set_name, rel, img = pindex.get((p["set"], p["num"]), ("", "", ""))[:3]
        cls, lbl = classify(p, card, rg)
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


def tokens_page(tokens: dict[str, Dico], prints: dict[str, Dico], cfg: Dico) -> list[Dico]:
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


def token_prints(key: str, prints: dict[str, Dico]) -> list[Dico]:
    """Impressions d'un jeton groupées par set (même forme que card_prints, sans état de set)."""
    sets: dict[str, Dico] = {}
    for s, n in prints[key]["prints"]:
        sets.setdefault(s, {"code": s, "name": s.upper(), "rel": "", "state": None, "prints": []})["prints"].append(
            {"num": n, "img": prints[key].get("img", {}).get((s, n), ""), "cls": "ok", "lbl": ""}
        )
    return sorted(sets.values(), key=lambda x: x["code"])


def deck_page(
    deck: Path,
    cards: Iterable[tuple[int, str, str | None, str | None, Dico | None]],
    pindex: IndexImpressions,
    cfg: Dico,
    commanders: Iterable[str] = (),
    side: Collection[str] = frozenset(),
    tokens: Iterable[tuple[str, str, str, str]] = (),
    tprints: dict[str, Dico] | None = None,
    commander_imgs: dict[str, str] | None = None,
) -> Dico:
    """Page d'un deck, en données : sections commandant, types (vo.SORT_ORDER), sideboard (side : noms en minuscules
    des cartes hors du deck), puis les jetons du deck [(clé, nom, set, num)].
    commanders : noms (un, ou deux partenaires) ; commander_imgs : {nom en minuscules : URL de son image
    (config/commandants.json)}, prioritaire sur Scryfall."""
    lows = {n.lower() for n in commanders}
    imgs = commander_imgs or {}

    def section(e: tuple[int, str, str | None, str | None, Dico | None]) -> tuple[int, int, str]:
        name = e[1].lower()
        if name in lows:
            return 0, 0, "Commandant"
        if name in side:
            return 2, 0, "Sideboard"
        r = vo.type_rank(e[4])
        return 1, r, (vo.SORT_ORDER[r][1] if r < len(vo.SORT_ORDER) else "Autres")

    sections: list[Dico] = []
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
    tprints = tprints or {}  # None : pas de jeton à afficher (tests) ; un jeton sans impressions arrête la page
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


def page_esthetique(cfg: Dico, valeurs: Dico) -> Dico:
    """Écran des réglages esthétiques : niveaux, familles (et leur parente), valeurs connues de chaque critère
    (esthetique.valeurs_connues) et réglages actuels de l'utilisateur."""
    return {"niveaux": list(es.NIVEAUX), "familles": es.FAMILLES, "criteres": valeurs, "reglages": cfg["esthetique"]}
