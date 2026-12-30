"""Contrôleurs des écrans à cocher en terminal : modèle (LandSession, EquilibrageSession) <-> vue (vues/terminal.py).
Les vues sont appelées par le module (vterm.choose) : les tests les remplacent là."""

import equilibrage as eq
import manabase as mb
import vues.messages as vm
import vues.terminal as vterm


def _deck_title(stem: str) -> str:
    """Nom du deck en tête des écrans : la relance de tous les decks les enchaîne, il faut savoir lequel est affiché."""
    return stem.replace("_", " ")


def terrains(s: mb.LandSession, pt_input: vterm.Entree | None = None, pt_output: vterm.Sortie | None = None) -> None:
    """Écran des terrains (--interactif) jusqu'à s.done ; résultat dans s.res (proposal = liste choisie).
    s est créée par l'appelant (controleurs/deck.py)."""
    while not s.done:
        sc = s.screen()
        s.submit(
            vterm.choose(
                {},
                sc["adds"],
                sc["cuts"],
                sc["total"],
                sc["target"],
                s.ban,
                pt_input=pt_input,
                pt_output=pt_output,
                msg=sc["msg"],
                title=f"Terrains · {_deck_title(s.stem)}",
                state=sc["state"],
                on_retire=s.retire,
                preselect=sc["preselect"],
                on_exclude=s.exclude,
                option=sc["option"],
                imposed=sc["imposed"],
                basics=sc["basics"],
                on_floor=s.floor,
                locked=sc["locked"],
                on_unlock=s.unlock,
                extras=sc["extras"],
                curve=sc["curve"],
                lands=sc["lands"],
            )
        )


def categories(s: eq.EquilibrageSession) -> None:
    """Écran des catégories (--interactif), avant le rapport et les suggestions : le choix refait le bilan et va
    dans la fiche du deck (s.set_categories)."""
    sans = vterm.choose_categories(s.categories(), deck=_deck_title(s.stem))
    if sans is not None:
        msg = s.set_categories(sans)
        if msg:
            vm.ecrire(msg)


def equilibrage(s: eq.EquilibrageSession) -> None:
    """Les deux écrans d'équilibrage (--interactif) jusqu'à s.done ; liste choisie : s.result().
    s est créée par l'appelant (controleurs/deck.py, equilibrer)."""
    while not s.done:
        sc = s.screen()
        if sc["ecran"] == "suggestions":
            s.submit(
                vterm.choose(
                    sc["b"],
                    sc["adds"],
                    sc["cuts"],
                    sc["total"],
                    sc["target"],
                    s.ban,
                    on_core=s.protect,
                    on_exclude=s.exclude,
                    msg=sc["msg"],
                    curve=s.curve(),
                    title=f"Équilibrage · {_deck_title(s.stem)}",
                )
            )
        else:
            s.submit_deck(
                vterm.choose_deck(
                    sc["rows"],
                    sc["core"],
                    lambda nom, on: s.set_core(nom, on=on),
                    curve=s.curve(),
                    count=(sc["total"], sc["target"]),
                    deck=_deck_title(s.stem),
                )
            )
