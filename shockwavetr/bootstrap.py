"""Apply saved preferences at start-up.

Precedence for every setting: command line flag > environment variable >
saved preference > built-in default.
"""

from shockwavetr import settings
from shockwavetr.core import history, preferences
from shockwavetr.ui import theme


def apply_preferences():
    """Set the theme and history state from the environment and saved prefs."""
    prefs = preferences.load()

    mode = settings.COLOR_MODE_ENV or prefs.get("theme") or "normal"
    theme.set_theme(mode if mode in theme.THEMES else "normal")

    if not settings.HISTORY_FROM_ENV and prefs.get("history") is not None:
        history.set_enabled(prefs["history"])

    theme.set_scrollback_cleaning(clear_scrollback_enabled())


def splash_enabled():
    """Whether to show the big logo when the menu starts."""
    if settings.SPLASH_FROM_ENV:
        return settings.SPLASH_ENABLED

    saved = preferences.get("splash")

    return True if saved is None else bool(saved)


def clear_scrollback_enabled():
    """Whether clearing a page also wipes the terminal's scrollback."""
    if settings.SCROLLBACK_FROM_ENV:
        return settings.CLEAR_SCROLLBACK

    saved = preferences.get("scrollback")

    return True if saved is None else bool(saved)
