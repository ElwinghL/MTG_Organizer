"""Relance de tous les decks de decklist/ (entrée relance) : la chaîne de chaque deck, en parallèle sans écrans.

Les modèles gardent un état de module (identité couleur de la manabase, réglages des impressions) : chaque deck
tourne dans son propre processus (lanceur.py chaine). Ces processus n'écrivent que les fichiers de leur deck
(rapports/) ; ce qui est commun à plusieurs decks (config/commandants.json, notes de cartes du vault) est écrit
ensuite par ce processus, un deck après l'autre.
"""

import argparse
import os
import shlex
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import fiche
import vues.messages as vm
from controleurs import config, deck, donnees, vault
from controleurs.memoire import GO, memoire_disponible

DOC = """Relance la chaîne complète (manabase -> équilibrage -> impressions -> vault Obsidian) sur TOUS les
decks de decklist/.

Pour chaque deck, reprend les options de sa fiche (config/decks.json : commandant, buts, --gate, --sans-basiques...,
réglés dans l'atelier). Un deck sans fiche reprend celles de son dernier lancement (vault/.historique.jsonl), sinon
aucune (le commandant est alors déduit par la manabase) ; signalé dans la liste. Sans config/decks.json : arrêt.

Par défaut, sans écrans et plusieurs decks à la fois (autant que les processeurs et la mémoire libre le
permettent, moins 1 Go laissé au reste du PC) : la manabase applique ses changements, l'équilibrage écrit son
rapport sans rien changer. La sortie de chaque deck va dans rapports/<deck>.relance.log. Les impressions et le
vault suivent, un deck après l'autre.

  --seulement / --sauf   filtre sur le nom du deck (sans .txt, sous-chaîne, insensible à la casse)
  --dry                  affiche les commandes sans rien lancer
  --opts "..."           options ajoutées à TOUS les decks (ex. "--sans-degats")
  --stop                 s'arrête au premier échec (défaut : continue et récapitule)
  --sans-equilibrage     saute l'équilibrage
  --interactif           un deck après l'autre, avec les écrans : terrains puis retraits / ajouts à cocher
  --impressions          impressions seules : chaque liste de decklist/ réharmonisée sur place, puis le vault
Le presse-papier n'est jamais touché ; l'historique est complété à chaque relance.
"""
# (deck, mention affichée, options de la chaîne) : planifier ; {deck : (statut, durée en s)} : résultats
type Plan = list[tuple[Path, str, list[str]]]
type Resultats = dict[Path, tuple[str, float]]

LANCEUR = Path(__file__).resolve().parents[2] / "lanceur.py"


