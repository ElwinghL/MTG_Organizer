"""Presse-papier : ordre des outils essayés et repli quand l'un échoue. Outils, sous-processus et tkinter factices :
aucun vrai presse-papier n'est touché."""

import subprocess
import sys
import unittest
from unittest import mock

import aide  # noqa: F401  (src/ dans le chemin)

from controleurs import presse_papier as pp


class Copier(unittest.TestCase):
    def setUp(self):
        self.appels = []
        self.tk = mock.MagicMock()
        for p in (mock.patch.object(pp.sys, "platform", "linux"), mock.patch.dict(sys.modules, {"tkinter": self.tk})):
            p.start()
            self.addCleanup(p.stop)

    def copier(self, outils, codes, texte="Lórien"):
        """outils : commandes présentes ; codes : code de retour de chacune (absente : 0)."""

        def lancer(cmd, input=None, **_):
            self.appels.append((cmd[0], input, _.get("env", {}).get("LC_ALL")))
            return subprocess.CompletedProcess(cmd, codes.get(cmd[0], 0))

        with (
            mock.patch.object(pp.shutil, "which", lambda c: f"/usr/bin/{c}" if c in outils else None),
            mock.patch.object(pp.subprocess, "run", lancer),
        ):
            return pp.copier(texte)

    def test_outil_en_echec_passe_au_suivant(self):
        self.assertEqual(self.copier({"xclip", "xsel"}, {"xclip": 1}), "xsel")
        self.assertEqual([a[0] for a in self.appels], ["xclip", "xsel"])
        self.assertEqual(self.appels[0][1], "Lórien".encode())
        self.tk.Tk.assert_not_called()

    def test_wayland_d_abord(self):
        self.assertEqual(self.copier({"wl-copy", "xclip"}, {}), "wl-copy")
        self.assertEqual([a[0] for a in self.appels], ["wl-copy"])

    def test_sans_outil_tkinter(self):
        self.assertEqual(self.copier(set(), {}), "tkinter")
        self.tk.Tk.return_value.clipboard_append.assert_called_once_with("Lórien")

    def test_rien_ne_marche(self):
        self.tk.Tk.side_effect = RuntimeError("pas d'affichage")
        self.assertIsNone(self.copier({"xclip"}, {"xclip": 1}))

    def test_mac_pbcopy_en_utf8(self):
        with mock.patch.object(pp.sys, "platform", "darwin"):
            self.assertEqual(self.copier({"pbcopy"}, {}), "pbcopy")
        self.assertEqual(self.appels, [("pbcopy", "Lórien".encode(), "en_US.UTF-8")])


if __name__ == "__main__":
    unittest.main()
