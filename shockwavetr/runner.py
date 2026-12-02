"""Run any lookup by kind. Shared by the menu and the command line."""

from shockwavetr.modules.diagnostics import run_checks
from shockwavetr.modules.domain_lookup import lookup_domain
from shockwavetr.modules.ip_lookup import lookup_ip
from shockwavetr.modules.name_search import search_name
from shockwavetr.modules.network_info import get_network_info, get_public_ip
from shockwavetr.modules.phone_lookup import lookup_phone
from shockwavetr.modules.username_search import search_usernames


def run_lookup(kind, value=None, region=None, progress=None, **extra):
    """Run the lookup for ``kind`` and return its raw result."""
    if kind == "ip":
        if not value or not str(value).strip():
            value = get_public_ip()

            if not value:
                raise ValueError(
                    "Could not detect your public IP address. Are you offline? Type an IP instead."
                )

        return lookup_ip(value)

    if kind == "phone":
        return lookup_phone(value, region)

    if kind == "domain":
        return lookup_domain(value)

    if kind == "username":
        return search_usernames(value, progress=progress)

    if kind == "name":
        return search_name(value, **extra)

    if kind == "network":
        return get_network_info()

    if kind == "doctor":
        return run_checks()

    raise ValueError(f"Unknown lookup: {kind}")
