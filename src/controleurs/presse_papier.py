"""Presse-papier : copie d'une liste (decklist finale, liste équilibrée, liste Tabletop Simulator).
Rend le nom de l'outil utilisé, ou None si aucun n'a marché (l'appelant le dit)."""

import contextlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable


def copier(text: str) -> str | None:
    """Copie `text` dans le presse-papier. Renvoie le nom de la méthode
    utilisée, ou None si aucune n'a fonctionné."""
    data = text.encode("utf-8")
    attempts: list[tuple[str, Callable[[], bool]]] = []
    if sys.platform.startswith("win"):

        def win_powershell() -> bool:
            # Fichier temporaire UTF-8 relu par PowerShell : gère les accents.
            with tempfile.NamedTemporaryFile("wb", suffix=".txt", delete=False) as f:
                f.write(data)
                tmp = f.name
            try:
                ps = shutil.which("powershell") or shutil.which("pwsh")
                if not ps:
                    return False
                cmd = f"Get-Content -Raw -Encoding UTF8 -LiteralPath '{tmp}' | Set-Clipboard"
                r = subprocess.run([ps, "-NoProfile", "-Command", cmd], capture_output=True, timeout=20, check=False)
                return r.returncode == 0
            finally:
                with contextlib.suppress(OSError):
                    Path(tmp).unlink()

        attempts.append(("PowerShell Set-Clipboard", win_powershell))
    elif sys.platform == "darwin":

        def mac() -> bool:
            env = dict(os.environ, LC_ALL="en_US.UTF-8")
            return subprocess.run(["pbcopy"], input=data, env=env, timeout=10, check=False).returncode == 0

        if shutil.which("pbcopy"):
            attempts.append(("pbcopy", mac))
    else:
        for tool, cmd in (
            ("wl-copy", ["wl-copy"]),
            ("xclip", ["xclip", "-selection", "clipboard"]),
            ("xsel", ["xsel", "--clipboard", "--input"]),
        ):
            if shutil.which(cmd[0]):

                def outil(c: list[str] = cmd) -> bool:
                    return subprocess.run(c, input=data, timeout=10, check=False).returncode == 0

                attempts.append((tool, outil))

    def par_tkinter() -> bool:
        import tkinter as tk

        root = tk.Tk()
        root.withdraw()
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update()  # le contenu reste disponible après destroy() sous Windows/macOS
        root.destroy()
        return True

    attempts.append(("tkinter", par_tkinter))

    for name, fn in attempts:
        try:
            if fn():
                return name
        except Exception:
            continue
    return None
