"""Fiche d'un deck (config/decks.json) : ce qui le décrit d'un lancement à l'autre, à la place des options retenues
par le menu ou l'historique. Modèle pur : le contrôleur (controleurs/config.py) lit et écrit le fichier.

Forme : {"commandant": ["Nom Scryfall", ...], "buts": [{"sorte": ..., "nom": ...}], "options": [argv]}
- commandant : un nom, ou deux (partenaires) ;
- buts : ce que le deck cherche à faire ; tribal, mot-cle et style ont un nom, landfall, gain-vie et perte-vie non ;
- options : les autres options de la chaîne (manabase, équilibrage), en argv, sans les options d'un seul lancement
  (EXECUTION)."""

import manabase as mb
import regles_speciales as rs
import styles

AVEC_NOM = {"tribal": "--tribal", "mot-cle": "--mot-cle", "style": "--style"}
SANS_NOM = {"landfall": "--landfall", "gain-vie": "--gain-vie", "perte-vie": "--perte-vie"}
# propres à un lancement (écran, presse-papier, téléchargement) : jamais gardées dans la fiche
EXECUTION = {"--interactif", "--no-clipboard", "--no-homogeneise", "--no-vault", "--sans-equilibrage", "--refresh"}
_OPTION_BUT = {v: k for k, v in {**AVEC_NOM, **SANS_NOM}.items()}


def _groupes(argv):
    """[[option, valeurs...]] : une option suivie des mots sans -- qui la suivent (« --taille 100 »)."""
    out = []
    for w in argv:
        if w.startswith("--") or not out:
            out.append([w])
        else:
            out[-1].append(w)
    return out


def options(fiche):
    """argv de la chaîne pour cette fiche : commandant, buts, puis les autres options."""
    out = ["--commander", " ; ".join(fiche["commandant"])]
    for b in fiche["buts"]:
        out += [AVEC_NOM[b["sorte"]], b["nom"]] if b["sorte"] in AVEC_NOM else [SANS_NOM[b["sorte"]]]
    return out + list(fiche["options"])


def avec_sans_categories(fiche, sans):
    """Fiche dont les options ne gardent, des --sans-categorie, que celles de sans (écran des catégories de
    l'équilibrage)."""
    garde = [w for g in _groupes(fiche["options"]) if g[0] != "--sans-categorie" for w in g]
    return {**fiche, "options": garde + [w for c in sans for w in ("--sans-categorie", c)]}


def depuis_argv(argv):
    """Fiche tirée d'une ligne de commande de la chaîne (migration depuis le menu ou l'historique). Les noms du
    commandant restent tels que donnés (« Arzakon ») : le contrôleur les complète avec l'index. Un but répété
    (« --tribal Merfolk --tribal Merfolk ») n'est gardé qu'une fois."""
    fiche = {"commandant": [], "buts": [], "options": []}
    # « --tribal=Elf » (forme argparse) : coupé en deux mots, sinon la valeur serait perdue
    mots = [m for w in argv for m in (w.split("=", 1) if w.startswith("--") else [w])]
    for cle, *vals in _groupes(mots):
        if cle in EXECUTION:
            continue
        if cle == "--commander":
            fiche["commandant"] = [n.strip() for n in " ".join(vals).split(";") if n.strip()]
        elif cle in _OPTION_BUT:
            but = {"sorte": _OPTION_BUT[cle], **({"nom": " ".join(vals)} if cle in AVEC_NOM.values() else {})}
            if but not in fiche["buts"]:
                fiche["buts"].append(but)
        else:
            fiche["options"] += [cle, *vals]
    return fiche


def valider(fiche, find):
    """Arrête (ValueError, message clair) une fiche mal formée ; find(nom) -> carte de l'index ou None."""
    if set(fiche) != {"commandant", "buts", "options"}:
        raise ValueError(f"clés attendues : commandant, buts, options (trouvé : {', '.join(sorted(fiche))})")
    cmd = fiche["commandant"]
    if not isinstance(cmd, list) or not 1 <= len(cmd) <= 2:
        raise ValueError("commandant : un nom, ou deux (partenaires)")
    cs = []
    for nom in cmd:
        cs.append(find(nom))
        if cs[-1] is None:
            raise ValueError(f"commandant introuvable dans l'index : {nom}")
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
        if sorte in SANS_NOM:
            if set(b) != {"sorte"}:
                raise ValueError(f"but {sorte} : pas de nom attendu ({b})")
        elif sorte in AVEC_NOM:
            if set(b) != {"sorte", "nom"} or not str(b["nom"]).strip():
                raise ValueError(f"but {sorte} : un nom est attendu ({b})")
            if sorte == "style" and b["nom"] not in styles.STYLES:
                raise ValueError(f"style inconnu : {b['nom']} (styles : {', '.join(styles.STYLES)})")
        else:
            raise ValueError(f"sorte de but inconnue : {sorte} (sortes : {', '.join([*AVEC_NOM, *SANS_NOM])})")
    opts = fiche["options"]
    if not isinstance(opts, list) or not all(isinstance(o, str) for o in opts):
        raise ValueError("options : une liste de mots (argv)")
    hors = sorted({o.split("=", 1)[0] for o in opts} & (EXECUTION | set(_OPTION_BUT) | {"--commander"}))
    if hors:
        raise ValueError(f"options : {', '.join(hors)} n'y ont pas leur place (commandant, buts, ou un seul lancement)")
