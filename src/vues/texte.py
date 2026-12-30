"""Vue texte des rapports : données du cœur (dict) -> lignes. Manabase : (texte, couleur ANSI, où) ;
où : "tout" (console et fichier rapport), "console" (notes grises), "fichier" (détail trop long pour la console).
équilibrage : lignes de texte simples (fichier seulement) ; homogénéisation : texte des deux fichiers. Aucun
calcul de règle ici : verdicts, plafonds et totaux viennent du cœur."""

from collections.abc import Callable
from typing import Any

# rapport du cœur (dict JSON) ou une de ses entrées ; ligne de la manabase : (texte, couleur ANSI, où)
type Dico = dict[str, Any]
type Ligne = tuple[str, str | None, str]

VERDICT_COLOR = {"OK": "32", "SOUS-ALIMENTÉE": "31;1", "sur-alimentée": "33"}
EFFECT_LABELS = {
    "landfall": "Landfall -> fetchlands et karoos favorisés",
    "lifeloss": "Perte de PV -> terrains qui font perdre des PV favorisés",
    "lifegain": "Gain de PV -> terrains qui font gagner des PV favorisés",
}
MUTED = "90"


def candidats_ligne(c: Dico) -> str:
    """Terrains que l'optimiseur peut ajouter ; pour 0, la raison réelle et la section des terrains utilitaires
    (l'optimiseur ne chiffre que les couleurs : les terrains à effet se cochent dans l'écran)."""
    if c["n"]:
        return f"Terrains candidats à l'ajout : {c['n']} (dont {c['fetchs']} fetchlands)"
    if c["couleurs"] <= 1:
        why = (
            "identité incolore : aucun terrain n'apporte de couleur"
            if not c["couleurs"]
            else "une seule couleur : aucun non-basique n'apporte plus de couleurs qu'un basique"
        )
    else:
        why = "aucun terrain d'au moins deux couleurs de l'identité n'est libre"
        if c["ecartes"]:
            why += " ; écartés surtout : " + ", ".join(f"{r} ({n})" for r, n in c["ecartes"])
    if c["utilitaires"]:
        why += f" ; {c['utilitaires']} terrains utilitaires à cocher dans l'écran" + (
            "" if c["interactif"] else " (--interactif)"
        )
    return f"Terrains candidats à l'ajout : 0 ({why})"


class _Lignes(list[Ligne]):
    """Lignes (texte, couleur ANSI, où) du rapport de manabase."""

    def out(self, s: str = "", color: str | None = None, ou: str = "tout") -> None:
        self.append((s, color, ou))

    def title(self, s: str) -> None:
        self.out("")
        self.out(s, "1;36")
        self.out("-" * len(s), "36")


def _verdict_color(v: str) -> str:
    return VERDICT_COLOR.get(v, "33")


def _entete(L: _Lignes, r: Dico) -> None:
    """En-tête : deck et identité couleur."""
    cmd = r["commandant_option"]
    L.out(f"Mana base — {r['deck']}", "1;35")
    L.out(
        f"Identité couleur : {' '.join(r['identite']) or 'aucune'}"
        f"{'  (commandant : ' + cmd + ')' if cmd else '  (déduite des cartes du deck)'}"
    )


def _vue(L: _Lignes, r: Dico) -> None:
    """Vue d'ensemble : cartes, terrains, utilitaires, terrains conseillés, candidats."""
    v = r["vue"]
    L.title("Vue d'ensemble")
    L.out(f"Cartes : {v['cartes']}")
    L.out(f"Terrains : {v['terrains']}  (dont {v['basiques']} basiques, {v['terrains'] - v['basiques']} non-basiques)")
    L.out(
        f"Utilitaires de mana : {v['cailloux']} cailloux / créatures"
        f"{', Leyline of the Guildpact ×' + str(v['leyline']) if v['leyline'] else ''}"
        f"{', médaillons ×' + str(v['medaillons_qte']) + ' (' + ', '.join(v['medaillons']) + ')' if v['medaillons'] else ''}"
    )
    L.out(f"Valeur de mana moyenne des sorts : {v['mv_moyenne']:.2f}")
    L.out(f"Ramp / pioche à bas coût (MV ≤ 3) : {v['ramp']}")
    L.out(
        f"Nombre de terrains conseillé : ~{v['terrains_conseilles']} (tu en joues {v['terrains']})",
        "32" if abs(v["terrains"] - v["terrains_conseilles"]) <= 1 else "33",
    )
    if r.get("candidats"):  # absent des rapports JSON écrits avant
        L.out(candidats_ligne(r["candidats"]))


