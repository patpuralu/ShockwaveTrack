"""Single key presses, so a menu option works without pressing ENTER.

``read_key`` returns the character typed, or one of the names ``enter``,
``esc``, ``eof`` or ``other`` (arrow and function keys). Ctrl+C raises
KeyboardInterrupt. It only works on a real terminal: callers check
``available()`` and fall back to ``input()`` otherwise (pipes, tests).
"""

import os
import sys


def available():
    """True when stdin is a terminal we can read single keys from."""
    try:
        return sys.stdin.isatty()
    except (AttributeError, ValueError):
        return False


def _read_raw_posix():
    import select
    import termios
    import tty

    fd = sys.stdin.fileno()
    previous = termios.tcgetattr(fd)

    try:
        # cbreak (not raw): no echo, no line buffering, but Ctrl+C still raises.
        tty.setcbreak(fd)
        data = os.read(fd, 1)

        if data == b"\x1b":
            # Arrow keys send ESC [ A ...: swallow the rest so it isn't read as typing.
            more = False

            while select.select([fd], [], [], 0.03)[0]:
                os.read(fd, 16)
                more = True

            return "other" if more else "esc"

        if data and data[0] >= 0xC0:  # start of a multi-byte UTF-8 character
            extra = 1 if data[0] < 0xE0 else 2 if data[0] < 0xF0 else 3
            data += os.read(fd, extra)

        return data.decode("utf-8", "ignore")
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, previous)


def _read_raw_windows():
    import msvcrt

    char = msvcrt.getwch()

    if char in ("\x00", "\xe0"):  # arrow / function key: a second code follows
        msvcrt.getwch()
        return "other"

    if char == "\x03":
        raise KeyboardInterrupt

    return char


def read_key():
    """Block until a key is pressed and return it (see module docstring)."""
    raw = _read_raw_windows() if os.name == "nt" else _read_raw_posix()

    if raw in ("\r", "\n"):
        return "enter"

    if raw in ("\x04", "\x1a"):
        return "eof"

    if raw == "\x1b":
        return "esc"

    return raw or "other"
