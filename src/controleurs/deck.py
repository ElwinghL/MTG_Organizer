"""Contrôleur de deck : seul à enchaîner les étapes d'un deck, dans ce processus (plus de script lancé à part).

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
    --commander NOM, --taille N, --tribal TYPE, --mot-cle MOT, --style landfall / lifeloss / lifegain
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
import os
import sys
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import Any

import equilibrage as eq
import fiche
import homogeneise_sets as hs
import manabase as mb
import styles
import synergie as syn
import vues.messages as vm
import vues.texte as vt
from controleurs import config, donnees, ecrans, memoire, presse_papier, vault
from erreurs import EntreeInvalideError
from ordre import Ordre
from vues.messages import lien

type Carte = dict[str, Any]
type Cartes = dict[str, Carte]
type Alias = dict[str, str]
type Chemin = str | Path
# résultat de manabase.run : rapport, liste proposée, commandants...
type Resultat = dict[str, Any]


def chaine_parser() -> argparse.ArgumentParser:
    """Options de l'entrée chaine."""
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
    ap.add_argument("--mot-cle", action=Ordre, metavar='"M1>M2"', help="Types / mots-clés à favoriser, le 1er d'abord")
    # équilibrage ; manabase_args ne transmet à la manabase que les styles qui y forcent une synergie
    ap.add_argument(
        "--style",
        action="append",
        default=[],
        choices=list(styles.STYLES),
        metavar="NOM",
        help="Style de jeu (aristocrats, voltron, tokens... liste dans src/styles.py ; cumulable) ; landfall, "
        "lifeloss et lifegain forcent aussi la synergie de la manabase",
    )
    styles.alias_styles(ap)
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


def manabase_args(a: argparse.Namespace, rest: list[str]) -> list[str]:
    """Options passées à la manabase : les partagées, puis toutes celles que la chaîne ne connaît pas."""
    out = (["--commander", a.commander] if a.commander else []) + (["--taille", str(a.taille)] if a.taille else [])
    out += [x for t in a.tribal for x in ("--tribal", t)] + [x for m in a.mot_cle for x in ("--mot-cle", m)]
    out += [x for s in dict.fromkeys(a.style) if s in styles.SYNERGIES for x in ("--style", s)]
    return out + rest + (["--interactif"] if a.interactif else [])


def read_entries(path: Chemin) -> list[dict[str, Any]]:
    """Entrées d'une decklist : le contrôleur lit, le modèle analyse le texte."""
    return mb.parse_lines(Path(path).read_text(encoding="utf-8"))


def commander_from_list(path: Chemin, cards: Cartes, alias: Alias) -> str | None:
    """Commandant écrit dans la liste (dernier bloc, même après SIDEBOARD:), utilisé faute de --commander ; None
    sinon. Annoncé : c'est une déduction, --commander la remplace."""
    name = mb.commander_in_list(read_entries(path), cards, alias)
    if name:
        vm.ecrire(f"Commandant lu dans la liste : {name} (--commander pour en donner un autre).")
    return name


def deck_count(path: Chemin, cmds: Sequence[Carte], cards: Cartes, alias: Alias) -> int:
    """Cartes de la liste, commandants exclus."""
    named = [e for e in read_entries(path) if e["name"]]
    found = {id(mb.find_card(cards, alias, e["name"])) for e in named}
    return sum(e["qty"] for e in named) - sum(id(m) in found for m in cmds)


def deck_size(path: Chemin, cmds: Sequence[Carte], cards: Cartes, alias: Alias) -> int:
    """Taille visée, comme la manabase : 99, ou la taille de la liste (sans commandants) à partir de 150."""
    return mb.default_size(deck_count(path, cmds, cards, alias))


def commanders(cards: Cartes, alias: Alias, text: str | None) -> list[Carte]:
    """Commandants de --commander (liste de cartes, vide sans option) ; arrêt sur un nom introuvable ou un couple
    de partenaires non permis."""
    try:
        return mb.find_commanders(cards, alias, text) if text else []
    except EntreeInvalideError as e:
        sys.exit(str(e))


