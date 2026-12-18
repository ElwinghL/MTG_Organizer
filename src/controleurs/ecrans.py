"""Contrôleurs des écrans à cocher en terminal : modèle (LandSession, EquilibrageSession) <-> vue (vues/terminal.py).
Les vues sont appelées par le module (vterm.choose) : les tests les remplacent là."""
from pathlib import Path

import equilibrage as eq
from scryfall_bulk import lien
import vues.terminal as vterm


def terrains(s, pt_input=None, pt_output=None):
    """Écran des terrains (--interactif) jusqu'à s.done ; résultat dans s.res (prop_path = liste choisie).
    s est créée par l'appelant : lancé en script, manabase est __main__ (CREATURE_TYPES rempli par son main) et
    l'importer ici en donnerait une seconde copie vide."""
    while not s.done:
        sc = s.screen()
        s.submit(vterm.choose({}, sc["adds"], sc["cuts"], sc["total"], sc["target"], s.ban,
                              pt_input=pt_input, pt_output=pt_output, msg=sc["msg"], title="Terrains",
                              state=sc["state"], on_retire=s.retire, preselect=sc["preselect"],
                              on_exclude=s.exclude, option=sc["option"], imposed=sc["imposed"],
                              basics=sc["basics"], on_floor=s.floor, locked=sc["locked"],
                              on_unlock=s.unlock, extras=sc["extras"], curve=sc["curve"],
                              lands=sc["lands"]))


def equilibrage(prop_path, stem, cmd, oracle, alias, opts, target, interactive, rep_dir):
    """Étape d'équilibrage : rapport, puis, si interactive, les deux écrans (logique : EquilibrageSession).
    Renvoie la liste modifiée (rep_dir/<deck>.equilibrage_propose.txt) s'il y a eu des changements, sinon None.
    Ne relance rien : la relance de la manabase est l'affaire de l'appelant (chaîne)."""
    s = eq.EquilibrageSession(prop_path, stem, cmd, oracle, alias, opts, target, rep_dir)
    report = Path(rep_dir) / f"{stem}.equilibrage.txt"
    eq.write_report(report, s.report(), cmd, opts)
    print(f"Rapport d'équilibrage : {lien(report)}")
    if not interactive:
        return None
    while not s.done:
        sc = s.screen()
        if sc["ecran"] == "suggestions":
            s.submit(vterm.choose(sc["b"], sc["adds"], sc["cuts"], sc["total"], sc["target"], s.ban,
                                  on_core=s.protect, on_exclude=s.exclude, msg=sc["msg"], curve=s.curve()))
        else:
            s.submit_deck(vterm.choose_deck(sc["rows"], sc["core"], s.set_core, curve=s.curve()))
    if s.result() is None:
        return None
    print(f"Équilibrage : liste modifiée ({s.total} cartes pour {target}) -> {lien(s.new)}")
    return s.new
