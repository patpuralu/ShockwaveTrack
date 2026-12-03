"""Launcher tests.

The Linux launcher is really executed. The Windows one cannot be run outside
Windows, so it is checked statically against the rules cmd.exe is known to
apply (escaping, line endings, encoding, labels).
"""

import os
import re
import shutil
import subprocess
import unittest
from pathlib import Path

from shockwavetr.ui import branding

ROOT = Path(__file__).resolve().parent.parent
SH = ROOT / "run_linux.sh"
BAT_BYTES = (ROOT / "run_windows.bat").read_bytes()
BAT = BAT_BYTES.decode("ascii").replace("\r\n", "\n")

ART = [line.rstrip() for line in branding.block(branding.TITLE)]
ART_WIDTH = max(len(line) for line in ART)                 # the widest row decides the visual centre
INDENT = " " * 4
TAGLINE = "PUBLIC INFORMATION     NETWORK ANALYSIS     OSINT"
CREDIT = "@CODE BY PATPURALU"
COLOUR_VARS = {"C1", "C2", "C3", "C4", "CM", "CA", "CB", "RST"}


def column_centre(line):
    text = line.strip()

    return line.index(text) + len(text) / 2


def expected_art_centre():
    return len(INDENT) + ART_WIDTH / 2


class TestWindowsLauncher(unittest.TestCase):

    def test_file_is_plain_ascii_with_crlf_only(self):
        self.assertEqual(sum(b > 127 for b in BAT_BYTES), 0, "non-ASCII bytes break cmd on other code pages")
        self.assertEqual(BAT_BYTES.count(b"\n"), BAT_BYTES.count(b"\r\n"), "every line must end in CRLF")
        self.assertNotIn(b"\t", BAT_BYTES)
        self.assertTrue(BAT.startswith("@ECHO OFF\n"))

    def banner_lines(self):
        return [line for line in BAT.splitlines() if line.startswith("echo(%C")]

    def test_art_lines_print_exactly_the_apps_banner(self):
        lines = self.banner_lines()[:4]
        self.assertEqual(len(lines), 4)

        for index, (line, art) in enumerate(zip(lines, ART)):
            match = re.fullmatch(rf"echo\(%C{index + 1}%(.*)%RST%", line)
            self.assertIsNotNone(match, line)

            printed = re.sub(r"\^(.)", r"\1", match.group(1))      # cmd drops each escaping caret

            self.assertEqual(printed, INDENT + art)

    def test_every_special_character_is_escaped(self):
        for line in self.banner_lines():
            body = re.sub(r"%[A-Z0-9]+%", "", line[len("echo("):])

            self.assertNotRegex(body, r"(?<!\^)[|<>&]", f"unescaped cmd operator in: {line}")

    def test_only_known_colour_variables_are_used(self):
        used = set(re.findall(r"%([A-Za-z0-9_]+)%", BAT.replace("%~dp0", "")))

        self.assertLessEqual(used - {"ESC"}, COLOUR_VARS)

    def test_blank_lines_use_echo_paren_not_a_bare_echo(self):
        # A bare "echo" prints "ECHO is off." instead of an empty line.
        for line in BAT.splitlines():
            self.assertNotRegex(line, r"^\s*echo\s*$")
            self.assertNotRegex(line, r"^\s*echo\.$")

    def test_comments_contain_no_cmd_operators(self):
        for line in BAT.splitlines():
            if line.lower().startswith("rem "):
                self.assertNotRegex(line, r"[|<>&^%]", f"special character in a comment: {line}")

    def test_taglines_and_title(self):
        centre = len(INDENT) + ART_WIDTH // 2

        self.assertIn(f"%CM%{' ' * (centre - len(TAGLINE) // 2)}{TAGLINE}%RST%", BAT)
        self.assertIn(f"%CA%{' ' * (centre - len(CREDIT) // 2)}{CREDIT}%RST%", BAT)
        self.assertIn(f"%CB%{' ' * (centre - len('WINDOWS LAUNCHER') // 2)}WINDOWS LAUNCHER%RST%", BAT)

    def test_text_is_centred_on_the_art(self):
        for text in (TAGLINE, CREDIT, "WINDOWS LAUNCHER"):
            line = next(x for x in BAT.splitlines() if text in x)
            printed = re.sub(r"%[A-Z0-9]+%", "", line[len("echo("):])

            self.assertAlmostEqual(column_centre(printed), expected_art_centre(), delta=0.5)

    def test_labels_exist_for_every_call_and_goto(self):
        labels = set(re.findall(r"^:(\w+)", BAT, re.M))
        used = set(re.findall(r"(?:call|goto) :?(\w+)", BAT)) - {"eof"}

        self.assertLessEqual(used, labels)

    def test_colour_is_optional_and_guarded(self):
        self.assertIn("NO_COLOR", BAT)
        self.assertIn('findstr /C:"Version 10.0"', BAT)          # ANSI needs Windows 10+
        self.assertIn("if not defined ESC goto :eof", BAT)        # a failed ESC capture leaves it plain

    def test_it_still_runs_the_app_the_same_way(self):
        self.assertIn('-m shockwavetr %*', BAT)
        self.assertIn("requirements.txt", BAT)
        self.assertIn("exit /b 0", BAT)


