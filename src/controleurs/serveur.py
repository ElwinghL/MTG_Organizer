"""serveur — serveur local commun aux pages web (127.0.0.1) : fichiers statiques d'une liste fermée, données JSON.

Sécurité, la même pour chaque page :
    Host exact (127.0.0.1:<port> ou localhost:<port>), sinon 403 : contre le DNS rebinding ;
    jeton lu par la page dans /api/session, exigé (en-tête X-Token) sur /api/* et sur tout POST ;
    aucun chemin de fichier construit à partir de l'URL.
"""

import json
import secrets
import sys
import webbrowser
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, cast
from urllib.parse import ParseResult, parse_qs, urlparse

import vues.messages as vm

TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
}


def creer(
    port: int,
    statique: dict[str, Path],
    get: Callable[[str, dict[str, str]], object],
    post: Callable[[str, Any], object] | None = None,
    session: Callable[[], dict[str, Any]] = dict,
) -> ThreadingHTTPServer:
    """Serveur pas encore lancé, sur port, port+1... (20 essais).
    statique : {chemin d'URL: fichier (Path)} ; get(chemin, {clé: valeur}) et post(chemin, données JSON) rendent
    l'objet à envoyer en JSON, None (404), ou un tuple (code, corps[, type]) envoyé tel quel (refus avec son message,
    image) ; get reçoit aussi les chemins hors de /api/ (sans jeton : une image affichée par la page n'envoie pas
    d'en-tête) ; session() : données ajoutées au jeton dans /api/session.
    ValueError, KeyError, TypeError (requête invalide) donnent 400 ; OSError, SystemExit (fichier illisible,
    config invalide) 500 avec leur message ; toute autre exception reste un bug et garde sa trace."""
    inconnus = [str(f) for f in statique.values() if f.suffix not in TYPES]
    if inconnus:  # bug du code, pas de la requête : arrêté au lancement plutôt que servi en 400
        raise ValueError(f"type de fichier inconnu (TYPES) : {', '.join(inconnus)}")
    token = secrets.token_hex(16)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a: object) -> None:
            pass

        def _send(self, code: int, data: str | bytes, ctype: str = "text/plain; charset=utf-8") -> None:
            data = data if isinstance(data, bytes) else data.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _repondre(self, faire: Callable[[ParseResult], object]) -> None:
            # DNS rebinding : un site dont le nom pointe soudain vers 127.0.0.1 passe pour la même origine et
            # lirait le jeton ; son nom reste dans Host. Comparaison exacte, Host absent refusé.
            p = cast("ThreadingHTTPServer", self.server).server_address[1]  # serveur TCP de creer
            if self.headers.get("Host") not in (f"127.0.0.1:{p}", f"localhost:{p}"):
                return self._send(403, "hôte refusé")
            try:
                rep = faire(urlparse(self.path))
            except (ValueError, KeyError, TypeError) as e:
                return self._send(400, str(e))
            except (OSError, SystemExit) as e:
                return self._send(500, str(e))
            if rep is None:
                return self._send(404, "introuvable")
            if isinstance(rep, tuple):  # (code, message) : refus déjà décidé
                return self._send(*rep)
            return self._send(200, json.dumps(rep), "application/json")

        def _jeton_ok(self) -> bool:
            return self.headers.get("X-Token") == token

        def _get(self, u: ParseResult) -> object:
            if u.path in statique:
                f = statique[u.path]
                return 200, f.read_bytes(), TYPES[f.suffix]
            if u.path == "/api/session":
                # le jeton n'est lisible que par la page elle-même : une autre origine ne peut pas lire la réponse
                return {"token": token, **session()}
            if u.path.startswith("/api/") and not self._jeton_ok():
                return 403, "refusé"
            return get(u.path, {k: v[0] for k, v in parse_qs(u.query).items()})

        def _post(self, u: ParseResult) -> object:
            if not self._jeton_ok():
                return 403, "refusé"
            n = int(self.headers.get("Content-Length", 0))
            if n < 0:  # rfile.read(-1) attendrait la fermeture de la connexion
                raise ValueError("Content-Length négatif")
            data = json.loads(self.rfile.read(n).decode("utf-8"))
            return post(u.path, data) if post else None

        def do_GET(self) -> None:
            self._repondre(self._get)

        def do_POST(self) -> None:
            self._repondre(self._post)

    for p in range(port, port + 20):
        try:
            return ThreadingHTTPServer(("127.0.0.1", p), Handler)
        except OSError:
            continue
    sys.exit("Aucun port libre trouvé (essaie --port).")


def servir(server: ThreadingHTTPServer, titre: str, chemin: str = "/", details: str = "") -> None:
    """Ouvre la page du serveur (chemin : avec sa requête) dans le navigateur et le fait tourner jusqu'à Ctrl+C ;
    details : lignes affichées avant « Ctrl+C pour arrêter. »."""
    url = f"http://127.0.0.1:{server.server_address[1]}{chemin}"
    vm.ecrire(f"\n{titre} : {url}\n{details}Ctrl+C pour arrêter.")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        vm.ecrire("\nServeur arrêté.")
    finally:
        server.server_close()
