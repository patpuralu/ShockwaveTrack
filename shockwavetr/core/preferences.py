"""Saved user preferences (theme, splash screen...). Stored as JSON."""

import json
import os
from pathlib import Path

from shockwavetr import settings
from shockwavetr.core.logger import logger

DEFAULTS = {
    "theme": None,         # None = use the default theme
    "history": None,       # None = use SHOCKWAVE_HISTORY / default (on)
    "splash": None,        # None = use SHOCKWAVE_SPLASH / default (on)
    "scrollback": None,    # None = use SHOCKWAVE_CLEAR_SCROLLBACK / default (on)
    "notice_ack": False,   # the responsible-use notice was accepted
    "last_region": "",     # last region code typed for phone numbers
}


def _path():
    return Path(settings.CONFIG_PATH)


def load():
    """Return the saved preferences merged over the defaults."""
    prefs = dict(DEFAULTS)

    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return prefs
    except (OSError, ValueError) as error:
        logger.warning("Could not read preferences: %s", error)
        return prefs

    if isinstance(data, dict):
        prefs.update({key: value for key, value in data.items() if key in DEFAULTS})

    return prefs


def save(prefs):
    """Write preferences atomically. Returns True on success."""
    path = _path()
    clean = {key: prefs.get(key, DEFAULTS[key]) for key in DEFAULTS}

    try:
        path.parent.mkdir(parents=True, exist_ok=True)

        temporary = path.with_name(f"{path.name}.{os.getpid()}.tmp")
        temporary.write_text(json.dumps(clean, indent=2), encoding="utf-8")
        os.replace(temporary, path)

        return True
    except OSError as error:
        logger.warning("Could not save preferences: %s", error)
        return False


def get(key):
    return load().get(key, DEFAULTS.get(key))


def set_value(key, value):
    """Change one preference and persist it."""
    if key not in DEFAULTS:
        raise KeyError(key)

    prefs = load()
    prefs[key] = value

    return save(prefs)
