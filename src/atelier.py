"""Atelier : logique de l'accueil et de la fiche de deck, sans prompt_toolkit (vue : vues/atelier.py ; contrôleur :
controleurs/atelier.py, qui lit et écrit les fichiers). Les écrans ne font qu'afficher ces sessions et leur passer
les touches."""

import argparse
import re
import shlex
import unicodedata
from typing import TYPE_CHECKING

import equilibrage as eq
import fiche as fi
import manabase as mb
import regles_speciales as rs
import styles
import synergie as syn

if TYPE_CHECKING:
    from pathlib import Path

# touche de la fiche -> (entrée lancée, libellé) ; c et m partent de la liste d'origine, les autres de decklist/
ACTIONS = {
    "c": ("chaine", "chaîne complète"),
    "m": ("manabase", "manabase"),
    "e": ("equilibrage", "équilibrage"),
    "v": ("homogeneise", "valider (impressions, decklist/, vault, presse-papier)"),
    "t": ("tts", "TTS"),
}
AJOUT = ("a", "ajouter des cartes")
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
    """Valeur de mana moyenne des sorts, 0 pour une liste vide."""
    return sum(mvs) / len(mvs) if mvs else 0.0


def but_texte(b):
    """« style mutate « Mutation » », « tribal Bear »."""
    if b["sorte"] == "style":
        return f"style {b['nom']} « {styles.STYLES[b['nom']][0]} »"
    return f"{b['sorte']} {b['nom']}" if "nom" in b else b["sorte"]


def but_depuis_texte(texte):
    """But tapé dans la fiche (« tribal Elf », « style flash » ; « landfall » devient « style landfall ») ; ValueError
    si la sorte est inconnue."""
    sorte, _, nom = texte.strip().partition(" ")
    sorte = sorte.lower()
    if sorte in fi.ANCIENS and not nom.strip():  # ancienne forme : style du même effet
        return {"sorte": "style", "nom": fi.ANCIENS[sorte]}
    if sorte in fi.AVEC_NOM:
        return {"sorte": sorte, "nom": nom.strip()}
    raise ValueError(f"but : « sorte nom » attendu (sortes : {', '.join(fi.AVEC_NOM)})")


def completions_but(texte, ctypes, keywords):
    """[(texte inséré, libellé)] pour le champ des buts : la sorte, puis le nom (type de créature, mot-clé ou style
    avec son libellé)."""
    sorte, sep, nom = texte.lstrip().partition(" ")
    if not sep:
        return [(s, s) for s in fi.AVEC_NOM if s.startswith(sorte.lower())]
    noms = {
        "tribal": [(t, t) for t in ctypes],
        "mot-cle": [(k, k) for k in keywords],
        "style": [(n, f"{n} · {lab}") for n, (lab, *_r) in styles.STYLES.items()],
    }.get(sorte.lower(), [])
    cle = nom.strip().lower()
    hits = [(f"{sorte} {n}", lab) for n, lab in noms if cle in n.lower() or cle in lab.lower()]
    hits.sort(key=lambda h: (not h[0].split(" ", 1)[1].lower().startswith(cle), h[0]))
    return hits[:60]


def _sans_accents(t):
    return "".join(ch for ch in unicodedata.normalize("NFKD", t.lower()) if not unicodedata.combining(ch))


def _en_francais(words, n, c):
    """True si les mots tapés désignent la carte par son nom français (c["nom_fr"]) et pas par son nom anglais."""
    fr = _sans_accents(c.get("nom_fr", ""))
    return bool(fr) and not all(w in _sans_accents(n) for w in words) and all(w in fr for w in words)


