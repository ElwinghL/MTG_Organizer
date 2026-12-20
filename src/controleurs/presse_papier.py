"""Presse-papier : copie d'une liste (decklist finale, liste équilibrée, liste Tabletop Simulator).
Rend le nom de l'outil utilisé, ou None si aucun n'a marché (l'appelant le dit)."""
import os
import shutil
import subprocess
import sys
import tempfile


def copier(text):
    """Copie `text` dans le presse-papier. Renvoie le nom de la méthode
    utilisée, ou None si aucune n'a fonctionné."""
    data = text.encode("utf-8")
    attempts = []
    if sys.platform.startswith("win"):
        def win_powershell():
            # Fichier temporaire UTF-8 relu par PowerShell : gère les accents.
            with tempfile.NamedTemporaryFile("wb", suffix=".txt", delete=False) as f:
                f.write(data)
                tmp = f.name
            try:
                ps = shutil.which("powershell") or shutil.which("pwsh")
                if not ps:
                    return False
                cmd = (f"Get-Content -Raw -Encoding UTF8 -LiteralPath '{tmp}' "
                       f"| Set-Clipboard")
                r = subprocess.run([ps, "-NoProfile", "-Command", cmd],
                                   capture_output=True, timeout=20)
                return r.returncode == 0
            finally:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
        attempts.append(("PowerShell Set-Clipboard", win_powershell))
    elif sys.platform == "darwin":
        def mac():
            env = dict(os.environ, LC_ALL="en_US.UTF-8")
            return subprocess.run(["pbcopy"], input=data, env=env,
                                  timeout=10).returncode == 0
        if shutil.which("pbcopy"):
            attempts.append(("pbcopy", mac))
    else:
        for tool, cmd in (("wl-copy", ["wl-copy"]),
                          ("xclip", ["xclip", "-selection", "clipboard"]),
                          ("xsel", ["xsel", "--clipboard", "--input"])):
            if shutil.which(cmd[0]):
                attempts.append((tool, lambda c=cmd: subprocess.run(
                    c, input=data, timeout=10).returncode == 0))

    def tk():
        import tkinter
        root = tkinter.Tk()
        root.withdraw()
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update()      # le contenu reste disponible après destroy() sous Windows/macOS
        root.destroy()
        return True
    attempts.append(("tkinter", tk))

    for name, fn in attempts:
        try:
            if fn():
                return name
        except Exception:
            continue
    return None
