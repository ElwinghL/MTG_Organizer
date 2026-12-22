"""Contrôleur de deck : seul à enchaîner les étapes d'un deck, dans ce processus (plus de script lancé à part) :

  manabase (terrains) -> équilibrage -> si l'équilibrage a changé ce que la manabase lit de la courbe (terrains
  conseillés, ou ±1 source visée d'une couleur), manabase refaite sur la liste équilibrée (ou si elle a plus de
  cartes que la taille visée, même après Échap) -> homogénéisation des impressions -> vault Obsidian -> decklist
  finale copiée dans le presse-papier.

Les modèles décrivent leurs options (manabase.parser(), equilibrage.parser()) et calculent ; les écrans passent par
controleurs/ecrans.py. Entrées : chaine, manabase, equilibrage, homogeneisation (lanceur.py, controleurs/entrees.py).

Options de la chaîne (toute option inconnue ici est passée à la manabase : --gate, --sans-degats, --biland...) :
    --interactif        écrans à cocher : terrains (à chaque passage de la manabase), puis équilibrage
                        (ajouté par le lanceur) ; sans lui, terrains appliqués d'office et rapport
                        d'équilibrage seulement
    --sans-equilibrage  saute l'équilibrage
    --no-homogeneise    s'arrête après la manabase et l'équilibrage (ni impressions, ni vault, ni copie)
    --no-vault          ne met pas à jour le vault Obsidian
    --no-clipboard      pas de copie dans le presse-papier
Options partagées avec la manabase (aussi lues par l'équilibrage) :
    --commander NOM, --taille N, --tribal TYPE, --landfall, --gain-vie, --perte-vie, --mot-cle MOT
Équilibrage seulement :
    --type "T1>T2"      types de carte préférés dans les ajouts (creature, instant, sorcery, artifact,
                        enchantment, planeswalker, battle), le premier d'abord ; un type absent n'est proposé
                        que si son rang EDHREC est 4 fois meilleur ; répétable (ancien nom : --favoriser-type) ;
                        ne vaut pas --mot-cle : sans effet sur les terrains ni sur le thème
    --cout-min N / --cout-max N  valeur de mana min / max des ajouts proposés (tous, ramp compris)
    --bracket N         bracket du deck (1 à 5) : fourchettes des fonctions plus larges en 4 et 5
    --style NOM         style de jeu (aristocrats, voltron, tokens...) : ses cartes comptent dans le thème ;
                        répétable, liste dans src/styles.py
    --sans-categorie CAT  catégorie ignorée (ramp, pioche, removal, mass, utilitaire, coeur ; répétable) ;
                        réglée par l'écran des catégories (--interactif), mémorisée dans la fiche du deck
"""

import argparse
import json
import sys
from pathlib import Path

import equilibrage as eq
import fiche
import homogeneise_sets as hs
import manabase as mb
import styles
import synergie as syn
import vues.texte as vt
from controleurs import config, donnees, ecrans, presse_papier, vault
from ordre import Ordre
from scryfall_bulk import lien


