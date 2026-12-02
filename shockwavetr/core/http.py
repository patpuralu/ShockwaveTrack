"""HTTP client with retries, and helpers to keep secrets out of errors."""

import re
import threading

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from shockwavetr import settings
from shockwavetr.core.logger import logger

USER_AGENT = (
    f"ShockwaveTR/{settings.APP_VERSION} "
    "(+https://github.com/patpuralu/ShockwaveTrack)"
)

# Hides values of query parameters that look like credentials.
_SECRET_PATTERN = re.compile(
    r"(?i)((?:api[_-]?key|apikey|token|secret|password|key)=)[^&\s'\"]+"
)

_local = threading.local()


def redact(text):
    """Remove API keys and tokens from an error message or URL."""
    return _SECRET_PATTERN.sub(r"\1***", str(text))


def friendly_error(error):
    """A short human description of a request failure (never leaks secrets)."""
    if isinstance(error, requests.exceptions.Timeout):
        return "Timed out"

    if isinstance(error, requests.exceptions.SSLError):
        return "TLS / certificate error"

    if isinstance(error, requests.exceptions.TooManyRedirects):
        return "Too many redirects"

    if isinstance(error, requests.exceptions.ConnectionError):
        text = str(error).lower()

        if any(marker in text for marker in ("name resolution", "getaddrinfo", "nodename nor servname",
                                              "name or service not known", "temporary failure")):
            return "Could not resolve the host name (offline?)"

        return "Could not connect"

    return redact(error)[:120]


def create_session(retries=None):
    """Create an HTTP session. ``retries=0`` disables retrying."""
    if retries is None:
        retries = settings.MAX_RETRIES

    session = requests.Session()

    retry_config = Retry(
        total=retries,
        connect=retries,
        read=retries,
        backoff_factor=0.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "HEAD"],
        respect_retry_after_header=True,
    )

    adapter = HTTPAdapter(
        max_retries=retry_config,
        pool_maxsize=max(10, settings.MAX_USERNAME_WORKERS),
    )

    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update({"User-Agent": USER_AGENT})

    return session


def _session(retries):
    """Return a per-thread session (requests.Session is not guaranteed
    to be thread-safe)."""
    cache = getattr(_local, "sessions", None)

    if cache is None:
        cache = _local.sessions = {}

    if retries not in cache:
        cache[retries] = create_session(retries)

    return cache[retries]


def get(url, params=None, headers=None, timeout=None, retries=None,
        allow_redirects=True):
    """Perform a GET request."""
    logger.debug("GET %s", redact(url))

    return _session(retries).get(
        url,
        params=params,
        headers=headers,
        timeout=timeout or settings.REQUEST_TIMEOUT,
        allow_redirects=allow_redirects,
    )