def _couleurs(L: _Lignes, r: Dico) -> None:
    """Besoin et sources par couleur."""
    L.title("Couleurs : besoin vs sources")
    L.out(f"{'Couleur':<8}{'Symboles':>9}{'Idéal':>7}{'Cible*':>8}{'Sources':>9}{'Ratio':>7}  Verdict")
    for c in r["couleurs"]:
        L.out(
            f"{c['nom']:<8}{c['symboles']:>9.0f}{c['ideal']:>7.0f}{c['cible']:>8.0f}{c['sources']:>9.1f}"
            f"{c['ratio']:>7.2f}  {c['verdict']}",
            _verdict_color(c["verdict"]),
        )
    L.out(
        "* Cible = exigence Karsten (moyenne des 3 cartes les plus gourmandes), réduite au budget de mana réel.",
        MUTED,
        "console",
    )


def _synergies(L: _Lignes, r: Dico) -> None:
    """Synergies retenues, terrains retirés ou remplaçables."""
    s = r["synergies"]
    L.title("Synergies retenues pour l'optimisation")
    for f in s["familles"]:
        L.out(
            f"  Famille {f['nom'].capitalize()} : {'forcée (--' + f['nom'] + ')' if f['forcee'] else 'détectée'} "
            f"({f['cartes']} carte(s) qui la citent, {f['terrains']} terrain(s) déjà au deck) "
            f"-> bonus ×{f['bonus']:.2f}",
            "32",
        )
    for e in s["effets"]:
        L.out(
            f"  {EFFECT_LABELS[e['effet']]} : {'forcé' if e['force'] else 'détecté'} "
            f"({e['cartes']} carte(s)) -> bonus ×{e['bonus']:.2f}",
            "32",
        )
    if s["mots_cles"]:
        L.out(f"  Mots-clés : {', '.join(s['mots_cles'])} -> terrains qui les citent autorisés et favorisés", "32")
    if not (s["familles"] or s["effets"] or s["mots_cles"]):
        L.out("  Aucune (les Gates, Caves, Lairs, Deserts, Planets ne sont donc pas proposés).")
    for d in r["retires"]:
        L.out(f"  déjà dans le deck, RETIRÉ : {d['nom']} ×{d['qte']}  ({d['raison']})", "33")
    for d in r["remplacables"]:
        why = " (--libre)" if d["libre"] else " (déverrouillé pour ce deck)" if d.get("deverrouille") else " (Thriving)"
        L.out(f"  déjà dans le deck, remplaçable{why} : {d['nom']}  ({d['raison']})")


def _exclus(L: _Lignes, r: Dico) -> None:
    """Terrains exclus de l'optimisation (le détail par raison va au fichier seulement)."""
    if r["exclus"] or r["verrouilles"]:
        L.title("Terrains exclus de l'optimisation")
        if r["exclus"]:  # détail par raison : rapport seulement, trop long en console
            L.out(
                f"  {sum(e['terrains'] for e in r['exclus'])} terrain(s) jamais proposé(s) "
                "(détail par raison dans le rapport).",
                MUTED,
                "console",
            )
        for e in r["exclus"]:
            L.out(f"  {e['terrains']:>3} terrain(s) jamais proposé(s) : {e['raison']}", ou="fichier")
        for d in r["verrouilles"]:
            L.out(f"  déjà dans le deck, verrouillé : {d['nom']}  ({d['raison']})")


