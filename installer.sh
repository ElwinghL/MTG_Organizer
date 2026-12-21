#!/bin/sh
# Installation (Linux, macOS) : crée .venv/ à la racine du dépôt et y installe requirements.txt.
# Relançable : met à jour les paquets d'un venv existant.
set -eu
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
    echo "Python 3 introuvable. Installez-le (Debian / Ubuntu : sudo apt install python3), puis relancez." >&2
    exit 1
fi
# Sur Debian, venv et ensurepip sont dans le paquet python3-venv : sans lui, la création du venv échoue.
if ! python3 -c "import venv, ensurepip" >/dev/null 2>&1; then
    echo "Le module venv de Python manque. Debian / Ubuntu : sudo apt install python3-venv, puis relancez." >&2
    exit 1
fi

if [ ! -x .venv/bin/python ]; then
    echo "Création du venv dans .venv/ ..."
    python3 -m venv .venv
fi
echo "Installation des paquets (requirements.txt) ..."
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install --upgrade -r requirements.txt

echo
echo "Installation terminée. Lancement :"
echo "    .venv/bin/python lanceur.py"
