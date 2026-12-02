"""Small DNS helpers shared by the IP and domain modules."""

DNS_TIMEOUT = 5


def make_resolver(timeout=DNS_TIMEOUT):
    """Create a dnspython resolver, or None when dnspython is missing."""
    try:
        import dns.resolver
    except ImportError:
        return None

    resolver = dns.resolver.Resolver()
    resolver.lifetime = timeout
    resolver.timeout = timeout

    return resolver


def query(resolver, name, record_type):
    """Return the text of every answer, or [] on any DNS failure."""
    if resolver is None:
        return []

    try:
        import dns.exception

        return [answer.to_text() for answer in resolver.resolve(name, record_type)]
    except (dns.exception.DNSException, OSError):
        return []


def reverse_lookup(ip, timeout=3):
    """PTR record of an IP address (without the trailing dot), or None."""
    resolver = make_resolver(timeout)

    if resolver is None:
        return None

    try:
        import dns.reversename

        name = dns.reversename.from_address(str(ip))
    except Exception:
        return None

    answers = query(resolver, name, "PTR")

    return answers[0].rstrip(".") if answers else None