def _echanges(L: _Lignes, r: Dico) -> None:
    """Échanges proposés et sources avant / après."""
    x = r["echanges"]
    L.title("Échanges proposés")
    L.out(
        f"Score exact (probabilité pondérée de jouer les sorts à la courbe) : "
        f"{x['score_avant']:.1%} → {x['score_apres']:.1%}",
        "32" if x["score_apres"] >= x["score_avant"] else "33",
    )
    L.out(f"Terrains multicolores : {x['multicolores'][0]} → {x['multicolores'][1]}")
    for f in x["familles"]:
        L.out(f"Terrains {f['nom'].capitalize()} : {f['avant']} → {f['apres']}")
    if x["fetch_pv"]:
        fp = x["fetch_pv"]
        L.out(
            f"Fetchlands : {fp['fetch'][0]} → {fp['fetch'][1]} ; terrains qui font perdre des PV : "
            f"{fp['pv'][0]} → {fp['pv'][1]}"
        )
    for c in x["retraits"]:
        L.out(f"  - {c['qte']} {c['nom']}", "31")
    for c in x["ajouts"]:
        L.out(f"  + {c['qte']} {c['nom']}  {c['desc']}", "32")
    if not (x["retraits"] or x["ajouts"]):
        L.out("Aucun échange : la mana base est déjà cohérente.", "32", "console")
    L.out("")
    L.out("Avant → après (sources par couleur) :")
    for c in r["avant_apres"]:
        L.out(
            f"  {c['nom']:<6} {c['avant']:5.1f} → {c['apres']:5.1f}   (cible {c['cible']:.0f})  {c['verdict']}",
            _verdict_color(c["verdict"]),
        )


def _taille(L: _Lignes, r: Dico) -> None:
    """Taille du deck : terrains en trop ou manquants, plafond."""
    t = r["taille"]
    L.title(f"Taille du deck : {t['cartes']} / {t['cible']}")
    if t["en_trop"]:
        L.out(f"{t['en_trop']} terrain(s) au-dessus du plafond : {t['retires']} retiré(s) ci-dessus.", "33")
        if t["basiques_baisses"]:
            L.out(
                "  Basiques retirés sous leur minimum pour faire de la place : "
                + ", ".join(f"{b['nom']} −{b['qte']}" for b in t["basiques_baisses"]),
                "33",
            )
        if t["retires"] < t["en_trop"]:
            L.out(
                f"  {t['en_trop'] - t['retires']} terrain(s) restent en trop : plus aucun basique, les autres "
                "terrains sont gardés ou imposés.",
                "31",
            )
    else:
        L.out(
            f"Il manquait {t['manquantes']} carte(s) : {t['ajoutes']} terrain(s) ajouté(s) ci-dessus."
            if t["manquantes"]
            else "Le deck est complet, aucun terrain ajouté.",
            "33" if t["manquantes"] else "32",
        )
    if t["manquantes"] > t["ajoutes"]:
        L.out(
            f"  Plafond atteint : terrains conseillés ({t['terrains_conseilles']}) + {t['marge']} = {t['plafond']} "
            f"au maximum. Il reste {t['manquantes'] - t['ajoutes']} place(s) : "
            f"utilitaires de mana proposés ci-dessous (plafond levé avec la synergie landfall).",
            "33",
        )


def _utilitaires(L: _Lignes, r: Dico) -> None:
    """Utilitaires de mana ajoutés aux places restantes."""
    u = r["utilitaires"]
    if u:
        L.title("Utilitaires de mana ajoutés (places restantes)")
        for c in u["ajouts"]:
            L.out(f"  + 1 {c['nom']}  (MV {c['mv']}, {c['desc']})", "32")
        if not u["ajouts"]:
            L.out("  Aucun utilitaire pertinent à ajouter.", MUTED, "console")
        elif len(u["ajouts"]) < u["places"]:
            L.out(
                f"  {u['places'] - len(u['ajouts'])} place(s) restent libres : aucun autre utilitaire pertinent.", "33"
            )


