"""Application settings.

Every value can be overridden with an environment variable (or a ``.env``
file in the project root / current directory).
"""

import os
from pathlib import Path

from dotenv import load_dotenv

from shockwavetr import __author__, __version__

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_DIR.parent

load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(Path.cwd() / ".env")

APP_NAME = "ShockwaveTR"
APP_VERSION = __version__
AUTHOR = __author__

PLACEHOLDER_KEYS = {"", "YOUR_API_KEY", "YOUR_API_KEY_HERE"}


def _env_int(name, default, minimum=1):
    """Read a positive integer from the environment."""
    try:
        value = int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default

    return value if value >= minimum else default


def _env_bool(name, default):
    """Read a boolean flag from the environment."""
    raw = os.getenv(name)

    if raw is None:
        return default

    return raw.strip().lower() not in ("0", "false", "no", "off", "")


def _env_key(name):
    """Read an API key, ignoring the placeholder from ``.env.example``."""
    value = os.getenv(name, "").strip()
    return "" if value in PLACEHOLDER_KEYS else value


# API keys
WHOISXML_API_KEY = _env_key("WHOISXML_API_KEY")

# HTTP
REQUEST_TIMEOUT = _env_int("SHOCKWAVE_TIMEOUT", 15)
MAX_RETRIES = _env_int("SHOCKWAVE_RETRIES", 2, minimum=0)

# Username search
USERNAME_CHECK_TIMEOUT = _env_int("SHOCKWAVE_USERNAME_TIMEOUT", 10)
MAX_USERNAME_WORKERS = _env_int("SHOCKWAVE_USERNAME_WORKERS", 20)
MAX_USERNAMES_PER_SEARCH = 10

# History. Results are stored locally in plain text; set
# SHOCKWAVE_HISTORY=off to disable it completely.
HISTORY_ENABLED = _env_bool("SHOCKWAVE_HISTORY", True)
HISTORY_MAX_ENTRIES = _env_int("SHOCKWAVE_HISTORY_MAX", 200)


def _is_checkout():
    return (PROJECT_ROOT / "pyproject.toml").exists()


def _default_history_dir():
    """Use ./history in a source checkout, ~/.shockwavetr otherwise."""
    if _is_checkout():
        return PROJECT_ROOT / "history"

    return Path.home() / ".shockwavetr" / "history"


def _default_data_dir():
    """Preferences and saved reports live here."""
    if _is_checkout():
        return PROJECT_ROOT / "data"

    return Path.home() / ".shockwavetr"


HISTORY_DIR = os.getenv("SHOCKWAVE_HISTORY_DIR") or str(_default_history_dir())
HISTORY_FROM_ENV = "SHOCKWAVE_HISTORY" in os.environ

# Saved preferences (theme, splash...) and exported reports.
DATA_DIR = os.getenv("SHOCKWAVE_HOME") or str(_default_data_dir())
CONFIG_PATH = str(Path(DATA_DIR) / "config.json")
REPORTS_DIR = os.getenv("SHOCKWAVE_REPORTS_DIR") or str(Path(DATA_DIR) / "reports")

# Interface. An explicit environment value beats the saved preference.
COLOR_MODE_ENV = os.getenv("SHOCKWAVE_COLOR_MODE", "").strip().lower() or None
SPLASH_ENABLED = _env_bool("SHOCKWAVE_SPLASH", True)
SPLASH_FROM_ENV = "SHOCKWAVE_SPLASH" in os.environ

# Clearing a page also erases the terminal's scrollback, so scrolling up never shows old pages.
CLEAR_SCROLLBACK = _env_bool("SHOCKWAVE_CLEAR_SCROLLBACK", True)
SCROLLBACK_FROM_ENV = "SHOCKWAVE_CLEAR_SCROLLBACK" in os.environ
