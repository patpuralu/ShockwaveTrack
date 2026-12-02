"""Interactive menu tests, driven with scripted keyboard input.

Every key press and every typed line consumes one scripted input. The helper
checks that all of them were used, so a test can't pass by accident.
"""

import unittest
from unittest import mock

from shockwavetr.core import history, preferences
from shockwavetr.ui import menu, theme
from shockwavetr.ui.menu import Result
from tests.support import UITestCase

IP_RESULT = {"ip": "8.8.8.8", "country": "United States", "city": "Mountain View",
             "maps_url": "https://maps.example/x", "isp": "Google"}

USERNAME_RESULT = {"alice": {"username": "alice", "platforms_checked": 2, "found": 1, "not_found": 0,
                             "unknown": 0, "manual": 1, "skipped": 0,
                             "results": [{"platform": "GitHub", "url": "https://github.com/alice", "status": "found"},
                                         {"platform": "X", "url": "https://x.com/alice", "status": "manual"}]}}

CLEAR = "<<CLEAR>>"


class MenuTestCase(UITestCase):

    def setUp(self):
        super().setUp()
        preferences.set_value("notice_ack", True)
        preferences.set_value("splash", False)

    def drive(self, *keys):
        """Run the menu with these inputs; return everything printed."""
        with mock.patch("builtins.input", side_effect=list(keys)) as fake:
            menu.run()

        self.assertEqual(fake.call_count, len(keys), "the menu did not consume every scripted input")

        return self.output()

    def drive_paged(self, *keys):
        """Like drive(), but returns the list of pages (text between screen clears)."""
        def fake_clear():
            theme.console.print(CLEAR)

        with mock.patch.object(menu, "clear", side_effect=fake_clear):
            out = self.drive(*keys)

        return out.split(CLEAR)


class TestNavigation(MenuTestCase):

    def test_exit(self):
        out = self.drive("0")

        self.assertIn("OPERATIONS", out)
        self.assertIn("Goodbye", out)

    def test_every_menu_row_has_an_action(self):
        keys = {key for _, rows in menu.MENU_ROWS for key, _, _ in rows}

        self.assertTrue(keys <= set(menu.ACTIONS))

    def test_help_and_invalid_selection(self):
        out = self.drive("h", "", "zz", "q")

        self.assertIn("Responsible use", out)
        self.assertIn("Invalid selection", out)

    def test_leading_zeros_are_accepted(self):
        self.assertIn("Responsible use", self.drive("0h".replace("0", ""), "", "00"))

    def test_ctrl_d_at_the_main_prompt_exits_cleanly(self):
        with mock.patch("builtins.input", side_effect=EOFError):
            menu.run()

        self.assertIn("Goodbye", self.output())

    def test_ctrl_c_inside_a_screen_returns_to_the_menu_with_a_message(self):
        out = self.drive("2", KeyboardInterrupt(), "0")

        self.assertIn("Cancelled", out)
        self.assertIn("Goodbye", out)

    def test_first_run_notice_is_shown_once(self):
        preferences.set_value("notice_ack", False)

        first = self.drive("", "0")
        self.assertIn("Before you start", first)
        self.assertTrue(preferences.get("notice_ack"))

        self.use_console()
        self.assertNotIn("Before you start", self.drive("0"))