def _terrains_utilitaires(L: _Lignes, r: Dico) -> None:
    """Terrains utilitaires à choisir (fichier seulement)."""
    # fichier seulement : jusqu'à 15 lignes, la console garde la ligne des candidats
    util = r.get("terrains_utilitaires")  # absent des rapports JSON écrits avant
    if util:
        L.out("", ou="fichier")
        L.out("Terrains utilitaires (à choisir)", "1;36", "fichier")
        L.out("-" * len("Terrains utilitaires (à choisir)"), "36", "fichier")
        for t in util:
            L.out(f"  {t['nom']}  ({t['raison']})", ou="fichier")
        reste = r["candidats"]["utilitaires"] - len(util)
        if reste > 0:
            L.out(f"  … et {reste} autre(s), tous à cocher dans l'écran des terrains (--interactif)", MUTED, "fichier")


def _basiques_finaux(L: _Lignes, r: Dico) -> None:
    """Basiques finaux."""
    if r["basiques_finaux"] is not None:
        L.title("Basiques finaux")
        L.out(", ".join(f"{b['nom']} {b['qte']}" for b in r["basiques_finaux"]))


def _simulation(L: _Lignes, r: Dico) -> None:
    """Validation par simulation, avant / après."""
    sim = r["simulation"]
    if sim:
        L.title(
            f"Validation par simulation ({sim['parties']} parties, main de 7, mulligan gratuit, pioche dès le tour 1)"
        )
        L.out(f"{'Métrique':<42}{'Avant':>9}{'Après':>9}{'Écart':>9}")
        for m in sim["lignes"]:
            b, a, pct = m["avant"], m["apres"], m["type"] == "pct"
            # couleur et signe d'après l'écart affiché (arrondi) : un -0.0 pt n'est pas une baisse
            d = round((a - b) * 100, 1) + 0.0 if pct else round(a - b, 2) + 0.0
            colr = "32" if d == 0 or (d > 0) == m["plus_haut_mieux"] else "31"
            fb, fa = (f"{b:.1%}", f"{a:.1%}") if pct else (f"{b:.2f}", f"{a:.2f}")
            dtxt = f"{'+' if d >= 0 else ''}{d:.1f} pt" if pct else f"{'+' if d >= 0 else ''}{d:.2f}"
            L.out(f"{m['metrique']:<42}{fb:>9}{fa:>9}{dtxt:>9}", colr)
        L.out("  Jeu en solitaire, sans interaction. Repère comparatif, pas une prédiction.", MUTED, "console")


def manabase_lignes(r: Dico) -> list[Ligne]:
    """Lignes du rapport de manabase, section par section."""
    L = _Lignes()
    for section in (
        _entete,
        _vue,
        _couleurs,
        _synergies,
        _exclus,
        _echanges,
        _taille,
        _utilitaires,
        _terrains_utilitaires,
        _basiques_finaux,
        _simulation,
    ):
        section(L, r)
    return list(L)


CATEGORIE_LABELS = {
    "terrains": "Terrains",
    "ramp": "Ramp",
    "pioche": "Pioche",
    "removal": "Removal ciblé",
    "mass": "Mass removal",
    "protection": "Protection",
    "tutor": "Tutor",
    "recursion": "Recursion",
    "selection": "Sélection",
    "impulse": "Impulse draw",
    "jetons": "Jetons",
    "compteurs": "Compteurs +1",
    "clones": "Clones",
    "reduction": "Réduc. de coût",
    "gratuit": "Lancement grat.",
    "anthem": "Anthem",
    "mots": "Mots-clés donnés",
    "copie": "Copie de sort",
    "blink": "Blink",
    "tour": "Tour supp.",
    "combat": "Combat supp.",
    "drain": "Drain",
    "vie": "Gain de vie",
    "aristocrates": "Aristocrates",
    "mill": "Mill",
    "selfmill": "Self-mill",
    "exilcim": "Exil cimetière",
    "stax": "Stax",
    "voltron": "Équip. et Auras",
    "vol": "Vol de contrôle",
    "doubleurs": "Doubleurs",
    "spells": "Spellslinger",
    "imblocable": "Imblocable",
    "fling": "Fling",
    "attaque": "Attaque forcée",
    "utilitaire": "Utilitaire",
    "coeur": "Cœur du deck",
}