def commander_completions(text, cards):
    """[(texte inséré, texte affiché)] après --commander « text » ; cards : {nom : carte} des commandants possibles.
    Un Background n'est proposé qu'en second ; « A ; » seulement après un A qui permet un second commandant, puis
    les seuls seconds permis avec A (décision de l'utilisateur). Les mots tapés (sans accents) cherchent aussi le nom
    français ; le texte inséré reste le nom anglais, celui de l'index, des fiches et de config/decks.json."""
    first, sep, rest = text.partition(";")
    key = rest if sep else text
    words = _sans_accents(key).split()
    if sep:
        a = cards.get(first.strip())
        if a is None or not rs.allows_second(a):
            return []
        hits = [
            n
            for n, c in cards.items()
            if n != first.strip()
            and (all(w in _sans_accents(n) for w in words) or _en_francais(words, n, c))
            and rs.pair_problem(a, c) is None
        ]
    else:
        hits = [
            n
            for n, c in cards.items()
            if "Background" not in c["type"]
            and (all(w in _sans_accents(n) for w in words) or _en_francais(words, n, c))
        ]
    debut = _sans_accents(key.strip())
    hits.sort(key=lambda n: (not _sans_accents(n).startswith(debut), n))
    out = []
    for n in hits[:60]:
        vu = f"{n} ({cards[n]['nom_fr']})" if _en_francais(words, n, cards[n]) else n
        if sep:
            out.append((f'"{first.strip()} ; {n}"', vu))
        else:
            out.append((f'"{n}"', vu))
            if rs.allows_second(cards[n]):
                out.append((f'"{n} ; ', f"{n} ; (second commandant)"))
    return out


# options à préférences ordonnées (ordre.py) : la complétion ouvre les guillemets et enchaîne les valeurs avec >
ORDONNEES = ("--type", "--mot-cle")


def option_values(before, lists):
    """(texte à remplacer, [(texte inséré, valeur affichée)]) quand le curseur suit une option à valeurs
    (--tribal, --type...) de `lists` ; None sinon. Option ordonnée : « "instant>sorcery> », les valeurs déjà
    choisies ne sont plus proposées ; Espace termine la liste (fin_de_liste)."""
    m = re.search(r'(--[\w-]+)\s+("?)((?:[^"\s>]+>)*)([^"\s>]*)$', before)
    if not m or m.group(1) not in lists:
        return None
    opt, guillemet, faites, mot = m.groups()
    deja = {v.lower() for v in faites.split(">")}
    hits = [v for v in lists[opt] if v.lower().startswith(mot.lower()) and v.lower() not in deja]
    if opt in ORDONNEES:
        return guillemet + faites + mot, [(f'"{faites}{v}>', v) for v in hits]
    return guillemet + mot, [(f'"{v}"' if " " in v else v, v) for v in hits]


def fin_de_liste(before):
    """Espace après une liste ordonnée en cours (« --type "instant>sorcery> ») : le texte qui la termine
    (« --type "instant>sorcery" »), sans > final, guillemet fermé ; None ailleurs (Espace normal)."""
    m = re.search(r'(--[\w-]+)\s+"[^"\s]+>$', before)
    return before[:-1] + '" ' if m and m.group(1) in ORDONNEES else None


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
                params = [
                    _arg(x) if not x.option_strings else f"[{x.option_strings[-1]} {_arg(x)}]".replace(" ]", "]")
                    for x in sous._actions
                    if x.help != argparse.SUPPRESS and "-h" not in x.option_strings
                ]
                out.append((nom, " ".join(params), choix.help or "", False))
            continue
        if not a.option_strings or a.help == argparse.SUPPRESS:
            continue
        opt = next((o for o in a.option_strings if o.startswith("--")), a.option_strings[0])  # --libre, pas --no-lock
        if opt in ("-h", "--help") or opt in sauf:
            continue
        out.append((opt, _arg(a), a.help or "", isinstance(a, (argparse._AppendAction, argparse._ExtendAction))))
    return out


def options_des_parseurs(parseurs, sauf=()):
    """options_du_parseur de chaque parseur à la suite, chaque option une seule fois (la première vue)."""
    vues, out = set(), []
    for ap in parseurs:
        for o in options_du_parseur(ap, sauf=sauf):
            if o[0] not in vues:
                vues.add(o[0])
                out.append(o)
    return out


def valeurs_des_options(ctypes, keywords):
    """{option : valeurs proposées} pour l'autocomplétion des options (outils et fiche de deck)."""
    return {
        "--tribal": ctypes,
        "--type": eq.CARD_TYPES,
        "--mot-cle": sorted(set(eq.CARD_TYPES) | set(keywords)),
        "--style": list(styles.STYLES),
    }


