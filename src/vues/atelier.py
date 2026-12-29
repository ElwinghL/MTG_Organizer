"""Vue terminal (prompt_toolkit) de l'atelier : accueil (decks, Outils) et fiche de deck. Affichage et touches
seulement : la logique est dans atelier.AccueilSession et atelier.FicheSession."""

import atelier as at
from vues.terminal import curve_lines

STYLE = {
    "label": "bold ansicyan",
    "sel": "reverse bold",
    "h1": "bold ansimagenta",
    "h2": "bold ansicyan",
    "opt": "ansigreen",
    "desc": "ansibrightblack",
    "warn": "ansired",
    "foot": "reverse",
    "input": "",
    "frame.border": "ansibrightblack",
}


def espace(buf):
    """Espace dans un champ d'options : termine une liste ordonnée en cours (« --type "a>b> » -> « --type "a>b" »,
    atelier.fin_de_liste), sinon insère un espace. Partagé par la fiche et le formulaire d'outil du lanceur."""
    t = at.fin_de_liste(buf.document.text_before_cursor)
    if t is None:
        buf.insert_text(" ")
        return
    apres = buf.document.text_after_cursor
    buf.text = t + apres
    buf.cursor_position = len(t)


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
        n = len(session.decks)
        out.append(("class:sel" if session.i == n else "class:label", " + Nouveau deck\n"))
        out.append(("class:desc", " " + "─" * 30 + "\n"))
        out.append(("class:sel" if session.i == n + 1 else "class:label", " Outils ▸\n"))
        return FormattedText(out)

    def droite():
        kind, nom = session.choix()
        if kind == "nouveau":
            return FormattedText(
                [("class:h1", " Nouveau deck\n"), ("", " Un nom et un commandant, puis l'ajout de cartes.\n")]
            )
        if kind == "outils":
            return FormattedText(
                [
                    ("class:h1", " Outils\n"),
                    ("", " Données Scryfall, sets, cartes personnalisées, vault, relance de tous les decks...\n"),
                ]
            )
        return FormattedText([("class:h1", f" {nom}\n")] + [("", f" {ligne}\n") for ligne in infos(nom)])

    kb = KeyBindings()

    @kb.add("up")
    def _(_e):
        session.bouger(-1)

    @kb.add("down")
    def _(_e):
        session.bouger(1)

    @kb.add("enter")
    def _(e):
        res["choix"] = session.choix()
        e.app.exit()

    @kb.add("w")
    def _(e):
        res["choix"] = ("web", None)
        e.app.exit()

    for touche, quoi in (("o", "outils"), ("n", "nouveau")):

        @kb.add(touche)
        def _(e, quoi=quoi):
            session.aller(quoi)
            res["choix"] = session.choix()
            e.app.exit()

    @kb.add("escape", eager=True)
    @kb.add("c-c")
    @kb.add("c-q")
    def _(e):
        e.app.exit()

    corps = VSplit(
        [
            Frame(
                Window(FormattedTextControl(liste, focusable=True, show_cursor=False)),
                title="Decks",
                width=Dimension(weight=4),
            ),
            Frame(Window(FormattedTextControl(droite), wrap_lines=True), width=Dimension(weight=5)),
        ]
    )
    pied = Window(
        FormattedTextControl(
            FormattedText(
                [
                    (
                        "class:foot",
                        (
                            " ↑↓ choisir · Entrée ouvrir · n nouveau deck · o outils · w atelier web · Échap quitter · * en cours (pas encore dans "
                            "decklist/) "
                        ),
                    )
                ]
            )
        ),
        height=1,
    )
    Application(
        layout=Layout(HSplit([corps, pied])),
        key_bindings=kb,
        style=Style.from_dict(STYLE),
        full_screen=True,
        input=pt_input,
        output=pt_output,
    ).run()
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
        def get_completions(self, document, _complete_event):
            texte = document.text_before_cursor
            for insere, vu in at.commander_completions(texte.strip("\"'"), aides["commandants"]):
                yield Completion(insere, start_position=-len(texte), display=vu)

    class Buts(Completer):
        def get_completions(self, document, _complete_event):
            texte = document.text_before_cursor
            for insere, vu in at.completions_but(texte, aides["types"], aides["mots"]):
                yield Completion(insere, start_position=-len(texte), display=vu)

    class Options(Completer):
        def get_completions(self, document, _complete_event):
            n, hits = at.completions_options(document.text_before_cursor, aides["options"], aides["valeurs"])
            for insere, vu, desc in hits:
                yield Completion(insere, start_position=-n, display=vu, display_meta=desc)

    def champ(texte, completer):
        # wrap_lines=False : sinon le menu de complétion perd la position du curseur (voir le formulaire d'outil)
        return TextArea(
            text=texte,
            height=1,
            multiline=False,
            wrap_lines=False,
            completer=completer,
            complete_while_typing=True,
            prompt="  ",
            style="class:input",
        )

    cmd_box = champ(" ; ".join(session.fiche["commandant"]), Commandants())
    but_box = champ("", Buts())
    opt_box = champ(" ".join(session.fiche["options"]), Options())

    def buts_texte():
        bs = session.fiche["buts"]
        if not bs:
            return FormattedText([("class:desc", "   (aucun but)\n")])
        sel["but"] = min(sel["but"], len(bs) - 1)
        actif = get_app().layout.has_focus(buts_win)
        return FormattedText(
            [("class:sel" if actif and k == sel["but"] else "", f"   {at.but_texte(b)}\n") for k, b in enumerate(bs)]
        )

    def actions_texte():
        out = [("class:h2", " Actions\n"), ("class:opt", f"   {at.AJOUT[0]} "), ("", f"{at.AJOUT[1]}\n")]
        for t, (_e, lab) in at.ACTIONS.items():
            out += [("class:opt", f"   {t} "), ("", f"{lab}\n")]
            if t == "v" and session.a_valider:
                out.append(("class:desc", f"     {session.a_valider}\n"))
        if session.message:
            out.append(("class:warn" if session.message != "enregistré" else "class:desc", f"\n {session.message}\n"))
        return FormattedText(out)

    buts_win = Window(
        FormattedTextControl(buts_texte, focusable=True, show_cursor=False),
        height=lambda: max(1, len(session.fiche["buts"])),
    )
    actions_win = Window(FormattedTextControl(actions_texte, focusable=True, show_cursor=False))

    def label(texte):
        return Window(FormattedTextControl(FormattedText([("class:label", texte)])), height=1)

    corps = HSplit(
        [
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
        ]
    )
    pied = Window(
        FormattedTextControl(
            FormattedText(
                [
                    (
                        "class:foot",
                        (
                            " Tab complétion (hors champ : suivant) · ↑↓ champs · Entrée enregistrer le champ · "
                            "lettre : action (zone Actions) · Échap accueil "
                        ),
                    )
                ]
            )
        ),
        height=1,
    )
    ordre = [actions_win, cmd_box.window, buts_win, but_box.window, opt_box.window]

    kb = KeyBindings()

    def suivant(e, pas):
        cur = e.app.layout.current_window
        i = ordre.index(cur) if cur in ordre else 0
        e.app.layout.focus(ordre[(i + pas) % len(ordre)])

    def completion_ouverte(box):
        b = box.buffer
        if b.complete_state and b.complete_state.current_completion:
            b.complete_state = None  # valide la complétion choisie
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
    def _(_e):
        if not completion_ouverte(cmd_box):
            session.commandant(cmd_box.text)
            cmd_box.text = " ; ".join(session.fiche["commandant"])

    @kb.add("enter", filter=has_focus(but_box))
    def _(_e):
        if not completion_ouverte(but_box) and session.ajouter_but(but_box.text):
            but_box.text = ""

    @kb.add("enter", filter=has_focus(opt_box))
    def _(_e):
        if not completion_ouverte(opt_box):
            session.options(opt_box.text)

    @kb.add("space", filter=has_focus(opt_box))
    def _(_e):
        espace(opt_box.buffer)

    @kb.add("up", filter=has_focus(buts_win))
    def _(_e):
        sel["but"] = max(sel["but"] - 1, 0)

    @kb.add("down", filter=has_focus(buts_win))
    def _(_e):
        sel["but"] = min(sel["but"] + 1, max(len(session.fiche["buts"]) - 1, 0))

    @kb.add("delete", filter=has_focus(buts_win))
    def _(_e):
        session.retirer_but(sel["but"])

    for touche in [at.AJOUT[0], *at.ACTIONS]:

        @kb.add(touche, filter=has_focus(actions_win))
        def _(e, touche=touche):
            res["action"] = touche
            e.app.exit()

    @kb.add("escape", eager=True)
    @kb.add("c-c")
    @kb.add("c-q")
    def _(e):
        e.app.exit()

    racine = FloatContainer(
        content=HSplit([corps, pied]),
        floats=[Float(xcursor=True, ycursor=True, content=CompletionsMenu(max_height=10, scroll_offset=1))],
    )
    Application(
        layout=Layout(racine, focused_element=actions_win),
        key_bindings=kb,
        style=Style.from_dict(STYLE),
        full_screen=True,
        input=pt_input,
        output=pt_output,
    ).run()
    return res["action"]