def commandants_de_la_chaine(path: Chemin, argv: Sequence[str]) -> list[Carte]:
    """Commandants d'un deck comme la chaîne les lit (relance) : --commander des options, sinon celui de la liste."""
    a, _ = chaine_parser().parse_known_args([str(path), *argv])
    oracle, alias = donnees.get_shared_index()
    cards = avec_faces_avant(oracle)
    return commanders(cards, alias, a.commander or commander_from_list(path, cards, alias))


def commander_option(cmds: Sequence[Carte]) -> list[str]:
    """Valeur de --commandant (homogénéisation) : « A », ou « A ; B » pour des partenaires."""
    return ["--commandant", " ; ".join(m["name"] for m in cmds)] if cmds else []


def avec_faces_avant(oracle: Cartes) -> Cartes:
    """Index de la manabase : face avant des cartes doubles en plus."""
    cards = dict(oracle)
    for ci in oracle.values():
        if " // " in ci["name"]:
            cards.setdefault(ci["name"].split(" // ")[0].lower(), ci)
    return cards


def unexpected_error(what: str, exc: BaseException) -> str:
    """Erreur que le code ne prévoit pas (KeyError...) : diagnostic lisible, puis la trace complète à joindre au
    signalement ; l'appelant reprend (menu, deck suivant). Les erreurs prévues arrêtent par sys.exit(message)."""
    import traceback

    vm.erreur(
        f"\n{what} : erreur inattendue, {type(exc).__name__} : {exc}\nTrace à joindre au signalement du problème :"
    )
    traceback.print_exception(exc)
    return f"ÉCHEC ({type(exc).__name__} : {exc})"


def annoncer_validation(path: Chemin, deck_name: str) -> None:
    """Manabase ou équilibrage seuls : la liste choisie reste dans rapports/ ; une seule porte l'écrit comme deck
    final (impressions, decklist/, vault), l'homogénéisation (touche v de l'atelier, qui prend cette liste si elle
    est plus récente que decklist/), au terminal comme dans le navigateur."""
    vm.dire(
        "muted",
        f"À valider : touche v de l'atelier, ou lanceur.py homogeneise {Path(path).resolve()} --nom {deck_name}",
    )


def afficher_manabase(res: Resultat) -> None:
    """Rapport de la manabase dans la console (après chaque passage, relances de l'écran des terrains comprises)."""
    vm.ecrire()  # sépare le rapport des messages de progression
    for s, colr, ou in vt.manabase_lignes(res["report_json"]["rapport"]):
        if ou != "fichier":
            vm.ecrire(vm.couleur(colr, s) if colr else s)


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
    dire = staticmethod(vm.dire)  # messages des relances de la manabase

    def __init__(self, stem: str, cmds: list[Carte], args: argparse.Namespace) -> None:
        """stem : nom du deck ; cmds : cartes des commandants ; args : options de la manabase (écrites au journal)."""
        from journal_choix import Journal

        self._journal = Journal("terrains", stem, cmds, args, config.ecrire_journal)

    def journal(self, lignes: list[dict[str, Any]]) -> None:
        """Écrit au journal les choix d'un écran des terrains validé."""
        self._journal.choix("terrains", lignes)


