"""Local search history (one JSON file per category).

History is stored in plain text on this machine. Disable it with
``SHOCKWAVE_HISTORY=off`` or the ``--no-history`` command line flag.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from shockwavetr import settings
from shockwavetr.core.logger import logger

CATEGORIES = (
    "ip_lookup",
    "phone_lookup",
    "domain_lookup",
    "username_search",
    "name_search",
)

# History files written by v2.0 (old name -> new name).
LEGACY_NAMES = {
    "ip_tracker": "ip_lookup",
    "phone_tracker": "phone_lookup",
    "username_tracker": "username_search",
}

_enabled = None


def set_enabled(value):
    """Enable or disable history for this process."""
    global _enabled
    _enabled = bool(value)


def is_enabled():
    """Return whether history is currently enabled."""
    return settings.HISTORY_ENABLED if _enabled is None else _enabled


def history_dir():
    """Directory where history files live."""
    return Path(settings.HISTORY_DIR)


def _safe_type(search_type):
    """Reduce a category name to a safe file stem."""
    cleaned = "".join(
        character
        for character in str(search_type).lower()
        if character.isalnum() or character in ("_", "-")
    )

    return LEGACY_NAMES.get(cleaned, cleaned)


def _path_for(search_type):
    safe_type = _safe_type(search_type)
    return (safe_type, history_dir() / f"{safe_type}.json") if safe_type else (None, None)


def _read_entries(file_path):
    """Read a history file. A corrupt file is moved aside, never lost."""
    if not file_path.exists():
        return []

    try:
        with file_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except json.JSONDecodeError:
        backup = file_path.with_suffix(".corrupt")
        logger.warning("History file %s is corrupt; moved to %s", file_path, backup)

        try:
            os.replace(file_path, backup)
        except OSError:
            pass

        return []
    except OSError as error:
        logger.warning("Could not read %s: %s", file_path, error)
        return []

    return data if isinstance(data, list) else []


def save_history(search_type, query, results):
    """Append an entry to the history of a category.

    Returns True when saved, False when disabled or on error.
    """
    if not is_enabled():
        return False

    safe_type, file_path = _path_for(search_type)

    if not safe_type:
        safe_type = "general"
        file_path = history_dir() / "general.json"

    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "type": safe_type,
        "query": str(query),
        "results": results,
    }

    try:
        history_dir().mkdir(parents=True, exist_ok=True)

        entries = _read_entries(file_path)
        entries.append(entry)
        entries = entries[-settings.HISTORY_MAX_ENTRIES:]

        temporary_path = file_path.with_name(f"{file_path.name}.{os.getpid()}.tmp")

        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(entries, file, indent=4, ensure_ascii=False, default=str)

        try:
            os.chmod(temporary_path, 0o600)
        except OSError:
            pass

        os.replace(temporary_path, file_path)

        return True

    except (OSError, TypeError, ValueError) as error:
        logger.warning("Could not save search history: %s", error)
        return False


def load_history(search_type):
    """Load the history of one category (newest entry last)."""
    safe_type, file_path = _path_for(search_type)

    if not safe_type:
        return []

    return _read_entries(file_path)


def clear_history(search_type=None):
    """Delete one category or every history file. Returns True on success."""
    try:
        if search_type:
            safe_type, file_path = _path_for(search_type)

            if not safe_type:
                return False

            file_path.unlink(missing_ok=True)
            return True

        if history_dir().exists():
            for file_path in history_dir().glob("*.json"):
                file_path.unlink()

        return True

    except OSError as error:
        logger.warning("Could not clear history: %s", error)
        return False
