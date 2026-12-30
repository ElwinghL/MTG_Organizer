"""Mémoire du PC : combien de processus lancer sans la saturer (relance des decks, optimiseur de la manabase).
Sans import d'un autre contrôleur : relance, deck et outils s'importent entre eux."""

from pathlib import Path

GO = 1024**3
PROCESSUS = 235 * 1024**2  # mémoire d'un processus de l'optimiseur de la manabase (estimation)


def memoire_disponible() -> int | None:
    """Mémoire disponible (octets) d'après /proc/meminfo ; None hors Linux."""
    try:
        lignes = Path("/proc/meminfo").read_text(encoding="ascii").splitlines()
    except OSError:
        return None
    for ligne in lignes:
        if ligne.startswith("MemAvailable:"):
            return int(ligne.split()[1]) * 1024
    return None


def processus(cpus: int, memoire: int | None, restarts: int) -> int:
    """Processus de l'optimiseur (best_of_restarts) : un par processeur et par essai, PROCESSUS chacun en laissant
    1 Go au reste du PC, au moins un ; mémoire inconnue : un par processeur, comme avant."""
    # relance lance plusieurs chaînes à la fois, chacune mesure à son départ : elles peuvent compter la même mémoire
    if memoire is None:
        return max(1, min(cpus, restarts))
    return max(1, min(cpus, restarts, (memoire - GO) // PROCESSUS))