def parser() -> argparse.ArgumentParser:
    """Options de l'entrée « relance » (leur aide est aussi celle du menu du lanceur)."""
    ap = argparse.ArgumentParser(
        prog="lanceur.py relance", description=DOC, formatter_class=argparse.RawDescriptionHelpFormatter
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
    ap.add_argument("--sans-equilibrage", action="store_true", help="Saute l'équilibrage")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--interactif", action="store_true", help="Un deck après l'autre, avec les écrans à cocher")
    mode.add_argument(
        "--impressions", action="store_true", help="Impressions seules (decklist/ réharmonisée sur place), puis vault"
    )
    return ap


def deck_command(path: Path, full: list[str], *, interactif: bool, sans_equilibrage: bool) -> list[str]:
    """Options de la chaîne pour un deck : écrans seulement si interactif."""
    return [
        str(path),
        *full,
        "--no-clipboard",
        *(["--sans-equilibrage"] if sans_equilibrage else []),
        *(["--interactif"] if interactif else []),
    ]


def degre(n: int, cpus: int, memoire: int | None) -> int:
    """Decks lancés à la fois : un par processeur, 1 Go par chaîne (pic mesuré : 0,9 Go, optimiseur compris) en
    laissant 1 Go au reste du PC ; un seul si la mémoire est inconnue."""
    if memoire is None:
        return 1
    return max(1, min(n, cpus, (memoire - GO) // GO))


def planifier(a: argparse.Namespace) -> Plan:
    """[(deck, mention, options)] des decks de decklist/ retenus par --seulement / --sauf ; arrêt sans
    config/decks.json (tous les decks repartiraient sans option et decklist/ et le vault seraient réécrits ainsi)."""
    decks = sorted(p for p in (deck.ROOT / "decklist").glob("*.txt") if p.is_file())
    if a.seulement:
        decks = [d for d in decks if any(s.lower() in d.stem.lower() for s in a.seulement)]
    if a.sauf:
        decks = [d for d in decks if not any(s.lower() in d.stem.lower() for s in a.sauf)]
    if not decks:
        return []
    if not config.DECKS_FILE.exists():
        sys.exit(f"{config.DECKS_FILE} absent : ouvre l'atelier (lanceur.py) ou lance « lanceur.py fiches » d'abord.")
    fiches = config.load_decks()
    hist = deck.load_history()
    extra = shlex.split(a.opts)
    plan: Plan = []
    for d in decks:
        opts: list[str] | None
        if d.stem in fiches:
            opts, tag = fiche.options(fiches[d.stem]), ""
        else:  # deck arrivé après la migration : son dernier lancement vaut mieux que rien
            opts = deck.last_manabase(hist, d)
            tag = (
                "   [sans fiche : options de l'historique]"
                if opts is not None
                else "   [ni fiche ni historique : options par défaut]"
            )
        plan.append((d, tag, deck.merge_options(opts or [], extra)))
    return plan


def lancer_deck(cmd: list[str], journal: Path) -> int:
    """Chaîne d'un deck dans son propre processus, sortie dans journal ; rend le code de sortie."""
    with journal.open("w", encoding="utf-8") as out:
        proc = subprocess.Popen(
            [sys.executable, str(LANCEUR), "chaine", *cmd], stdin=subprocess.DEVNULL, stdout=out, stderr=out
        )
        _EN_COURS.add(proc)
        try:
            return proc.wait()
        finally:
            _EN_COURS.discard(proc)


_EN_COURS: set[subprocess.Popen[Any]] = set()  # processus des decks en cours : Ctrl+C les arrête tous


def en_parallele(plan: Plan, a: argparse.Namespace) -> tuple[Resultats, bool]:
    """Chaîne sans écrans ni impressions de chaque deck, plusieurs à la fois ; rend {deck: statut}."""
    n = degre(len(plan), os.cpu_count() or 1, memoire_disponible())
    vm.ecrire(f"\n{n} deck(s) à la fois (sortie de chacun : rapports/<deck>.relance.log).\n")
    donnees.get_shared_index()  # index construit ici une fois, jamais par plusieurs chaînes à la fois
    rapports = donnees.reports_dir()
    arret = threading.Event()
    res: Resultats = {}

    def un(d: Path, full: list[str]) -> None:
        if arret.is_set():
            return
        cmd = [*deck_command(d, full, interactif=False, sans_equilibrage=a.sans_equilibrage), "--no-homogeneise"]
        t = time.time()
        code = lancer_deck(cmd, rapports / f"{d.stem}.relance.log")
        st = "ok" if code == 0 else f"ÉCHEC ({code})"
        res[d] = (st, time.time() - t)
        vm.ecrire(f"  {'✔' if st == 'ok' else '✘'} {d.stem:<40} {st:<16} {time.time() - t:5.0f} s")
        if st != "ok" and a.stop:
            arret.set()

    with ThreadPoolExecutor(n) as ex:
        futs = [ex.submit(un, d, full) for d, _tag, full in plan]
        try:
            for f in futs:
                f.result()
        except KeyboardInterrupt:
            arret.set()
            for p in list(_EN_COURS):
                p.terminate()
            vm.ecrire("\nInterrompu.")
            ex.shutdown(cancel_futures=True)
            return res, True
    return res, False


def relance(argv: list[str]) -> int:
    """Entrée relance : relance la chaîne (ou les impressions) sur les decks planifiés ; 1 s'il n'y en a aucun."""
    args: list[str] = []
    i = 0
    while i < len(argv):  # --opts "--x" : valeur commençant par -- acceptée
        if argv[i] == "--opts" and i + 1 < len(argv):
            args.append("--opts=" + argv[i + 1])
            i += 2
        else:
            args.append(argv[i])
            i += 1
    a = parser().parse_args(args)
    plan = planifier(a)
    if not plan:
        vm.ecrire("Aucun deck à traiter dans decklist/.")
        return 1
    quoi = "impressions" if a.impressions else "chaîne complète"
    vm.ecrire(f"{len(plan)} deck(s) à relancer ({quoi}) :\n")
    for d, tag, full in plan:
        vm.ecrire(f"  • {d.stem:<40} {' '.join(shlex.quote(x) for x in full)}{tag}")
    if a.dry:
        return 0

    t0 = time.time()
    for d, _tag, full in plan:
        if not a.impressions:
            cmd = deck_command(d, full, interactif=a.interactif, sans_equilibrage=a.sans_equilibrage)
            deck.log(["chaine"] + [x for x in cmd if x != "--no-clipboard"])
    if a.interactif:
        res, interrompu = un_par_un(plan, a)
    elif a.impressions:
        res, interrompu = {d: ("ok", 0.0) for d, _t, _f in plan}, False
    else:
        res, interrompu = en_parallele(plan, a)
    vault_st = "ok"  # --interactif : chaque chaîne met elle-même le vault à jour
    if not a.interactif and not interrompu:
        res, vault_st = finir(plan, res, a)

    vm.ecrire(f"\n{'=' * 78}\nRécapitulatif ({time.time() - t0:.0f} s)\n{'=' * 78}")
    for d, (st, dt) in ((d, res[d]) for d, _t, _f in plan if d in res):
        vm.ecrire(f"  {'✔' if st == 'ok' else '✘'} {d.stem:<40} {st:<16} {dt:5.0f} s")
    if vault_st != "ok":  # decklist/ est à jour, seul le vault a échoué : la relance n'a pas tout fait
        vm.ecrire(f"  ✘ {'(vault Obsidian)':<40} {vault_st}")
    nok = sum(1 for st, _ in res.values() if st == "ok")
    vm.ecrire(f"\n{nok}/{len(plan)} deck(s) traité(s) avec succès.")
    return 0 if nok == len(plan) and vault_st == "ok" else 1


def finir(plan: Plan, res: Resultats, a: argparse.Namespace) -> tuple[Resultats, str]:
    """Impressions de chaque deck réussi, l'un après l'autre (config/commandants.json est commun), puis le vault de
    tous ces decks en une fois (notes de cartes communes). Rend (res, statut du vault : « ok » s'il n'avait rien à
    faire)."""
    rapports = donnees.reports_dir()
    faits: list[Path] = []
    vault_st = "ok"
    for d, _tag, full in plan:
        if res.get(d, ("",))[0] != "ok":
            continue
        source = d if a.impressions else rapports / f"{d.stem}.manabase_proposee.txt"
        t = time.time()
        try:
            deck.impressions(
                source,
                d.name,
                deck.commandants_de_la_chaine(d, full),
                no_clipboard=True,
                no_vault=True,
                ecraser=a.impressions,
            )
            faits.append(d)
        except SystemExit as e:
            if e.code not in (None, 0):
                res[d] = (f"ÉCHEC ({e.code})", res[d][1] + time.time() - t)
        except Exception as e:  # bug : trace affichée, le deck suivant est traité quand même
            res[d] = (deck.unexpected_error(d.stem, e), res[d][1] + time.time() - t)
    if faits:
        vm.ecrire("\nMise à jour du vault Obsidian ...")
        try:
            vault.main([*(str(d) for d in faits), "--cartes", "--rulings"])
        except SystemExit as e:
            if e.code not in (None, 0):  # decklist/ est écrite, le vault seul a échoué
                vault_st = f"ÉCHEC ({e.code})"
                vm.erreur(f"Vault Obsidian : échec ({e.code}).")
    return res, vault_st


def un_par_un(plan: Plan, a: argparse.Namespace) -> tuple[Resultats, bool]:
    """Relance avec écrans : chaque deck dans ce processus, l'un après l'autre (vault compris)."""
    res: Resultats = {}
    for n, (d, _tag, full) in enumerate(plan, 1):
        argv_deck = deck_command(d, full, interactif=True, sans_equilibrage=a.sans_equilibrage)
        vm.ecrire(
            f"\n{'=' * 78}\n[{n}/{len(plan)}] {d.stem}\n$ lanceur.py chaine {d.name} "
            f"{' '.join(shlex.quote(x) for x in full)}\n{'=' * 78}"
        )
        t = time.time()
        try:
            deck.chaine(argv_deck)
            st = "ok"
        except SystemExit as e:  # un deck en échec n'arrête pas les suivants (sauf --stop)
            st = "ok" if e.code in (None, 0) else f"ÉCHEC ({e.code})"
        except KeyboardInterrupt:
            vm.ecrire("\nInterrompu.")
            res[d] = ("interrompu", time.time() - t)
            return res, True
        except Exception as e:  # bug : trace affichée, le deck suivant est traité quand même
            st = deck.unexpected_error(d.stem, e)
        res[d] = (st, time.time() - t)
        if st != "ok" and a.stop:
            break
    return res, False
