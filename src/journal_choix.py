"""Journal des choix faits aux écrans (équilibrage, terrains) : config/journal_choix.jsonl, une ligne JSON par
événement, jamais réécrit. Sert à croiser plus tard les choix et ce qui caractérise les decks (tâche du TODO).

Deux types de lignes, chacune avec "v" (version du schéma) :
  session : {"v", "type": "session", "id", "date" (jour), "outil", "deck", "commandant", "couleurs", "options",
             "empreinte"} : écrite une fois, au premier choix journalisé.
  choix   : {"v", "type": "choix", "session" (id), "ecran", "carte", "sens" ("ajout" | "retrait"),
             "action", "precochee", "rang", "categories"} : une ligne par carte et par décision.
Actions : cochee, ignoree (proposée, laissée décochée), bannie, coeur, decoeur (sortie du cœur), exclue,
retiree (écran deck de l'équilibrage, ou terrain imposé retiré).
Une ligne par carte (et non par écran) : compter « refusée N fois pour tel type de deck » reste un simple comptage.
"""

import argparse
import time
import uuid
from collections.abc import Callable
from typing import Any

from manabase import options_hash

VERSION = 1


class Journal:
    """Une session d'écran (un deck, un outil) ; la ligne session n'est écrite qu'au premier choix : un
    lancement sans écran ne laisse rien. ecrire(lignes) : ajout au fichier (controleurs/config.ecrire_journal)."""

    def __init__(
        self,
        outil: str,
        deck: str,
        cmds: list[dict[str, Any]],
        opts: argparse.Namespace,
        ecrire: Callable[[list[dict[str, Any]]], None],
    ) -> None:
        """outil : "equilibrage" ou "terrains" ; deck : nom du deck ; cmds : cartes des commandants (identité) ; opts :
        options du lancement, recopiées dans la ligne session ; ecrire : ajout de lignes au journal."""
        self.outil, self.deck, self.cmds, self.opts = outil, deck, cmds, opts
        self._write = ecrire
        self.id: str | None = None

    def choix(self, ecran: str, lignes: list[dict[str, Any]]) -> None:
        """Note les choix faits sur un écran (ecran : nom de l'écran), précédés de la ligne session au premier
        appel. lignes : [{"carte", "sens", "action", "rang", "categories", "precochee"}] ; rien à écrire si vide."""
        if not lignes:
            return
        head: list[dict[str, Any]] = []
        if self.id is None:
            self.id = uuid.uuid4().hex
            options = {k: v for k, v in vars(self.opts).items() if k != "deck"}
            ident = set().union(*(m["identity"] for m in self.cmds))
            head = [
                {
                    "v": VERSION,
                    "type": "session",
                    "id": self.id,
                    "date": time.strftime("%Y-%m-%d"),
                    "outil": self.outil,
                    "deck": self.deck,
                    "commandant": " ; ".join(m["name"] for m in self.cmds) or None,
                    "couleurs": "".join(c for c in "WUBRG" if c in ident) if self.cmds else None,
                    "options": options,
                    "empreinte": options_hash(options),
                }
            ]
        self._write(
            head
            + [
                {
                    "v": VERSION,
                    "type": "choix",
                    "session": self.id,
                    "ecran": ecran,
                    "precochee": False,
                    "rang": None,
                    "categories": [],
                    **x,
                }
                for x in lignes
            ]
        )
