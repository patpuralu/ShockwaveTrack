"""Username search across public platforms.

Many sites answer ``200 OK`` for profiles that do not exist (login walls,
single page apps, bot protection). Reporting those as "found" would be
wrong, so every platform declares how it can be checked:

* ``status``  - a real 404 means "not found", 200 means "found".
* ``marker``  - 200 for everything, but missing profiles contain a known text.
* ``manual``  - cannot be checked automatically; the URL is returned so the
  profile can be opened by hand.
"""

import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse

from shockwavetr import settings
from shockwavetr.core.history import save_history
from shockwavetr.core.http import friendly_error, get
from shockwavetr.core.validation import validate_username

PLATFORMS = {
    "GitHub": {"url": "https://github.com/{}", "check": "status",
               "pattern": r"[A-Za-z0-9-]{1,39}"},
    "Instagram": {"url": "https://www.instagram.com/{}/", "check": "manual",
                  "pattern": r"[A-Za-z0-9_.]{1,30}"},
    "TikTok": {"url": "https://www.tiktok.com/@{}", "check": "manual"},
    "YouTube": {"url": "https://www.youtube.com/@{}", "check": "status"},
    "Twitch": {"url": "https://www.twitch.tv/{}", "check": "manual",
               "pattern": r"[A-Za-z0-9_]{4,25}"},
    "SoundCloud": {"url": "https://soundcloud.com/{}", "check": "status"},
    "Pinterest": {"url": "https://www.pinterest.com/{}/", "check": "status"},
    "Tumblr": {"url": "https://{}.tumblr.com/", "check": "status",
               "pattern": r"[A-Za-z0-9-]{1,32}"},
    "Reddit": {"url": "https://www.reddit.com/user/{}/", "check": "status",
               "pattern": r"[A-Za-z0-9_-]{3,20}"},
    "X": {"url": "https://x.com/{}", "check": "manual",
          "pattern": r"[A-Za-z0-9_]{1,15}"},
    "LinkedIn": {"url": "https://www.linkedin.com/in/{}/", "check": "manual"},
    "Behance": {"url": "https://www.behance.net/{}", "check": "status"},
    "Medium": {"url": "https://medium.com/@{}", "check": "status"},
    "Flickr": {"url": "https://www.flickr.com/people/{}/", "check": "status"},
    "Dribbble": {"url": "https://dribbble.com/{}", "check": "status"},
    "DeviantArt": {"url": "https://www.deviantart.com/{}", "check": "status"},
    "Steam": {"url": "https://steamcommunity.com/id/{}/", "check": "marker",
              "marker": "The specified profile could not be found",
              "pattern": r"[A-Za-z0-9_-]{2,32}"},
    "Spotify": {"url": "https://open.spotify.com/user/{}", "check": "manual"},
    "Product Hunt": {"url": "https://www.producthunt.com/@{}", "check": "status"},
    "Quora": {"url": "https://www.quora.com/profile/{}", "check": "status"},
    "Telegram": {"url": "https://t.me/{}", "check": "manual",
                 "pattern": r"[A-Za-z0-9_]{5,32}"},
    "Snapchat": {"url": "https://www.snapchat.com/add/{}", "check": "status"},
}

STATUSES = ("found", "not_found", "unknown", "manual", "skipped")


def _host(url):
    """Host name without a leading ``www.``."""
    host = (urlparse(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def classify_response(config, requested_url, response):
    """Decide what an HTTP response says about a profile.

    Returns ``(status, reason)``; ``reason`` is None unless the result is
    inconclusive.
    """
    # Redirects to a consent page, login wall or another site prove nothing.
    if _host(response.url) != _host(requested_url):
        return "unknown", f"Redirected to {_host(response.url) or 'another site'}"

    code = response.status_code

    if code in (404, 410):
        return "not_found", None

    if code == 200:
        marker = config.get("marker")

        if marker and marker.lower() in (response.text or "").lower():
            return "not_found", None

        return "found", None

    if code in (401, 403, 429):
        return "unknown", f"Blocked by the site (HTTP {code})"

    return "unknown", f"Unexpected HTTP status {code}"


def check_profile(platform, username):
    """Check one platform. Never raises."""
    config = PLATFORMS[platform]
    url = config["url"].format(username)

    pattern = config.get("pattern")

    if pattern and not re.fullmatch(pattern, username):
        return {"platform": platform, "url": url, "status": "skipped",
                "reason": "Username format is not valid on this platform"}

    if config["check"] == "manual":
        return {"platform": platform, "url": url, "status": "manual",
                "reason": "Cannot be verified automatically; open the URL"}

    try:
        response = get(url, timeout=settings.USERNAME_CHECK_TIMEOUT, retries=0)
    except Exception as error:
        return {"platform": platform, "url": url, "status": "unknown",
                "reason": friendly_error(error)}

    status, reason = classify_response(config, url, response)

    result = {"platform": platform, "url": url, "status": status,
              "http_status": response.status_code}

    if reason:
        result["reason"] = reason

    return result


def search_username(username, progress=None):
    """Search one username on every configured platform.

    ``progress(done, total, result)`` is called from the calling thread each
    time a platform finishes, which lets a UI draw a progress bar.
    """
    username = username.strip()

    if not validate_username(username):
        raise ValueError(f"Invalid username: {username}")

    workers = max(1, min(settings.MAX_USERNAME_WORKERS, len(PLATFORMS)))
    results = []

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [executor.submit(check_profile, platform, username) for platform in PLATFORMS]

        for done, future in enumerate(as_completed(futures), 1):
            result = future.result()
            results.append(result)

            if progress:
                progress(done, len(futures), result)

    results.sort(key=lambda item: item["platform"].lower())

    summary = {
        "username": username,
        "platforms_checked": len(results),
        **{status: sum(item["status"] == status for item in results)
           for status in STATUSES},
        "results": results,
    }

    save_history("username_search", username, summary)

    return summary


def search_usernames(usernames, progress=None):
    """Search several usernames (comma separated string or list)."""
    if isinstance(usernames, str):
        usernames = usernames.split(",")

    cleaned = []

    for username in usernames:
        username = username.strip()

        if username and username not in cleaned:
            cleaned.append(username)

    if not cleaned:
        raise ValueError("No usernames were provided.")

    if len(cleaned) > settings.MAX_USERNAMES_PER_SEARCH:
        raise ValueError(
            f"Too many usernames (maximum {settings.MAX_USERNAMES_PER_SEARCH})."
        )

    results = {}

    for username in cleaned:
        try:
            results[username] = search_username(username, progress)
        except ValueError as error:
            results[username] = {"error": str(error)}

    return results