SALT_SHOWN = 1.0  # saltiness EDHREC (MTGJSON) affichée à partir de là : ~2 % des cartes, médiane 0.13


def fonctions(p: Dico) -> str:
    """Toutes les catégories d'une proposition, puis ses types favorisés (--favoriser-type) ; « desc » si
    donné (écran des terrains de manabase.py : description du terrain)."""
    if "desc" in p:
        return p["desc"]
    # « Pioche* » : ce n'est pas forcément soi qui pioche (cas listés dans la docstring de roles.py)
    labels = [
        CATEGORIE_LABELS[k]
        + (" asymétrique" if k == "mass" and p.get("asym") else "")
        + ("*" if k == "pioche" and p.get("star") else "")
        for k in p["cats"]
    ]
    salt = p.get("salt")
    return (
        ", ".join(labels)
        + (" · " + ", ".join(p["fav"]) if p.get("fav") else "")
        + (" · synergie : " + ", ".join(p["syn"]) if p.get("syn") else "")
        + (" · " + p["hist"] if p.get("hist") else "")
        + (f" · sel {salt:.1f}" if salt is not None and salt >= SALT_SHOWN else "")
    )


def ligne_proposition(p: Dico) -> str:
    """Ligne d'une carte proposée dans le rapport d'équilibrage : nom, fonctions, rang EDHREC."""
    return f"  {p['name']:<36} {fonctions(p):<28} {'#' + str(p['rank']) if p['rank'] else 'sans rang'}"


def equilibrage_lignes(r: Dico) -> list[str]:
    """Rapport d'équilibrage (equilibrage.report_data) -> lignes du fichier rapports/<deck>.equilibrage.txt."""
    L = [f"Équilibrage — {r['deck']}", f"Cartes : {r['cartes']} (cible {r['cible']})", "", "Catégories", "----------"]
    for c in r["categories"]:
        if c.get("desactivee"):
            rng = "désactivée"
        elif c["min"] is None and c["max"] is None:
            rng = "sans fourchette" + (" (aucune option de thème)" if c["sans_theme"] else "")
        elif c["min"] is None:  # balayages des brackets 4 et 5 : aucun minimum
            rng = f"≤ {c['max']}"
        else:
            rng = f"{c['min']}-{c['max']}" if c["max"] is not None else f"≥ {c['min']}"
        flag = (f"  ⚠ manque {c['manque']}" if c["manque"] else "") + (
            f"  ⚠ excédent {c['excedent']}" if c["excedent"] else ""
        )
        L.append(f"  {CATEGORIE_LABELS[c['cle']]:<16} {c['n']:>3}   ({rng}){flag}")
    L += [
        "",
        "Cartes qui synergisent (synergie, puis rang EDHREC)",
        "---------------------------------------------------",
    ]
    L += [ligne_proposition(p) for p in r["ajouts"] if p.get("syn")] or ["  aucune"]
    L += ["", "Ajouts proposés (rang EDHREC)", "-----------------------------"]
    L += [ligne_proposition(p) for p in r["ajouts"] if not p.get("syn")] or ["  aucun"]
    L += ["", "Retraits proposés", "-----------------"]
    L += [ligne_proposition(p) for p in r["retraits"]] or ["  aucun"]
    if r["notes"]:
        L += ["", "Remarques", "---------"] + [f"  {n}" for n in r["notes"]]
    for c in r["categories"]:
        L += ["", f"{CATEGORIE_LABELS[c['cle']]} ({c['n']})", "-" * 20] + [f"  {n}" for n in c["cartes"]]
    return L


