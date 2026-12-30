"""Version HTML de la doc du projet : lit le Markdown des notes de la CI (README, Code/, Couverture, Qualite) et
rend, pour chaque page, des données JSON (blocs et texte en ligne) que la page statique src/vues/web/doc/ affiche.
Seul le sous-ensemble de Markdown de ces notes est lu : titres, paragraphes, listes imbriquées, blocs de code,
tableaux, callouts, `code`, **gras**, _italique_, liens, images et liens Obsidian [[...]]. Les liens sont résolus
ici : une note ou une ancre inconnue arrête la génération (lien cassé dans la doc)."""

import posixpath
import re
import urllib.parse
from collections.abc import Mapping
from typing import Any

Noeud = dict[str, Any]

_TITRE = re.compile(r"(#{1,6}) +(.*?) *#*$")
_LISTE = re.compile(r"( *)([-*]|\d+\.) +(.*)")
_CLOTURE = re.compile(r" *```")
_SEPARATEUR = re.compile(r" *\|?( *:?-+:? *\|)+ *(:?-+:? *)?$")
_EN_LIGNE = re.compile(
    r"`(?P<code>[^`]+)`"
    r"|!\[(?P<alt>[^\]]*)\]\((?P<src>[^)\s]+)\)"
    r"|\[\[(?P<wiki>[^\]]+)\]\]"
    r"|\[(?P<texte>(?:!\[[^\]]*\]\([^)\s]*\)|[^\]])*)\]\((?P<href>[^)\s]+)\)"
    r"|\*\*(?P<gras>.+?)\*\*"
    r"|(?<![\w*])\*(?P<etoile>[^*\s](?:[^*]*[^*\s])?)\*(?![\w*])"
    r"|(?<!\w)_(?P<souligne>[^_\s](?:[^_]*[^_\s])?)_(?!\w)"
)


def page(note: str) -> str:
    """Chemin de la page HTML d'une note (« Code/x.md » -> « Code/x.html ») ; le README devient index.html."""
    return "index.html" if note == "README.md" else note.removesuffix(".md") + ".html"


def ancre(texte: str) -> str:
    """Identifiant d'un titre, comme GitHub : minuscules, ponctuation retirée, espaces changés en tirets."""
    return re.sub(r"[^\w\- ]", "", texte.strip().lower()).replace(" ", "-")


def texte_brut(contenu: list[Noeud]) -> str:
    """Texte d'une suite d'éléments en ligne, sans mise en forme (titres des pages, ancres)."""
    return "".join(n["v"] if "v" in n else texte_brut(n.get("contenu", [])) or n.get("alt", "") for n in contenu)


