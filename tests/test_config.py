import json
import tempfile
import unittest
from pathlib import Path

import config as config_module
from config import Config, load_config, save_config


class ConfigTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "config.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_default_config_when_file_missing(self):
        config = load_config(self.path)
        self.assertEqual(config.provider, "mistral")
        self.assertEqual(config.language, "auto")
        self.assertEqual(config.hotkey, config_module.DEFAULT_HOTKEY)
        self.assertEqual(config.api_key(), "")

    def test_save_and_load_roundtrip(self):
        config = Config(
            provider="gemini",
            api_keys={"mistral": "cle-m", "openai": "", "gemini": "cle-g"},
            language="fa",
            hotkey="ctrl+shift+d",
        )
        save_config(config, self.path)
        loaded = load_config(self.path)
        self.assertEqual(loaded.provider, "gemini")
        self.assertEqual(loaded.api_key(), "cle-g")
        self.assertEqual(loaded.language, "fa")
        self.assertEqual(loaded.hotkey, "ctrl+shift+d")

    def test_corrupted_file_returns_defaults(self):
        self.path.write_text("{pas du json", encoding="utf-8")
        config = load_config(self.path)
        self.assertEqual(config.provider, "mistral")

    def test_invalid_values_are_ignored(self):
        self.path.write_text(
            json.dumps(
                {
                    "provider": "inconnu",
                    "language": "xx",
                    "hotkey": 42,
                    "api_keys": "pas un dict",
                }
            ),
            encoding="utf-8",
        )
        config = load_config(self.path)
        self.assertEqual(config.provider, "mistral")
        self.assertEqual(config.language, "auto")
        self.assertEqual(config.hotkey, config_module.DEFAULT_HOTKEY)
        self.assertEqual(config.api_keys, {})

    def test_validate_reports_missing_key(self):
        config = Config(provider="openai", api_keys={})
        self.assertIn("Aucune clé API", config.validate()[0])
        config.api_keys["openai"] = "  cle  "
        self.assertEqual(config.validate(), [])
        self.assertEqual(config.api_key(), "cle")

    def test_config_path_override(self):
        self.assertTrue(str(config_module.config_path()).endswith("config.json"))


if __name__ == "__main__":
    unittest.main()
