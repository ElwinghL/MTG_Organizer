#!/bin/sh
# Compile MTG Organizer et le range dans un dossier : programme, pages et lanceur. Relancé sur le même dossier, il met
# ces fichiers à jour ; les données (sous-dossier donnees/) ne sont jamais touchées.
# Usage : sh installer.sh <dossier>
set -eu
[ $# -eq 1 ] || { echo "Usage : sh installer.sh <dossier>" >&2; exit 1; }
command -v blood > /dev/null || { echo "Blood est introuvable : voir « Installer » dans README.md." >&2; exit 1; }
# un dossier déjà plein d'autre chose : ne rien y mélanger ni y remplacer
if [ -d "$1" ] && [ ! -f "$1/lancer.sh" ] && [ -n "$(ls -A "$1")" ]; then
  echo "$1 contient déjà autre chose : donner un dossier vide ou nouveau." >&2
  exit 1
fi
mkdir -p "$1"
dossier=$(CDPATH= cd -- "$1" && pwd)
cd -- "$(dirname -- "$0")"
# à côté puis renommé : une compilation ratée laisse l'ancien programme, ou un dossier vide qui permet de relancer
blood build mtg.main -o "$dossier/mtg.neuf"
mv "$dossier/mtg.neuf" "$dossier/mtg"
mkdir -p "$dossier/web"
cp web/* "$dossier/web/"
cp lancer.sh README.md "$dossier/"
chmod +x "$dossier/lancer.sh"
echo "Installé. Pour démarrer : $dossier/lancer.sh"
