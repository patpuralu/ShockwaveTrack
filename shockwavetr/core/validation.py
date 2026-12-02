"""Input validation and normalisation."""

import ipaddress
import re
from urllib.parse import urlparse

import phonenumbers

USERNAME_PATTERN = re.compile(r"[A-Za-z0-9_.-]{1,64}")
DOMAIN_LABEL_PATTERN = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?")


def validate_ip(value):
    """Check whether a value is a valid IPv4 or IPv6 address."""
    try:
        ipaddress.ip_address(value.strip())
        return True
    except (ValueError, AttributeError):
        return False


def extract_domain(value):
    """Return the host name from a domain, URL or ``user@host`` string.

    ``https://Example.com:8080/path?q=1`` -> ``example.com``
    """
    if not isinstance(value, str):
        return ""

    value = value.strip()

    if "://" in value:
        value = urlparse(value).hostname or ""
    else:
        value = value.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
        value = value.rsplit("@", 1)[-1]

        # Drop a trailing :port (but leave IPv6 literals alone).
        if value.count(":") == 1:
            value = value.split(":", 1)[0]

    return value.strip().rstrip(".").lower()


def validate_domain(value):
    """Validate a domain name (IDNA aware)."""
    if not isinstance(value, str):
        return False

    domain = value.strip().rstrip(".")

    if not domain or len(domain) > 253:
        return False

    try:
        domain = domain.encode("idna").decode("ascii")
    except UnicodeError:
        return False

    labels = domain.split(".")

    if len(labels) < 2:
        return False

    return all(DOMAIN_LABEL_PATTERN.fullmatch(label) for label in labels)


def validate_region(value):
    """Check that a value is a supported ISO 3166 region code (ES, US...)."""
    return (
        isinstance(value, str)
        and value.strip().upper() in phonenumbers.SUPPORTED_REGIONS
    )


def parse_phone(value, region=None):
    """Parse a phone number, raising ValueError with a readable message."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("A phone number must be provided.")

    if region:
        if not validate_region(region):
            raise ValueError(f"Unknown region code: {region}")

        region = region.strip().upper()
    else:
        region = None

    try:
        number = phonenumbers.parse(value.strip(), region)
    except phonenumbers.NumberParseException as error:
        if error.error_type == phonenumbers.NumberParseException.INVALID_COUNTRY_CODE:
            raise ValueError(
                "Missing or invalid country code. Use the international "
                "format (+34 600 000 000) or provide a region code (ES)."
            ) from error

        raise ValueError(f"Could not read the phone number: {error}") from error

    if not (
        phonenumbers.is_possible_number(number)
        and phonenumbers.is_valid_number(number)
    ):
        raise ValueError("Invalid phone number.")

    return number


def validate_phone(value, region=None):
    """Check whether a phone number is valid."""
    try:
        parse_phone(value, region)
        return True
    except ValueError:
        return False


def validate_username(value):
    """Allow common username characters (letters, digits, _ . -)."""
    if not isinstance(value, str):
        return False

    return bool(USERNAME_PATTERN.fullmatch(value.strip()))


def validate_name(value):
    """Check that a name contains useful text."""
    if not isinstance(value, str):
        return False

    value = value.strip()

    return 1 <= len(value) <= 150 and any(c.isalpha() for c in value)