class _Page:
    """Lecture d'une note : ses blocs, puis les ancres qu'elle définit et les liens à vérifier."""

    def __init__(self, note: str, notes: Mapping[str, str], blob: str | None) -> None:
        """notes : {note : texte} de toute la doc ; blob : début des liens vers le dépôt (fichiers cités en relatif)."""
        self.note, self.notes, self.blob = note, notes, blob
        self.vus: dict[str, int] = {}  # titres déjà vus, pour suffixer les doublons (-1, -2...)
        self.ids: set[str] = set()
        self.liens: list[tuple[str, str]] = []  # (note visée, ancre) à vérifier une fois toutes les pages lues

    def _href(self, cible: str, ancre_: str) -> str:
        if cible not in self.notes:
            raise ValueError(f"{self.note} : lien vers une note inconnue ({cible})")
        self.liens.append((cible, ancre_))
        rel = "" if cible == self.note else posixpath.relpath(page(cible), posixpath.dirname(page(self.note)) or ".")
        return urllib.parse.quote(rel) + (f"#{ancre_}" if ancre_ else "")

    def _wiki(self, lien: str) -> Noeud:
        cible, _, alias = lien.replace("\\|", "|").partition("|")
        nom, _, titre = cible.partition("#")
        if nom.startswith("Cartes/"):
            carte = nom.removeprefix("Cartes/").replace("--", "//")
            href = "https://scryfall.com/search?q=" + urllib.parse.quote(f'!"{carte}"')
            return {"t": "lien", "href": href, "contenu": [{"t": "texte", "v": alias or carte}]}
        if nom and not nom.startswith("Projet/"):
            raise ValueError(f"{self.note} : lien [[{lien}]] hors de la doc du projet")
        note = nom.removeprefix("Projet/") + ".md" if nom else self.note
        texte = alias or cible.removeprefix("Projet/")
        return {"t": "lien", "href": self._href(note, ancre(titre)), "contenu": [{"t": "texte", "v": texte}]}

    def _lien(self, href: str, texte: str) -> Noeud:
        contenu = self.en_ligne(texte)
        if href.startswith("#"):
            return {"t": "lien", "href": self._href(self.note, href[1:]), "contenu": contenu}
        if re.match(r"https?://", href):
            return {"t": "lien", "href": href, "contenu": contenu}
        if self.blob is None:  # fichier du dépôt, sans adresse du dépôt : le texte seul
            return {"t": "texte", "v": texte_brut(contenu)}
        return {"t": "lien", "href": f"{self.blob}/{href}", "contenu": contenu}

    def en_ligne(self, texte: str) -> list[Noeud]:
        """Éléments en ligne d'un texte ; le code est lu d'abord : ce qu'il contient reste du texte."""
        out: list[Noeud] = []
        pos = 0
        for m in _EN_LIGNE.finditer(texte):
            if m.start() > pos:
                out.append({"t": "texte", "v": texte[pos : m.start()]})
            pos = m.end()
            g = m.groupdict()
            if g["code"] is not None:
                out.append({"t": "code", "v": g["code"]})
            elif g["src"] is not None:
                out.append({"t": "image", "src": g["src"], "alt": g["alt"]})
            elif g["wiki"] is not None:
                out.append(self._wiki(g["wiki"]))
            elif g["href"] is not None:
                out.append(self._lien(g["href"], g["texte"]))
            elif g["gras"] is not None:
                out.append({"t": "gras", "contenu": self.en_ligne(g["gras"])})
            else:
                out.append({"t": "italique", "contenu": self.en_ligne(g["etoile"] or g["souligne"])})
        if pos < len(texte):
            out.append({"t": "texte", "v": texte[pos:]})
        return out

    def _titre(self, niveau: int, texte: str) -> Noeud:
        contenu = self.en_ligne(texte)
        base = ancre(texte_brut(contenu))
        n = self.vus.get(base, 0)
        self.vus[base] = n + 1
        id_ = base if n == 0 else f"{base}-{n}"
        self.ids.add(id_)
        return {"t": "titre", "niveau": niveau, "id": id_, "contenu": contenu}

    def _cellules(self, ligne: str) -> list[list[Noeud]]:
        # | de séparation : hors du code et sauf \| (alias d'un lien [[...]] dans un tableau, gardé en |)
        cells, cur, code = [], "", False
        s = ligne.strip().removeprefix("|").removesuffix("|")
        i = 0
        while i < len(s):
            c = s[i]
            if c == "\\" and s[i + 1 : i + 2] == "|":
                cur += "|"
                i += 2
                continue
            if c == "`":
                code = not code
            if c == "|" and not code:
                cells.append(cur)
                cur = ""
            else:
                cur += c
            i += 1
        cells.append(cur)
        return [self.en_ligne(x.strip()) for x in cells]

    def blocs(self, lignes: list[str]) -> list[Noeud]:
        """Blocs d'une suite de lignes (une note, le contenu d'un élément de liste ou d'un callout)."""
        out: list[Noeud] = []
        para: list[str] = []
        i = 0

        def fin_para() -> None:
            if para:
                out.append({"t": "para", "contenu": self.en_ligne(" ".join(x.strip() for x in para))})
                para.clear()

        while i < len(lignes):
            ligne = lignes[i]
            if not ligne.strip():
                fin_para()
                i += 1
            elif _CLOTURE.match(ligne):
                fin_para()
                retrait = len(ligne) - len(ligne.lstrip())
                langue = ligne.strip()[3:].strip()
                j = i + 1
                while j < len(lignes) and not _CLOTURE.match(lignes[j]):
                    j += 1
                if j == len(lignes):
                    raise ValueError(f"{self.note} : bloc de code jamais fermé (ligne « {ligne.strip()} »)")
                corps = [x[retrait:] if x[:retrait].strip() == "" else x for x in lignes[i + 1 : j]]
                out.append({"t": "code", "langue": langue, "texte": "\n".join(corps)})
                i = j + 1
            elif m := _TITRE.match(ligne):
                fin_para()
                out.append(self._titre(len(m[1]), m[2]))
                i += 1
            elif ligne.startswith(">"):
                fin_para()
                j = i
                while j < len(lignes) and lignes[j].startswith(">"):
                    j += 1
                corps = [x[1:].removeprefix(" ") for x in lignes[i:j]]
                c = re.match(r"\[!(\w+)\][-+]? *(.*)", corps[0])
                genre, titre = (c[1].lower(), c[2]) if c else ("quote", "")
                out.append(
                    {
                        "t": "callout",
                        "genre": genre,
                        "titre": self.en_ligne(titre),
                        "contenu": self.blocs(corps[1:] if c else corps),
                    }
                )
                i = j
            elif ligne.lstrip().startswith("|") and i + 1 < len(lignes) and _SEPARATEUR.match(lignes[i + 1]):
                fin_para()
                j = i + 2
                while j < len(lignes) and lignes[j].lstrip().startswith("|"):
                    j += 1
                out.append(
                    {
                        "t": "tableau",
                        "entetes": self._cellules(ligne),
                        "lignes": [self._cellules(x) for x in lignes[i + 2 : j]],
                    }
                )
                i = j
            elif m := _LISTE.match(ligne):
                fin_para()
                i = self._liste(lignes, i, m, out)
            else:
                para.append(ligne)
                i += 1
        fin_para()
        return out

    def _liste(self, lignes: list[str], i: int, m: re.Match[str], out: list[Noeud]) -> int:
        """Lit la liste qui commence à la ligne i (m : son premier élément) et l'ajoute à out ; rend l'indice de la
        ligne qui la suit."""
        base, ordonnee = len(m[1]), m[2][0].isdigit()
        elements: list[list[Noeud]] = []
        while i < len(lignes) and (e := _LISTE.match(lignes[i])) and len(e[1]) == base:
            if e[2][0].isdigit() != ordonnee:
                break
            retrait = len(e[0]) - len(e[3])
            corps, i = [e[3]], i + 1
            # suite de l'élément : lignes plus en retrait que son tiret, lignes vides suivies d'une telle ligne
            while i < len(lignes):
                x = lignes[i]
                if x.strip() and len(x) - len(x.lstrip()) > base:
                    corps.append(x[retrait:] if x[:retrait].strip() == "" else x.lstrip())
                elif not x.strip() and i + 1 < len(lignes) and len(lignes[i + 1]) - len(lignes[i + 1].lstrip()) > base:
                    corps.append("")
                else:
                    break
                i += 1
            elements.append(self.blocs(corps))
        out.append({"t": "liste", "ordonnee": ordonnee, "elements": elements})
        return i


