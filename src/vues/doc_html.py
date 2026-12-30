"""Pages HTML de la doc du projet : remplit le gabarit src/vues/web/doc/page.html avec les données d'une page
(doc_html.site). Le gabarit et doc.js font la page ; ici, seulement le remplissage de ses trois repères."""

import html
import json
import re
from typing import Any

REPERES = ("{{titre}}", "{{racine}}", "{{donnees}}")


def remplir(gabarit: str, donnees: dict[str, Any]) -> str:
    r"""Page d'après le gabarit : titre et chemin de la racine échappés pour le HTML, données en JSON où chaque < est
    écrit \u003c (le JSON reste le même, mais rien ne peut fermer le <script> qui le contient). ValueError si un
    repère manque au gabarit."""
    for r in REPERES:
        if r not in gabarit:
            raise ValueError(f"gabarit de la doc HTML : le repère {r} manque")
    valeurs = {
        "{{titre}}": html.escape(donnees["titre"]),
        "{{racine}}": html.escape(donnees["racine"]),
        "{{donnees}}": json.dumps(donnees, ensure_ascii=False).replace("<", "\\u003c"),
    }
    # une seule passe sur le gabarit : un repère écrit dans les données ({{titre}} dans une note) reste tel quel
    return "".join(valeurs.get(x, x) for x in re.split("(" + "|".join(map(re.escape, REPERES)) + ")", gabarit))