FACULTATIF = (
    " Facultatif, pour générer le deck : la mécanique en quelques mots, les cartes essentielles « A ; B »"
    " (rien n'est écrit avant ta validation)"
)


def nouveau(aides, message="", pt_input=None, pt_output=None):
    """Formulaire du nouveau deck : (nom, commandant, mécanique, cartes essentielles) tapés, ou None (Échap) ;
    mécanique et cartes essentielles sont facultatives (remplies : deck généré). message : refus précédent."""
    from prompt_toolkit import Application
    from prompt_toolkit.completion import Completer, Completion
    from prompt_toolkit.filters import has_focus
    from prompt_toolkit.formatted_text import FormattedText
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.layout import Float, FloatContainer, HSplit, Layout, VSplit, Window
    from prompt_toolkit.layout.controls import FormattedTextControl
    from prompt_toolkit.layout.menus import CompletionsMenu
    from prompt_toolkit.styles import Style
    from prompt_toolkit.widgets import TextArea

    res = {"r": None}

    class Commandants(Completer):
        def get_completions(self, document, _complete_event):
            texte = document.text_before_cursor
            for insere, vu in at.commander_completions(texte.strip("\"'"), aides["commandants"]):
                yield Completion(insere, start_position=-len(texte), display=vu)

    nom_box = TextArea(height=1, multiline=False, wrap_lines=False, prompt="  ", style="class:input")
    cmd_box = TextArea(
        height=1,
        multiline=False,
        wrap_lines=False,
        completer=Commandants(),
        complete_while_typing=True,
        prompt="  ",
        style="class:input",
    )
    meca_box = TextArea(height=2, multiline=False, wrap_lines=True, prompt="  ", style="class:input")
    ess_box = TextArea(height=1, multiline=False, wrap_lines=False, prompt="  ", style="class:input")
    kb = KeyBindings()

    @kb.add("enter", filter=has_focus(nom_box))
    @kb.add("tab", filter=has_focus(nom_box))
    def _(e):
        e.app.layout.focus(cmd_box)

    @kb.add("enter", filter=has_focus(meca_box))
    @kb.add("tab", filter=has_focus(meca_box))
    def _(e):
        e.app.layout.focus(ess_box)

    @kb.add("tab", filter=has_focus(cmd_box))
    def _(_e):
        b = cmd_box.buffer
        if b.complete_state:
            b.complete_next()
        else:
            b.start_completion(select_first=True)

    @kb.add("s-tab")
    def _(e):
        e.app.layout.focus(nom_box)

    @kb.add("enter", filter=has_focus(cmd_box))
    def _(e):
        b = cmd_box.buffer
        if b.complete_state and b.complete_state.current_completion:
            b.complete_state = None  # valide la complétion choisie
            return
        e.app.layout.focus(meca_box)

    @kb.add("enter", filter=has_focus(ess_box))
    def _(e):
        res["r"] = (nom_box.text, cmd_box.text, meca_box.text, ess_box.text)
        e.app.exit()

    @kb.add("escape", eager=True)
    @kb.add("c-c")
    def _(e):
        e.app.exit()

    corps = HSplit(
        [
            Window(FormattedTextControl(FormattedText([("class:h1", " Nouveau deck\n")])), height=1),
            VSplit([Window(FormattedTextControl(" Nom "), width=14), nom_box]),
            VSplit([Window(FormattedTextControl(" Commandant "), width=14), cmd_box]),
            Window(FormattedTextControl(FormattedText([("class:desc", FACULTATIF)])), height=1),
            VSplit([Window(FormattedTextControl(" Mécanique "), width=14), meca_box]),
            VSplit([Window(FormattedTextControl(" Essentielles "), width=14), ess_box]),
            Window(FormattedTextControl(FormattedText([("class:warn", f" {message}" if message else "")])), height=1),
            Window(),
            Window(
                FormattedTextControl(
                    FormattedText(
                        [
                            (
                                "class:foot",
                                (
                                    " Entrée champ suivant, puis valider · Tab complétion (commandant, « A ; B » pour "
                                    "deux partenaires) · Échap accueil "
                                ),
                            )
                        ]
                    )
                ),
                height=1,
            ),
        ]
    )
    racine = FloatContainer(
        content=corps,
        floats=[Float(xcursor=True, ycursor=True, content=CompletionsMenu(max_height=10, scroll_offset=1))],
    )
    Application(
        layout=Layout(racine, focused_element=nom_box),
        key_bindings=kb,
        style=Style.from_dict(STYLE),
        full_screen=True,
        input=pt_input,
        output=pt_output,
    ).run()
    return res["r"]