def completions_options(avant, options, valeurs):
    """(longueur du texte remplacé, [(texte inséré, affiché, description ou None)]) pour le champ des options ;
    avant : texte avant le curseur ; options : [(option, argument, description, répétable)] ; valeurs :
    valeurs_des_options. Après une option à valeurs, ses valeurs ; sinon les options (une non répétable déjà
    tapée n'est plus proposée)."""
    vals = option_values(avant, valeurs)
    if vals:
        brut, hits = vals
        return len(brut), [(insere, v, None) for insere, v in hits]
    mot = re.search(r"(\S*)$", avant).group(1)
    if mot and not mot.startswith("-"):
        return 0, []
    vus = set(avant.split())
    return len(mot), [
        (opt, opt, (arg + "  " if arg else "") + desc)
        for opt, arg, desc, rep in options
        if opt.startswith(mot) and (rep or opt not in vus)
    ]


def aides_cartes(oracle):
    """({nom : carte} des commandants possibles et des Backgrounds, types de créature, codes de set, mots-clés
    Scryfall) tirés de l'index, pour l'autocomplétion."""
    names, ctypes, sets, kws = {}, set(), set(), set()
    for ci in oracle.values():
        t = ci["type"]
        if (
            "Legendary" in t and ("Creature" in t or "Planeswalker" in t or "Background" in t)
        ) or "can be your commander" in ci["text"]:
            names[ci["name"].split(" // ")[0]] = ci
        if "Creature" in t and "—" in t:
            ctypes.update(w for w in t.split("—", 1)[1].split() if w.isalpha())
        sets.update(p["set"] for p in ci["prints"])
        kws.update(k.lower() for k in ci.get("kw", ()))
    return dict(sorted(names.items())), sorted(ctypes), sorted(sets), sorted(kws)


def pour_parseur(argv, ap):
    """Les options de argv que le parseur ap connaît, avec leurs valeurs : la fiche porte celles de la chaîne,
    l'équilibrage ou TTS seuls refuseraient celles de la manabase (--gate...)."""
    connues = {o for a in ap._actions for o in a.option_strings}
    return [w for g in fi.groupes(argv) if g[0] in connues for w in g]


def liste_a_valider(base, propositions):
    """Liste que valide la touche v (homogénéisation) : la proposition de rapports/ la plus récente (manabase ou
    équilibrage lancés seuls) si elle est plus récente que base, sinon base. base : (chemin, date) de la liste du
    deck (decklist/, sinon originaux/) ; propositions : [(chemin, date)] des propositions qui existent."""
    chemin, date = max(propositions, key=lambda p: p[1], default=base)
    return chemin if date > base[1] else base[0]


def commande(action, nom, fiche, chemin, ap, *, interactif=True):
    """[entrée, liste, options...] lancée pour la touche action de la fiche du deck nom ; chemin : liste lue ;
    ap : parseur de l'entrée ; interactif=False : sans les écrans à cocher (atelier du navigateur, sans terminal)."""
    entree = ACTIONS[action][0]
    if entree == "homogeneise":  # l'homogénéisation nomme son option --commandant
        # valider écrit decklist/<nom>.txt : sans --nom, une proposition de rapports/ y garderait son nom de fichier ;
        # --ecraser n'agit que si la liste lue est decklist/<nom>.txt elle-même, sinon seule une copie serait écrite
        return [
            entree,
            str(chemin),
            "--commandant",
            " ; ".join(fiche["commandant"]),
            "--nom",
            f"{nom}.txt",
            "--ecraser",
        ]
    argv = pour_parseur(fi.options(fiche), ap)
    return [entree, str(chemin), *argv, *(["--interactif"] if interactif and entree in INTERACTIF else [])]


