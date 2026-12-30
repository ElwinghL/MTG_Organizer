"""Options à préférences ordonnées (--type, --mot-cle) : « a>b>c » ou option répétée, la première valeur est la
préférée. Les deux formes se cumulent dans l'ordre donné : une fiche (un but par mot-clé) ou un historique écrits
avant la forme « a>b>c » restent valides."""

import argparse
from collections.abc import Sequence
from typing import Any, cast


class Ordre(argparse.Action):
    """Ajoute les valeurs de « a>b>c » (minuscules, sans doublon) à la liste de l'option. valeurs : valeurs
    permises (None : libres) ; une valeur inconnue arrête avec la liste des valeurs permises. argparse vérifierait
    choices sur la chaîne entière (« instant>sorcery »), d'où la vérification ici."""

    def __init__(
        self, option_strings: Sequence[str], dest: str, valeurs: Sequence[str] | None = None, **k: Any
    ) -> None:
        """Option de liste (défaut : liste vide) ; valeurs : valeurs permises, None pour des valeurs libres. Les
        autres arguments sont ceux d'argparse.Action."""
        k.setdefault("default", [])
        super().__init__(option_strings, dest, **k)
        self.valeurs = valeurs

    def __call__(
        self,
        parser: argparse.ArgumentParser,
        namespace: argparse.Namespace,
        texte: str | Sequence[Any] | None,
        option_string: str | None = None,
    ) -> None:
        """Appelée par argparse à chaque occurrence de l'option : ajoute les valeurs de texte (« a>b>c ») à la
        liste, sans doublon ; une valeur hors de valeurs arrête par parser.error."""
        morceaux = [m.strip().lower() for m in cast("str", texte).split(">") if m.strip()]
        if not morceaux:
            parser.error(f"{option_string} : valeur vide")
        inconnus = [m for m in morceaux if self.valeurs is not None and m not in self.valeurs]
        if inconnus:
            parser.error(f"{option_string} : {', '.join(inconnus)} inconnu (valeurs : {', '.join(self.valeurs or ())})")
        deja = list(getattr(namespace, self.dest) or [])
        setattr(namespace, self.dest, deja + [m for m in dict.fromkeys(morceaux) if m not in deja])
