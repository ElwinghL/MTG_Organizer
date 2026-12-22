"""Vue terminal (prompt_toolkit) de l'atelier : accueil (decks, Outils) et fiche de deck. Affichage et touches
seulement : la logique est dans atelier.AccueilSession et atelier.FicheSession."""
import re

import atelier as at
from vues.terminal import curve_lines

STYLE = {"label": "bold ansicyan", "sel": "reverse bold", "h1": "bold ansimagenta", "h2": "bold ansicyan",
         "opt": "ansigreen", "desc": "ansibrightblack", "warn": "ansired", "foot": "reverse", "input": "",
         "frame.border": "ansibrightblack"}


def accueil(session, infos, pt_input=None, pt_output=None):
    """Liste des decks et résumé du deck choisi ; infos(nom) -> lignes du résumé. Rend session.choix(), ou None
    (Échap : quitter)."""
    from prompt_toolkit import Application
    from prompt_toolkit.formatted_text import FormattedText
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.layout import Dimension, HSplit, Layout, VSplit, Window
    from prompt_toolkit.layout.controls import FormattedTextControl
    from prompt_toolkit.styles import Style
    from prompt_toolkit.widgets import Frame

    res = {"choix": None}

    def liste():
        out = []
        for k, d in enumerate(session.decks):
            ligne = f" {d['nom']}{' *' if d['en_cours'] else ''}\n"
            out.append(("class:sel" if k == session.i else "", ligne))
        out.append(("class:desc", " " + "─" * 30 + "\n"))
        out.append(("class:sel" if session.i == len(session.decks) else "class:label", " Outils ▸\n"))
        return FormattedText(out)

    def droite():
        kind, nom = session.choix()
        if kind == "outils":
            return FormattedText([("class:h1", " Outils\n"),
                                  ("", " Données Scryfall, sets, cartes personnalisées, vault, relance de tous les "
                                       "decks...\n")])
        return FormattedText([("class:h1", f" {nom}\n")] + [("", f" {ligne}\n") for ligne in infos(nom)])

    kb = KeyBindings()

    @kb.add("up")
    def _(e):
        session.bouger(-1)

    @kb.add("down")
    def _(e):
        session.bouger(1)

    @kb.add("enter")
    def _(e):
        res["choix"] = session.choix()
        e.app.exit()

    @kb.add("o")
    def _(e):
        session.i = len(session.decks)
        res["choix"] = session.choix()
        e.app.exit()

    @kb.add("escape", eager=True)
    @kb.add("c-c")
    @kb.add("c-q")
    def _(e):
        e.app.exit()

    corps = VSplit([Frame(Window(FormattedTextControl(liste, focusable=True, show_cursor=False)), title="Decks",
                          width=Dimension(weight=4)),
                    Frame(Window(FormattedTextControl(droite), wrap_lines=True), width=Dimension(weight=5))])
    pied = Window(FormattedTextControl(FormattedText([
        ("class:foot", " ↑↓ choisir · Entrée ouvrir · o outils · Échap quitter · * en cours (pas encore dans "
                       "decklist/) ")])), height=1)
    Application(layout=Layout(HSplit([corps, pied])), key_bindings=kb, style=Style.from_dict(STYLE),
                full_screen=True, input=pt_input, output=pt_output).run()
    return res["choix"]


