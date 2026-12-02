"""IP geolocation client (ipwho.is), shared by the IP and domain modules."""

from shockwavetr.core.http import friendly_error, get

GEOIP_URL = "https://ipwho.is/"


class GeoIPError(Exception):
    """Raised when the geolocation service cannot answer."""


def fetch_geoip(ip):
    """Return the raw ipwho.is record for an IP address."""
    try:
        response = get(f"{GEOIP_URL}{ip}")
        response.raise_for_status()
        data = response.json()
    except Exception as error:
        raise GeoIPError(
            f"Geolocation service request failed: {friendly_error(error)}"
        ) from error

    if not data.get("success"):
        raise GeoIPError(
            data.get("message") or "No information was found for this IP."
        )

    return data