def chaine_parser():
    # allow_abbrev=False : une option de manabase (--sans-degats...) ne doit jamais passer pour l'abréviation
    # d'une option d'ici (--sans-equilibrage)
    ap = argparse.ArgumentParser(
        prog="lanceur.py chaine",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
    )
    ap.add_argument("deck")
    ap.add_argument("--interactif", action="store_true")
    ap.add_argument(
        "--sans-equilibrage",
        action="store_true",
        help="Saute l'équilibrage (comptes par fonction, retraits / ajouts à cocher)",
    )
    ap.add_argument("--no-homogeneise", action="store_true", help="Ne lance pas l'homogénéisation ensuite")
    ap.add_argument("--no-vault", action="store_true", help="Ne met pas à jour le vault Obsidian en fin de chaîne")
    ap.add_argument("--no-clipboard", action="store_true", help="Pas de copie dans le presse-papier")
    # options partagées avec la manabase : le menu les décrit avec l'aide de manabase.parser
    ap.add_argument("--commander", metavar="NOM", help="Commandant")
    ap.add_argument("--taille", type=int, metavar="N", help="Taille du deck sans commandant")
    ap.add_argument("--tribal", action="append", default=[], metavar="TYPE", help="Type de créature")
    ap.add_argument("--landfall", action="store_true", help="Synergie landfall")
    ap.add_argument("--gain-vie", action="store_true", help="Synergie gain de PV")
    ap.add_argument("--perte-vie", action="store_true", help="Synergie perte de PV")
    ap.add_argument("--mot-cle", action=Ordre, metavar='"M1>M2"', help="Types / mots-clés à favoriser, le 1er d'abord")
    # équilibrage seulement : manabase_args ne le transmet pas, la manabase n'a pas de styles
    ap.add_argument(
        "--style",
        action="append",
        default=[],
        choices=list(styles.STYLES),
        metavar="NOM",
        help="Équilibrage : style de jeu (aristocrats, voltron, tokens... liste dans src/styles.py ; cumulable)",
    )
    ap.add_argument(
        "--type",
        dest="favoriser_type",
        action=Ordre,
        valeurs=eq.CARD_TYPES,
        metavar='"T1>T2"',
        help="Équilibrage : types préférés dans les ajouts, le 1er d'abord (creature, instant, sorcery, artifact, "
        "enchantment, planeswalker, battle) ; un type absent n'est proposé que s'il vaut beaucoup mieux ; sans "
        "effet sur les terrains : ce n'est pas un --mot-cle",
    )
    # ancien nom (historique, options mémorisées par l'ancien menu) : même liste
    ap.add_argument(
        "--favoriser-type", dest="favoriser_type", action=Ordre, valeurs=eq.CARD_TYPES, help=argparse.SUPPRESS
    )
    ap.add_argument(
        "--cout-min",
        type=int,
        metavar="N",
        help="Équilibrage : valeur de mana minimale des ajouts proposés (tous, ramp compris)",
    )
    ap.add_argument(
        "--cout-max", type=int, metavar="N", help="Équilibrage : valeur de mana maximale des ajouts proposés"
    )
    ap.add_argument(
        "--bracket",
        type=int,
        choices=range(1, 6),
        metavar="N",
        help="Équilibrage : bracket du deck (1 à 5), fourchettes des fonctions plus larges en 4 et 5",
    )
    ap.add_argument(
        "--sans-categorie",
        action="append",
        default=[],
        choices=eq.DESACTIVABLES,
        metavar="CAT",
        help="Équilibrage : catégorie ignorée (ramp, pioche, removal, mass, utilitaire, coeur ; cumulable ; "
        "réglée par l'écran des catégories, mémorisée dans la fiche du deck)",
    )
    return ap


def manabase_args(a, rest):
    """Options passées à la manabase : les partagées, puis toutes celles que la chaîne ne connaît pas."""
    out = (["--commander", a.commander] if a.commander else []) + (["--taille", str(a.taille)] if a.taille else [])
    out += [x for t in a.tribal for x in ("--tribal", t)] + [x for m in a.mot_cle for x in ("--mot-cle", m)]
    out += [f for f, on in (("--landfall", a.landfall), ("--gain-vie", a.gain_vie), ("--perte-vie", a.perte_vie)) if on]
    return out + rest + (["--interactif"] if a.interactif else [])


def read_entries(path):
    """Entrées d'une decklist : le contrôleur lit, le modèle analyse le texte."""
    return mb.parse_lines(Path(path).read_text(encoding="utf-8"))


def commander_from_list(path, cards, alias):
    """Commandant écrit dans la liste (dernier bloc, même après SIDEBOARD:), utilisé faute de --commander ; None
    sinon. Annoncé : c'est une déduction, --commander la remplace."""
    name = mb.commander_in_list(read_entries(path), cards, alias)
    if name:
        print(f"Commandant lu dans la liste : {name} (--commander pour en donner un autre).")
    return name


def deck_count(path, cmds, cards, alias):
    """Cartes de la liste, commandants exclus."""
    named = [e for e in read_entries(path) if e["name"]]
    found = {id(mb.find_card(cards, alias, e["name"])) for e in named}
    return sum(e["qty"] for e in named) - sum(id(m) in found for m in cmds)


def deck_size(path, cmds, cards, alias):
    """Taille visée, comme la manabase : 99, ou la taille de la liste (sans commandants) à partir de 150."""
    return mb.default_size(deck_count(path, cmds, cards, alias))