def fiche(session, mvs, aides, pt_input=None, pt_output=None):
    """Fiche du deck : commandant, buts, options, courbe ; touches des actions (atelier.ACTIONS). Rend la touche
    choisie, ou None (Échap : retour à l'accueil). aides : {"commandants": {nom: carte}, "types", "mots",
    "options": [(option, argument, description, répétable)], "valeurs": {option: [valeurs]}}."""
    from prompt_toolkit import Application
    from prompt_toolkit.application import get_app
    from prompt_toolkit.completion import Completer, Completion
    from prompt_toolkit.filters import Condition, has_completions, has_focus
    from prompt_toolkit.formatted_text import FormattedText
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.layout import Float, FloatContainer, HSplit, Layout, VSplit, Window
    from prompt_toolkit.layout.controls import FormattedTextControl
    from prompt_toolkit.layout.menus import CompletionsMenu
    from prompt_toolkit.styles import Style
    from prompt_toolkit.widgets import TextArea

    res = {"action": None}
    sel = {"but": 0}

    class Commandants(Completer):
        def get_completions(self, document, complete_event):
            texte = document.text_before_cursor
            for inseré, vu in at.commander_completions(texte.strip("\"'"), aides["commandants"]):
                yield Completion(inseré, start_position=-len(texte), display=vu)

    class Buts(Completer):
        def get_completions(self, document, complete_event):
            texte = document.text_before_cursor
            for inseré, vu in at.completions_but(texte, aides["types"], aides["mots"]):
                yield Completion(inseré, start_position=-len(texte), display=vu)

    class Options(Completer):
        def get_completions(self, document, complete_event):
            avant = document.text_before_cursor
            vals = at.option_values(avant, aides["valeurs"])
            if vals:
                brut, hits = vals
                for v in hits:
                    yield Completion(f'"{v}"' if " " in v else v, start_position=-len(brut), display=v)
                return
            mot = re.search(r"(\S*)$", avant).group(1)
            if mot and not mot.startswith("-"):
                return
            vus = set(avant.split())
            for opt, arg, desc, rep in aides["options"]:
                if opt.startswith(mot) and (rep or opt not in vus):
                    yield Completion(opt, start_position=-len(mot), display_meta=(arg + "  " if arg else "") + desc)

    def champ(texte, completer):
        # wrap_lines=False : sinon le menu de complétion perd la position du curseur (voir le formulaire d'outil)
        return TextArea(text=texte, height=1, multiline=False, wrap_lines=False, completer=completer,
                        complete_while_typing=True, prompt="  ", style="class:input")

    cmd_box = champ(" ; ".join(session.fiche["commandant"]), Commandants())
    but_box = champ("", Buts())
    opt_box = champ(" ".join(session.fiche["options"]), Options())

    def buts_texte():
        bs = session.fiche["buts"]
        if not bs:
            return FormattedText([("class:desc", "   (aucun but)\n")])
        sel["but"] = min(sel["but"], len(bs) - 1)
        actif = get_app().layout.has_focus(buts_win)
        return FormattedText([("class:sel" if actif and k == sel["but"] else "", f"   {at.but_texte(b)}\n")
                              for k, b in enumerate(bs)])

    def actions_texte():
        out = [("class:h2", " Actions\n")]
        for t, (_e, lab) in at.ACTIONS.items():
            out += [("class:opt", f"   {t} "), ("", f"{lab}\n")]
        if session.message:
            out.append(("class:warn" if session.message != "enregistré" else "class:desc", f"\n {session.message}\n"))
        return FormattedText(out)

    buts_win = Window(FormattedTextControl(buts_texte, focusable=True, show_cursor=False),
                      height=lambda: max(1, len(session.fiche["buts"])))
    actions_win = Window(FormattedTextControl(actions_texte, focusable=True, show_cursor=False))

    def label(texte):
        return Window(FormattedTextControl(FormattedText([("class:label", texte)])), height=1)

    corps = HSplit([
        label(f" {session.nom}"),
        VSplit([Window(FormattedTextControl(" Commandant "), width=14), cmd_box]),
        label(" Buts (Suppr : retirer le but choisi)"),
        buts_win,
        VSplit([Window(FormattedTextControl(" Nouveau but "), width=14), but_box]),
        VSplit([Window(FormattedTextControl(" Options "), width=14), opt_box]),
        Window(height=1, char="─", style="class:desc"),
        Window(FormattedTextControl(lambda: FormattedText(curve_lines(mvs, mvs))), dont_extend_height=True),
        Window(height=1, char="─", style="class:desc"),
        actions_win,
    ])
    pied = Window(FormattedTextControl(FormattedText([
        ("class:foot", " Tab complétion (hors champ : suivant) · ↑↓ champs · Entrée enregistrer le champ · "
                       "lettre : action (zone Actions) · Échap accueil ")])), height=1)
    ordre = [actions_win, cmd_box.window, buts_win, but_box.window, opt_box.window]

    kb = KeyBindings()

    def suivant(e, pas):
        cur = e.app.layout.current_window
        i = ordre.index(cur) if cur in ordre else 0
        e.app.layout.focus(ordre[(i + pas) % len(ordre)])

    def complétion_ouverte(box):
        b = box.buffer
        if b.complete_state and b.complete_state.current_completion:
            b.complete_state = None             # valide la complétion choisie
            return True
        return False

    champs = (cmd_box, but_box, opt_box)
    dans_un_champ = Condition(lambda: any(get_app().layout.has_focus(b) for b in champs))

    @kb.add("tab", filter=dans_un_champ)
    def _(e):
        b = e.app.current_buffer
        if b.complete_state:
            b.complete_next()
        else:
            b.start_completion(select_first=True)

    @kb.add("tab", filter=~dans_un_champ)
    def _(e):
        suivant(e, 1)

    @kb.add("s-tab")
    def _(e):
        suivant(e, -1)

    # flèches : passent d'un champ à l'autre, sauf quand la liste de complétion est ouverte (elle s'y parcourt)
    @kb.add("up", filter=dans_un_champ & ~has_completions)
    def _(e):
        suivant(e, -1)

    @kb.add("down", filter=dans_un_champ & ~has_completions)
    def _(e):
        suivant(e, 1)

    @kb.add("enter", filter=has_focus(cmd_box))
    def _(e):
        if not complétion_ouverte(cmd_box):
            session.commandant(cmd_box.text)
            cmd_box.text = " ; ".join(session.fiche["commandant"])

    @kb.add("enter", filter=has_focus(but_box))
    def _(e):
        if not complétion_ouverte(but_box) and session.ajouter_but(but_box.text):
            but_box.text = ""

    @kb.add("enter", filter=has_focus(opt_box))
    def _(e):
        if not complétion_ouverte(opt_box):
            session.options(opt_box.text)

    @kb.add("up", filter=has_focus(buts_win))
    def _(e):
        sel["but"] = max(sel["but"] - 1, 0)

    @kb.add("down", filter=has_focus(buts_win))
    def _(e):
        sel["but"] = min(sel["but"] + 1, max(len(session.fiche["buts"]) - 1, 0))

    @kb.add("delete", filter=has_focus(buts_win))
    def _(e):
        session.retirer_but(sel["but"])

    for touche in at.ACTIONS:
        @kb.add(touche, filter=has_focus(actions_win))
        def _(e, touche=touche):
            res["action"] = touche
            e.app.exit()

    @kb.add("escape", eager=True)
    @kb.add("c-c")
    @kb.add("c-q")
    def _(e):
        e.app.exit()

    racine = FloatContainer(content=HSplit([corps, pied]),
                            floats=[Float(xcursor=True, ycursor=True,
                                          content=CompletionsMenu(max_height=10, scroll_offset=1))])
    Application(layout=Layout(racine, focused_element=actions_win), key_bindings=kb,
                style=Style.from_dict(STYLE), full_screen=True, input=pt_input, output=pt_output).run()
    return res["action"]
