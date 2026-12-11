"""Colour themes, the shared console and icons.

Every colour in the interface is a *semantic* style (``sw.ok``, ``sw.bad``...),
so a theme only has to redefine that small set. Status is never conveyed by
colour alone: each state also has its own icon and label.
"""

import os

from rich.console import Console
from rich.theme import Theme

PAGE_WIDTH = 100
MIN_WIDTH = 40

_BASE = {
    "sw.value": "default",
    "sw.title": "bold #f72585",
}

THEMES = {
    "normal": {
        "sw.accent": "bold #c77dff", "sw.accent2": "#4cc9f0",
        "sw.ok": "bold #57cc99", "sw.bad": "bold #ff6b6b", "sw.warn": "#ffd166",
        "sw.info": "#6cb4ff", "sw.muted": "#7d7d8c", "sw.label": "#9a9ab0",
        "sw.link": "underline #6cb4ff", "sw.border": "#7b2cbf",
    },
    # Red-green colour blindness: blue / orange pair (Okabe-Ito palette).
    "protanopia": {
        "sw.accent": "bold #b9a3ff", "sw.accent2": "#f4f4ff",
        "sw.ok": "bold #56b4e9", "sw.bad": "bold #e69f00", "sw.warn": "#f0e442",
        "sw.info": "#cc79a7", "sw.muted": "#8a8a99", "sw.label": "#a5a5b8",
        "sw.link": "underline #56b4e9", "sw.border": "#6b5fb5",
    },
    "deuteranopia": {
        "sw.accent": "bold #b9a3ff", "sw.accent2": "#f4f4ff",
        "sw.ok": "bold #56b4e9", "sw.bad": "bold #e69f00", "sw.warn": "#f0e442",
        "sw.info": "#cc79a7", "sw.muted": "#8a8a99", "sw.label": "#a5a5b8",
        "sw.link": "underline #56b4e9", "sw.border": "#6b5fb5",
    },
    # Blue-yellow colour blindness: keep red / green, avoid blue vs yellow.
    "tritanopia": {
        "sw.accent": "bold #ff8fb8", "sw.accent2": "#f4f4ff",
        "sw.ok": "bold #2ec4b6", "sw.bad": "bold #ff4d6d", "sw.warn": "#ff9f1c",
        "sw.info": "#e5989b", "sw.muted": "#8a8a99", "sw.label": "#a5a5b8",
        "sw.link": "underline #2ec4b6", "sw.border": "#b5446e",
    },
    # No colour at all: weight and underline only.
    "mono": {
        "sw.accent": "bold", "sw.accent2": "bold", "sw.ok": "bold", "sw.bad": "bold reverse",
        "sw.warn": "italic", "sw.info": "underline", "sw.muted": "dim", "sw.label": "dim",
        "sw.link": "underline", "sw.border": "default",
    },
}

GRADIENTS = {
    "normal": ["#f72585", "#d946ef", "#a855f7", "#7c3aed"],
}

DESCRIPTIONS = {
    "normal": "Shockwave purple",
    "protanopia": "Red-green safe (blue / orange)",
    "deuteranopia": "Red-green safe (blue / orange)",
    "tritanopia": "Blue-yellow safe (teal / red)",
    "mono": "No colour: bold, dim and underline",
}

GLYPHS = {
    "ok": "✔", "bad": "✖", "warn": "▲", "info": "●", "manual": "↗",
    "skip": "–", "unknown": "?", "arrow": "›", "dot": "·", "bullet": "•",
}

ASCII_GLYPHS = {
    "ok": "+", "bad": "x", "warn": "!", "info": "*", "manual": ">",
    "skip": "-", "unknown": "?", "arrow": ">", "dot": "-", "bullet": "*",
}

_current = "normal"
_clean_scrollback = True

# Erase saved lines (scrollback), erase the screen, move the cursor home.
WIPE_SEQUENCE = "\x1b[3J\x1b[H\x1b[2J"


def _styles(mode):
    return {**_BASE, **THEMES[mode]}


def make_console(**kwargs):
    """Create a console that uses the active theme."""
    console = Console(theme=Theme(_styles(_current)), highlight=False, **kwargs)
    console._sw_pushed = False

    return console


console = make_console()


def set_console(new_console):
    """Replace the shared console (used by tests and ``--no-color``)."""
    global console
    console = new_console
    return console


def current_theme():
    return _current


def set_theme(mode):
    """Switch theme. Returns False for an unknown name."""
    global _current

    if mode not in THEMES:
        return False

    _current = mode

    if getattr(console, "_sw_pushed", False):
        console.pop_theme()

    console.push_theme(Theme(_styles(mode)))
    console._sw_pushed = True

    return True


def gradient():
    """Gradient colours for the title, or None."""
    return GRADIENTS.get(_current)


def set_color(enabled):
    """Turn colour on or off. ``None`` restores automatic detection."""
    if enabled is None:
        console.no_color = bool(os.environ.get("NO_COLOR"))
    else:
        console.no_color = not enabled


def unicode_ok():
    encoding = (console.encoding or "utf-8").lower()
    return "utf" in encoding and not getattr(console, "legacy_windows", False)


def glyph(name):
    """Icon for a state, with an ASCII fallback for limited terminals."""
    return (GLYPHS if unicode_ok() else ASCII_GLYPHS)[name]


def page_width():
    """Content width: the terminal width, capped for readability."""
    return max(MIN_WIDTH, min(console.width, PAGE_WIDTH))


def swatch(mode):
    """A row of coloured dots previewing a theme (works for any theme)."""
    from rich.text import Text

    styles = _styles(mode)
    text = Text()

    for name in ("sw.accent", "sw.ok", "sw.bad", "sw.warn", "sw.info"):
        text.append("● ", style=styles[name])

    return text


def set_scrollback_cleaning(enabled):
    """Choose whether clear_screen() also erases the scrollback."""
    global _clean_scrollback
    _clean_scrollback = bool(enabled)


def scrollback_cleaning():
    return _clean_scrollback


def clear_screen():
    """Start a fresh page. Does nothing when output is not a terminal.

    ``Console.clear()`` only blanks the visible screen, so scrolling up still
    shows earlier pages. This also erases the scrollback buffer.
    """
    console_ = console

    if not console_.is_terminal:
        return

    if not _clean_scrollback:
        console_.clear()
        return

    if getattr(console_, "legacy_windows", False):
        os.system("cls")  # old consoles ignore ANSI; cls empties the whole buffer
        return

    console_.file.write(WIPE_SEQUENCE)
    console_.file.flush()

    if os.name == "nt":
        # Windows consoles differ in how much of the ANSI sequence they honour; cls is the sure way.
        os.system("cls")