def generation(fiche, cartes, pt_input=None, pt_output=None):
    """Proposition du deck généré (buts de la fiche, cartes) : True (Entrée : créer le deck), False (Échap : retour
    au formulaire, rien d'écrit). ↑↓ font défiler la liste."""
    from prompt_toolkit import Application
    from prompt_toolkit.formatted_text import FormattedText
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.layout import HSplit, Layout, Window
    from prompt_toolkit.layout.controls import FormattedTextControl
    from prompt_toolkit.styles import Style
    from prompt_toolkit.widgets import TextArea

    res = {"r": False}
    buts = ", ".join(at.but_texte(b) for b in fiche["buts"]) or "aucun (ajoute-les dans la fiche)"
    liste = TextArea(
        text="\n".join(f"{i:>3}  {c['name']}" for i, c in enumerate(cartes, 1)), read_only=True, scrollbar=True
    )
    kb = KeyBindings()

    @kb.add("enter")
    def _(e):
        res["r"] = True
        e.app.exit()

    @kb.add("escape", eager=True)
    @kb.add("c-c")
    def _(e):
        e.app.exit()

    entete = [
        ("class:h1", " Deck généré\n"),
        ("class:label", " Buts : "),
        ("", f"{buts}\n"),
        ("class:desc", f" {len(cartes)} sorts ; la chaîne pose ensuite les terrains\n"),
    ]
    pied = " Entrée créer le deck (puis ajout de cartes) · ↑↓ défiler · Échap revenir au formulaire "
    Application(
        layout=Layout(
            HSplit(
                [
                    Window(FormattedTextControl(FormattedText(entete)), height=4),
                    liste,
                    Window(FormattedTextControl(FormattedText([("class:foot", pied)])), height=1),
                ]
            ),
            focused_element=liste,
        ),
        key_bindings=kb,
        style=Style.from_dict(STYLE),
        full_screen=True,
        input=pt_input,
        output=pt_output,
    ).run()
    return res["r"]