class AccueilSession:
    """Liste des decks, puis « Nouveau deck » et « Outils » ; decks : [{"nom", "en_cours"}] triés par le contrôleur."""

    FIN = ("nouveau", "outils")

    def __init__(self, decks, choisi=None) -> None:
        """choisi : deck sous le curseur au départ (le premier s'il n'est pas dans la liste)."""
        self.decks = decks
        noms = [d["nom"] for d in decks]
        self.i = noms.index(choisi) if choisi in noms else 0

    def taille(self):
        """Nombre de lignes : les decks, puis « Nouveau deck » et « Outils »."""
        return len(self.decks) + len(self.FIN)

    def bouger(self, pas):
        """Déplace le curseur de pas lignes, en bouclant."""
        self.i = (self.i + pas) % self.taille()

    def aller(self, quoi):
        """Met le curseur sur « nouveau » ou « outils »."""
        self.i = len(self.decks) + self.FIN.index(quoi)

    def choix(self):
        """("deck", nom), ("nouveau", None) ou ("outils", None)."""
        if self.i < len(self.decks):
            return "deck", self.decks[self.i]["nom"]
        return self.FIN[self.i - len(self.decks)], None


NOM_RE = re.compile(r"\w[\w' -]*")


def nouveau_deck(nom, commandant, existants, find):
    """(nom, fiche) d'un deck à créer ; ValueError si le nom n'est pas un nom de fichier simple, s'il est déjà pris
    (decklist/ ou originaux/, sans casse) ou si le commandant est refusé (fiche.valider)."""
    nom = nom.strip()
    if not NOM_RE.fullmatch(nom):
        raise ValueError("nom : lettres, chiffres, espaces, - ' et _ seulement")
    if nom.lower() in {n.lower() for n in existants}:
        raise ValueError(f"le deck {nom} existe déjà")
    noms = [n.strip().strip("\"'") for n in commandant.split(";") if n.strip().strip("\"'")]
    cartes = [find(n) for n in noms]
    f = {"commandant": [c["name"] if c else n for n, c in zip(noms, cartes, strict=True)], "buts": [], "options": []}
    fi.valider(f, find)
    return nom, f


class FicheSession:
    """Fiche d'un deck en cours d'édition. Chaque changement est validé (fiche.valider) puis enregistré par
    enregistrer(fiche) ; refusé, la fiche reste telle quelle et message dit pourquoi."""

    def __init__(self, nom, fiche, find, enregistrer) -> None:
        """find(nom) -> carte ou None ; enregistrer(fiche) écrit la fiche validée."""
        self.nom, self.fiche, self.find, self.enregistrer = nom, fiche, find, enregistrer
        self.message = ""
        self.a_valider: Path | None = None  # liste que validera la touche v (affichée dans la fiche)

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
        """Remplace les commandants par ceux de texte (noms séparés par « ; ») ; False si la fiche est refusée."""
        noms = [n.strip().strip("\"'") for n in texte.split(";") if n.strip().strip("\"'")]
        cartes = [self.find(n) for n in noms]
        # nom Scryfall exact quand la carte est trouvée ; sinon valider dit lequel manque
        return self._changer(commandant=[c["name"] if c else n for n, c in zip(noms, cartes, strict=True)])

    def ajouter_but(self, texte):
        """Ajoute le but tapé (« tribal Elf », « style flash ») ; False s'il est inconnu, déjà présent ou refusé."""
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
        """Retire le but numéro i ; False si i est hors de la liste ou si la fiche est refusée."""
        if not 0 <= i < len(self.fiche["buts"]):
            return False
        return self._changer(buts=[b for k, b in enumerate(self.fiche["buts"]) if k != i])

    def options(self, texte):
        """Remplace les options par texte, découpé comme une ligne de commande ; False si les guillemets sont mal fermés ou la fiche refusée."""
        try:
            argv = shlex.split(texte)
        except ValueError as e:
            self.message = f"options : {e}"
            return False
        return self._changer(options=argv)


