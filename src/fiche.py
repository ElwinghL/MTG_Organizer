"""Fiche d'un deck (config/decks.json) : ce qui le décrit d'un lancement à l'autre, à la place des options retenues
par le menu ou l'historique. Modèle pur : le contrôleur (controleurs/config.py) lit et écrit le fichier.

Forme : {"commandant": ["Nom Scryfall", ...], "buts": [{"sorte": ..., "nom": ...}], "options": [argv]}
- commandant : un nom, ou deux (partenaires) ;
- buts : ce que le deck cherche à faire : tribal, mot-cle ou style, avec un nom ; les anciens buts sans nom landfall,
  gain-vie et perte-vie sont lus comme les styles landfall, lifegain et lifeloss (a_jour) ;
- options : les autres options de la chaîne (manabase, équilibrage), en argv, sans les options d'un seul lancement
  (EXECUTION)."""

from collections.abc import Callable
from typing import Any

import manabase as mb
import regles_speciales as rs
import styles

AVEC_NOM = {"tribal": "--tribal", "mot-cle": "--mot-cle", "style": "--style"}
# anciens buts sans nom -> style (les options --landfall... sont des alias cachés de --style : styles.ALIAS)
ANCIENS = {"landfall": "landfall", "gain-vie": "lifegain", "perte-vie": "lifeloss"}
# propres à un lancement (écran, presse-papier, téléchargement) : jamais gardées dans la fiche
EXECUTION = {"--interactif", "--no-clipboard", "--no-homogeneise", "--no-vault", "--sans-equilibrage", "--refresh"}
_OPTION_BUT = {v: k for k, v in AVEC_NOM.items()}


def a_jour(fiche: dict[str, Any]) -> dict[str, Any]:
    """Fiche dont les anciens buts (landfall, gain-vie, perte-vie) sont devenus des buts style ; un but en double
    après la conversion n'est gardé qu'une fois. Les autres fiches sont rendues telles quelles."""
    if not any(b.get("sorte") in ANCIENS for b in fiche.get("buts", ())):
        return fiche
    buts = []
    for ancien in fiche["buts"]:
        b = (
            {"sorte": "style", "nom": ANCIENS[ancien["sorte"]]}
            if ancien.get("sorte") in ANCIENS and set(ancien) == {"sorte"}
            else ancien
        )
        if b not in buts:
            buts.append(b)
    return {**fiche, "buts": buts}


def _groupes(argv: list[str]) -> list[list[str]]:
    """[[option, valeurs...]] : une option suivie des mots sans -- qui la suivent (« --taille 100 »)."""
    out: list[list[str]] = []
    for w in argv:
        if w.startswith("--") or not out:
            out.append([w])
        else:
            out[-1].append(w)
    return out


def options(fiche: dict[str, Any]) -> list[str]:
    """argv de la chaîne pour cette fiche : commandant, buts, puis les autres options."""
    out = ["--commander", " ; ".join(fiche["commandant"])]
    for b in a_jour(fiche)["buts"]:
        out += [AVEC_NOM[b["sorte"]], b["nom"]]
    return out + list(fiche["options"])


def avec_sans_categories(fiche: dict[str, Any], sans: list[str]) -> dict[str, Any]:
    """Fiche dont les options ne gardent, des --sans-categorie, que celles de sans (écran des catégories de
    l'équilibrage)."""
    garde = [w for g in _groupes(fiche["options"]) if g[0] != "--sans-categorie" for w in g]
    return {**fiche, "options": garde + [w for c in sans for w in ("--sans-categorie", c)]}


def depuis_argv(argv: list[str]) -> dict[str, Any]:
    """Fiche tirée d'une ligne de commande de la chaîne (migration depuis le menu ou l'historique). Les noms du
    commandant restent tels que donnés (« Arzakon ») : le contrôleur les complète avec l'index. Un but répété
    (« --tribal Merfolk --tribal Merfolk ») n'est gardé qu'une fois."""
    fiche: dict[str, Any] = {"commandant": [], "buts": [], "options": []}
    # « --tribal=Elf » (forme argparse) : coupé en deux mots, sinon la valeur serait perdue
    mots = [m for w in argv for m in (w.split("=", 1) if w.startswith("--") else [w])]
    for cle, *vals in _groupes(mots):
        if cle in EXECUTION:
            continue
        if cle == "--commander":
            fiche["commandant"] = [n.strip() for n in " ".join(vals).split(";") if n.strip()]
        elif cle in _OPTION_BUT or cle in styles.ALIAS:
            but = (
                {"sorte": _OPTION_BUT[cle], "nom": " ".join(vals)}
                if cle in _OPTION_BUT
                else {"sorte": "style", "nom": styles.ALIAS[cle]}
            )
            if but not in fiche["buts"]:
                fiche["buts"].append(but)
        else:
            fiche["options"] += [cle, *vals]
    return fiche


def valider(fiche: dict[str, Any], find: Callable[[str], dict[str, Any] | None]) -> None:
    """Arrête (ValueError, message clair) une fiche mal formée ; find(nom) -> carte de l'index ou None."""
    if set(fiche) != {"commandant", "buts", "options"}:
        raise ValueError(f"clés attendues : commandant, buts, options (trouvé : {', '.join(sorted(fiche))})")
    cmd = fiche["commandant"]
    if not isinstance(cmd, list) or not 1 <= len(cmd) <= 2:
        raise ValueError("commandant : un nom, ou deux (partenaires)")
    cs = []
    for nom in cmd:
        c = find(nom)
        if c is None:
            raise ValueError(f"commandant introuvable dans l'index : {nom}")
        cs.append(c)
    # un Background n'est pas une créature : seul le second d'un couple peut l'être (comme mb.commander_in_list)
    for c in cs[:1] if len(cs) == 2 else cs:
        if not mb.can_command(c):
            raise ValueError(
                f"{c['name']} ne peut pas être commandant (ni créature légendaire, ni « can be your commander »)"
            )
    why = rs.pair_problem(*cs) if len(cs) == 2 else None
    if why:
        raise ValueError(why)
    for b in fiche["buts"]:
        sorte = b.get("sorte")
        if sorte in ANCIENS:
            if set(b) != {"sorte"}:
                raise ValueError(f"but {sorte} : pas de nom attendu ({b})")
        elif sorte in AVEC_NOM:
            if set(b) != {"sorte", "nom"} or not str(b["nom"]).strip():
                raise ValueError(f"but {sorte} : un nom est attendu ({b})")
            if sorte == "style" and b["nom"] not in styles.STYLES:
                raise ValueError(f"style inconnu : {b['nom']} (styles : {', '.join(styles.STYLES)})")
        else:
            raise ValueError(f"sorte de but inconnue : {sorte} (sortes : {', '.join(AVEC_NOM)})")
    opts = fiche["options"]
    if not isinstance(opts, list) or not all(isinstance(o, str) for o in opts):
        raise ValueError("options : une liste de mots (argv)")
    hors = sorted(
        {o.split("=", 1)[0] for o in opts} & (EXECUTION | set(_OPTION_BUT) | set(styles.ALIAS) | {"--commander"})
    )
    if hors:
        raise ValueError(f"options : {', '.join(hors)} n'y ont pas leur place (commandant, buts, ou un seul lancement)")
