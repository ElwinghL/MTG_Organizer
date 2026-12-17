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
import json
import time
import uuid

import sets_config

VERSION = 1
FICHIER = "journal_choix.jsonl"     # dans config/, à côté de sets_config.json


class Journal:
    """Une session d'écran (un deck, un outil) ; la ligne session n'est écrite qu'au premier choix : un
    lancement sans écran ne laisse rien."""

    def __init__(self, outil, deck, cmd, opts):
        self.outil, self.deck, self.cmd, self.opts = outil, deck, cmd, opts
        self.id = None

    def _write(self, lines):
        with open(sets_config.CONFIG_FILE.parent / FICHIER, "a", encoding="utf-8") as f:
            f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in lines)

    def choix(self, ecran, lignes):
        """lignes : [{"carte", "sens", "action", "rang", "categories", "precochee"}] ; rien à écrire si vide."""
        if not lignes:
            return
        head = []
        if self.id is None:
            from manabase import options_hash   # manabase importe ce module (écran des terrains)
            self.id = uuid.uuid4().hex
            options = {k: v for k, v in vars(self.opts).items() if k != "deck"}
            ident = set(self.cmd["identity"]) if self.cmd is not None else set()
            head = [{"v": VERSION, "type": "session", "id": self.id, "date": time.strftime("%Y-%m-%d"),
                     "outil": self.outil, "deck": self.deck,
                     "commandant": self.cmd["name"] if self.cmd is not None else None,
                     "couleurs": "".join(c for c in "WUBRG" if c in ident) if self.cmd is not None else None,
                     "options": options, "empreinte": options_hash(options)}]
        self._write(head + [{"v": VERSION, "type": "choix", "session": self.id, "ecran": ecran,
                             "precochee": False, "rang": None, "categories": [], **x} for x in lignes])