def changer_quantite(lignes, nom, delta, commandants=()):
    """Lignes de la liste avec delta exemplaire(s) de nom (nom Scryfall) : la ligne existante change de quantité
    (son set et son numéro restent), disparaît à 0 ; une carte absente est ajoutée après la dernière carte de la
    liste principale qui n'est pas un commandant (avant SIDEBOARD:, hors du bloc du commandant que
    manabase.commander_in_list lit en fin de liste). Les autres lignes, vides comprises, ne bougent pas."""
    out, side, apres = list(lignes), False, 0
    for i, raw in enumerate(lignes):
        side = side or raw.strip().rstrip(":").lower() in ("sideboard", "maybeboard")
        m = None if side else mb.LINE_RE.match(raw)
        if not m:
            continue
        if _meme_nom(m["name"].strip(), nom):
            q = int(m["qty"]) + delta
            if q > 0:
                out[i] = mb.set_qty(raw, q)
            else:
                del out[i]
            return out
        if not any(_meme_nom(m["name"].strip(), c) for c in commandants):
            apres = i + 1
    if delta > 0:
        out.insert(apres, f"{delta} {nom.replace(' // ', ' / ')}")
    return out


def _meme_nom(a, b):
    norm = lambda n: re.sub(r"\s+/{1,2}\s+", " // ", n.strip().lower())
    return norm(a) == norm(b) or norm(a).split(" // ")[0] == norm(b).split(" // ")[0]


def contexte_synergie(opts, cmds, oracle, prefs, stem):
    """Ce que l'ajout de cartes garde d'une carte ajoutée à l'autre pour la synergie (equilibrage.suggest_synergy) :
    opts : options de l'équilibrage (equilibrage.parser) tirées de la fiche ; prefs : choix de cartes (bannis)."""
    syn.load_creature_types(oracle)
    banned = prefs["suggestions_bannies"].get(stem, []) + prefs["suggestions_bannies_partout"]
    return {
        "cmds": cmds,
        "oracle": oracle,
        "identity": rs.identity(cmds) & set("WUBRG"),
        "themes": eq.theme_patterns(opts),
        "banned": {n.lower() for n in banned},
        "cmc": (opts.cout_min, opts.cout_max),
        "rule": rs.deck_rule(cmds),
        # thèmes sans le tribal : la synergie a déjà son signal de type (comme l'équilibrage)
        "plan": eq.theme_patterns(argparse.Namespace(**{**vars(opts), "tribal": []})),
        "traits": {},
        "tribal": eq.tribal_types(opts),
        "impulse": any(eq.EXILE_DECK_RE.search(m["text"]) for m in cmds),
    }


def synergie(ctx, cartes):
    """Suggestions par synergie pour le deck cartes ([(quantité, carte)]) : equilibrage.suggest_synergy."""
    keys = {c["name"].lower() for _, c in cartes} | {m["name"].lower() for m in ctx["cmds"]}
    colors = rs.mana_colors(ctx["cmds"], [c for _, c in cartes])
    f = eq.FiltreAjouts(keys, ctx["identity"], ctx["banned"], ctx["cmc"], ctx["rule"], colors)
    return eq.suggest_synergy(
        cartes,
        ctx["cmds"],
        ctx["oracle"],
        f,
        ctx["themes"],
        impulse_draw=ctx["impulse"],
        plan=ctx["plan"],
        traits=ctx["traits"],
        tribal=ctx["tribal"],
    )


def jouables(oracle, identity):
    """Cartes légales dans l'identité, une fois chacune, triées par rang EDHREC (sans rang : à la fin, par nom)."""
    vues, out = set(), []
    for c in oracle.values():
        if id(c) in vues or not c.get("legal") or not c["type"] or not set(c["identity"]) <= identity:
            continue
        vues.add(id(c))
        out.append(c)
    return sorted(out, key=lambda c: (c.get("edhrec") or 10**9, c["name"]))


# shortcut: la liste de gauche n'affiche que les MONTRES premières cartes du filtre (l'index en compte ~20 000) ;
# taper quelques lettres du nom suffit à atteindre les autres. Un défilement paresseux lèverait la limite.
MONTRES = 300