def _sans_entete(texte: str) -> list[str]:
    lignes = texte.splitlines()
    if lignes and lignes[0].strip() == "---":
        fin = next((k for k in range(1, len(lignes)) if lignes[k].strip() == "---"), None)
        if fin is None:
            raise ValueError("en-tête YAML jamais fermé")
        return lignes[fin + 1 :]
    return lignes


def site(notes: Mapping[str, str], blob: str | None = None) -> dict[str, Noeud]:
    """{page HTML : données} de toute la doc ; notes : {note (« Code/x.md ») : texte Markdown} ; blob : début des
    liens vers les fichiers du dépôt ({depot}/blob/{commit}), None pour les laisser en texte. Chaque donnée a le
    titre de la page, son chemin depuis la racine du site, le chemin vers cette racine, les blocs et la liste des pages (navigation). ValueError
    si un lien vise une note ou une ancre absente."""
    lues = {n: _Page(n, notes, blob) for n in notes}
    blocs = {n: p.blocs(_sans_entete(notes[n])) for n, p in lues.items()}
    for p in lues.values():
        for cible, a in p.liens:
            if a and a not in lues[cible].ids:
                raise ValueError(f"{p.note} : lien vers une ancre absente ({cible}#{a})")

    def titre(n: str) -> str:
        h1 = next((b for b in blocs[n] if b["t"] == "titre" and b["niveau"] == 1), None)
        return texte_brut(h1["contenu"]) if h1 else posixpath.basename(n).removesuffix(".md")

    nav = [{"titre": titre(n), "href": urllib.parse.quote(page(n))} for n in sorted(notes, key=_ordre)]
    return {
        page(n): {
            "titre": titre(n),
            "page": urllib.parse.quote(page(n)),
            "racine": "../" * page(n).count("/"),
            "blocs": blocs[n],
            "pages": nav,
        }
        for n in notes
    }


def _ordre(note: str) -> tuple[int, str]:
    # navigation : README, puis les notes du projet, l'index du code, les modules
    if note == "README.md":
        return 0, ""
    if "/" not in note:
        return 1, note
    return (2, "") if note.endswith("/Index du code.md") else (3, note)
