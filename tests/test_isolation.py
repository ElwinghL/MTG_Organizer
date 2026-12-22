"""La suite ne lit ni n'écrit jamais la configuration de l'utilisateur (config/ du dépôt) : aide.py la redirige."""

import unittest

import aide

from controleurs import config, deck, vault


class ConfigDesTests(unittest.TestCase):
    def test_fichiers_de_config_dans_le_dossier_temporaire(self):
        for nom in ("CONFIG_FILE", "DECKS_FILE", "COMMANDERS_FILE"):
            with self.subTest(fichier=nom):
                f = getattr(config, nom)
                self.assertEqual(f.parent, aide._CONFIG_TESTS)
                self.assertNotEqual(f.parent, aide.RACINE / "config")

    def test_rapports_et_historique_dans_le_dossier_temporaire(self):
        self.assertEqual(vault.VAULT_DIR.parent, aide._CONFIG_TESTS)
        self.assertEqual([d.parent for d in vault.RAPPORTS_DIRS], [aide._CONFIG_TESTS])
        self.assertEqual(deck.HISTORY_FILE.parent.parent, aide._CONFIG_TESTS)
