"""Clearing a page must also erase the scrollback, or scrolling up shows old pages."""

import unittest
from unittest import mock

from shockwavetr import bootstrap, settings
from shockwavetr.core import preferences
from shockwavetr.ui import theme
from tests.support import UITestCase

WIPE = "\x1b[3J\x1b[H\x1b[2J"


class TestClearScreen(UITestCase):

    def test_erases_scrollback_screen_and_homes_the_cursor(self):
        self.use_console(color=True)
        theme.clear_screen()

        self.assertEqual(self.output(), WIPE)

    def test_can_keep_the_scrollback(self):
        self.use_console(color=True)
        theme.set_scrollback_cleaning(False)
        theme.clear_screen()

        self.assertIn("\x1b[2J", self.output())
        self.assertNotIn("\x1b[3J", self.output())

    def test_does_nothing_when_output_is_not_a_terminal(self):
        self.use_console(color=False)
        theme.clear_screen()

        self.assertEqual(self.output(), "")

    def test_posix_does_not_spawn_a_process(self):
        self.use_console(color=True)

        with mock.patch.object(theme.os, "name", "posix"), mock.patch.object(theme.os, "system") as system:
            theme.clear_screen()

        system.assert_not_called()

    def test_windows_also_runs_cls(self):
        self.use_console(color=True)

        with mock.patch.object(theme.os, "name", "nt"), mock.patch.object(theme.os, "system") as system:
            theme.clear_screen()

        self.assertEqual(self.output(), WIPE)
        system.assert_called_once_with("cls")

    def test_legacy_windows_console_uses_cls_only(self):
        self.use_console(color=True)
        theme.console.legacy_windows = True

        with mock.patch.object(theme.os, "system") as system:
            theme.clear_screen()

        system.assert_called_once_with("cls")
        self.assertEqual(self.output(), "")

    def test_keeping_scrollback_never_runs_cls(self):
        self.use_console(color=True)
        theme.set_scrollback_cleaning(False)

        with mock.patch.object(theme.os, "name", "nt"), mock.patch.object(theme.os, "system") as system:
            theme.clear_screen()

        system.assert_not_called()


class TestScrollbackPreference(UITestCase):

    def setUp(self):
        super().setUp()

        for patch in (mock.patch.object(settings, "SCROLLBACK_FROM_ENV", False),
                      mock.patch.object(settings, "CLEAR_SCROLLBACK", True)):
            patch.start()
            self.addCleanup(patch.stop)

    def test_on_by_default(self):
        self.assertTrue(bootstrap.clear_scrollback_enabled())

    def test_saved_preference_is_applied_at_start_up(self):
        preferences.set_value("scrollback", False)
        bootstrap.apply_preferences()

        self.assertFalse(theme.scrollback_cleaning())

    def test_environment_beats_the_saved_preference(self):
        preferences.set_value("scrollback", False)

        with mock.patch.object(settings, "SCROLLBACK_FROM_ENV", True), \
                mock.patch.object(settings, "CLEAR_SCROLLBACK", True):
            bootstrap.apply_preferences()

        self.assertTrue(theme.scrollback_cleaning())

    def test_environment_can_switch_it_off(self):
        with mock.patch.object(settings, "SCROLLBACK_FROM_ENV", True), \
                mock.patch.object(settings, "CLEAR_SCROLLBACK", False):
            self.assertFalse(bootstrap.clear_scrollback_enabled())


if __name__ == "__main__":
    unittest.main()
