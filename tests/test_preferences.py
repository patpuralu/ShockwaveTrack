"""Preferences and start-up tests."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from shockwavetr import bootstrap, settings
from shockwavetr.core import history, preferences
from shockwavetr.ui import theme


class TestPreferences(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = f"{self.tmp.name}/sub/config.json"

        patch = mock.patch.object(settings, "CONFIG_PATH", self.path)
        patch.start()
        self.addCleanup(patch.stop)

    def test_defaults_when_missing(self):
        self.assertEqual(preferences.load(), preferences.DEFAULTS)

    def test_set_and_get_persist_across_loads(self):
        self.assertTrue(preferences.set_value("theme", "mono"))

        self.assertEqual(preferences.get("theme"), "mono")
        self.assertEqual(json.loads(Path(self.path).read_text())["theme"], "mono")

    def test_corrupt_file_falls_back_to_defaults(self):
        preferences.set_value("theme", "mono")
        Path(self.path).write_text("{broken")

        self.assertEqual(preferences.load(), preferences.DEFAULTS)

    def test_unknown_keys_are_ignored(self):
        preferences.set_value("theme", "mono")
        data = json.loads(Path(self.path).read_text())
        data["evil"] = "x"
        Path(self.path).write_text(json.dumps(data))

        self.assertNotIn("evil", preferences.load())

    def test_unknown_key_cannot_be_set(self):
        with self.assertRaises(KeyError):
            preferences.set_value("nope", 1)

    def test_unwritable_location_does_not_raise(self):
        # A "folder" inside a regular file can't be created on any operating system.
        blocker = Path(self.tmp.name) / "blocker"
        blocker.write_text("x")

        with mock.patch.object(settings, "CONFIG_PATH", str(blocker / "config.json")):
            self.assertFalse(preferences.set_value("theme", "mono"))


class TestBootstrap(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        for patch in (mock.patch.object(settings, "CONFIG_PATH", f"{self.tmp.name}/c.json"),
                      mock.patch.object(history, "_enabled", None),
                      mock.patch.object(settings, "HISTORY_FROM_ENV", False),
                      mock.patch.object(settings, "COLOR_MODE_ENV", None),
                      mock.patch.object(settings, "SPLASH_FROM_ENV", False)):
            patch.start()
            self.addCleanup(patch.stop)

        self.original = theme.current_theme()
        self.addCleanup(theme.set_theme, self.original)

    def test_saved_theme_is_applied(self):
        preferences.set_value("theme", "mono")
        bootstrap.apply_preferences()

        self.assertEqual(theme.current_theme(), "mono")

    def test_environment_beats_saved_theme(self):
        preferences.set_value("theme", "mono")

        with mock.patch.object(settings, "COLOR_MODE_ENV", "tritanopia"):
            bootstrap.apply_preferences()

        self.assertEqual(theme.current_theme(), "tritanopia")

    def test_invalid_theme_falls_back_to_normal(self):
        preferences.set_value("theme", "neon")
        bootstrap.apply_preferences()

        self.assertEqual(theme.current_theme(), "normal")

    def test_saved_history_preference(self):
        preferences.set_value("history", False)
        bootstrap.apply_preferences()

        self.assertFalse(history.is_enabled())

    def test_environment_beats_saved_history_preference(self):
        preferences.set_value("history", False)

        with mock.patch.object(settings, "HISTORY_FROM_ENV", True):
            bootstrap.apply_preferences()

        self.assertTrue(history.is_enabled())

    def test_splash_default_and_preference(self):
        self.assertTrue(bootstrap.splash_enabled())

        preferences.set_value("splash", False)
        self.assertFalse(bootstrap.splash_enabled())

        with mock.patch.object(settings, "SPLASH_FROM_ENV", True), \
                mock.patch.object(settings, "SPLASH_ENABLED", True):
            self.assertTrue(bootstrap.splash_enabled())


if __name__ == "__main__":
    unittest.main()