def sets_total(r: Dico) -> str:
    """Ligne « Total » des sets (fichier sets_choisis.txt et note du vault)."""
    s = r["sets"]
    return (
        f"{s['nb_preferes']} préféré(s) + {len(s['autorises'])} autre(s) autorisé(s) + "
        f"{len(s['bannis'])} banni(s)/repli, {r['couvertes']}/{r['cartes']} cartes couvertes."
    )


def sets_choisis_texte(r: Dico) -> str:
    """Rapport d'homogénéisation (homogeneise_sets.report_data) -> texte de rapports/<entrée>.sets_choisis.txt."""
    s, L = r["sets"], []
    if s["nb_preferes"]:
        L += ["Sets PRÉFÉRÉS (priorité forcée, hors calcul glouton) :"]
        L += [f"{c.upper()}\t({n} carte(s))" for c, n in s["preferes"]] + [""]
    L += ["Sets AUTORISÉS retenus pour le reste (ordre de sélection) :"]
    L += [f"{c.upper()}\t(couvrait {n} carte(s) restante(s))" for c, n in s["autorises"]]
    if s["bannis"]:
        L += ["", "Sets BANNIS/repli utilisés en dernier recours :"]
        L += [f"{c.upper()}\t(seule option pour {n} carte(s))" for c, n in s["bannis"]]
    return "\n".join(L + ["", f"Total : {sets_total(r)}"]) + "\n"


def _avant_apres(e: Dico) -> str:
    (a, an), (b, bn) = e["avant"], e["apres"]
    return f"({a}) {an}  -->  ({b}) {bn}" + (" [SET BANNI - aucune alternative]" if e["banni"] else "")


HOMOGENEISATION_LIGNE: dict[str, Callable[[Dico], str]] = {
    "non_parse": lambda e: f"[IGNORÉ - non parsé] {e['brut']}",
    "personnalisee": lambda e: f"[CARTE PERSONNALISÉE - inchangée] {e['carte']}",
    "basique_absent": lambda e: f"[TERRAIN DE BASE - aucun {e['set']} trouvé, inchangé] {e['carte']}",
    "basique_deja": lambda e: f"[TERRAIN DE BASE - déjà {e['set']}] {e['carte']}",
    "basique_change": lambda e: (
        f"[TERRAIN DE BASE → {e['apres'][0]}] {e['carte']} : ({e['avant'][0]}) "
        f"{e['avant'][1]} → ({e['apres'][0]}) {e['apres'][1]}"
    ),
    "sans_cadre": lambda e: (
        f"[AUCUNE IMPRESSION ACCEPTABLE - impressions réglées « jamais »] {e['carte']} — ligne sans set"
    ),
    "introuvable": lambda e: f"[INTROUVABLE] {e['carte']} — reste en ({e['avant'][0]}) {e['avant'][1]}",
    "change_meme_set": lambda e: f"[CHANGÉ - même set] {e['carte']} : {_avant_apres(e)}",
    "optimal": lambda e: (
        f"[DÉJÀ OPTIMAL] {e['carte']} ({e['set']})" + (" [SET BANNI - aucune alternative]" if e["banni"] else "")
    ),
    "change": lambda e: f"[CHANGÉ] {e['carte']} : {_avant_apres(e)}",
}


def homogeneisation_texte(r: Dico) -> str:
    """Rapport d'homogénéisation -> texte de rapports/<entrée>.rapport.txt (sans fin de ligne finale, comme avant)."""
    return (
        f"Rapport — {r['changes']} changements, {r['optimales']} déjà optimales, {r['introuvables']} introuvables\n"
        + "=" * 80
        + "\n"
        + "\n".join(HOMOGENEISATION_LIGNE[e["etat"]](e) for e in r["lignes"])
    )