def write_manabase(stem: str, res: Resultat) -> tuple[Path, Path]:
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
    historique = staticmethod(config.lire_journal)

    def __init__(self, stem: str, cmds: list[Carte], opts: argparse.Namespace) -> None:
        """stem : nom du deck ; cmds : cartes des commandants ; opts : options de l'équilibrage (écrites au journal)."""
        from journal_choix import Journal

        self._journal = Journal("equilibrage", stem, cmds, opts, config.ecrire_journal)

    def journal(self, ecran: str, lignes: list[dict[str, Any]]) -> None:
        """Écrit au journal les choix d'un écran d'équilibrage validé (ecran : « suggestions » ou « deck »)."""
        self._journal.choix(ecran, lignes)

    @staticmethod
    def memoriser_categories(stem: str, sans: list[str]) -> str | None:
        """Catégories désactivées à l'écran : écrites dans la fiche du deck (config/decks.json), relues par
        l'atelier et la relance ; rend un message si le deck n'a pas de fiche."""
        decks = config.load_decks()
        if stem not in decks:
            return f"{stem} n'a pas de fiche (config/decks.json) : catégories valables pour ce lancement seulement."
        decks[stem] = fiche.avec_sans_categories(decks[stem], sans)
        config.save_decks(decks)
        return None