@unittest.skipUnless(os.name == "posix" and shutil.which("bash"), "needs bash on a POSIX system")
class TestLinuxLauncher(unittest.TestCase):

    def banner(self, **env):
        base = {"PATH": os.environ["PATH"], "HOME": os.environ.get("HOME", "/tmp")}
        result = subprocess.run(["bash", "-c", "source ./run_linux.sh; banner"], cwd=ROOT,
                                env={**base, **env}, capture_output=True, text=True, timeout=20, check=True)

        return result.stdout

    def test_script_is_valid_bash_and_executable(self):
        subprocess.run(["bash", "-n", str(SH)], check=True)

        self.assertTrue(os.access(SH, os.X_OK))
        self.assertTrue(SH.read_text(encoding="utf-8").startswith("#!/usr/bin/env bash\n"))

    def test_plain_output_is_the_apps_banner_exactly(self):
        lines = self.banner(NO_COLOR="1").splitlines()
        printed = [line.rstrip() for line in lines[1:5]]

        self.assertEqual(printed, [INDENT + art for art in ART])
        self.assertIn(TAGLINE, lines[6])
        self.assertIn(CREDIT, lines[8])
        self.assertIn("LINUX LAUNCHER", lines[10])

    def test_backslashes_pipes_and_angle_brackets_survive(self):
        out = self.banner(NO_COLOR="1")

        for fragment in ("\\/ ___/", "| /| /", ",<", "_\\ \\/"):
            self.assertIn(fragment, out)

    def test_text_is_centred_on_the_art(self):
        lines = self.banner(NO_COLOR="1").splitlines()

        for index in (6, 8, 10):
            self.assertAlmostEqual(column_centre(lines[index]), expected_art_centre(), delta=0.5)

    def test_no_escape_codes_when_not_a_terminal(self):
        self.assertNotIn("\x1b", self.banner(TERM="xterm-256color", COLORTERM="truecolor"))

    def test_no_color_beats_force_color(self):
        self.assertNotIn("\x1b", self.banner(NO_COLOR="1", FORCE_COLOR="1", TERM="xterm"))

    def test_dumb_terminal_gets_no_colour(self):
        self.assertNotIn("\x1b", self.banner(FORCE_COLOR="1", TERM="dumb"))

    def test_truecolour_gradient(self):
        out = self.banner(FORCE_COLOR="1", COLORTERM="truecolor", TERM="xterm-256color")

        for rgb in ("247;37;133", "217;70;239", "168;85;247", "124;58;237"):
            self.assertIn(f"\x1b[38;2;{rgb}m", out)

        self.assertEqual(out.count("\x1b[0m"), 7)               # 4 art lines + 3 text lines, each reset

    def test_256_colour_gradient(self):
        out = self.banner(FORCE_COLOR="1", TERM="xterm-256color")

        if "\x1b[38;5;198m" not in out:
            self.skipTest("terminfo for xterm-256color is not installed here")

        for code in ("198", "171", "135", "99"):
            self.assertIn(f"\x1b[38;5;{code}m", out)

    def test_16_colour_fallback(self):
        out = self.banner(FORCE_COLOR="1", TERM="linux")

        self.assertIn("\x1b[95m", out)
        self.assertNotIn("38;5;", out)
        self.assertNotIn("38;2;", out)

    def test_sourcing_the_script_does_not_run_it(self):
        # main() must only run when the script is executed, never when it is sourced.
        out = self.banner(NO_COLOR="1")

        self.assertNotIn("Creating virtual environment", out)
        self.assertNotIn("[ERROR]", out)


if __name__ == "__main__":
    unittest.main()
