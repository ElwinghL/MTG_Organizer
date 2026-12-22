"""Atelier : logique de l'accueil et de la fiche de deck, sans prompt_toolkit (vue : vues/atelier.py ; contrôleur :
controleurs/atelier.py, qui lit et écrit les fichiers). Les écrans ne font qu'afficher ces sessions et leur passer
les touches."""
import argparse
import re
import shlex

import fiche as fi
import manabase as mb
import regles_speciales as rs
import styles

# touche de la fiche -> (entrée lancée, libellé) ; c et m partent de la liste d'origine, les autres de decklist/
ACTIONS = {"c": ("chaine", "chaîne complète"), "m": ("manabase", "manabase"), "e": ("equilibrage", "équilibrage"),
           "v": ("homogeneise", "valider (impressions, decklist/, vault, presse-papier)"), "t": ("tts", "TTS")}
DEPUIS_ORIGINAUX = {"chaine", "manabase"}
# l'atelier ouvre toujours les écrans à cocher (terrains, équilibrage), comme le faisait le menu
INTERACTIF = {"chaine", "manabase", "equilibrage"}


def resume(entries, find):
    """{"cartes", "terrains", "mvs"} d'une liste (entrées de mb.parse_lines) : MV des sorts trouvés dans l'index."""
    out = {"cartes": 0, "terrains": 0, "mvs": []}
    for e in entries:
        if not e["name"]:
            continue
        c = find(e["name"])
        out["cartes"] += e["qty"]
        if c and mb.is_land(c):
            out["terrains"] += e["qty"]
        elif c:
            out["mvs"] += [c["cmc"]] * e["qty"]
    return out


def mv_moyenne(mvs):
    return sum(mvs) / len(mvs) if mvs else 0.0


def but_texte(b):
    """« style mutate « Mutation » », « tribal Bear », « landfall »."""
    if b["sorte"] == "style":
        return f"style {b['nom']} « {styles.STYLES[b['nom']][0]} »"
    return f"{b['sorte']} {b['nom']}" if "nom" in b else b["sorte"]


def but_depuis_texte(texte):
    """But tapé dans la fiche (« tribal Elf », « style flash », « landfall ») ; ValueError si la sorte est inconnue."""
    sorte, _, nom = texte.strip().partition(" ")
    sorte = sorte.lower()
    if sorte in fi.SANS_NOM and not nom.strip():
        return {"sorte": sorte}
    if sorte in fi.AVEC_NOM:
        return {"sorte": sorte, "nom": nom.strip()}
    raise ValueError(f"but : « sorte nom » attendu (sortes : {', '.join([*fi.AVEC_NOM, *fi.SANS_NOM])})")


def completions_but(texte, ctypes, keywords):
    """[(texte inséré, libellé)] pour le champ des buts : la sorte, puis le nom (type de créature, mot-clé ou style
    avec son libellé)."""
    sorte, sep, nom = texte.lstrip().partition(" ")
    if not sep:
        return [(s, s) for s in [*fi.AVEC_NOM, *fi.SANS_NOM] if s.startswith(sorte.lower())]
    noms = {"tribal": [(t, t) for t in ctypes], "mot-cle": [(k, k) for k in keywords],
            "style": [(n, f"{n} · {lab}") for n, (lab, *_r) in styles.STYLES.items()]}.get(sorte.lower(), [])
    cle = nom.strip().lower()
    hits = [(f"{sorte} {n}", lab) for n, lab in noms if cle in n.lower() or cle in lab.lower()]
    hits.sort(key=lambda h: (not h[0].split(" ", 1)[1].lower().startswith(cle), h[0]))
    return hits[:60]


def commander_completions(text, cards):
    """[(texte inséré, texte affiché)] après --commander « text » ; cards : {nom : carte} des commandants possibles.
    Un Background n'est proposé qu'en second ; « A ; » seulement après un A qui permet un second commandant, puis
    les seuls seconds permis avec A (décision de l'utilisateur)."""
    first, sep, rest = text.partition(";")
    key = rest if sep else text
    words = key.lower().split()
    if sep:
        a = cards.get(first.strip())
        if a is None or not rs.allows_second(a):
            return []
        hits = [n for n, c in cards.items() if n != first.strip() and all(w in n.lower() for w in words)
                and rs.pair_problem(a, c) is None]
    else:
        hits = [n for n, c in cards.items() if "Background" not in c["type"] and all(w in n.lower() for w in words)]
    hits.sort(key=lambda n: (not n.lower().startswith(key.strip().lower()), n))
    out = []
    for n in hits[:60]:
        if sep:
            out.append((f'"{first.strip()} ; {n}"', n))
        else:
            out.append((f'"{n}"', n))
            if rs.allows_second(cards[n]):
                out.append((f'"{n} ; ', f"{n} ; (second commandant)"))
    return out


def option_values(before, lists):
    """(texte à remplacer, valeurs proposées) quand le curseur suit une option à valeurs
    (--tribal, --mot-cle...) de `lists` ; None sinon."""
    m = re.search(r"(--[\w-]+)\s+(\"?)([^\"\s]*)$", before)
    if not m or m.group(1) not in lists:
        return None
    return m.group(2) + m.group(3), [v for v in lists[m.group(1)] if v.lower().startswith(m.group(3).lower())]


