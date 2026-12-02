"""Single-key reader tests."""

import os
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

from shockwavetr.ui import keys

ROOT = str(Path(__file__).resolve().parent.parent)


class TestKeyNames(unittest.TestCase):
    """The mapping from raw characters to key names (any platform)."""

    def read(self, raw):
        with mock.patch.object(keys, "_read_raw_posix", return_value=raw), \
                mock.patch.object(keys, "_read_raw_windows", return_value=raw):
            return keys.read_key()

    def test_named_keys(self):
        self.assertEqual(self.read("\r"), "enter")
        self.assertEqual(self.read("\n"), "enter")
        self.assertEqual(self.read("\x1b"), "esc")
        self.assertEqual(self.read("\x04"), "eof")
        self.assertEqual(self.read("\x1a"), "eof")

    def test_characters_pass_through(self):
        self.assertEqual(self.read("s"), "s")
        self.assertEqual(self.read("é"), "é")

    def test_empty_read_is_other(self):
        self.assertEqual(self.read(""), "other")

    def test_available_is_false_when_stdin_is_not_a_terminal(self):
        with mock.patch.object(sys, "stdin", None):
            self.assertFalse(keys.available())


@unittest.skipUnless(os.name == "posix", "needs a POSIX pseudo-terminal")
class TestRealTerminal(unittest.TestCase):
    """Runs read_key() in a child process attached to a real pty."""

    CODE = (
        "import sys; sys.path.insert(0, {root!r})\n"
        "from shockwavetr.ui import keys\n"
        "print('READY', flush=True)\n"
        "try:\n"
        "    print('KEY=' + repr(keys.read_key()), flush=True)\n"
        "except KeyboardInterrupt:\n"
        "    print('KEY=INTERRUPT', flush=True)\n"
    )

    def press(self, payload):
        import pty
        import select

        pid, fd = pty.fork()

        if pid == 0:
            os.execv(sys.executable, [sys.executable, "-c", self.CODE.format(root=ROOT)])

        seen = b""

        def read_until(marker, timeout):
            nonlocal seen
            end = time.time() + timeout

            while marker not in seen and time.time() < end:
                if select.select([fd], [], [], 0.1)[0]:
                    try:
                        seen += os.read(fd, 1024)
                    except OSError:
                        break

        try:
            read_until(b"READY", 10)
            time.sleep(0.4)                      # let the child switch the tty to cbreak mode
            os.write(fd, payload)
            read_until(b"KEY=", 10)
            time.sleep(0.1)
        finally:
            os.close(fd)
            os.waitpid(pid, 0)

        text = seen.decode("utf-8", "replace")

        return text.split("KEY=")[1].split()[0] if "KEY=" in text else None

    def test_plain_key_needs_no_enter(self):
        self.assertEqual(self.press(b"x"), "'x'")

    def test_enter(self):
        self.assertEqual(self.press(b"\r"), "'enter'")

    def test_escape(self):
        self.assertEqual(self.press(b"\x1b"), "'esc'")

    def test_arrow_keys_are_swallowed_whole(self):
        self.assertEqual(self.press(b"\x1b[A"), "'other'")

    def test_ctrl_c_raises_keyboard_interrupt(self):
        self.assertEqual(self.press(b"\x03"), "INTERRUPT")

    def test_ctrl_d(self):
        self.assertEqual(self.press(b"\x04"), "'eof'")

    def test_utf8_character(self):
        self.assertEqual(self.press("é".encode()), "'é'")


if __name__ == "__main__":
    unittest.main()