def commanders(cards, alias, text):
    """Commandants de --commander (liste de cartes, vide sans option) ; arrêt sur un nom introuvable ou un couple
    de partenaires non permis."""
    try:
        return mb.find_commanders(cards, alias, text) if text else []
    except ValueError as e:
        sys.exit(str(e))


def commander_option(cmds):
    """Valeur de --commandant (homogénéisation) : « A », ou « A ; B » pour des partenaires."""
    return ["--commandant", " ; ".join(m["name"] for m in cmds)] if cmds else []


def _cards(oracle):
    """Index de la manabase : face avant des cartes doubles en plus."""
    cards = dict(oracle)
    for ci in oracle.values():
        if " // " in ci["name"]:
            cards.setdefault(ci["name"].split(" // ")[0].lower(), ci)
    return cards


def unexpected_error(what, exc):
    """Erreur que le code ne prévoit pas (KeyError...) : diagnostic lisible, puis la trace complète à joindre au
    signalement ; l'appelant reprend (menu, deck suivant). Les erreurs prévues arrêtent par sys.exit(message)."""
    import traceback

    print(
        f"\n{what} : erreur inattendue, {type(exc).__name__} : {exc}\nTrace à joindre au signalement du problème :",
        file=sys.stderr,
    )
    traceback.print_exception(exc)
    return f"ÉCHEC ({type(exc).__name__} : {exc})"


def valider(path, deck_name, cmds, no_clipboard=False, ask=input):
    """Manabase ou équilibrage seuls : propose d'écrire la liste choisie comme deck final, par l'homogénéisation
    (impressions, decklist/, vault), comme le fait la chaîne. Non ou fin d'entrée : rien d'écrit."""
    try:
        rep = ask(f"\nValider ce deck ({deck_name} : impressions, decklist/, vault) ? o/N ").strip().lower()
    except EOFError:
        rep = ""
    if rep not in ("o", "oui"):
        return False
    homogeneisation(
        [str(path), "--nom", deck_name] + commander_option(cmds) + (["--no-clipboard"] if no_clipboard else [])
    )
    return True


def afficher_manabase(res):
    """Rapport de la manabase dans la console (après chaque passage, relances de l'écran des terrains comprises)."""
    print()  # sépare le rapport des messages de progression
    for s, colr, ou in vt.manabase_lignes(res["report_json"]["rapport"]):
        if ou != "fichier":
            print(mb._c(colr, s) if colr else s, flush=True)


class LandStore:
    """Écritures de l'écran des terrains (touches b, e, d, r, planchers, journal) et choix relus avant une relance :
    LandSession n'écrit rien elle-même."""

    ban_land = staticmethod(config.ban_land)
    exclude_land = staticmethod(config.exclude_land)
    unlock_land = staticmethod(config.unlock_land)
    set_floor = staticmethod(config.set_floor)
    retire_land = staticmethod(config.retire_land)
    prefs = staticmethod(config.load_choix)
    afficher = staticmethod(afficher_manabase)

    def __init__(self, stem, cmds, args) -> None:
        from journal_choix import Journal

        self._journal = Journal("terrains", stem, cmds, args, config.ecrire_journal)

    def journal(self, lignes):
        self._journal.choix("terrains", lignes)