def _arg(a):
    """Argument d'une option tel que l'affiche l'aide : « N », « [PRIX] », « NOM... »."""
    if a.nargs == 0:
        return ""
    mv = a.metavar or a.dest.upper()
    return {"?": f"[{mv}]", "+": f"{mv}...", "*": f"[{mv}...]"}.get(a.nargs, mv)


def options_du_parseur(ap, prefixe="", sauf=()):
    """(option, argument, description, répétable) de chaque option visible. Une sous-commande sans sous-commandes
    devient une ligne (« favori ajouter », « CODE... [--position N] ») ; les autres sont parcourues."""
    out = []
    for a in ap._actions:
        if isinstance(a, argparse._SubParsersAction):
            for choix in a._choices_actions:
                sous = a.choices[choix.dest]
                nom = prefixe + choix.dest
                if any(isinstance(x, argparse._SubParsersAction) for x in sous._actions):
                    out += options_du_parseur(sous, nom + " ")
                    continue
                params = [_arg(x) if not x.option_strings else f"[{x.option_strings[-1]} {_arg(x)}]".replace(" ]", "]")
                          for x in sous._actions
                          if x.help != argparse.SUPPRESS and "-h" not in x.option_strings]
                out.append((nom, " ".join(params), choix.help or "", False))
            continue
        if not a.option_strings or a.help == argparse.SUPPRESS:
            continue
        opt = next((o for o in a.option_strings if o.startswith("--")), a.option_strings[0])    # --libre, pas --no-lock
        if opt in ("-h", "--help") or opt in sauf:
            continue
        out.append((opt, _arg(a), a.help or "", isinstance(a, (argparse._AppendAction, argparse._ExtendAction))))
    return out


def pour_parseur(argv, ap):
    """Les options de argv que le parseur ap connaît, avec leurs valeurs : la fiche porte celles de la chaîne,
    l'équilibrage ou TTS seuls refuseraient celles de la manabase (--gate...)."""
    connues = {o for a in ap._actions for o in a.option_strings}
    return [w for g in fi._groupes(argv) if g[0] in connues for w in g]


def commande(action, fiche, chemin, ap):
    """[entrée, deck, options...] lancée pour la touche action de la fiche ; ap : parseur de l'entrée."""
    entree = ACTIONS[action][0]
    if entree == "homogeneise":                        # l'homogénéisation nomme son option --commandant
        return [entree, str(chemin), "--commandant", " ; ".join(fiche["commandant"])]
    argv = pour_parseur(fi.options(fiche), ap)
    return [entree, str(chemin), *argv, *(["--interactif"] if entree in INTERACTIF else [])]


class AccueilSession:
    """Liste des decks puis « Outils » ; decks : [{"nom", "en_cours", ...}] triés par le contrôleur."""

    def __init__(self, decks, choisi=None):
        self.decks = decks
        noms = [d["nom"] for d in decks]
        self.i = noms.index(choisi) if choisi in noms else 0

    def taille(self):
        return len(self.decks) + 1                      # + Outils

    def bouger(self, pas):
        self.i = (self.i + pas) % self.taille()

    def choix(self):
        """("deck", nom) ou ("outils", None)."""
        return ("deck", self.decks[self.i]["nom"]) if self.i < len(self.decks) else ("outils", None)


class FicheSession:
    """Fiche d'un deck en cours d'édition. Chaque changement est validé (fiche.valider) puis enregistré par
    enregistrer(fiche) ; refusé, la fiche reste telle quelle et message dit pourquoi."""

    def __init__(self, nom, fiche, find, enregistrer):
        self.nom, self.fiche, self.find, self.enregistrer = nom, fiche, find, enregistrer
        self.message = ""

    def _changer(self, **k):
        nouvelle = {**self.fiche, **k}
        try:
            fi.valider(nouvelle, self.find)
        except ValueError as e:
            self.message = str(e)
            return False
        self.fiche, self.message = nouvelle, "enregistré"
        self.enregistrer(nouvelle)
        return True

    def commandant(self, texte):
        noms = [n.strip().strip("\"'") for n in texte.split(";") if n.strip().strip("\"'")]
        cartes = [self.find(n) for n in noms]
        # nom Scryfall exact quand la carte est trouvée ; sinon valider dit lequel manque
        return self._changer(commandant=[c["name"] if c else n for n, c in zip(noms, cartes, strict=True)])

    def ajouter_but(self, texte):
        try:
            b = but_depuis_texte(texte)
        except ValueError as e:
            self.message = str(e)
            return False
        if b in self.fiche["buts"]:
            self.message = "but déjà présent"
            return False
        return self._changer(buts=[*self.fiche["buts"], b])

    def retirer_but(self, i):
        if not 0 <= i < len(self.fiche["buts"]):
            return False
        return self._changer(buts=[b for k, b in enumerate(self.fiche["buts"]) if k != i])

    def options(self, texte):
        try:
            argv = shlex.split(texte)
        except ValueError as e:
            self.message = f"options : {e}"
            return False
        return self._changer(options=argv)
