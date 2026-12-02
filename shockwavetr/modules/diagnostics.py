"""Self-checks: dependencies, terminal, data folder and Internet reachability."""

import importlib
import importlib.metadata
import platform
import socket
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from shockwavetr import settings
from shockwavetr.core.http import friendly_error, get
from shockwavetr.ui import theme

MIN_PYTHON = (3, 9)

# (package name on PyPI, import name, optional?)
DEPENDENCIES = (
    ("requests", "requests", False),
    ("phonenumbers", "phonenumbers", False),
    ("dnspython", "dns", False),
    ("python-dotenv", "dotenv", False),
    ("rich", "rich", False),
    ("psutil", "psutil", True),
)

NETWORK_TIMEOUT = 8


def _check(name, state, detail):
    return {"name": name, "state": state, "detail": detail}


def check_python():
    ok = tuple(int(part) for part in platform.python_version_tuple()[:2]) >= MIN_PYTHON
    detail = f"{platform.python_version()} on {platform.system()} {platform.machine()}"

    return _check("Python", "ok" if ok else "bad",
                  detail if ok else f"{detail} (needs {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+)")


def check_dependencies():
    results = []

    for package, module, optional in DEPENDENCIES:
        try:
            importlib.import_module(module)
            version = importlib.metadata.version(package)
            results.append(_check(package, "ok", version))
        except Exception:
            detail = ("optional: network interfaces use a fallback without it"
                      if optional else f"missing: python -m pip install {package}")
            results.append(_check(package, "warn" if optional else "bad", detail))

    return results


def check_terminal():
    console = theme.console
    colors = console.color_system
    unicode_ok = theme.unicode_ok()
    size = console.size
    detail = ", ".join((
        f"{colors} colour" if colors else "no colour",
        "Unicode" if unicode_ok else "ASCII only",
        f"{size.width}x{size.height}",
        "interactive" if console.is_terminal else "not a terminal",
    ))

    good = bool(colors) and unicode_ok
    return _check("Terminal", "ok" if good else "warn", detail)


def check_data_folder():
    folder = Path(settings.DATA_DIR)

    try:
        folder.mkdir(parents=True, exist_ok=True)

        with tempfile.NamedTemporaryFile(dir=folder):
            pass
    except OSError as error:
        return _check("Data folder", "bad", f"{folder}: {error}")

    return _check("Data folder", "ok", f"{folder} is writable")


def check_whois_key():
    if settings.WHOISXML_API_KEY:
        return _check("WHOIS API key", "ok", "configured")

    return _check("WHOIS API key", "warn", "not set (optional: enables WHOIS in domain lookups)")


def _timed(name, action):
    started = time.perf_counter()

    try:
        problem = action()
    except socket.gaierror:
        return _check(name, "bad", "Could not resolve host names (offline, or DNS is blocked)")
    except Exception as error:
        return _check(name, "bad", friendly_error(error))

    if problem:
        return _check(name, "bad", problem)

    return _check(name, "ok", f"{int((time.perf_counter() - started) * 1000)} ms")


def _dns():
    socket.getaddrinfo("example.com", 443)


def _geoip():
    response = get("https://ipwho.is/8.8.8.8", timeout=NETWORK_TIMEOUT, retries=0)
    response.raise_for_status()

    return None if response.json().get("success") else "The service answered with an error"


def _ipify():
    response = get("https://api.ipify.org", timeout=NETWORK_TIMEOUT, retries=0)
    response.raise_for_status()

    return None if response.text.strip() else "Empty answer"


def check_network():
    """Reach DNS and the two web services the lookups depend on (in parallel)."""
    jobs = (
        ("DNS resolution", _dns),
        ("Geolocation (ipwho.is)", _geoip),
        ("Public IP (ipify.org)", _ipify),
    )

    with ThreadPoolExecutor(max_workers=len(jobs)) as executor:
        futures = [executor.submit(_timed, name, action) for name, action in jobs]

    return [future.result() for future in futures]


def run_checks(network=True):
    """Run every check. ``network=False`` skips the Internet ones."""
    checks = [check_python(), *check_dependencies(), check_terminal(),
              check_data_folder(), check_whois_key()]

    if network:
        checks.extend(check_network())

    summary = {state: sum(item["state"] == state for item in checks) for state in ("ok", "warn", "bad")}

    return {"checks": checks, "summary": summary}
