"""Command line interface tests."""

import contextlib
import io
import json
import unittest
from pathlib import Path
from unittest import mock

from shockwavetr import cli, settings
from shockwavetr.core import history, preferences
from shockwavetr.modules.ip_lookup import IPLookupError
from shockwavetr.ui import menu, theme
from tests.support import UITestCase

IP = {"ip": "8.8.8.8", "country": "ñ", "city": "Mountain View"}


class CLITestCase(UITestCase):

    def run_cli(self, *argv):
        """Returns (exit code, stdout, stderr). Rich output is in self.output()."""
        out, err = io.StringIO(), io.StringIO()

        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(list(argv))

        return code, out.getvalue(), err.getvalue()


class TestParsing(unittest.TestCase):

    def test_flags_work_before_and_after_the_command(self):
        for argv in (["--json", "ip", "8.8.8.8"], ["ip", "8.8.8.8", "--json"]):
            with self.subTest(argv=argv):
                self.assertTrue(cli.build_parser().parse_args(argv).json)

    def test_flag_given_before_command_is_not_overwritten(self):
        args = cli.build_parser().parse_args(["--no-history", "domain", "example.com"])

        self.assertTrue(args.no_history)

    def test_output_flag(self):
        args = cli.build_parser().parse_args(["ip", "8.8.8.8", "-o", "out.md"])

        self.assertEqual(args.output, "out.md")

    def test_invalid_history_category_is_rejected(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            cli.build_parser().parse_args(["history", "../../etc"])


class TestJSONOutput(CLITestCase):

    def test_json_is_valid_and_clean(self):
        with mock.patch.object(cli, "run_lookup", return_value=IP) as lookup:
            code, out, _ = self.run_cli("ip", "8.8.8.8", "--json")

        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), IP)
        self.assertNotIn("\x1b", out)
        self.assertEqual(self.output(), "")  # nothing drawn besides the JSON
        lookup.assert_called_once_with("ip", "8.8.8.8", None)

    def test_username_arguments_are_joined(self):
        with mock.patch.object(cli, "run_lookup", return_value={}) as lookup:
            self.run_cli("username", "alice", "bob,carol", "--json")

        self.assertEqual(lookup.call_args[0][:2], ("username", "alice,bob,carol"))

    def test_phone_region_is_forwarded(self):
        with mock.patch.object(cli, "run_lookup", return_value={}) as lookup:
            self.run_cli("phone", "612345678", "--region", "ES", "--json")

        self.assertEqual(lookup.call_args[0], ("phone", "612345678", "ES"))

    def test_name_options_are_forwarded(self):
        with mock.patch.object(cli, "run_lookup", return_value={}) as lookup:
            self.run_cli("name", "Jane Doe", "--location", "Valencia", "--keywords", "a,b", "--json")

        self.assertEqual(lookup.call_args[1], {"context": None, "location": "Valencia", "keywords": "a,b"})

    def test_real_phone_lookup_end_to_end(self):
        code, out, _ = self.run_cli("phone", "+34 612 345 678", "--json", "--no-history")

        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["region_code"], "ES")


class TestHumanOutput(CLITestCase):

    def test_human_output_uses_the_rich_renderer(self):
        with mock.patch.object(cli, "run_lookup", return_value=IP):
            code, out, _ = self.run_cli("ip", "8.8.8.8")

        self.assertEqual(code, 0)
        self.assertEqual(out, "")
        self.assertIn("IP LOOKUP", self.output())
        self.assertIn("Mountain View", self.output())

    def test_no_color_flag(self):
        self.use_console(color=True)

        with mock.patch.object(cli, "run_lookup", return_value=IP):
            self.run_cli("ip", "8.8.8.8", "--no-color")

        self.assertNotIn("38;", self.output())

    def test_saved_theme_is_applied(self):
        preferences.set_value("theme", "mono")

        with mock.patch.object(cli, "run_lookup", return_value=IP):
            self.run_cli("ip", "8.8.8.8")

        self.assertEqual(theme.current_theme(), "mono")


class TestErrors(CLITestCase):

    def test_errors_go_to_stderr_with_exit_code_1(self):
        with mock.patch.object(cli, "run_lookup", side_effect=IPLookupError("nope")):
            code, out, err = self.run_cli("ip", "10.0.0.1")

        self.assertEqual((code, out), (1, ""))
        self.assertIn("nope", err)

    def test_unexpected_errors_hide_traceback_unless_debug(self):
        with mock.patch.object(cli, "run_lookup", side_effect=RuntimeError("kaboom")):
            code, _, err = self.run_cli("ip", "8.8.8.8")
            self.assertEqual(code, 1)
            self.assertIn("kaboom", err)
            self.assertNotIn("Traceback", err)

            with self.assertRaises(RuntimeError):
                self.run_cli("ip", "8.8.8.8", "--debug")

    def test_json_and_output_need_a_command(self):
        for flags in (["--json"], ["-o", "x.json"]):
            with self.subTest(flags=flags):
                code, _, err = self.run_cli(*flags)

                self.assertEqual(code, 2)
                self.assertIn("need a command", err)

    def test_keyboard_interrupt(self):
        with mock.patch.object(cli, "run_lookup", side_effect=KeyboardInterrupt):
            code, _, err = self.run_cli("ip", "8.8.8.8")

        self.assertEqual(code, 130)
        self.assertIn("Interrupted", err)