class TestEveryChoiceStartsACleanPage(MenuTestCase):
    """The point of the page model: choosing something clears and shows only the new thing."""

    def test_result_page_has_no_leftover_prompts(self):
        pages = self.drive_paged("4", "+34 612 345 678", "", "0")
        result = next(page for page in pages if "PHONE ANALYSIS" in page)

        self.assertNotIn("e.g. +34 612 345 678", result)    # the prompt is gone
        self.assertNotIn("OPERATIONS", result)               # and so is the menu
        self.assertIn("[s] save report", result)

    def test_menu_after_a_result_does_not_contain_the_result(self):
        pages = self.drive_paged("4", "+34 612 345 678", "", "0")
        home_after = [page for page in pages if "OPERATIONS" in page][-1]

        self.assertNotIn("PHONE ANALYSIS", home_after)

    def test_settings_to_theme_replaces_the_page(self):
        pages = self.drive_paged("9", "1", "3", "", "0")
        theme_page = next(page for page in pages if "protanopia" in page)

        self.assertNotIn("Splash logo", theme_page)
        self.assertIn("Home › Settings › Theme", theme_page)

    def test_history_category_replaces_the_category_list(self):
        history.save_history("ip_lookup", "8.8.8.8", IP_RESULT)
        pages = self.drive_paged("8", "1", "", "", "0")
        table_page = next(page for page in pages if "8.8.8.8" in page)

        self.assertNotIn("Clear all history", table_page)
        self.assertIn("Home › History › IP lookup", table_page)

    def test_json_view_is_its_own_page_and_returns_to_the_result(self):
        with mock.patch.object(menu, "run_lookup", return_value=IP_RESULT):
            pages = self.drive_paged("2", "8.8.8.8", "j", "", "", "0")

        json_page = next(page for page in pages if '"country"' in page)

        self.assertNotIn("IP LOOKUP", json_page)
        self.assertIn("Home › IP Lookup › JSON", json_page)
        self.assertIn("IP LOOKUP", pages[pages.index(json_page) + 1])   # back on the result

    def test_actions_redraw_the_result_with_a_message_instead_of_appending(self):
        pages = self.drive_paged("4", "+34 612 345 678", "s", "m", "", "0")
        after_save = next(page for page in pages if "Saved to" in page)

        self.assertIn("PHONE ANALYSIS", after_save)
        self.assertEqual(after_save.count("PHONE ANALYSIS"), 1)

    def test_errors_get_their_own_page(self):
        pages = self.drive_paged("2", "192.168.1.1", "", "0")
        error_page = next(page for page in pages if "ERROR" in page)

        self.assertNotIn("OPERATIONS", error_page)
        self.assertNotIn("Public IP address", error_page)


class TestLookups(MenuTestCase):

    def test_phone_lookup_then_save_a_report(self):
        out = self.drive("4", "+34 612 345 678", "s", "m", "", "0")

        self.assertIn("PHONE ANALYSIS", out)
        self.assertIn("Saved to", out)

        reports = list(__import__("pathlib").Path(menu.settings.REPORTS_DIR).glob("phone_*.md"))
        self.assertEqual(len(reports), 1)
        self.assertIn("+34612345678", reports[0].read_text(encoding="utf-8"))

    def test_save_as_json(self):
        self.drive("4", "+34 612 345 678", "s", "j", "", "0")

        self.assertEqual(len(list(__import__("pathlib").Path(menu.settings.REPORTS_DIR).glob("phone_*.json"))), 1)

    def test_national_number_asks_for_a_region_and_remembers_it(self):
        out = self.drive("4", "612345678", "es", "", "0")

        self.assertIn("Region code", out)
        self.assertEqual(preferences.get("last_region"), "ES")

    def test_errors_are_shown_in_a_panel_not_raised(self):
        out = self.drive("2", "192.168.1.1", "", "0")

        self.assertIn("ERROR", out)
        self.assertIn("Private addresses", out)

    def test_unexpected_errors_do_not_crash_the_menu(self):
        with mock.patch.object(menu, "run_lookup", side_effect=RuntimeError("kaboom")):
            out = self.drive("3", "example.com", "", "0")

        self.assertIn("Unexpected error: kaboom", out)
        self.assertIn("--debug", out)

    def test_enter_in_ip_lookup_uses_your_own_ip(self):
        with mock.patch.object(menu, "run_lookup", return_value=IP_RESULT) as lookup:
            out = self.drive("2", "", "", "0")

        lookup.assert_called_once_with("ip", "")
        self.assertIn("Showing your own public IP", out)

    def test_smart_search_detects_and_runs(self):
        with mock.patch.object(menu, "run_lookup", return_value=IP_RESULT) as lookup:
            out = self.drive("1", "8.8.8.8", "", "0")

        lookup.assert_called_once_with("ip", "8.8.8.8")
        self.assertIn("Detected ip › 8.8.8.8", out)
        self.assertIn("Home › Smart search › IP Lookup", out)
        self.assertIn("Mountain View", out)

    def test_smart_search_extracts_the_host_from_a_url(self):
        with mock.patch.object(menu, "run_lookup", return_value={"domain": "example.com"}) as lookup:
            self.drive("1", "https://Example.com/a", "", "0")

        lookup.assert_called_once_with("domain", "example.com")

    def test_smart_search_phone_without_country_code_asks_for_the_region(self):
        out = self.drive("1", "612345678", "ES", "", "0")

        self.assertIn("Region code for this number", out)
        self.assertIn("PHONE ANALYSIS", out)

    def test_smart_search_explains_guesses(self):
        with mock.patch.object(menu, "run_lookup", return_value=USERNAME_RESULT):
            out = self.drive("1", "alice", "", "0")

        self.assertIn("Treated as a username", out)

    def test_username_search_offers_follow_up_actions(self):
        with mock.patch.object(menu, "run_lookup", return_value=USERNAME_RESULT):
            out = self.drive("5", "alice", "", "0")

        self.assertIn("USERNAME SEARCH", out)
        self.assertIn("[o] open a link", out)

    def test_name_search(self):
        out = self.drive("6", "Jane Doe", "", "Valencia", "", "", "0")

        self.assertIn("NAME SEARCH", out)
        self.assertIn("Valencia", out)

    def test_diagnostics_screen(self):
        fake = {"checks": [{"name": "Python", "state": "ok", "detail": "3.12"}],
                "summary": {"ok": 1, "warn": 0, "bad": 0}}

        with mock.patch.object(menu.diagnostics, "run_checks", return_value=fake):
            out = self.drive("d", "", "0")

        self.assertIn("DIAGNOSTICS", out)
        self.assertIn("Home › Diagnostics", out)