def ajout(session, pt_input=None, pt_output=None):
    """Ajout de cartes (atelier.AjoutSession) : lettres = filtre par nom (liste de gauche), ↑↓ choisir, Tab changer
    de liste, Entrée ajouter, Suppr retirer, Échap retour à la fiche."""
    from prompt_toolkit import Application
    from prompt_toolkit.data_structures import Point
    from prompt_toolkit.formatted_text import FormattedText
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.keys import Keys
    from prompt_toolkit.layout import Dimension, HSplit, Layout, VSplit, Window
    from prompt_toolkit.layout.controls import FormattedTextControl
    from prompt_toolkit.styles import Style
    from prompt_toolkit.widgets import Frame

    def tete():
        return FormattedText(
            [
                ("class:h1", f" {session.nom} · Ajouter des cartes"),
                ("", f"   {session.compte()} / {session.taille}   "),
                ("class:label", f"filtre : {session.filtre}▏"),
            ]
        )

    def gauche():
        actif = session.cote == "gauche"
        out = []
        for k, c in enumerate(session.gauche()):
            rang = f"#{c['edhrec']}" if c.get("edhrec") else ""
            marque = "✔" if c["name"] in session.au_deck else " "
            ligne = f" {marque} {c['name'][:34]:<34} {rang:>7}  {c['type'].split(' — ')[0][:18]}\n"
            out.append(("class:sel" if actif and k == session.i["gauche"] else "", ligne))
        return FormattedText(out or [("class:desc", " (aucune carte)\n")])

    def droite():
        actif = session.cote == "droite"
        out = []
        for k, s in enumerate(session.droite):
            ligne = f" {s['name'][:30]:<30} {', '.join(s['syn'])[:60]}\n"
            out.append(("class:sel" if actif and k == session.i["droite"] else "", ligne))
        return FormattedText(out or [("class:desc", " (aucune synergie trouvée)\n")])

    def bas():
        mvs = session.mvs()
        return FormattedText(
            curve_lines(mvs, mvs)
            + [
                (
                    "class:warn" if "déjà" in session.message or "n'est pas" in session.message else "class:desc",
                    f" {session.message}\n",
                )
            ]
        )

    kb = KeyBindings()

    @kb.add("up")
    def _(_e):
        session.bouger(-1)

    @kb.add("down")
    def _(_e):
        session.bouger(1)

    @kb.add("pageup")
    def _(_e):
        session.bouger(-15)

    @kb.add("pagedown")
    def _(_e):
        session.bouger(15)

    @kb.add("tab")
    def _(_e):
        session.changer_de_liste()

    @kb.add("enter")
    def _(_e):
        session.ajouter()

    @kb.add("delete")
    def _(_e):
        session.retirer()

    @kb.add("backspace")
    def _(_e):
        session.taper(session.filtre[:-1])

    @kb.add(Keys.Any)
    def _(e):
        ch = e.data
        if ch.isprintable() and session.cote == "gauche":
            session.taper(session.filtre + ch)

    @kb.add("escape", eager=True)
    @kb.add("c-c")
    def _(e):
        e.app.exit()

    def curseur(cote):
        return lambda: Point(0, session.i[cote])

    corps = HSplit(
        [
            Window(FormattedTextControl(tete), height=1),
            VSplit(
                [
                    Frame(
                        Window(FormattedTextControl(gauche, show_cursor=False, get_cursor_position=curseur("gauche"))),
                        title="Cartes jouables (rang EDHREC)",
                        width=Dimension(weight=5),
                    ),
                    Frame(
                        Window(FormattedTextControl(droite, show_cursor=False, get_cursor_position=curseur("droite"))),
                        title="Synergie (mise à jour à chaque ajout)",
                        width=Dimension(weight=5),
                    ),
                ]
            ),
            Window(FormattedTextControl(bas), dont_extend_height=True),
            Window(
                FormattedTextControl(
                    FormattedText(
                        [
                            (
                                "class:foot",
                                (
                                    " lettres : filtre · ↑↓ choisir · Tab changer de liste · Entrée ajouter · Suppr retirer · "
                                    "Échap fiche "
                                ),
                            )
                        ]
                    )
                ),
                height=1,
            ),
        ]
    )
    Application(
        layout=Layout(corps),
        key_bindings=kb,
        style=Style.from_dict(STYLE),
        full_screen=True,
        input=pt_input,
        output=pt_output,
    ).run()
