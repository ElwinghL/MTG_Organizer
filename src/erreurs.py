"""Erreurs d'entrée de l'utilisateur levées par les modèles (option impossible, commandant introuvable...) : seules
celles-ci sont attrapées par les contrôleurs et affichées comme un message ; toute autre exception, bug compris,
remonte avec sa trace."""


class EntreeInvalideError(ValueError):
    """Entrée de l'utilisateur refusée ; le message s'affiche tel quel. Sous-classe de ValueError : les appelants
    qui attendent ValueError la reçoivent toujours."""