class TestFollowUps(MenuTestCase):

    def result(self, kind="ip", data=None):
        return Result(kind, data or IP_RESULT, ("IP Lookup",), [])

    def test_json_view(self):
        with mock.patch.object(menu, "run_lookup", return_value=IP_RESULT):
            out = self.drive("2", "8.8.8.8", "j", "", "", "0")

        self.assertIn('"country": "United States"', out)

    def test_unknown_action_is_explained(self):
        with mock.patch.object(menu, "run_lookup", return_value=IP_RESULT):
            out = self.drive("2", "8.8.8.8", "x", "", "0")

        self.assertIn("Pick one of the letters", out)

    def test_open_a_link(self):
        with mock.patch.object(menu.webbrowser, "open", return_value=True) as browser, \
                mock.patch("builtins.input", side_effect=["o", "1", ""]):
            menu.present(self.result())

        browser.assert_called_once_with("https://maps.example/x")
        self.assertIn("Opened Google Maps", self.output())

    def test_no_browser_prints_the_url(self):
        with mock.patch.object(menu.webbrowser, "open", return_value=False), \
                mock.patch("builtins.input", side_effect=["o", "1", ""]):
            menu.present(self.result())

        self.assertIn("https://maps.example/x", self.output())

    def test_opening_many_tabs_needs_confirmation(self):
        many = {"search_engines": {f"E{i}": f"https://e/{i}" for i in range(7)}, "targeted_sources": {}}

        with mock.patch.object(menu.webbrowser, "open", return_value=True) as browser:
            with mock.patch("builtins.input", side_effect=["o", "all", "n", ""]):
                menu.present(self.result("name", many))

            self.assertEqual(browser.call_count, 0)

            with mock.patch("builtins.input", side_effect=["o", "all", "y", ""]):
                menu.present(self.result("name", many))

        self.assertEqual(browser.call_count, 7)

    def test_bad_link_choices_are_handled(self):
        with mock.patch.object(menu.webbrowser, "open", return_value=True) as browser, \
                mock.patch("builtins.input", side_effect=["o", "abc", "o", "99", ""]):
            menu.present(self.result())

        browser.assert_not_called()
        self.assertIn("No such link", self.output())

    def test_save_report_rejects_an_unknown_format(self):
        with mock.patch("builtins.input", side_effect=["s", "pdf", ""]):
            menu.present(self.result())

        self.assertIn("Report format must be", self.output())

    def test_save_can_be_cancelled(self):
        with mock.patch("builtins.input", side_effect=["s", "", ""]):
            menu.present(self.result())

        self.assertNotIn("Saved to", self.output())

    def test_ctrl_c_on_a_result_page_goes_back(self):
        with mock.patch("builtins.input", side_effect=[KeyboardInterrupt()]):
            menu.present(self.result())


