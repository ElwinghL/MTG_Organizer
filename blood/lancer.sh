#!/bin/sh
# Ouvre MTG Organizer dans le navigateur. Installé par installer.sh à côté du programme et de ses pages.
set -eu
ici=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
base="$ici/donnees/mtg.db"
adresse=http://127.0.0.1:8790
repond() { curl -fs "$adresse" | grep -q '<title>MTG Organizer</title>'; }
ouvrir() { xdg-open "$adresse" > /dev/null 2>&1 || echo "Ouvrir $adresse dans un navigateur."; }

if repond; then
  echo "MTG Organizer tourne déjà."
  ouvrir
  exit 0
fi
mkdir -p "$ici/donnees"
# base neuve, ou premier téléchargement interrompu
if [ ! -f "$base" ] || "$ici/mtg" donnees "$base" | grep -q '^Cartes : 0,'; then
  echo "Premier démarrage : téléchargement des cartes, selon la connexion quelques secondes ou minutes."
  "$ici/mtg" telecharger "$base"
fi
# la page s'ouvre dès que l'interface répond
(
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    if repond; then ouvrir; exit; fi
    sleep 0.5
  done
  # $$ est devenu « mtg web » : rien à ouvrir s'il s'est arrêté
  ! kill -0 $$ 2> /dev/null || echo "Ouvrir $adresse dans un navigateur."
) &
exec "$ici/mtg" web "$base" --pages "$ici/web" --sortie "$ici/donnees/sortie"
