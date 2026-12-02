"""Domain intelligence: DNS, hosting, TLS certificate, email security, WHOIS."""

import re
import socket
import ssl
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from shockwavetr import settings
from shockwavetr.core import dns_tools
from shockwavetr.core.geoip import GeoIPError, fetch_geoip
from shockwavetr.core.history import save_history
from shockwavetr.core.http import get, redact
from shockwavetr.core.validation import extract_domain, validate_domain

WHOIS_API_URL = "https://www.whoisxmlapi.com/whoisserver/WhoisService"
DNS_RECORD_TYPES = ("A", "AAAA", "MX", "NS", "TXT", "CNAME", "SOA")
TLS_TIMEOUT = 5
MAX_SAN_ENTRIES = 25


def resolve_domain(domain):
    """Resolve IPv4 and IPv6 addresses with the system resolver."""
    addresses = {"ipv4": [], "ipv6": []}

    try:
        records = socket.getaddrinfo(domain, None, socket.AF_UNSPEC, socket.SOCK_STREAM)
    except socket.gaierror:
        return addresses

    for record in records:
        ip = record[4][0]
        key = "ipv6" if ":" in ip else "ipv4"

        if ip not in addresses[key]:
            addresses[key].append(ip)

    return addresses


def get_server_information(ip):
    """Retrieve approximate hosting information for an IP."""
    if not ip:
        return {}

    try:
        data = fetch_geoip(ip)
    except GeoIPError:
        return {}

    connection = data.get("connection") or {}
    timezone_data = data.get("timezone") or {}

    return {
        "country": data.get("country"),
        "city": data.get("city"),
        "region": data.get("region"),
        "isp": connection.get("isp"),
        "organization": connection.get("org"),
        "asn": connection.get("asn"),
        "timezone": timezone_data.get("id"),
    }


def get_whois_information(domain):
    """Retrieve registration data from WHOISXML (needs an API key)."""
    if not settings.WHOISXML_API_KEY:
        return {
            "available": False,
            "message": "WHOISXML API key not configured (see .env.example).",
        }

    try:
        response = get(
            WHOIS_API_URL,
            params={
                "apiKey": settings.WHOISXML_API_KEY,
                "domainName": domain,
                "outputFormat": "JSON",
            },
        )
        response.raise_for_status()
        data = response.json()
    except Exception as error:
        # Request errors include the URL, and therefore the API key.
        return {"available": False, "message": redact(error)}

    if data.get("ErrorMessage"):
        message = data["ErrorMessage"].get("msg") or "WHOIS request rejected."
        return {"available": False, "message": redact(message)}

    record = data.get("WhoisRecord") or {}
    registry = record.get("registryData") or {}
    registrar = record.get("registrarName") or record.get("registrar")

    if isinstance(registrar, dict):
        registrar = registrar.get("name")

    return {
        "available": True,
        "registrar": registrar,
        "creation_date": record.get("createdDate") or registry.get("createdDate"),
        "expiration_date": record.get("expiresDate") or registry.get("expiresDate"),
        "updated_date": record.get("updatedDate") or registry.get("updatedDate"),
    }


def get_dns_records(domain, resolver=None):
    """Common DNS records, queried in parallel. {} if dnspython is missing."""
    resolver = resolver or dns_tools.make_resolver()

    if resolver is None:
        return {}

    with ThreadPoolExecutor(max_workers=len(DNS_RECORD_TYPES)) as executor:
        futures = {
            record_type: executor.submit(dns_tools.query, resolver, domain, record_type)
            for record_type in DNS_RECORD_TYPES
        }

    return {record_type: future.result() for record_type, future in futures.items()}


def get_dmarc_records(domain, resolver=None):
    """TXT records published at ``_dmarc.<domain>``."""
    resolver = resolver or dns_tools.make_resolver()
    return dns_tools.query(resolver, f"_dmarc.{domain}", "TXT")


def _unquote_txt(text):
    """DNS TXT answers come as '"part1" "part2"'; join the parts."""
    parts = re.findall(r'"((?:[^"\\]|\\.)*)"', text)
    return "".join(parts) if parts else text.strip('"')


