"""Shared test helpers: an isolated UI environment."""

import io
import tempfile
import unittest
from unittest import mock

from shockwavetr import settings
from shockwavetr.core import history
from shockwavetr.ui import theme


class UITestCase(unittest.TestCase):
    """Runs every test with a private console, data directory and theme."""

    width = 100
    height = 40

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        for patch in (
            mock.patch.object(settings, "HISTORY_DIR", f"{self.tmp.name}/history"),
            mock.patch.object(settings, "CONFIG_PATH", f"{self.tmp.name}/config.json"),
            mock.patch.object(settings, "REPORTS_DIR", f"{self.tmp.name}/reports"),
            mock.patch.object(history, "_enabled", True),
        ):
            patch.start()
            self.addCleanup(patch.stop)

        self.original_console = theme.console
        self.original_theme = theme.current_theme()
        self.addCleanup(self.restore_ui)

        theme.set_theme("normal")
        self.use_console()

    def restore_ui(self):
        theme.set_console(self.original_console)
        theme.set_theme(self.original_theme)
        theme.set_scrollback_cleaning(True)

    def use_console(self, width=None, color=False, encoding=None, height=None):
        """Install a recording console and return its buffer."""
        stream = io.StringIO()

        if encoding:
            stream = io.TextIOWrapper(io.BytesIO(), encoding=encoding, errors="replace")

        theme.set_console(theme.make_console(
            file=stream, width=width or self.width, height=height or self.height,
            force_terminal=color, color_system="truecolor" if color else None,
            # Rich calls a redirected Windows stdout a "legacy console", which would switch the icons to
            # ASCII on a Windows CI runner. The tests state their terminal explicitly instead.
            legacy_windows=False,
        ))
        self.stream = stream

        return stream

    def output(self):
        """Everything printed to the test console so far."""
        if isinstance(self.stream, io.TextIOWrapper):
            self.stream.flush()
            return self.stream.buffer.getvalue().decode(self.stream.encoding, "replace")

        return self.stream.getvalue()
