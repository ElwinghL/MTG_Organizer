#!/usr/bin/env bash
# Ouvre le vault (vault/) dans Obsidian ; l'enregistre automatiquement s'il est inconnu.
# Usage : ./obsidian.sh
# (Si Obsidian est déjà ouvert et ne connaît pas le vault, ferme-le puis relance ce script :
#  Obsidian réécrit sa configuration à la fermeture, on ne peut pas la modifier pendant qu'il tourne.)
set -euo pipefail

VAULT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/vault"
mkdir -p "$VAULT"

# --- enregistrement du vault dans la configuration d'Obsidian (obsidian.json) -------------
register() {
  python3 - "$VAULT" <<'PY'
import json, os, secrets, sys, time
vault = os.path.realpath(sys.argv[1])
home = os.path.expanduser("~")
cands = [f"{home}/.config/obsidian/obsidian.json",
         f"{home}/.var/app/md.obsidian.Obsidian/config/obsidian/obsidian.json",
         f"{home}/snap/obsidian/current/.config/obsidian/obsidian.json"]
cfg = next((c for c in cands if os.path.exists(c)), cands[0])
try:
    data = json.load(open(cfg, encoding="utf-8"))
except Exception:
    data = {}
vaults = data.setdefault("vaults", {})
if any(os.path.realpath(v.get("path", "")) == vault for v in vaults.values()):
    print("deja")
    sys.exit(0)
os.makedirs(os.path.dirname(cfg), exist_ok=True)
vaults[secrets.token_hex(8)] = {"path": vault, "ts": int(time.time() * 1000), "open": True}
json.dump(data, open(cfg, "w", encoding="utf-8"))
print("ajoute")
PY
}

if pgrep -xi obsidian >/dev/null 2>&1; then
  # Obsidian tourne : on ne touche pas à sa config ; on tente l'ouverture directe
  ETAT="en_cours"
else
  ETAT="ferme"
  [ "$(register)" = "ajoute" ] && echo "Vault enregistré dans Obsidian : $VAULT"
fi

URI="obsidian://open?path=$(python3 -c 'import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1],safe=""))' "$VAULT")"
detach() { nohup "$@" >/dev/null 2>&1 & disown; }

if command -v obsidian >/dev/null 2>&1; then
  detach obsidian "$URI"
elif command -v flatpak >/dev/null 2>&1 && flatpak info md.obsidian.Obsidian >/dev/null 2>&1; then
  detach flatpak run md.obsidian.Obsidian "$URI"
elif command -v snap >/dev/null 2>&1 && snap list obsidian >/dev/null 2>&1; then
  detach snap run obsidian "$URI"
elif command -v xdg-open >/dev/null 2>&1; then
  xdg-open "$URI" >/dev/null 2>&1 || true
else
  echo "Obsidian introuvable (installe-le, ou ouvre à la main : $VAULT)."
  exit 1
fi
echo "Obsidian : $VAULT"
[ "$ETAT" = "en_cours" ] && echo "(Obsidian était déjà ouvert : si « Vault not found » s'affiche, ferme Obsidian puis relance ./obsidian.sh)"
exit 0
