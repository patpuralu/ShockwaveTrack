"""Public IP address lookup."""

import ipaddress
from datetime import datetime, timedelta
from datetime import timezone as dt_timezone

from shockwavetr.core.dns_tools import reverse_lookup
from shockwavetr.core.geoip import GeoIPError, fetch_geoip
from shockwavetr.core.history import save_history


class IPLookupError(Exception):
    """Raised when an IP lookup cannot be completed."""


def _explain_non_global(address):
    """Return a readable reason why an address cannot be looked up."""
    if address.is_loopback:
        return "Loopback addresses belong to this machine, not to the Internet."

    if address.is_private:
        return "Private addresses are only meaningful inside a local network."

    if address.is_multicast:
        return "Multicast addresses do not identify a single host."

    return "This module only supports public IP addresses."


def lookup_ip(target_ip):
    """Retrieve public information about an IP address.

    Geolocation is approximate (usually city level or worse) and does not
    identify a person's exact physical location.
    """
    try:
        address = ipaddress.ip_address(target_ip.strip())
    except (ValueError, AttributeError):
        raise IPLookupError("Invalid IP address.") from None

    # is_global is True for IPv4 multicast, which has no single location.
    if not address.is_global or address.is_multicast:
        raise IPLookupError(_explain_non_global(address))

    try:
        data = fetch_geoip(address)
    except GeoIPError as error:
        raise IPLookupError(str(error)) from error

    latitude = data.get("latitude")
    longitude = data.get("longitude")

    maps_url = None

    if latitude is not None and longitude is not None:
        maps_url = f"https://www.google.com/maps/@{latitude},{longitude},8z"

    connection = data.get("connection") or {}

    offset = (data.get("timezone") or {}).get("offset")
    local_time = None

    if isinstance(offset, (int, float)):
        local_time = (datetime.now(dt_timezone.utc) + timedelta(seconds=offset)).strftime("%Y-%m-%d %H:%M")

    timezone = data.get("timezone") or {}
    flag = data.get("flag") or {}

    result = {
        "ip": str(address),
        "type": data.get("type"),
        "country": data.get("country"),
        "country_code": data.get("country_code"),
        "city": data.get("city"),
        "continent": data.get("continent"),
        "continent_code": data.get("continent_code"),
        "region": data.get("region"),
        "region_code": data.get("region_code"),
        "latitude": latitude,
        "longitude": longitude,
        "maps_url": maps_url,
        "is_eu": data.get("is_eu"),
        "postal": data.get("postal"),
        "calling_code": data.get("calling_code"),
        "capital": data.get("capital"),
        "borders": data.get("borders"),
        "flag": flag.get("emoji"),
        "asn": connection.get("asn"),
        "organization": connection.get("org"),
        "isp": connection.get("isp"),
        "domain": connection.get("domain"),
        "reverse_dns": reverse_lookup(address),
        "timezone_id": timezone.get("id"),
        "timezone_abbreviation": timezone.get("abbr"),
        "timezone_is_dst": timezone.get("is_dst"),
        "timezone_offset": timezone.get("offset"),
        "timezone_utc": timezone.get("utc"),
        "local_time": local_time,
    }

    save_history("ip_lookup", str(address), result)

    return result