class TestVersion(unittest.TestCase):

    def test_version_is_always_2_0(self):
        self.assertEqual(settings.APP_VERSION, "2.0")

    def test_version_flag(self):
        out = io.StringIO()

        with self.assertRaises(SystemExit), contextlib.redirect_stdout(out):
            cli.main(["--version"])

        self.assertEqual(out.getvalue().strip(), "ShockwaveTR 2.0")


class TestIPAndDoctor(CLITestCase):

    def test_ip_without_a_target(self):
        with mock.patch.object(cli, "run_lookup", return_value=IP) as lookup:
            code, _, _ = self.run_cli("ip", "--json")

        self.assertEqual(code, 0)
        self.assertEqual(lookup.call_args[0][:2], ("ip", None))

    def test_doctor_json_and_exit_code(self):
        good = {"checks": [], "summary": {"ok": 3, "warn": 1, "bad": 0}}
        broken = {"checks": [], "summary": {"ok": 2, "warn": 0, "bad": 1}}

        with mock.patch.object(cli, "run_lookup", return_value=good):
            code, out, _ = self.run_cli("doctor", "--json")
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["summary"]["ok"], 3)

        with mock.patch.object(cli, "run_lookup", return_value=broken):
            self.assertEqual(self.run_cli("doctor", "--json")[0], 1)

    def test_doctor_human_output(self):
        data = {"checks": [{"name": "Python", "state": "ok", "detail": "3.12"}],
                "summary": {"ok": 1, "warn": 0, "bad": 0}}

        with mock.patch.object(cli, "run_lookup", return_value=data):
            self.run_cli("doctor")

        self.assertIn("DIAGNOSTICS", self.output())


class TestSearchCommand(CLITestCase):

    def test_detects_the_kind(self):
        cases = {
            ("8.8.8.8",): ("ip", "8.8.8.8"),
            ("https://Example.com/x",): ("domain", "example.com"),
            ("Jane", "Doe"): ("name", "Jane Doe"),
            ("@alice",): ("username", "alice"),
        }

        for target, expected in cases.items():
            with self.subTest(target=target), mock.patch.object(cli, "run_lookup", return_value={}) as lookup:
                self.run_cli("search", *target, "--json")

                self.assertEqual(lookup.call_args[0][:2], expected)

    def test_phone_without_country_code_needs_a_region(self):
        code, _, err = self.run_cli("search", "612345678", "--json")

        self.assertEqual(code, 1)
        self.assertIn("--region", err)

        code, out, _ = self.run_cli("search", "612345678", "--region", "ES", "--json", "--no-history")

        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["region_code"], "ES")

    def test_guesses_are_explained_on_stderr(self):
        with mock.patch.object(cli, "run_lookup", return_value={}):
            _, _, err = self.run_cli("search", "alice")

        self.assertIn("Treated as a username", err)

    def test_unusable_target(self):
        code, _, err = self.run_cli("search", "###")

        self.assertEqual(code, 1)
        self.assertIn("error:", err)


class TestOutputFile(CLITestCase):

    def test_markdown_and_json_files(self):
        folder = Path(self.tmp.name)

        with mock.patch.object(cli, "run_lookup", return_value=IP):
            code, _, err = self.run_cli("ip", "8.8.8.8", "-o", str(folder / "r.md"))
            self.assertEqual(code, 0)
            self.assertIn("Saved to", err)

            self.run_cli("ip", "8.8.8.8", "--json", "--output", str(folder / "nested" / "r.json"))

        self.assertTrue((folder / "r.md").read_text(encoding="utf-8").startswith("# ShockwaveTR report"))
        self.assertEqual(json.loads((folder / "nested" / "r.json").read_text(encoding="utf-8")), IP)


class TestHistoryCommand(CLITestCase):

    def test_no_history_flag_prevents_saving(self):
        self.run_cli("phone", "+34 612 345 678", "--no-history", "--json")

        self.assertEqual(history.load_history("phone_lookup"), [])

    def test_history_is_saved_listed_and_cleared(self):
        self.run_cli("phone", "+34 612 345 678", "--json")
        self.assertEqual(len(history.load_history("phone_lookup")), 1)

        _, out, _ = self.run_cli("history", "phone_lookup", "--json")
        self.assertEqual(len(json.loads(out)["phone_lookup"]), 1)

        self.run_cli("history")
        self.assertIn("+34 612 345 678", self.output())

        code, _, _ = self.run_cli("history", "--clear", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(history.load_history("phone_lookup"), [])

    def test_empty_history_message(self):
        self.run_cli("history")

        self.assertIn("No history entries", self.output())


class TestMenuLaunch(CLITestCase):

    def test_no_command_starts_the_menu(self):
        with mock.patch.object(menu, "run") as run:
            self.assertEqual(self.run_cli()[0], 0)

        run.assert_called_once_with(show_splash_screen=True)

    def test_no_splash_flag(self):
        with mock.patch.object(menu, "run") as run:
            self.run_cli("--no-splash")

        run.assert_called_once_with(show_splash_screen=False)

    def test_interrupting_the_menu_exits_130(self):
        with mock.patch.object(menu, "run", side_effect=KeyboardInterrupt):
            self.assertEqual(self.run_cli()[0], 130)


if __name__ == "__main__":
    unittest.main()