class AjoutSession:
    """Ajout de cartes : à gauche les cartes jouables (rang EDHREC, filtre par nom, ✔ celles du deck), à droite la
    synergie avec le deck, recalculée après chaque ajout ou retrait. lignes : la liste du deck ; find(nom) -> carte ;
    synergie(cartes) -> [{"name", "syn", ...}] ; enregistrer(lignes) après chaque changement."""

    def __init__(self, nom, lignes, candidats, find, synergie, taille, enregistrer, commandants=()) -> None:
        """candidats : cartes jouables triées par rang EDHREC ; taille : nombre de cartes visé ; commandants : leurs noms."""
        self.nom, self.lignes, self.candidats, self.find = nom, list(lignes), candidats, find
        self.jouables = {c["name"] for c in candidats}
        self.commandants = commandants
        self._synergie, self.taille, self.enregistrer = synergie, taille, enregistrer
        self.filtre, self.cote, self.i, self.message = "", "gauche", {"gauche": 0, "droite": 0}, ""
        self._maj()

    def _maj(self):
        self.cartes = [
            (e["qty"], c) for e in mb.parse_lines("\n".join(self.lignes)) if e["name"] and (c := self.find(e["name"]))
        ]
        self.au_deck = {c["name"] for _, c in self.cartes}
        self.droite = self._synergie(self.cartes)
        self.i["droite"] = min(self.i["droite"], max(len(self.droite) - 1, 0))

    def compte(self):
        """Nombre de cartes de la liste."""
        return sum(e["qty"] for e in mb.parse_lines("\n".join(self.lignes)) if e["name"])

    def mvs(self):
        """Valeurs de mana des sorts de la liste, une par exemplaire."""
        return [c["cmc"] for q, c in self.cartes if not eq.is_land_card(c) for _ in range(q)]

    def gauche(self):
        """Cartes jouables dont le nom contient le filtre, au plus MONTRES."""
        f = self.filtre.lower()
        return [c for c in self.candidats if f in c["name"].lower()][:MONTRES]

    def liste(self):
        """Liste du côté actif (gauche : jouables filtrées ; droite : synergie)."""
        return self.gauche() if self.cote == "gauche" else self.droite

    def taper(self, texte):
        """Change le filtre par nom de la liste de gauche et remonte son curseur."""
        self.filtre = texte
        self.i["gauche"] = 0

    def bouger(self, pas):
        """Déplace le curseur du côté actif de pas lignes, sans sortir de la liste."""
        n = len(self.liste())
        self.i[self.cote] = min(max(self.i[self.cote] + pas, 0), max(n - 1, 0))

    def changer_de_liste(self):
        """Passe d'une liste à l'autre."""
        self.cote = "droite" if self.cote == "gauche" else "gauche"

    def choisie(self):
        """Nom de la carte sous le curseur, ou None (liste vide)."""
        lst = self.liste()
        if not lst:
            return None
        x = lst[self.i[self.cote]]
        return x["name"]

    def relire(self, lignes):
        """La liste a changé hors de cette session (autre écran, chaîne) : repart de lignes."""
        self.lignes = list(lignes)
        self._maj()

    def _changer(self, delta):
        nom = self.choisie()
        return False if nom is None else self.changer(nom, delta)

    def changer(self, nom, delta):
        """delta exemplaire(s) de la carte nom (+1 ajout, -1 retrait) ; refusé (False, message) : un second
        exemplaire hors basiques, le retrait d'une carte absente. ValueError si nom n'est ni une carte jouable du
        deck (identité, légalité : candidats) ni une carte de la liste : la page web envoie un nom, pas un curseur."""
        c = self.find(nom)
        if c is None or (c["name"] not in self.jouables and c["name"] not in self.au_deck):
            raise ValueError(f"carte ni jouable dans ce deck ni dans sa liste : {nom}")
        nom = c["name"]
        if delta > 0 and nom in self.au_deck and not mb.is_basic(c):
            self.message = f"{nom} est déjà dans le deck (un seul exemplaire hors basiques)"
            return False
        if delta < 0 and nom not in self.au_deck:
            self.message = f"{nom} n'est pas dans le deck"
            return False
        self.lignes = changer_quantite(self.lignes, nom, delta, self.commandants)
        self.enregistrer(self.lignes)
        self.message = f"{'ajoutée' if delta > 0 else 'retirée'} : {nom}"
        self._maj()
        return True

    def ajouter(self):
        """Ajoute un exemplaire de la carte sous le curseur (voir changer)."""
        return self._changer(1)

    def retirer(self):
        """Retire un exemplaire de la carte sous le curseur (voir changer)."""
        return self._changer(-1)