def equilibrer(
    path: Chemin,
    stem: str,
    cmds: list[Carte],
    cards: Cartes,
    alias: Alias,
    opts: argparse.Namespace,
    target: int,
    *,
    interactive: bool,
) -> Path | None:
    """Étape d'équilibrage (entrée equilibrage et chaîne) : si interactive, écran des catégories ; rapport dans
    rapports/, puis, si interactive, les deux écrans de cartes. Rend rapports/<deck>.equilibrage_propose.txt s'il y a eu des changements, sinon None. Ne relance rien :
    la relance de la manabase est l'affaire de la chaîne."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    try:
        s = eq.EquilibrageSession(lines, stem, cmds, cards, alias, opts, target, EqStore(stem, cmds, opts))
    except EntreeInvalideError as e:  # options contradictoires (--cout-min > --cout-max)
        sys.exit(str(e))
    if interactive:  # avant le rapport : il suit les catégories choisies
        ecrans.categories(s)
    rep_dir = donnees.reports_dir()
    report = rep_dir / f"{stem}.equilibrage.txt"
    data = s.report()
    report.write_text("\n".join(vt.equilibrage_lignes(data)) + "\n", encoding="utf-8")
    report.with_suffix(".json").write_text(
        json.dumps(eq.report_json(data, cmds, opts), ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    vm.ecrire(f"Rapport d'équilibrage : {lien(report)}")
    if not interactive:
        return None
    ecrans.equilibrage(s)
    propose = s.result()
    if propose is None:
        return None
    new = rep_dir / f"{stem}.equilibrage_propose.txt"
    new.write_text("\n".join(propose) + "\n", encoding="utf-8")
    vm.ecrire(f"Équilibrage : liste modifiée ({s.total} cartes pour {target}) -> {lien(new)}")
    return new


def manabase(argv: list[str]) -> None:
    """Manabase seule (ou un passage de la chaîne, --chaine : la chaîne valide elle-même)."""
    args = mb.parser().parse_args(argv)
    deck_path = Path(args.deck).resolve()
    deck_name = args.nom or deck_path.name  # rapports, decklist/ et vault gardent le nom du deck
    if not deck_path.exists():
        sys.exit(f"Fichier introuvable : {deck_path}")
    donnees.download_bulk_file(force_refresh=args.refresh)
    oracle, alias = donnees.get_shared_index()
    cards = avec_faces_avant(oracle)
    syn.load_creature_types(cards, mb.BASIC_TYPE_COLOR)
    if not args.commander:
        args.commander = commander_from_list(deck_path, cards, alias)
    try:
        workers = memoire.processus(os.cpu_count() or 1, memoire.memoire_disponible(), args.restarts)
        res = mb.run(
            args, read_entries(deck_path), deck_name, cards, alias, config.load_choix(), dire=vm.dire, workers=workers
        )
    except EntreeInvalideError as e:  # commandant introuvable, identité vide : message en rouge, comme avant
        vm.dire("error", str(e))
        sys.exit(1)
    afficher_manabase(res)
    stem = Path(deck_name).stem
    if args.interactif:
        # Rapport à jour dans rapports/ même si l'écran est quitté par Ctrl+C ou une erreur.
        write_manabase(stem, res)
        s = mb.LandSession(args, deck_name, cards, alias, res, LandStore(stem, res["cmds"], args))
        ecrans.terrains(s)
        res = s.res
    report, prop = write_manabase(stem, res)
    vm.ecrire()
    vm.dire("success", f"Rapport : {lien(report)}")
    vm.dire("success", f"Liste proposée : {lien(prop)}")
    if not args.chaine:
        annoncer_validation(prop, deck_name)


def equilibrage(argv: list[str]) -> int:
    """Équilibrage seul : rien n'est relancé ; la liste cochée reste dans rapports/, decklist/ seulement si elle
    est validée."""
    a = eq.parser().parse_args(argv)
    try:
        deck_path = donnees.find_deck(a.deck)
    except ValueError as e:
        sys.exit(str(e))
    oracle, alias = donnees.get_shared_index()
    if not a.commander:
        a.commander = commander_from_list(deck_path, oracle, alias)
    cmds = commanders(avec_faces_avant(oracle), alias, a.commander)
    new = equilibrer(deck_path, deck_path.stem, cmds, oracle, alias, a, a.taille, interactive=a.interactif)
    vm.ecrire((donnees.reports_dir() / f"{deck_path.stem}.equilibrage.txt").read_text(encoding="utf-8"))
    if new:
        vm.ecrire(f"Liste modifiée : {lien(new)} (decklist/ inchangé)")
        annoncer_validation(new, deck_path.name)
    if not a.no_clipboard:  # liste finale : la modifiée, sinon celle analysée
        how = presse_papier.copier((new or deck_path).read_text(encoding="utf-8"))
        vm.ecrire(
            f"Liste copiée dans le presse-papier ({how})." if how else "Presse-papier indisponible : liste non copiée."
        )
    return 0


def _rapports_homogeneisation(rep_dir: Path, stem: str, res: Resultat) -> list[tuple[str, Path]]:
    """Écrit les rapports de l'homogénéisation dans rapports/ ; renvoie (libellé, chemin) de ceux à annoncer."""
    sets_path = rep_dir / f"{stem}.sets_choisis.txt"
    report_path = rep_dir / f"{stem}.rapport.txt"
    sets_path.write_text(vt.sets_choisis_texte(res["rapport"]), encoding="utf-8")
    report_path.write_text(vt.homogeneisation_texte(res["rapport"]), encoding="utf-8")
    (rep_dir / f"{stem}.homogeneisation.json").write_text(
        json.dumps(res["rapport_json"], ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    out = [("Sets choisis     ", sets_path), ("Rapport détaillé ", report_path)]
    if res["illustration"] is not None:
        illus_path = rep_dir / f"{stem}.illustration.txt"
        illus_path.write_text("\n".join(res["illustration"]) + "\n", encoding="utf-8")
        out.append(("Illustration     ", illus_path))
    return out


def _copier_decklist(text: str, lignes: int, path: Path, dire: Callable[[str, str], object]) -> None:
    """Copie la decklist à jour pour la coller dans Moxfield, ou dit où la prendre."""
    how = presse_papier.copier(text)
    if how:
        dire(
            "success",
            f"Decklist à jour copiée dans le presse-papier ({lignes} "
            f"lignes, via {how}) : colle-la directement dans Moxfield.",
        )
    else:
        dire(
            "warn",
            f"Impossible de copier dans le presse-papier (aucun outil trouvé) : ouvre {path} et copie son contenu.",
        )


def homogeneisation(argv: list[str]) -> None:
    """Impressions harmonisées (homogeneise_sets) : rapports/, decklist/, impression du commandant
    (config/commandants.json), presse-papier, puis le vault (sauf --no-vault)."""
    a = hs.parser().parse_args(argv)
    dire = vm.parleur("impressions")
    # relue à chaque fois : le lanceur enchaîne les entrées dans un processus, la config a pu changer entre deux
    rg = hs.reglages(config.load_config())
    in_path = Path(a.deck)
    if not in_path.exists():
        dire("error", f"Fichier introuvable : {in_path}")
        sys.exit(1)
    dire("muted", hs.texte_config(rg))
    donnees.download_bulk_file(force_refresh=a.refresh)
    motif = donnees.art_search(a.illustration, refresh=a.refresh) if a.illustration else (None, None)
    oracle, alias = donnees.get_shared_index()
    res = hs.homogenise(
        a,
        in_path.read_text(encoding="utf-8"),
        in_path.stem,
        oracle,
        alias,
        rg,
        motif,
        donnees.scryfall_fuzzy_name,
        dire=dire,
    )
    dest = Path(a.sortie) if a.sortie else donnees.decklist_dir()
    dest.mkdir(parents=True, exist_ok=True)
    rep_dir = donnees.reports_dir()
    path = dest / (a.nom or in_path.name)
    deck = path.stem  # nom du deck : le commandant y est noté, jamais sous « X.homogene »
    copie = path.resolve() == in_path.resolve() and not a.ecraser
    if copie:  # ne jamais écraser l'entrée ; la copie va dans rapports/ : dans decklist/,
        path = rep_dir / f"{deck}.homogene{path.suffix}"  # deck_files la prendrait pour un deck
    rapports = [] if a.sans_rapports else _rapports_homogeneisation(rep_dir, in_path.stem, res)
    if res["commandants"]:  # config/commandants.json, éditable aussi depuis la page d'aperçu
        config.set_commander(deck, res["commandants"])
    text = "\n".join(res["lignes"]) + "\n"
    donnees.ecrire_texte(path, text)  # decklist/ : jamais laissée vide ou coupée
    for niveau, texte in hs.bilan_final(res, rg):
        dire(niveau, texte)
    for libelle, p in rapports:
        dire("info", f"{libelle} : {lien(p)}")
    dire("info", f"Decklist à jour   : {lien(path)}")
    if not a.no_clipboard:
        _copier_decklist(text, len(res["lignes"]), path, dire)
    if a.no_vault:
        return
    if copie:  # le deck d'entrée est inchangé ; la copie n'a pas de note dans le vault
        dire(
            "info", "\nVault Obsidian inchangé : la liste d'entrée n'a pas été modifiée (--ecraser pour la remplacer)."
        )
        return
    dire("info", "\nMise à jour du vault Obsidian ...")
    try:
        vault.main([str(path), "--cartes", "--rulings"])
    except SystemExit as e:
        if e.code not in (None, 0):  # comme avant : decklist/ est écrite, le vault seul a échoué
            dire("warn", f"Vault Obsidian : échec ({e.code}).")


def chaine(argv: list[str]) -> int:
    """Chaîne complète sur un deck."""
    a, rest = chaine_parser().parse_known_args(argv)
    deck = Path(a.deck).resolve()
    if not deck.exists():
        sys.exit(f"Fichier introuvable : {deck}")
    if not a.commander:  # avant manabase_args : la manabase et l'homogénéisation le reçoivent
        oracle, alias = donnees.get_shared_index()
        a.commander = commander_from_list(deck, avec_faces_avant(oracle), alias)
    fwd = manabase_args(a, rest)
    manabase(["--chaine", str(deck), *fwd])
    prop = donnees.reports_dir() / f"{deck.stem}.manabase_proposee.txt"
    oracle, alias = donnees.get_shared_index()
    cards = avec_faces_avant(oracle)
    cmds = commanders(cards, alias, a.commander)
    if not a.sans_equilibrage:
        vm.ecrire("\nÉquilibrage du deck ...\n")
        target = a.taille or deck_size(prop, cmds, cards, alias)
        new = equilibrer(prop, deck.stem, cmds, cards, alias, a, target, interactive=a.interactif)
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
                vm.ecrire(
                    f"\nCourbe changée ou deck trop long ({' ; '.join(why)}) : relance de la manabase sur "
                    f"{(new or prop).name} ...\n"
                )
                manabase(["--chaine", str(new or prop), *fwd, "--nom", deck.name])
            elif new is not None:  # why vide : pas de liste trop longue, donc une liste équilibrée
                vm.ecrire(
                    f"\nCourbe presque inchangée (MV moyenne {avant['avg_mv']:.2f} → {apres['avg_mv']:.2f}, "
                    f"{apres['terrains']} terrains conseillés) : manabase gardée.\n"
                )
                prop.write_text(new.read_text(encoding="utf-8"), encoding="utf-8")
    if a.no_homogeneise:
        vm.ecrire("Les cartes ajoutées n'ont pas de set : lance l'homogénéisation pour harmoniser les impressions.")
        return 0
    impressions(prop, deck.name, cmds, no_clipboard=a.no_clipboard, no_vault=a.no_vault)
    return 0


def impressions(
    source: Chemin, nom: str, cmds: Sequence[Carte], *, no_clipboard: bool, no_vault: bool, ecraser: bool = False
) -> None:
    """Dernière étape de la chaîne (et de la relance) : impressions de source vers decklist/<nom>, puis le vault sauf
    no_vault. ecraser : source est decklist/<nom> elle-même (relance --impressions), réécrite sur place."""
    vm.ecrire(f"\nHomogénéisation des impressions ({Path(source).name}) ...\n")
    homogeneisation(
        [str(source), "--nom", nom]
        + (["--ecraser"] if ecraser else [])
        + commander_option(cmds)
        + (["--no-clipboard"] if no_clipboard else [])
        + (["--no-vault"] if no_vault else [])
    )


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
# entrées du lanceur qui portent les options d'un deck : nom d'entrée (historique récent) ou script (avant)
_DECK_ENTRIES = ("chaine", "manabase", "chaine.py", "manabase.py")


def load_history() -> list[dict[str, Any]]:
    """Lancements historisés (vault/.historique.jsonl) : donnees.lire_historique (absent : vide ; ligne illisible :
    arrêt, sinon la relance reprendrait sans bruit des options plus anciennes pour ce deck)."""
    return donnees.lire_historique(HISTORY_FILE)


def last_manabase(hist: Sequence[dict[str, Any]], deck: Path) -> list[str] | None:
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


def merge_options(hist: list[str], extra: list[str]) -> list[str]:
    """Options de l'historique complétées par --opts de la relance : chaque option est prise avec ses valeurs (mots
    suivants sans --), et une option donnée dans --opts remplace celle de l'historique (sinon « --taille 100 » et
    « --taille 99 » donnaient « --taille 100 99 »)."""

    def groups(words: list[str]) -> list[list[str]]:
        out: list[list[str]] = []
        for w in words:
            if w.startswith("--") or not out:
                out.append([w])
            else:
                out[-1].append(w)
        return out

    extra_g = groups(extra)
    given = {g[0].split("=", 1)[0] for g in extra_g}
    return [w for g in groups(hist) if g[0].split("=", 1)[0] not in given for w in g] + [w for g in extra_g for w in g]


def log(cmd: Iterable[object]) -> None:
    """Historise un lancement dans vault/.historique.jsonl (lu par le vault et par la relance)."""
    import datetime as dt

    try:
        HISTORY_FILE.parent.mkdir(exist_ok=True)
        with HISTORY_FILE.open("a", encoding="utf-8") as f:
            f.write(
                json.dumps(
                    {"date": dt.datetime.now().isoformat(timespec="seconds"), "cmd": [str(a) for a in cmd]},
                    ensure_ascii=False,
                )
                + "\n"
            )
    except OSError as e:  # le lancement continue ; seule la relance perdra ces options
        vm.erreur(
            f"Attention : lancement non historisé dans {HISTORY_FILE} ({e}) ; la relance ne retrouvera pas ces options."
        )