def write_manabase(stem, res):
    """Rapport (texte, JSON) et liste proposée du dernier passage de la manabase dans rapports/ ; rend
    (rapport, liste proposée)."""
    rep_dir = donnees.reports_dir()
    report = rep_dir / f"{stem}.manabase.txt"
    report.write_text(
        "\n".join(s for s, _, ou in vt.manabase_lignes(res["report_json"]["rapport"]) if ou != "console") + "\n",
        encoding="utf-8",
    )
    (rep_dir / f"{stem}.manabase.json").write_text(
        json.dumps(res["report_json"], ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    prop = rep_dir / f"{stem}.manabase_proposee.txt"
    prop.write_text("\n".join(res["proposal"]) + "\n", encoding="utf-8")
    return report, prop


class EqStore:
    """Écritures des écrans d'équilibrage (touches b, e, c, journal) et choix relus à chaque bilan :
    EquilibrageSession n'écrit rien elle-même."""

    ban_suggestion_all = staticmethod(config.ban_suggestion_all)
    ban_suggestion = staticmethod(config.ban_suggestion)
    mark_core = staticmethod(config.mark_core)
    unmark_core = staticmethod(config.unmark_core)
    prefs = staticmethod(config.load_choix)

    def __init__(self, stem, cmds, opts) -> None:
        from journal_choix import Journal

        self._journal = Journal("equilibrage", stem, cmds, opts, config.ecrire_journal)

    def journal(self, ecran, lignes):
        self._journal.choix(ecran, lignes)

    @staticmethod
    def memoriser_categories(stem, sans) -> str | None:
        """Catégories désactivées à l'écran : écrites dans la fiche du deck (config/decks.json), relues par
        l'atelier et la relance ; rend un message si le deck n'a pas de fiche."""
        import fiche

        decks = config.load_decks()
        if stem not in decks:
            return f"{stem} n'a pas de fiche (config/decks.json) : catégories valables pour ce lancement seulement."
        decks[stem] = fiche.avec_sans_categories(decks[stem], sans)
        config.save_decks(decks)
        return None


def equilibrer(path, stem, cmds, cards, alias, opts, target, interactive):
    """Étape d'équilibrage (entrée equilibrage et chaîne) : si interactive, écran des catégories ; rapport dans
    rapports/, puis, si interactive, les deux écrans de cartes. Rend rapports/<deck>.equilibrage_propose.txt s'il y a eu des changements, sinon None. Ne relance rien :
    la relance de la manabase est l'affaire de la chaîne."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    s = eq.EquilibrageSession(lines, stem, cmds, cards, alias, opts, target, EqStore(stem, cmds, opts))
    if interactive:  # avant le rapport : il suit les catégories choisies
        ecrans.categories(s)
    rep_dir = donnees.reports_dir()
    report = rep_dir / f"{stem}.equilibrage.txt"
    data = s.report()
    report.write_text("\n".join(vt.equilibrage_lignes(data)) + "\n", encoding="utf-8")
    report.with_suffix(".json").write_text(
        json.dumps(eq.report_json(data, cmds, opts), ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    print(f"Rapport d'équilibrage : {lien(report)}")
    if not interactive:
        return None
    ecrans.equilibrage(s)
    lines = s.result()
    if lines is None:
        return None
    new = rep_dir / f"{stem}.equilibrage_propose.txt"
    new.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Équilibrage : liste modifiée ({s.total} cartes pour {target}) -> {lien(new)}")
    return new


def manabase(argv):
    """Manabase seule (ou un passage de la chaîne, --chaine : la chaîne valide elle-même)."""
    args = mb.parser().parse_args(argv)
    deck_path = Path(args.deck).resolve()
    deck_name = args.nom or deck_path.name  # rapports, decklist/ et vault gardent le nom du deck
    if not deck_path.exists():
        sys.exit(f"Fichier introuvable : {deck_path}")
    donnees.download_bulk_file(force_refresh=args.refresh)
    oracle, alias = donnees.get_shared_index()
    cards = _cards(oracle)
    syn.load_creature_types(cards, mb.BASIC_TYPE_COLOR)
    if not args.commander:
        args.commander = commander_from_list(deck_path, cards, alias)
    res = mb.run(args, read_entries(deck_path), deck_name, cards, alias, config.load_choix())
    afficher_manabase(res)
    stem = Path(deck_name).stem
    if args.interactif:
        # Rapport à jour dans rapports/ même si l'écran est quitté par Ctrl+C ou une erreur.
        write_manabase(stem, res)
        s = mb.LandSession(args, deck_name, cards, alias, res, LandStore(stem, res["cmds"], args))
        ecrans.terrains(s)
        res = s.res
    report, prop = write_manabase(stem, res)
    print()
    mb.success(f"Rapport : {lien(report)}")
    mb.success(f"Liste proposée : {lien(prop)}")
    if args.interactif and not args.chaine and not valider(prop, deck_name, res["cmds"]):
        mb.muted("Équilibrage, impressions et vault : entrée « Chaîne complète » du lanceur.")


def equilibrage(argv):
    """Équilibrage seul : rien n'est relancé ; la liste cochée reste dans rapports/, decklist/ seulement si elle
    est validée."""
    a = eq.parser().parse_args(argv)
    try:
        deck_path = Path(a.deck) if Path(a.deck).exists() else donnees.find_deck(a.deck)
    except ValueError as e:
        sys.exit(str(e))
    oracle, alias = donnees.get_shared_index()
    if not a.commander:
        a.commander = commander_from_list(deck_path, oracle, alias)
    cmds = commanders(_cards(oracle), alias, a.commander)
    new = equilibrer(deck_path, deck_path.stem, cmds, oracle, alias, a, a.taille, a.interactif)
    print((donnees.reports_dir() / f"{deck_path.stem}.equilibrage.txt").read_text(encoding="utf-8"))
    if new:
        print(f"Liste modifiée : {lien(new)} (decklist/ inchangé)")
        # homogénéisation validée : elle écrit decklist/ et copie elle-même la liste finale
        if a.interactif and valider(new, deck_path.name, cmds, a.no_clipboard):
            return 0
    if not a.no_clipboard:  # liste finale : la modifiée, sinon celle analysée
        how = presse_papier.copier((new or deck_path).read_text(encoding="utf-8"))
        print(
            f"Liste copiée dans le presse-papier ({how})." if how else "Presse-papier indisponible : liste non copiée."
        )
    return 0


def homogeneisation(argv):
    """Impressions harmonisées (homogeneise_sets) : rapports/, decklist/, impression du commandant
    (config/commandants.json), presse-papier, puis le vault (sauf --no-vault)."""
    a = hs.parser().parse_args(argv)
    # relue à chaque fois : le lanceur enchaîne les entrées dans un processus, la config a pu changer entre deux
    hs.apply_config(config.load_config())
    in_path = Path(a.deck)
    if not in_path.exists():
        hs.error(f"Fichier introuvable : {in_path}")
        sys.exit(1)
    hs.afficher_config()
    donnees.download_bulk_file(force_refresh=a.refresh)
    motif = donnees.art_search(a.illustration, refresh=a.refresh) if a.illustration else (None, None)
    oracle, alias = donnees.get_shared_index()
    res = hs.homogenise(
        a, in_path.read_text(encoding="utf-8"), in_path.stem, oracle, alias, motif, donnees.scryfall_fuzzy_name
    )
    dest = Path(a.sortie) if a.sortie else donnees.decklist_dir()
    dest.mkdir(parents=True, exist_ok=True)
    rep_dir = donnees.reports_dir()
    report_path = rep_dir / f"{in_path.stem}.rapport.txt"
    sets_path = rep_dir / f"{in_path.stem}.sets_choisis.txt"
    illus_path = rep_dir / f"{in_path.stem}.illustration.txt"
    path = dest / (a.nom or in_path.name)
    deck = path.stem  # nom du deck : le commandant y est noté, jamais sous « X.homogene »
    copie = path.resolve() == in_path.resolve() and not a.ecraser
    if copie:  # ne jamais écraser l'entrée ; la copie va dans rapports/ : dans decklist/,
        path = rep_dir / f"{deck}.homogene{path.suffix}"  # deck_files la prendrait pour un deck
    if not a.sans_rapports:
        sets_path.write_text(vt.sets_choisis_texte(res["rapport"]), encoding="utf-8")
        report_path.write_text(vt.homogeneisation_texte(res["rapport"]), encoding="utf-8")
        (rep_dir / f"{in_path.stem}.homogeneisation.json").write_text(
            json.dumps(res["rapport_json"], ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
        )
        if res["illustration"] is not None:
            illus_path.write_text("\n".join(res["illustration"]) + "\n", encoding="utf-8")
    if res["commandants"]:  # config/commandants.json, éditable aussi depuis la page d'aperçu
        config.set_commander(deck, res["commandants"])
    text = "\n".join(res["lignes"]) + "\n"
    donnees.ecrire_texte(path, text)  # decklist/ : jamais laissée vide ou coupée
    hs.bilan_final(res)
    if not a.sans_rapports:
        hs.info(f"Sets choisis      : {lien(sets_path)}")
        hs.info(f"Rapport détaillé  : {lien(report_path)}")
        if res["illustration"] is not None:
            hs.info(f"Illustration      : {lien(illus_path)}")
    hs.info(f"Decklist à jour   : {lien(path)}")
    if not a.no_clipboard:
        how = presse_papier.copier(text)
        if how:
            hs.success(
                f"Decklist à jour copiée dans le presse-papier ({len(res['lignes'])} "
                f"lignes, via {how}) : colle-la directement dans Moxfield."
            )
        else:
            hs.warn(
                f"Impossible de copier dans le presse-papier (aucun outil trouvé) : ouvre {path} et copie son contenu."
            )
    if a.no_vault:
        return
    if copie:  # le deck d'entrée est inchangé ; la copie n'a pas de note dans le vault
        hs.info("\nVault Obsidian inchangé : la liste d'entrée n'a pas été modifiée (--ecraser pour la remplacer).")
        return
    hs.info("\nMise à jour du vault Obsidian ...")
    try:
        vault.main([str(path), "--cartes", "--rulings"])
    except SystemExit as e:
        if e.code not in (None, 0):  # comme avant : decklist/ est écrite, le vault seul a échoué
            hs.warn(f"Vault Obsidian : échec ({e.code}).")


def chaine(argv):
    """Chaîne complète sur un deck."""
    a, rest = chaine_parser().parse_known_args(argv)
    deck = Path(a.deck).resolve()
    if not deck.exists():
        sys.exit(f"Fichier introuvable : {deck}")
    if not a.commander:  # avant manabase_args : la manabase et l'homogénéisation le reçoivent
        oracle, alias = donnees.get_shared_index()
        a.commander = commander_from_list(deck, _cards(oracle), alias)
    fwd = manabase_args(a, rest)
    manabase(["--chaine", str(deck), *fwd])
    prop = donnees.reports_dir() / f"{deck.stem}.manabase_proposee.txt"
    oracle, alias = donnees.get_shared_index()
    cards = _cards(oracle)
    cmds = commanders(cards, alias, a.commander)
    if not a.sans_equilibrage:
        print("\nÉquilibrage du deck ...\n", flush=True)
        target = a.taille or deck_size(prop, cmds, cards, alias)
        new = equilibrer(prop, deck.stem, cmds, cards, alias, a, target, a.interactif)
        # Échap dans l'équilibrage avec des cartes en trop : la manabase (écran des terrains, case « Garder ces
        # terrains ») est seule à proposer des retraits de terrains ; une liste trop courte reste à combler
        n = deck_count(new or prop, cmds, cards, alias)
        over = [f"{n} cartes pour {target}"] if n > target else []
        if new is not None or over:
            # sorts changés : terrains refaits (écran compris), une seule fois, et seulement si ce que la manabase
            # lit de la courbe a changé ; sinon la liste équilibrée devient la liste de référence telle quelle
            avant, apres = (mb.list_needs(read_entries(x), cmds, cards, alias, target) for x in (prop, new or prop))
            why = (mb.needs_change(avant, apres) if new is not None else []) + over
            if why:
                print(
                    f"\nCourbe changée ou deck trop long ({' ; '.join(why)}) : relance de la manabase sur "
                    f"{(new or prop).name} ...\n",
                    flush=True,
                )
                manabase(["--chaine", str(new or prop), *fwd, "--nom", deck.name])
            else:
                print(
                    f"\nCourbe presque inchangée (MV moyenne {avant['avg_mv']:.2f} → {apres['avg_mv']:.2f}, "
                    f"{apres['terrains']} terrains conseillés) : manabase gardée.\n",
                    flush=True,
                )
                prop.write_text(new.read_text(encoding="utf-8"), encoding="utf-8")
    if a.no_homogeneise:
        print("Les cartes ajoutées n'ont pas de set : lance l'homogénéisation pour harmoniser les impressions.")
        return 0
    print(f"\nHomogénéisation des impressions ({prop.name}) ...\n", flush=True)
    homogeneisation(
        [str(prop), "--nom", deck.name]
        + commander_option(cmds)
        + (["--no-clipboard"] if a.no_clipboard else [])
        + (["--no-vault"] if a.no_vault else [])
    )
    return 0


# --- Relance de tous les decks de decklist/ ---------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[2]
HISTORY_FILE = ROOT / "vault" / ".historique.jsonl"
DROP = {
    "--no-vault",
    "--no-homogeneise",
    "--no-clipboard",  # chaîne complète forcée
    "--interactif",
    "--sans-equilibrage",  # équilibrage : décidé par --sans-equilibrage ici
}
RELANCE_DOC = """Relance la chaîne complète (manabase -> équilibrage -> impressions -> vault Obsidian) sur TOUS les
decks de decklist/.

Pour chaque deck, reprend les options de sa fiche (config/decks.json : commandant, buts, --gate, --sans-basiques...,
réglés dans l'atelier). Un deck sans fiche reprend celles de son dernier lancement (vault/.historique.jsonl), sinon
aucune (le commandant est alors déduit par la manabase) ; signalé dans la liste. Sans config/decks.json : arrêt.

  --seulement / --sauf   filtre sur le nom du deck (sans .txt, sous-chaîne, insensible à la casse)
  --dry                  affiche les commandes sans rien lancer
  --opts "..."           options ajoutées à TOUS les decks (ex. "--sans-degats")
  --stop                 s'arrête au premier échec (défaut : continue et récapitule)
  --sans-equilibrage     saute l'équilibrage et tous les écrans ; sinon, pour chaque deck, terrains puis
                         retraits / ajouts à cocher (Échap : aucun)
Le presse-papier n'est jamais touché ; l'historique est complété à chaque relance.
"""
# entrées du lanceur qui portent les options d'un deck : nom d'entrée (historique récent) ou script (avant)
_DECK_ENTRIES = ("chaine", "manabase", "chaine.py", "manabase.py")


def load_history():
    """Lancements historisés (vault/.historique.jsonl) : donnees.lire_historique (absent : vide ; ligne illisible :
    arrêt, sinon la relance reprendrait sans bruit des options plus anciennes pour ce deck)."""
    return donnees.lire_historique(HISTORY_FILE)


def last_manabase(hist, deck):
    """Options (liste) du dernier lancement de la chaîne ou de la manabase pour ce deck, ou None."""
    for e in reversed(hist):
        cmd = e.get("cmd", [])
        i = next(
            (k for k, a in enumerate(cmd) if a in _DECK_ENTRIES or a.endswith(("/chaine.py", "/manabase.py"))), None
        )
        if i is None or i + 1 >= len(cmd) or cmd[i + 1].startswith("--"):
            continue
        if Path(cmd[i + 1]).name.lower() == deck.name.lower():
            return [a for a in cmd[i + 2 :] if a not in DROP]
    return None


def merge_options(hist, extra):
    """Options de l'historique complétées par --opts de la relance : chaque option est prise avec ses valeurs (mots
    suivants sans --), et une option donnée dans --opts remplace celle de l'historique (sinon « --taille 100 » et
    « --taille 99 » donnaient « --taille 100 99 »)."""

    def groups(words):
        out = []
        for w in words:
            if w.startswith("--") or not out:
                out.append([w])
            else:
                out[-1].append(w)
        return out

    extra_g = groups(extra)
    given = {g[0].split("=", 1)[0] for g in extra_g}
    return [w for g in groups(hist) if g[0].split("=", 1)[0] not in given for w in g] + [w for g in extra_g for w in g]


def log(cmd):
    """Historise un lancement dans vault/.historique.jsonl (lu par le vault et par la relance)."""
    import datetime as dt

    try:
        HISTORY_FILE.parent.mkdir(exist_ok=True)
        with open(HISTORY_FILE, "a", encoding="utf-8") as f:
            f.write(
                json.dumps(
                    {"date": dt.datetime.now().isoformat(timespec="seconds"), "cmd": [str(a) for a in cmd]},
                    ensure_ascii=False,
                )
                + "\n"
            )
    except OSError as e:  # le lancement continue ; seule la relance perdra ces options
        print(
            f"Attention : lancement non historisé dans {HISTORY_FILE} ({e}) ; la relance ne retrouvera pas "
            "ces options.",
            file=sys.stderr,
        )


def deck_command(deck, full, sans_equilibrage):
    """Options de la chaîne pour un deck : écrans à cocher sauf avec --sans-equilibrage."""
    return [str(deck), *full, "--no-clipboard", "--sans-equilibrage" if sans_equilibrage else "--interactif"]


def relance_parser():
    """Options de l'entrée « relance » (leur aide est aussi celle du menu du lanceur)."""
    ap = argparse.ArgumentParser(
        prog="lanceur.py relance", description=RELANCE_DOC, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument(
        "--dry", action="store_true", help="Affiche ce qui serait relancé (decks et options) sans rien exécuter"
    )
    ap.add_argument(
        "--seulement", nargs="+", default=[], metavar="NOM", help="Seulement les decks dont le nom contient ce texte"
    )
    ap.add_argument("--sauf", nargs="+", default=[], metavar="NOM", help="Tous sauf ceux dont le nom contient ce texte")
    ap.add_argument(
        "--opts", default="", metavar='"OPTIONS"', help='Options ajoutées à tous les decks, ex. "--sans-degats"'
    )
    ap.add_argument("--stop", action="store_true", help="S'arrête au premier échec (sinon continue et récapitule)")
    ap.add_argument("--sans-equilibrage", action="store_true", help="Saute l'équilibrage (sinon interactif)")
    return ap


def relance(argv):
    import shlex
    import time

    ap = relance_parser()
    args, i = [], 0
    while i < len(argv):  # --opts "--x" : valeur commençant par -- acceptée
        if argv[i] == "--opts" and i + 1 < len(argv):
            args.append("--opts=" + argv[i + 1])
            i += 2
        else:
            args.append(argv[i])
            i += 1
    a = ap.parse_args(args)

    decks = sorted(p for p in (ROOT / "decklist").glob("*.txt") if p.is_file())
    if a.seulement:
        decks = [d for d in decks if any(s.lower() in d.stem.lower() for s in a.seulement)]
    if a.sauf:
        decks = [d for d in decks if not any(s.lower() in d.stem.lower() for s in a.sauf)]
    if not decks:
        print("Aucun deck à traiter dans decklist/.")
        return 1
    if not config.DECKS_FILE.exists():
        # sans fiches, tous les decks repartiraient sans option et decklist/ et le vault seraient réécrits ainsi
        sys.exit(f"{config.DECKS_FILE} absent : ouvre l'atelier (lanceur.py) ou lance « lanceur.py fiches » d'abord.")
    fiches = config.load_decks()
    hist = load_history()
    extra = shlex.split(a.opts)
    plan = []
    for d in decks:
        if d.stem in fiches:
            opts, tag = fiche.options(fiches[d.stem]), ""
        else:  # deck arrivé après la migration : son dernier lancement vaut mieux que rien
            opts = last_manabase(hist, d)
            tag = (
                "   [sans fiche : options de l'historique]"
                if opts is not None
                else "   [ni fiche ni historique : options par défaut]"
            )
        plan.append((d, tag, merge_options(opts or [], extra)))
    print(f"{len(plan)} deck(s) à relancer (chaîne complète) :\n")
    for d, tag, full in plan:
        print(f"  • {d.stem:<40} {' '.join(shlex.quote(x) for x in full)}{tag}")
    if a.dry:
        return 0

    res, t0 = [], time.time()
    for n, (d, _opts, full) in enumerate(plan, 1):
        argv_deck = deck_command(d, full, a.sans_equilibrage)
        print(
            f"\n{'=' * 78}\n[{n}/{len(plan)}] {d.stem}\n$ lanceur.py chaine {d.name} "
            f"{' '.join(shlex.quote(x) for x in full)}\n{'=' * 78}",
            flush=True,
        )
        log(["chaine"] + [x for x in argv_deck if x != "--no-clipboard"])
        t = time.time()
        try:
            chaine(argv_deck)
            st = "ok"
        except SystemExit as e:  # un deck en échec n'arrête pas les suivants (sauf --stop)
            st = "ok" if e.code in (None, 0) else f"ÉCHEC ({e.code})"
        except KeyboardInterrupt:
            print("\nInterrompu.")
            res.append((d.stem, "interrompu", time.time() - t))
            break
        except Exception as e:  # bug : trace affichée, le deck suivant est traité quand même
            st = unexpected_error(d.stem, e)
        res.append((d.stem, st, time.time() - t))
        if st != "ok" and a.stop:
            break

    print(f"\n{'=' * 78}\nRécapitulatif ({time.time() - t0:.0f} s)\n{'=' * 78}")
    for name, st, dt in res:
        print(f"  {'✔' if st == 'ok' else '✘'} {name:<40} {st:<16} {dt:5.0f} s")
    nok = sum(1 for _, s, _ in res if s == "ok")
    print(f"\n{nok}/{len(plan)} deck(s) traité(s) avec succès.")
    return 0 if nok == len(plan) else 1
