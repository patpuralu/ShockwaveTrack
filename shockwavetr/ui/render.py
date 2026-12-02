"""Rich renderers: one per module result.

All data that comes from outside (DNS records, API answers...) is wrapped in
``Text`` objects, never interpolated into markup, so it can't break the layout.
"""

from contextlib import contextmanager

from rich import box
from rich.console import Group
from rich.padding import Padding
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.style import Style
from rich.table import Table
from rich.text import Text

from shockwavetr.ui import theme
from shockwavetr.ui.theme import glyph

LABEL_WIDTH = 14
SIDE_BY_SIDE_MIN = 92
MAX_DNS_VALUES = 8


# ---------------------------------------------------------------- primitives

def emit(*parts):
    """Print renderables at the page width, centred in wide terminals."""
    width = theme.page_width()
    total = theme.console.width
    left = max(0, (total - width) // 2)
    right = max(0, total - width - left)

    theme.console.print(Padding(Group(*parts), (0, right, 0, left)))


def empty():
    return Text("—", style="sw.muted")


def is_empty(value):
    return value is None or value == "" or value == [] or value == {}


def value_text(value, style="sw.value"):
    """Any value as display text."""
    if is_empty(value):
        return empty()

    if isinstance(value, Text):
        return value

    if isinstance(value, bool):
        text = "Yes" if value else "No"
    elif isinstance(value, (list, tuple)):
        text = ", ".join(map(str, value))
    elif isinstance(value, dict):
        text = ", ".join(f"{key}: {item}" for key, item in value.items())
    else:
        text = str(value)

    return Text(text, style=style)


def link_text(url, label=None):
    """A URL (or a short label for it), clickable where hyperlinks work."""
    text = Text(str(label or url), style="sw.link", overflow="fold")
    text.stylize(Style(link=str(url)))

    return text


def kv_table(rows, hide_empty=False):
    """Two-column label/value grid. Rows: (label, value[, style])."""
    grid = Table.grid(padding=(0, 2), expand=True)
    grid.add_column(style="sw.label", width=LABEL_WIDTH, no_wrap=True)
    grid.add_column(ratio=1, overflow="fold")

    shown = 0

    for row in rows:
        label, value = row[0], row[1]
        style = row[2] if len(row) > 2 else "sw.value"

        if hide_empty and is_empty(value):
            continue

        grid.add_row(Text(label), value_text(value, style))
        shown += 1

    if not shown:
        grid.add_row(Text(""), empty())

    return grid


def section(title, body, expand=True):
    return Panel(
        body, title=Text(title, style="sw.accent"), title_align="left",
        border_style="sw.border", box=box.ROUNDED, padding=(0, 1), expand=expand,
    )


def headline(title, lines, badge=None):
    """The main panel at the top of a result."""
    body = [line if isinstance(line, Text) else Text(line, style="sw.muted") for line in lines]

    return Panel(
        Group(*body), title=Text(title.upper(), style="sw.title"), title_align="left",
        subtitle=badge, subtitle_align="right",
        border_style="sw.accent", box=box.ROUNDED, padding=(0, 1),
    )


def pair(left, right):
    """Two panels side by side when there is room, stacked otherwise."""
    if theme.page_width() < SIDE_BY_SIDE_MIN:
        return Group(left, right)

    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(ratio=1)
    grid.add_column(ratio=1)
    grid.add_row(left, right)

    return grid


def note(text):
    """A muted footnote. Padding (not a leading space) keeps wrapped lines aligned."""
    return Padding(Text(text, style="sw.muted"), (0, 1))


def badge(state, label=None):
    """Icon + label. Colour is secondary: the icon carries the meaning."""
    styles = {
        "ok": "sw.ok", "bad": "sw.bad", "warn": "sw.warn", "info": "sw.accent2",
        "skip": "sw.muted", "unknown": "sw.warn", "manual": "sw.accent2", "muted": "sw.muted",
    }
    icons = {"muted": "bad"}

    return Text(f"{glyph(icons.get(state, state))} {label or state.upper()}",
                style=styles.get(state, "sw.value"))


def yes_no(value, yes="Valid", no="Invalid"):
    return badge("ok", yes) if value else badge("bad", no)


# ----------------------------------------------------------------- renderers

def render_ip(data):
    place = ", ".join(str(x) for x in (data.get("city"), data.get("region"), data.get("country")) if x)
    asn = f"AS{data['asn']}" if data.get("asn") else None
    carrier = " · ".join(str(x) for x in (data.get("isp") or data.get("organization"), asn) if x)
    flag = data.get("flag") if theme.unicode_ok() else None

    big = Text.assemble((str(data.get("ip", "")), "bold"), (f"  {flag}" if flag else "", ""))

    location = kv_table([
        ("Country", data.get("country")),
        ("Region", data.get("region")),
        ("City", data.get("city")),
        ("Postal code", data.get("postal")),
        ("Coordinates", f"{data['latitude']}, {data['longitude']}"
         if data.get("latitude") is not None and data.get("longitude") is not None else None),
        ("Map", link_text(data["maps_url"], "Open in Google Maps ↗" if theme.unicode_ok()
                          else "Open in Google Maps") if data.get("maps_url") else None),
    ], hide_empty=True)

    network = kv_table([
        ("IP type", data.get("type")),
        ("ISP", data.get("isp")),
        ("Organization", data.get("organization")),
        ("ASN", data.get("asn")),
        ("Domain", data.get("domain")),
        ("Reverse DNS", data.get("reverse_dns")),
    ], hide_empty=True)

    zone = kv_table([
        ("Time zone", data.get("timezone_id")),
        ("Local time", data.get("local_time")),
        ("Abbreviation", data.get("timezone_abbreviation")),
        ("UTC offset", data.get("timezone_utc")),
    ], hide_empty=True)

    facts = kv_table([
        ("Continent", data.get("continent")),
        ("Capital", data.get("capital")),
        ("Calling code", data.get("calling_code")),
        ("EU member", data.get("is_eu")),
        ("Borders", data.get("borders")),
    ], hide_empty=True)

    emit(
        headline("IP lookup", [big, Text(place or "Location unknown", style="sw.value"),
                               Text(carrier, style="sw.muted")]),
        pair(section("Location · approximate", location), section("Network", network)),
        pair(section("Time zone", zone), section("Country facts", facts)),
        note("Geolocation is approximate (city level at best). "
             "It does not identify a person or an address."),
    )


MAX_INTERFACES_SHOWN = 8


def _interface_panel(item):
    """One panel per network interface: mask, CIDR, broadcast, host range, /24 subnets."""
    hosts = item.get("usable_hosts")
    span = f"{item.get('first_host')} – {item.get('last_host')}" if item.get("first_host") else None
    total = item.get("subnets_24_total")
    subnets = None

    if total:
        listed = item.get("subnets_24") or []
        more = f"  +{total - len(listed):,} more" if total > len(listed) else ""
        subnets = f"{total:,}: {', '.join(listed)}{more}"

    rows = kv_table([
        ("IPv4", item.get("ip"), "sw.accent"),
        ("Subnet mask", item.get("netmask")),
        ("CIDR", f"/{item['cidr']}" if item.get("cidr") is not None else None),
        ("Network", item.get("network")),
        ("Broadcast", item.get("broadcast")),
        ("Usable hosts", f"{hosts:,}" if hosts is not None else None),
        ("Host range", span),
        ("Subnets /24", subnets),
    ], hide_empty=True)

    return section(f"Interface {theme.glyph('dot')} {item.get('interface')}", rows)


def render_network(data):
    top = kv_table([
        ("Hostname", data.get("hostname")),
        ("Public IP", data.get("public_ip"), "sw.accent"),
        ("Gateway", data.get("gateway")),
    ])

    parts = [headline("Network information", [Text("This machine, as seen locally and from the Internet.",
                                                    style="sw.muted")]),
             section("Overview", top)]

    interfaces = data.get("interfaces") or []

    if interfaces:
        panels = [_interface_panel(item) for item in interfaces[:MAX_INTERFACES_SHOWN]]

        for index in range(0, len(panels), 2):
            pair_ = panels[index:index + 2]
            parts.append(pair(*pair_) if len(pair_) == 2 else pair_[0])

        if len(interfaces) > MAX_INTERFACES_SHOWN:
            parts.append(note(f"+{len(interfaces) - MAX_INTERFACES_SHOWN} more interfaces not shown "
                              "(use --json for all of them)."))
    else:
        parts.append(section("Local interfaces", Text("No local interfaces detected.", style="sw.warn")))

    emit(*parts)


def render_phone(data):
    place = " · ".join(str(x) for x in (data.get("type"), data.get("location")) if x)

    number = kv_table([
        ("Valid", yes_no(data.get("valid"), "Yes", "No")),
        ("Possible", yes_no(data.get("possible"), "Yes", "No")),
        ("Type", data.get("type")),
        ("Country code", f"+{data['country_code']}" if data.get("country_code") else None),
        ("Region", data.get("region_code")),
        ("Location", data.get("location")),
        ("Carrier", data.get("carrier")),
    ])

    formats = kv_table([
        ("International", data.get("international_format")),
        ("E.164", data.get("e164_format")),
        ("National", data.get("national_format")),
        ("Mobile dialing", data.get("mobile_dialing")),
        ("Time zones", data.get("timezones")),
    ])

    parts = [
        headline("Phone analysis", [Text(str(data.get("international_format") or data.get("input")),
                                         style="bold"), Text(place, style="sw.muted")]),
        pair(section("Number", number), section("Formats", formats)),
    ]

    if data.get("note"):
        parts.append(note(data["note"]))

    emit(*parts)


def _expiry_style(days):
    if days is None:
        return "sw.value"

    return "sw.bad" if days < 15 else "sw.warn" if days < 30 else "sw.ok"


def _tls_panel(tls):
    if not tls or not tls.get("available"):
        body = Text(tls.get("message") if tls else "TLS check unavailable.", style="sw.muted")
        return section("TLS certificate", body)

    if not tls.get("valid"):
        body = Group(badge("bad", "NOT TRUSTED"),
                     Text(f"{tls.get('error', 'Certificate verification failed.')}", style="sw.warn"))
        return section("TLS certificate", body)

    days = tls.get("days_left")
    expires = (f"{str(tls.get('not_after', ''))[:10]} {theme.glyph('dot')} {days} days left"
               if days is not None else None)
    names = tls.get("alt_names") or []
    extra = (tls.get("alt_names_total") or len(names)) - min(len(names), 6)
    shown = ", ".join(names[:6]) + (f"  +{extra} more" if extra > 0 else "")

    rows = kv_table([
        ("Subject", tls.get("subject")),
        ("Issuer", tls.get("issuer")),
        ("Valid from", str(tls.get("not_before", ""))[:10] or None),
        ("Expires", Text(expires, style=_expiry_style(days)) if expires else None),
        ("Protocol", tls.get("tls_version")),
        ("Names", shown or None),
    ], hide_empty=True)

    return section("TLS certificate", Group(badge("ok", "TRUSTED"), rows))


def _policy_state(kind, policy):
    """Map a published SPF/DMARC policy to a badge state."""
    if kind == "spf":
        return {"-all": "ok", "~all": "warn", "?all": "warn", "+all": "bad"}.get(policy, "warn")

    return {"reject": "ok", "quarantine": "ok", "none": "warn"}.get(policy, "warn")


def _email_panel(email):
    email = email or {}
    rows = []

    for key, label in (("spf", "SPF"), ("dmarc", "DMARC")):
        item = email.get(key) or {}

        if item.get("present"):
            policy = item.get("policy") or "published"
            shown = policy if key == "spf" else f"p={policy}"
            rows.append((label, badge(_policy_state(key, item.get("policy")), shown)))
            rows.append(("", Text(item.get("assessment") or "", style="sw.muted")))
        else:
            rows.append((label, badge("warn", "NONE PUBLISHED")))

    reports = (email.get("dmarc") or {}).get("reports_to")

    if reports:
        rows.append(("Reports to", reports))

    return section("Email security", kv_table(rows))


def _dns_table(records):
    table = Table(box=box.SIMPLE_HEAD, expand=True, header_style="sw.label", pad_edge=False,
                  show_edge=False)
    table.add_column("Type", style="sw.accent2", width=6, no_wrap=True)
    table.add_column("Records", overflow="fold")

    for record_type, values in records.items():
        if not values:
            continue

        shown = [Text(str(value), overflow="fold") for value in values[:MAX_DNS_VALUES]]

        if len(values) > MAX_DNS_VALUES:
            shown.append(Text(f"+{len(values) - MAX_DNS_VALUES} more", style="sw.muted"))

        table.add_row(record_type, Group(*shown))

    return table


def render_domain(data):
    addresses = data.get("addresses") or {}
    primary = (addresses.get("ipv4") or addresses.get("ipv6") or [None])[0]
    server = data.get("server_information") or {}
    whois = data.get("whois") or {}

    resolution = kv_table([
        ("IPv4", addresses.get("ipv4")),
        ("IPv6", addresses.get("ipv6")),
    ])

    hosting = kv_table([
        ("Country", server.get("country")),
        ("City", server.get("city")),
        ("ISP", server.get("isp")),
        ("Organization", server.get("organization")),
        ("ASN", server.get("asn")),
    ], hide_empty=True)

    if whois.get("available"):
        whois_body = kv_table([
            ("Registrar", whois.get("registrar")),
            ("Created", whois.get("creation_date")),
            ("Expires", whois.get("expiration_date")),
            ("Updated", whois.get("updated_date")),
        ])
    else:
        whois_body = Text(whois.get("message", "WHOIS information unavailable."), style="sw.muted")

    records = data.get("dns_records") or {}

    parts = [
        headline("Domain lookup", [Text(str(data.get("domain", "")), style="bold"),
                                   Text(f"Resolves to {primary}" if primary else "Does not resolve",
                                        style="sw.muted" if primary else "sw.warn")]),
        pair(section("DNS resolution", resolution),
             section("Hosting · approximate", hosting if server else Text("Unavailable", style="sw.muted"))),
        pair(_tls_panel(data.get("tls")), _email_panel(data.get("email_security"))),
        section("WHOIS", whois_body),
    ]

    if any(records.values()):
        parts.append(section("DNS records", _dns_table(records)))
    elif not records:
        parts.append(note("DNS records unavailable (install dnspython)."))

    emit(*parts)


STATUS_ORDER = {"found": 0, "manual": 1, "unknown": 2, "skipped": 3, "not_found": 4}

STATUS_BADGES = {
    "found": ("ok", "FOUND"),
    "not_found": ("muted", "NOT FOUND"),
    "unknown": ("unknown", "UNKNOWN"),
    "manual": ("manual", "CHECK MANUALLY"),
    "skipped": ("skip", "SKIPPED"),
}


def username_summary(data):
    """One line: ``✔ 3 found   ✖ 12 not found ...``"""
    line = Text()

    for status, label in (("found", "found"), ("manual", "to check"), ("unknown", "unknown"),
                          ("skipped", "skipped"), ("not_found", "not found")):
        count = data.get(status) or 0

        if count or status == "found":
            state, _ = STATUS_BADGES[status]
            line.append_text(badge(state, f"{count} {label}").copy())
            line.append("   ")

    return line


def render_username(data):
    if data.get("error"):
        emit(Panel(Text(str(data["error"]), style="sw.bad"), border_style="sw.bad", box=box.ROUNDED))
        return

    table = Table(box=box.SIMPLE_HEAD, expand=True, header_style="sw.label", pad_edge=False,
                  show_edge=False)
    table.add_column("Platform", no_wrap=True, min_width=12)
    table.add_column("Status", no_wrap=True)
    table.add_column("Profile / note", overflow="fold", ratio=1)

    all_results = sorted(data.get("results", []),
                         key=lambda r: (STATUS_ORDER.get(r.get("status"), 9), r.get("platform", "").lower()))
    missing = [r.get("platform", "?") for r in all_results if r.get("status") == "not_found"]
    results = [r for r in all_results if r.get("status") != "not_found"]

    for result in results:
        state, label = STATUS_BADGES.get(result.get("status"), ("unknown", "UNKNOWN"))
        status = result.get("status")

        if status in ("found", "manual"):
            detail = link_text(result.get("url", ""))
        elif result.get("reason"):
            detail = Text(str(result["reason"]), style="sw.muted", overflow="fold")
        else:
            detail = Text("")

        table.add_row(Text(result.get("platform", "?")), badge(state, label), detail)

    body = [table] if results else [Text("No profile was confirmed on any platform.", style="sw.muted")]

    if missing:
        body.append(Text(f"\n{glyph('bad')} Not found ({len(missing)}): " + f" {glyph('dot')} ".join(missing),
                         style="sw.muted"))

    parts = [
        headline("Username search", [Text(f"@{data.get('username', '')}", style="bold"),
                                     username_summary(data)]),
        section("Platforms", Group(*body)),
    ]

    checked = max(1, (data.get("platforms_checked") or 0) - (data.get("manual") or 0)
                  - (data.get("skipped") or 0))

    if (data.get("unknown") or 0) >= 3 and data["unknown"] >= checked // 2:
        parts.append(Padding(Text(f"{glyph('warn')} Many platforms could not be reached. "
                                  "Check your connection or try again later.", style="sw.warn"), (0, 1)))

    parts.append(note("FOUND means the profile page exists. A match is a lead, not proof of identity."))
    emit(*parts)


def render_names(data):
    table = Table.grid(padding=(0, 2), expand=True)
    table.add_column(style="sw.accent2", no_wrap=True, min_width=14)
    table.add_column(ratio=1, overflow="fold")

    def add(items):
        for label, url in items.items():
            table.add_row(Text(label), link_text(url))

    add(data.get("search_engines") or {})

    emit(
        headline("Name search", [Text(str(data.get("name", "")), style="bold"),
                                 Text(f"Query: {data.get('query', '')}", style="sw.muted")]),
        section("Search engines", table),
    )

    sources = Table.grid(padding=(0, 2), expand=True)
    sources.add_column(style="sw.accent2", no_wrap=True, min_width=14)
    sources.add_column(ratio=1, overflow="fold")

    for label, url in (data.get("targeted_sources") or {}).items():
        sources.add_row(Text(label), link_text(url))

    emit(section("Targeted platforms", sources),
         note("A name match is not proof of identity. Verify with independent sources."))


def render_doctor(data):
    summary = data.get("summary") or {}
    table = Table(box=box.SIMPLE_HEAD, expand=True, header_style="sw.label", pad_edge=False, show_edge=False)
    table.add_column("Check", no_wrap=True)
    table.add_column("Status", no_wrap=True)
    table.add_column("Detail", overflow="fold", ratio=1)

    labels = {"ok": "OK", "warn": "WARNING", "bad": "PROBLEM"}

    for item in data.get("checks", []):
        state = item.get("state", "warn")
        table.add_row(Text(item.get("name", "?")), badge(state, labels.get(state, state.upper())),
                      Text(str(item.get("detail", "")), style="sw.muted", overflow="fold"))

    line = Text()

    for state, label in (("ok", "ok"), ("warn", "warnings"), ("bad", "problems")):
        line.append_text(badge(state, f"{summary.get(state, 0)} {label}"))
        line.append("   ")

    parts = [headline("Diagnostics", [Text("Is everything ready to run lookups?", style="sw.muted"), line]),
             section("Checks", table)]

    if summary.get("bad"):
        parts.append(Padding(Text(f"{glyph('warn')} Lookups that depend on a failed check will not work "
                                  "until it is fixed.", style="sw.warn"), (0, 1)))

    emit(*parts)


HISTORY_KINDS = {
    "ip_lookup": "ip", "phone_lookup": "phone", "domain_lookup": "domain",
    "username_search": "username", "name_search": "name",
}


def summarize(kind, entry):
    """A one-line description of a stored history entry."""
    result = entry.get("results") or {}

    if not isinstance(result, dict):
        return ""

    if kind == "ip":
        return " · ".join(str(x) for x in (result.get("city"), result.get("country"), result.get("isp")) if x)

    if kind == "phone":
        return " · ".join(str(x) for x in (result.get("type"), result.get("location")) if x)

    if kind == "domain":
        ips = (result.get("addresses") or {}).get("ipv4") or []
        return ips[0] if ips else ""

    if kind == "username":
        return f"{result.get('found', 0)} found, {result.get('manual', 0)} to check"

    return str(result.get("query", ""))


def render_history(entries, kind=None):
    """A table of history entries (newest first). ``kind`` enables summaries."""
    if not entries:
        emit(Panel(Text("No history entries found.", style="sw.muted"), border_style="sw.border",
                   box=box.ROUNDED, title=Text("HISTORY", style="sw.title"), title_align="left"))
        return

    table = Table(box=box.SIMPLE_HEAD, expand=True, header_style="sw.label", pad_edge=False,
                  show_edge=False)
    table.add_column("#", style="sw.accent2", justify="right", no_wrap=True)
    table.add_column("When", no_wrap=True)
    table.add_column("Query", overflow="fold")
    table.add_column("Summary", style="sw.muted", overflow="fold")

    for index, entry in enumerate(entries, 1):
        stamp = str(entry.get("timestamp", ""))[:16].replace("T", " ")
        table.add_row(str(index), stamp, Text(str(entry.get("query", ""))),
                      Text(summarize(kind, entry) if kind else ""))

    emit(section("History", table))


RENDERERS = {
    "ip": render_ip,
    "network": render_network,
    "phone": render_phone,
    "domain": render_domain,
    "username": render_username,
    "name": render_names,
    "history": render_history,
    "doctor": render_doctor,
}


def render_result(kind, data):
    """Render a result with the renderer for its kind."""
    renderer = RENDERERS.get(kind)

    if renderer is None:
        emit(Text(f"No renderer available for '{kind}'.", style="sw.warn"))
        return

    renderer(data)


# --------------------------------------------------------------- status bits

def error_panel(message, hint=None):
    """A red panel for errors, with an optional hint."""
    body = [Text(f"{glyph('bad')} {message}", style="sw.bad")]

    if hint:
        body.append(Text(hint, style="sw.muted"))

    emit(Panel(Group(*body), border_style="sw.bad", box=box.ROUNDED,
               title=Text("ERROR", style="sw.bad"), title_align="left"))


def notice_panel(title, lines, style="sw.accent2"):
    emit(Panel(Group(*[Text(line) if isinstance(line, str) else line for line in lines]),
               title=Text(title, style="sw.title"), title_align="left",
               border_style=style, box=box.ROUNDED, padding=(0, 1)))


@contextmanager
def working(message):
    """A spinner while a single request runs."""
    with theme.console.status(Text(message, style="sw.accent2"), spinner="dots"):
        yield


@contextmanager
def progress_bar(description):
    """A progress bar; yields a ``callback(done, total, result)``."""
    progress = Progress(
        SpinnerColumn(style="sw.accent"),
        TextColumn("{task.description}"),
        BarColumn(bar_width=None, complete_style="sw.accent", finished_style="sw.ok"),
        MofNCompleteColumn(),
        TimeElapsedColumn(),
        console=theme.console,
        transient=True,
    )

    with progress:
        task = progress.add_task(description, total=None)

        def callback(done, total, result):
            progress.update(task, total=total, completed=done,
                            description=f"{description} {theme.glyph('dot')} {result.get('platform', '')}")

        yield callback
