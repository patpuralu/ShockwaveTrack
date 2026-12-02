"""Local and public network information."""

import ipaddress
import itertools
import os
import re
import socket
import subprocess
import sys

from shockwavetr.core.http import get

MAX_SUBNETS_LISTED = 8


def get_public_ip():
    """Retrieve the public IPv4 address (contacts api.ipify.org)."""
    try:
        response = get("https://api.ipify.org", timeout=10)
        response.raise_for_status()

        public_ip = response.text.strip()
        ipaddress.IPv4Address(public_ip)

        return public_ip
    except Exception:
        return None


def _valid_ipv4(value):
    try:
        ipaddress.IPv4Address(value)
        return True
    except ValueError:
        return False


def parse_gateway_windows(output):
    """Pick the default gateway (lowest metric) from ``route print -4``."""
    candidates = []

    for line in output.splitlines():
        parts = line.split()

        # Destination  Netmask  Gateway  Interface  Metric
        if len(parts) >= 5 and parts[0] == "0.0.0.0" and parts[1] == "0.0.0.0":
            gateway = parts[2]

            if gateway != "0.0.0.0" and _valid_ipv4(gateway):
                metric = int(parts[4]) if parts[4].isdigit() else 9999
                candidates.append((metric, gateway))

    return min(candidates)[1] if candidates else None


def parse_gateway_linux(output):
    """Pick the default gateway (lowest metric) from ``ip route show default``."""
    candidates = []

    for line in output.splitlines():
        match = re.search(r"\bdefault\s+via\s+(\d{1,3}(?:\.\d{1,3}){3})", line)

        if match and _valid_ipv4(match.group(1)):
            metric = re.search(r"\bmetric\s+(\d+)", line)
            candidates.append((int(metric.group(1)) if metric else 0, match.group(1)))

    return min(candidates)[1] if candidates else None


def parse_gateway_macos(output):
    """Read the gateway from ``route -n get default``."""
    match = re.search(r"gateway:\s*(\d{1,3}(?:\.\d{1,3}){3})", output)
    return match.group(1) if match and _valid_ipv4(match.group(1)) else None


def _run(command):
    result = subprocess.run(
        command, capture_output=True, text=True, timeout=8, check=False
    )
    return result.stdout


def get_default_gateway():
    """Detect the default IPv4 gateway."""
    try:
        if os.name == "nt":
            return parse_gateway_windows(_run(["route", "print", "-4"]))

        if sys.platform == "darwin":
            return parse_gateway_macos(_run(["route", "-n", "get", "default"]))

        return parse_gateway_linux(_run(["ip", "route", "show", "default"]))
    except (OSError, subprocess.SubprocessError):
        return None


def describe_network(interface, ip, netmask=None):
    """Describe the IPv4 network an interface address belongs to."""
    info = {
        "interface": interface,
        "ip": ip,
        "netmask": None,
        "cidr": None,
        "network": None,
        "broadcast": None,
        "first_host": None,
        "last_host": None,
        "total_addresses": None,
        "usable_hosts": None,
        "subnets_24_total": None,
        "subnets_24": [],
    }

    if not netmask:
        return info

    try:
        network = ipaddress.IPv4Network(f"{ip}/{netmask}", strict=False)
    except ValueError:
        return info

    info.update(
        netmask=str(network.netmask),
        cidr=network.prefixlen,
        network=str(network.network_address),
        broadcast=str(network.broadcast_address),
        total_addresses=network.num_addresses,
    )

    if network.prefixlen < 24:
        info["subnets_24_total"] = 2 ** (24 - network.prefixlen)
        info["subnets_24"] = [
            str(subnet) for subnet in itertools.islice(network.subnets(new_prefix=24), MAX_SUBNETS_LISTED)
        ]

    if network.prefixlen == 32:  # single host
        info.update(first_host=ip, last_host=ip, usable_hosts=1, broadcast=None)
    elif network.prefixlen == 31:  # point-to-point link (RFC 3021)
        info.update(
            first_host=str(network.network_address),
            last_host=str(network.broadcast_address),
            usable_hosts=2,
        )
    else:
        info.update(
            first_host=str(network.network_address + 1),
            last_host=str(network.broadcast_address - 1),
            usable_hosts=network.num_addresses - 2,
        )

    return info


def parse_ip_addr(output):
    """Parse ``ip -o -4 addr show`` into ``[(interface, ip, netmask)]``."""
    found = []

    for line in output.splitlines():
        match = re.match(r"\d+:\s+(\S+)\s+inet\s+(\d{1,3}(?:\.\d{1,3}){3})/(\d{1,2})", line)

        if not match or match.group(2).startswith("127."):
            continue

        try:
            netmask = str(ipaddress.IPv4Network(f"0.0.0.0/{match.group(3)}").netmask)
        except ValueError:
            continue

        found.append((match.group(1).rstrip(":"), match.group(2), netmask))

    return found


def _interfaces_from_ip_command():
    """Fallback for Linux / Termux when psutil is not installed."""
    if os.name == "nt" or sys.platform == "darwin":
        return []

    try:
        return [describe_network(*item) for item in parse_ip_addr(_run(["ip", "-o", "-4", "addr", "show"]))]
    except (OSError, subprocess.SubprocessError):
        return []


def get_local_interfaces():
    """List local IPv4 interfaces: psutil, then the ``ip`` command, then sockets."""
    interfaces = []

    try:
        import psutil

        for name, addresses in psutil.net_if_addrs().items():
            for entry in addresses:
                if entry.family != socket.AF_INET or entry.address.startswith("127."):
                    continue

                interfaces.append(describe_network(name, entry.address, entry.netmask))
    except Exception:
        interfaces = []

    if interfaces:
        return interfaces

    interfaces = _interfaces_from_ip_command()

    if interfaces:
        return interfaces

    try:
        hostname = socket.gethostname()

        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]

            if ip.startswith("127.") or any(i["ip"] == ip for i in interfaces):
                continue

            interfaces.append(describe_network(hostname, ip))
    except OSError:
        pass

    return interfaces


def get_network_info():
    """Return a complete local and public network report."""
    return {
        "hostname": socket.gethostname(),
        "public_ip": get_public_ip(),
        "gateway": get_default_gateway(),
        "interfaces": get_local_interfaces(),
    }