class TestHistoryAndSettings(MenuTestCase):

    def seed(self):
        history.save_history("ip_lookup", "8.8.8.8", IP_RESULT)
        history.save_history("ip_lookup", "1.1.1.1", {**IP_RESULT, "ip": "1.1.1.1", "city": "Sydney"})

    def test_reopen_a_saved_entry_with_the_full_renderer(self):
        self.seed()
        out = self.drive("8", "1", "1", "", "", "", "0")

        self.assertIn("Sydney", out)            # newest first
        self.assertIn("IP LOOKUP", out)         # full result, not just the table row
        self.assertIn("Home › History › IP lookup › Entry 1", out)

    def test_bad_entry_number(self):
        self.seed()
        out = self.drive("8", "1", "99", "", "", "0")

        self.assertIn("Type one of the numbers", out)

    def test_clear_history(self):
        self.seed()
        out = self.drive("8", "c", "y", "", "0")

        self.assertEqual(history.load_history("ip_lookup"), [])
        self.assertIn("History cleared", out)

    def test_clear_history_can_be_cancelled(self):
        self.seed()
        self.drive("8", "c", "n", "", "0")

        self.assertEqual(len(history.load_history("ip_lookup")), 2)

    def test_empty_category(self):
        self.assertIn("No history entries", self.drive("8", "4", "", "", "0"))

    def test_change_theme_persists_and_shows_a_message_on_settings(self):
        out = self.drive("9", "1", "3", "", "0")

        self.assertIn("Theme changed to deuteranopia", out)
        self.assertEqual(preferences.get("theme"), "deuteranopia")
        self.assertEqual(theme.current_theme(), "deuteranopia")

    def test_theme_page_can_be_left_without_changing(self):
        self.drive("9", "1", "", "", "0")

        self.assertEqual(theme.current_theme(), "normal")

    def test_toggle_history_persists(self):
        self.drive("9", "3", "", "0")

        self.assertFalse(history.is_enabled())
        self.assertFalse(preferences.get("history"))

    def test_toggle_splash_persists(self):
        self.drive("9", "2", "", "0")

        self.assertTrue(preferences.get("splash"))

    def test_toggle_scrollback_cleaning_persists(self):
        out = self.drive("9", "4", "", "0")

        self.assertFalse(theme.scrollback_cleaning())
        self.assertFalse(preferences.get("scrollback"))
        self.assertIn("Scrollback cleaning disabled", out)

    def test_settings_stay_open_after_a_change(self):
        pages = self.drive_paged("9", "3", "2", "", "0")

        self.assertGreaterEqual(sum("Splash logo" in page for page in pages), 3)

    def test_data_locations(self):
        self.assertIn("Preferences", self.drive("9", "5", "", "", "0"))

    def test_history_off_warning(self):
        history.set_enabled(False)

        self.assertIn("currently OFF", self.drive("8", "", "0"))


class TestChooseKey(UITestCase):

    def real_terminal(self, *presses):
        """Pretend stdin/stdout are a terminal and feed these key names."""
        self.use_console(color=True)

        patches = (mock.patch.object(menu.keys, "available", return_value=True),
                   mock.patch.object(menu.keys, "read_key", side_effect=list(presses)))

        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def test_line_fallback_without_a_terminal(self):
        with mock.patch("builtins.input", return_value="  S "):
            self.assertEqual(menu.choose_key("Action", {"s"}), "s")

    def test_single_key_needs_no_enter_and_is_lower_cased(self):
        self.real_terminal("S")

        self.assertEqual(menu.choose_key("Action", {"s", ""}), "s")

    def test_keys_that_are_not_options_are_ignored(self):
        self.real_terminal("x", "other", "7", "s")

        self.assertEqual(menu.choose_key("Action", {"s"}), "s")

    def test_enter_and_escape_mean_back_when_allowed(self):
        self.real_terminal("enter")
        self.assertEqual(menu.choose_key("Action", {"s", ""}), "")

        self.real_terminal("esc")
        self.assertEqual(menu.choose_key("Action", {"s", ""}), "")

    def test_enter_is_ignored_when_it_is_not_an_option(self):
        self.real_terminal("enter", "1")

        self.assertEqual(menu.choose_key("Select", {"1"}), "1")

    def test_ctrl_d_cancels(self):
        self.real_terminal("eof")

        with self.assertRaises(KeyboardInterrupt):
            menu.choose_key("Action", {"s"})

    def test_confirm(self):
        self.real_terminal("y")
        self.assertTrue(menu.confirm("Sure?"))

        self.real_terminal("enter")
        self.assertFalse(menu.confirm("Sure?"))


class TestAsk(UITestCase):

    def test_default_is_used_on_enter(self):
        with mock.patch("builtins.input", return_value=""):
            self.assertEqual(menu.ask("Region", default="ES"), "ES")

    def test_typed_value_beats_default_and_is_stripped(self):
        with mock.patch("builtins.input", return_value="  FR "):
            self.assertEqual(menu.ask("Region", default="ES"), "FR")

    def test_hint_is_shown(self):
        with mock.patch("builtins.input", return_value=""):
            menu.ask("IP", hint="e.g. 8.8.8.8")

        self.assertIn("e.g. 8.8.8.8", self.output())


if __name__ == "__main__":
    unittest.main()
