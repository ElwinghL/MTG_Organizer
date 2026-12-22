"""Extension VSCodium des liens du vault (outils/vscode-liens-vault) : sa logique est testée avec node."""

import shutil
import subprocess
import unittest
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent.parent / "outils" / "vscode-liens-vault"


class LogiqueDesLiens(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "node absent : extension non testée")
    def test_node(self):
        r = subprocess.run(
            ["node", "--test", str(DOSSIER / "test_liens.js")], capture_output=True, text=True, check=False
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