def analyze_email_security(txt_records, dmarc_records):
    """Summarise SPF and DMARC from raw TXT answers.

    The ``assessment`` fields are a quick reading of the published policy,
    not an audit of the mail setup.
    """
    spf_record = next(
        (_unquote_txt(r) for r in txt_records if "v=spf1" in _unquote_txt(r).lower()), None
    )
    spf = {"present": bool(spf_record), "record": spf_record, "policy": None, "assessment": None}

    if spf_record:
        match = re.search(r"(?<!\S)([+\-~?]?)all(?!\S)", spf_record.lower())
        qualifier = match.group(1) if match else None
        spf["policy"] = f"{qualifier or '+'}all" if match else None
        spf["assessment"] = {
            "-": "strict: unlisted senders are rejected",
            "~": "soft fail: unlisted senders are flagged",
            "?": "neutral: no statement about unlisted senders",
            "": "permissive: anyone may send",
            "+": "permissive: anyone may send",
            None: "no 'all' mechanism found",
        }[qualifier]

    dmarc_record = next(
        (_unquote_txt(r) for r in dmarc_records if "v=dmarc1" in _unquote_txt(r).lower()), None
    )
    dmarc = {"present": bool(dmarc_record), "record": dmarc_record, "policy": None,
             "assessment": None, "reports_to": None}

    if dmarc_record:
        tags = {}

        for part in dmarc_record.split(";"):
            if "=" in part:
                key, _, value = part.partition("=")
                tags[key.strip().lower()] = value.strip()

        policy = tags.get("p", "").lower() or None
        dmarc["policy"] = policy
        dmarc["reports_to"] = tags.get("rua")
        dmarc["assessment"] = {
            "reject": "strict: failing mail is rejected",
            "quarantine": "moderate: failing mail goes to spam",
            "none": "monitoring only: nothing is blocked",
        }.get(policy, "policy not recognised")

    return {"spf": spf, "dmarc": dmarc}


def _flatten_name(entries):
    """``((('commonName', 'x'),), ...)`` -> {'commonName': 'x'}"""
    return {key: value for group in entries or () for key, value in group}


def _to_iso(timestamp):
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat(timespec="seconds")


def get_tls_info(host, port=443, timeout=TLS_TIMEOUT, context=None):
    """Read the TLS certificate a server presents.

    Connects to the host (like opening it in a browser). A certificate that
    fails verification is reported as invalid together with the reason.
    """
    context = context or ssl.create_default_context()

    try:
        with socket.create_connection((host, port), timeout=timeout) as sock:
            with context.wrap_socket(sock, server_hostname=host) as tls:
                cert = tls.getpeercert()
                version = tls.version()
    except ssl.SSLCertVerificationError as error:
        return {"available": True, "valid": False,
                "error": getattr(error, "verify_message", None) or str(error)}
    except (OSError, ssl.SSLError) as error:
        return {"available": False, "message": f"No TLS service answered on port {port}: {error}"}

    subject = _flatten_name(cert.get("subject"))
    issuer = _flatten_name(cert.get("issuer"))
    not_before = ssl.cert_time_to_seconds(cert["notBefore"])
    not_after = ssl.cert_time_to_seconds(cert["notAfter"])
    names = [value for kind, value in cert.get("subjectAltName", ()) if kind == "DNS"]

    return {
        "available": True,
        "valid": True,
        "subject": subject.get("commonName") or (names[0] if names else None),
        "issuer": issuer.get("organizationName") or issuer.get("commonName"),
        "not_before": _to_iso(not_before),
        "not_after": _to_iso(not_after),
        "days_left": int((not_after - datetime.now(timezone.utc).timestamp()) // 86400),
        "alt_names": names[:MAX_SAN_ENTRIES],
        "alt_names_total": len(names),
        "tls_version": version,
    }


def lookup_domain(domain):
    """Perform a complete domain lookup. Accepts a domain or a URL."""
    domain = extract_domain(domain)

    if not validate_domain(domain):
        raise ValueError("Invalid domain name.")

    resolver = dns_tools.make_resolver()

    # Independent network calls run side by side.
    with ThreadPoolExecutor(max_workers=5) as executor:
        addresses_future = executor.submit(resolve_domain, domain)
        whois_future = executor.submit(get_whois_information, domain)
        dns_future = executor.submit(get_dns_records, domain, resolver)
        dmarc_future = executor.submit(get_dmarc_records, domain, resolver)
        tls_future = executor.submit(get_tls_info, domain)

        addresses = addresses_future.result()
        primary_ip = (addresses["ipv4"] or addresses["ipv6"] or [None])[0]
        server_information = get_server_information(primary_ip)

        dns_records = dns_future.result()
        email_security = analyze_email_security(
            dns_records.get("TXT", []), dmarc_future.result()
        )

        result = {
            "domain": domain,
            "addresses": addresses,
            "server_information": server_information,
            "whois": whois_future.result(),
            "tls": tls_future.result(),
            "email_security": email_security,
            "dns_records": dns_records,
        }

    save_history("domain_lookup", domain, result)

    return result
