"""Work out what kind of thing a pasted string is (IP, domain, phone...)."""

import re
from collections import namedtuple

from shockwavetr.core.validation import (
    extract_domain,
    validate_domain,
    validate_ip,
    validate_name,
    validate_username,
)

Detection = namedtuple("Detection", "kind value note needs_region")

KINDS = ("ip", "domain", "phone", "username", "name")

# Explicit prefixes win over guessing: ``domain:foo.bar``, ``user:jdoe``...
PREFIXES = {
    "ip": "ip",
    "domain": "domain",
    "phone": "phone",
    "tel": "phone",
    "user": "username",
    "username": "username",
    "name": "name",
}

# Any 2-letter ending is a country code; these are the common longer ones.
COMMON_TLDS = {
    "com", "net", "org", "edu", "gov", "mil", "int", "info", "biz", "name", "pro",
    "dev", "app", "io", "ai", "xyz", "online", "site", "tech", "cloud", "shop",
    "store", "blog", "page", "link", "live", "life", "work", "club", "top", "icu",
    "wiki", "news", "email", "studio", "design", "agency", "digital", "network",
}

EMAIL_PATTERN = re.compile(r"[^@\s]+@([^@\s]+\.[^@\s]+)")
PHONE_PATTERN = re.compile(r"\+?[\d\s().\-]{6,}")


def _looks_like_tld(label):
    return (
        label in COMMON_TLDS
        or (len(label) == 2 and label.isalpha())
        or label.startswith("xn--")
    )


def detect_target(text):
    """Guess the kind of ``text``. Raises ValueError when it is unusable."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Nothing to search: type an IP, domain, phone, username or name.")

    text = text.strip()

    prefix, _, rest = text.partition(":")

    if prefix.lower() in PREFIXES and rest.strip() and "//" not in rest[:2]:
        kind = PREFIXES[prefix.lower()]
        value = rest.strip()

        return Detection(kind, value, None, kind == "phone" and not value.startswith("+"))

    if validate_ip(text):
        return Detection("ip", text, None, False)

    email = EMAIL_PATTERN.fullmatch(text)

    if email and validate_domain(email.group(1)):
        local = text.rsplit("@", 1)[0]
        return Detection(
            "domain", email.group(1).lower(),
            f"Email address: the domain was looked up ('{local}' was not).", False,
        )

    if "://" in text or "/" in text:
        host = extract_domain(text)

        if validate_ip(host):
            return Detection("ip", host, None, False)

        if validate_domain(host):
            return Detection("domain", host, None, False)

        raise ValueError(f"Could not find a valid host in: {text}")

    digits = re.sub(r"\D", "", text)

    if PHONE_PATTERN.fullmatch(text) and 7 <= len(digits) <= 15:
        return Detection("phone", text, None, not text.startswith("+"))

    if text.startswith("@") and validate_username(text[1:]):
        return Detection("username", text[1:], None, False)

    if re.search(r"\s", text):
        if validate_name(text):
            return Detection("name", text, None, False)

        raise ValueError("That does not look like a name.")

    if validate_domain(text):
        if _looks_like_tld(text.rsplit(".", 1)[-1].lower()):
            return Detection("domain", extract_domain(text), None, False)

        if validate_username(text):
            return Detection(
                "username", text,
                "Treated as a username (unrecognised domain ending). "
                f"Use 'domain:{text}' to look it up as a domain.", False,
            )

    if validate_username(text):
        return Detection(
            "username", text,
            "Treated as a username. Use 'name:' for a person's name.", False,
        )

    if validate_name(text):
        return Detection("name", text, None, False)

    raise ValueError(f"Could not work out what '{text}' is. Try a prefix like 'domain:'.")
