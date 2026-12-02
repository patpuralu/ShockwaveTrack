"""Interactive terminal menu.

Every screen is a *page*: choosing something clears the terminal and draws only
the new content (header, result, follow-up actions). Menu options work with a
single key press; free text (IPs, names...) is typed and confirmed with ENTER.
"""

import webbrowser
from collections import namedtuple

from rich import box
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from shockwavetr import bootstrap, settings
from shockwavetr.core import history, preferences, report
from shockwavetr.core.detect import detect_target
from shockwavetr.modules import diagnostics
from shockwavetr.modules.ip_lookup import IPLookupError
from shockwavetr.runner import run_lookup
from shockwavetr.ui import branding, keys, render, theme

# What a lookup screen hands back to be shown (and acted on) as a result page.
Result = namedtuple("Result", "kind data crumbs notes")

KIND_LABELS = {
    "ip": "IP Lookup", "domain": "Domain Lookup", "phone": "Phone Analysis",
    "username": "Username Search", "name": "Name Search", "network": "Network Info",
}

HISTORY_LABELS = {
    "ip_lookup": "IP lookup",
    "phone_lookup": "Phone analysis",
    "domain_lookup": "Domain lookup",
    "username_search": "Username search",
    "name_search": "Name search",
}

HISTORY_PAGE_SIZE = 15
OPEN_ALL_CONFIRM_ABOVE = 5

NOTICE = [
    "ShockwaveTR works with public information, for learning, administration and",
    "legitimate analysis.",
    "",
    "  - Respect the law and the terms of service of the services you query.",
    "  - A match is a lead, never proof of identity. Verify independently.",
    "  - Do not use the results to harass, surveil or dox anyone.",
    "  - Your queries are saved locally in plain text (see Settings to turn that off).",
]


# --------------------------------------------------------------------- input

def ask(label, hint=None, default=None):
    """Read a line. Ctrl+D behaves like Ctrl+C. ``default`` is used on ENTER."""
    prompt = Text("  ")
    prompt.append(label, style="sw.accent2")

    if hint:
        prompt.append(f" ({hint})", style="sw.muted")

    if default:
        prompt.append(f" [{default}]", style="sw.muted")

    prompt.append(f" {theme.glyph('arrow')} ", style="sw.accent")

    try:
        answer = theme.console.input(prompt).strip()
    except EOFError:
        raise KeyboardInterrupt from None

    return answer or (default or "")


def choose_key(label, allowed):
    """One key press chosen from ``allowed`` ("" means ENTER / Esc).

    On a real terminal no ENTER is needed and other keys are ignored. Elsewhere
    (pipes, tests) it reads a line instead, and the caller handles unknown text.
    """
    if not (keys.available() and theme.console.is_terminal):
        return ask(label).lower()

    prompt = Text("  ")
    prompt.append(label, style="sw.accent2")
    prompt.append(f" {theme.glyph('arrow')} ", style="sw.accent")
    theme.console.print(prompt, end="")

    while True:
        key = keys.read_key()

        if key == "eof":
            theme.console.print()
            raise KeyboardInterrupt

        key = "" if key in ("enter", "esc") else key.lower()

        if key in allowed:
            theme.console.print(key)
            return key


def confirm(label):
    return choose_key(f"{label} (y/N)", {"y", "n", ""}) == "y"


def pause(message="Press ENTER to go back"):
    try:
        ask(message)
    except KeyboardInterrupt:
        pass


# ------------------------------------------------------------------- drawing

def clear():
    theme.clear_screen()


def page(*crumbs):
    """Start a fresh page: clear the screen and draw the header."""
    clear()
    render.emit(branding.top_bar(*crumbs))


def say(text, style="sw.value"):
    theme.console.print(Text(f"  {text}", style=style))


def show_flash(flash):
    """A one-line message (success / warning) shown at the bottom of a page."""
    if flash:
        theme.console.print()
        say(flash[0], flash[1])


def ok(text):
    return f"{theme.glyph('ok')} {text}", "sw.ok"


def warn(text):
    return f"{theme.glyph('warn')} {text}", "sw.warn"


def bad(text):
    return f"{theme.glyph('bad')} {text}", "sw.bad"


def action_bar(items):
    """``[s] save report   [j] JSON   [Enter] back``"""
    bar = Text("  ")

    for key, label in items:
        bar.append(f"[{key}]", style="sw.accent2")
        bar.append(f" {label}   ", style="sw.muted")

    return bar


def draw_result(kind, data):
    if kind == "username":
        for result in data.values():
            render.render_result("username", result)
    else:
        render.render_result(kind, data)


# ------------------------------------------------------------ result actions

def save_report_flow(result):
    theme.console.print()
    theme.console.print(action_bar([("m", "Markdown"), ("j", "JSON"), ("Enter", "cancel")]))

    choice = choose_key("Save as", {"m", "j", ""})

    if choice == "":
        return None

    fmt = {"m": "md", "md": "md", "markdown": "md", "j": "json", "json": "json"}.get(choice)

    if not fmt:
        return bad("Report format must be 'md' or 'json'.")

    try:
        path = report.save_report(result.kind, result.data, fmt)
    except (ValueError, OSError) as error:
        return bad(str(error))

    return ok(f"Saved to {path}")


def json_page(result):
    page(*result.crumbs, "JSON")
    theme.console.print_json(report.to_json(result.data))
    theme.console.print()
    pause()


def links_page(result, links):
    page(*result.crumbs, "Links")

    table = Table.grid(padding=(0, 2))
    table.add_column(style="sw.accent2", justify="right")
    table.add_column()

    for index, (label, _) in enumerate(links, 1):
        table.add_row(str(index), Text(label))

    render.emit(render.section("Open in your browser", table))

    choice = ask("Open which?", hint="number, 1,3 or 'all'  ·  ENTER to go back")

    if not choice:
        return None

    if choice.lower() == "all":
        picked = list(range(len(links)))
    else:
        try:
            picked = [int(part) - 1 for part in choice.replace(" ", "").split(",") if part]
        except ValueError:
            return warn("Type link numbers separated by commas.")

    picked = [index for index in picked if 0 <= index < len(links)]

    if not picked:
        return warn("No such link.")

    if len(picked) > OPEN_ALL_CONFIRM_ABOVE and not confirm(f"Open {len(picked)} tabs?"):
        return None

    failed = []

    for index in picked:
        if not webbrowser.open(links[index][1]):
            failed.append(links[index][1])

    if failed:
        return warn("No browser available. Copy this URL: " + failed[0])

    names = links[picked[0]][0] if len(picked) == 1 else f"{len(picked)} links"

    return ok(f"Opened {names}")


def present(result):
    """The result page and its follow-up actions. Every action redraws the page."""
    links = report.extract_links(result.kind, result.data)
    items = [("s", "save report"), ("j", "show JSON")]
    allowed = {"s", "j", ""}

    if links:
        items.append(("o", "open a link"))
        allowed.add("o")

    items.append(("Enter", "back"))
    flash = None

    while True:
        page(*result.crumbs)

        for note in result.notes:
            say(note, "sw.muted")

        draw_result(result.kind, result.data)
        show_flash(flash)
        theme.console.print()
        theme.console.print(action_bar(items))

        try:
            choice = choose_key("Action", allowed)
        except KeyboardInterrupt:
            return

        flash = None

        if choice == "":
            return

        if choice == "s":
            flash = save_report_flow(result)
        elif choice == "j":
            json_page(result)
        elif choice == "o" and links:
            flash = links_page(result, links)
        else:
            flash = warn("Pick one of the letters above, or press ENTER.")


# -------------------------------------------------------------------- screens

def ip_screen():
    target = ask("Public IP address", hint="e.g. 8.8.8.8  ·  ENTER = your own")
    notes = [] if target else ["Showing your own public IP address."]

    with render.working("Looking up " + (target or "your public IP")):
        data = run_lookup("ip", target)

    return Result("ip", data, ("IP Lookup",), notes)


def phone_screen():
    number = ask("Phone number", hint="e.g. +34 612 345 678")
    region = None

    if number and not number.startswith("+"):
        region = ask("Region code", hint="e.g. ES", default=preferences.get("last_region")).upper()
        preferences.set_value("last_region", region)

    data = run_lookup("phone", number, region or None)

    return Result("phone", data, ("Phone Analysis",), [])


def domain_screen():
    target = ask("Domain or URL", hint="e.g. example.com")

    with render.working(f"Looking up {target}"):
        data = run_lookup("domain", target)

    return Result("domain", data, ("Domain Lookup",), [])


def username_screen():
    names = ask("Username(s)", hint="separate several with commas")

    with render.progress_bar("Checking platforms") as callback:
        data = run_lookup("username", names, progress=callback)

    return Result("username", data, ("Username Search",), [])


def name_screen():
    name = ask("Full name")
    context = ask("Context", hint="optional: job, school...")
    location = ask("Location", hint="optional")
    keywords = ask("Keywords", hint="optional, comma separated")

    data = run_lookup("name", name, context=context or None, location=location or None,
                      keywords=keywords or None)

    return Result("name", data, ("Name Search",), [])


def network_screen():
    with render.working("Reading network configuration"):
        data = run_lookup("network")

    return Result("network", data, ("Network Info",), [])


def smart_screen():
    text = ask("Target", hint="IP, domain/URL, phone, @username or a full name")
    detection = detect_target(text)

    notes = [f"Detected {detection.kind} {theme.glyph('arrow')} {detection.value}"]

    if detection.note:
        notes.append(detection.note)

    region = None

    if detection.needs_region:
        region = ask("Region code for this number", hint="e.g. ES",
                     default=preferences.get("last_region")).upper()
        preferences.set_value("last_region", region)

    kind = detection.kind

    if kind == "username":
        with render.progress_bar("Checking platforms") as callback:
            data = run_lookup(kind, detection.value, progress=callback)
    elif kind in ("ip", "domain"):
        with render.working(f"Looking up {detection.value}"):
            data = run_lookup(kind, detection.value)
    else:
        data = run_lookup(kind, detection.value, region or None)

    return Result(kind, data, ("Smart search", KIND_LABELS[kind]), notes)


def diagnostics_screen():
    with render.working("Running checks"):
        data = diagnostics.run_checks()

    return Result("doctor", data, ("Diagnostics",), [])


# --------------------------------------------------------- history & settings

def history_screen():
    """Categories -> entries -> full result, each one a clean page."""
    categories = history.CATEGORIES
    flash = None

    while True:
        page("History")

        if not history.is_enabled():
            say("History is currently OFF: new searches are not being saved.", "sw.warn")

        table = Table.grid(padding=(0, 2))
        table.add_column(style="sw.accent2", justify="right")
        table.add_column(min_width=18)
        table.add_column(style="sw.muted", justify="right")

        for index, category in enumerate(categories, 1):
            table.add_row(str(index), Text(HISTORY_LABELS[category]),
                          str(len(history.load_history(category))))

        table.add_row("c", Text("Clear all history", style="sw.bad"), "")

        render.emit(render.section("History", table))
        show_flash(flash)
        theme.console.print()

        flash = None

        try:
            choice = choose_key("Category", {str(i) for i in range(1, len(categories) + 1)} | {"c", ""})
        except KeyboardInterrupt:
            return None

        if choice == "":
            return None

        if choice == "c":
            if confirm("Delete ALL history files?"):
                flash = ok("History cleared.") if history.clear_history() else bad("Could not clear history.")
        elif choice.isdigit() and 1 <= int(choice) <= len(categories):
            flash = history_category(categories[int(choice) - 1])
        else:
            flash = warn("Invalid selection.")


def history_category(category):
    label = HISTORY_LABELS[category]
    kind = render.HISTORY_KINDS[category]
    flash = None

    while True:
        entries = history.load_history(category)
        shown = entries[-HISTORY_PAGE_SIZE:][::-1]  # newest first

        page("History", label)
        render.render_history(shown, kind)

        if len(entries) > len(shown):
            say(f"Showing the latest {len(shown)} of {len(entries)} entries.", "sw.muted")

        show_flash(flash)
        flash = None

        if not shown:
            pause()
            return None

        theme.console.print()

        try:
            pick = ask("Open entry", hint="number  ·  ENTER to go back")
        except KeyboardInterrupt:
            return None

        if not pick:
            return None

        if not pick.isdigit() or not 1 <= int(pick) <= len(shown):
            flash = warn("Type one of the numbers in the table.")
            continue

        entry = shown[int(pick) - 1]
        present(Result(kind, entry.get("results"), ("History", label, f"Entry {pick}"), []))


def theme_screen():
    """Pick a theme. Returns a flash message for the settings page."""
    modes = list(theme.THEMES)

    page("Settings", "Theme")

    table = Table.grid(padding=(0, 2))
    table.add_column(style="sw.accent2", justify="right")
    table.add_column(min_width=13)
    table.add_column()
    table.add_column(style="sw.muted")

    for index, mode in enumerate(modes, 1):
        marker = theme.glyph("ok") if mode == theme.current_theme() else ""
        table.add_row(str(index), Text(mode), theme.swatch(mode),
                      Text(f"{theme.DESCRIPTIONS[mode]} {marker}".strip()))

    render.emit(render.section("Theme", table))
    theme.console.print()

    choice = choose_key("Theme", {str(i) for i in range(1, len(modes) + 1)} | {""})

    if choice == "":
        return None

    if not choice.isdigit() or not 1 <= int(choice) <= len(modes):
        return warn("Invalid selection.")

    mode = modes[int(choice) - 1]
    theme.set_theme(mode)
    preferences.set_value("theme", mode)

    return ok(f"Theme changed to {mode}.")


def locations_page():
    page("Settings", "Data locations")

    paths = render.kv_table([
        ("History", history.history_dir()),
        ("Reports", settings.REPORTS_DIR),
        ("Preferences", settings.CONFIG_PATH),
    ])

    render.emit(render.section("Data locations", paths))
    theme.console.print()
    pause()


def settings_screen():
    flash = None

    while True:
        page("Settings")

        current = theme.current_theme()
        table = Table.grid(padding=(0, 2))
        table.add_column(style="sw.accent2", justify="right")
        table.add_column(min_width=16)
        table.add_column()

        table.add_row("1", Text("Theme"), Text.assemble((current, "sw.accent"), "  ", theme.swatch(current)))
        table.add_row("2", Text("Splash logo"), Text("on" if bootstrap.splash_enabled() else "off"))
        table.add_row("3", Text("History"), Text("on" if history.is_enabled() else "off"))
        table.add_row("4", Text("Clean scrollback"), Text("on" if theme.scrollback_cleaning() else "off"))
        table.add_row("5", Text("Data locations"), Text(""))

        render.emit(render.section("Settings", table))
        show_flash(flash)
        theme.console.print()

        flash = None

        try:
            choice = choose_key("Option", {"1", "2", "3", "4", "5", ""})
        except KeyboardInterrupt:
            return None

        if choice == "":
            return None

        if choice == "1":
            flash = theme_screen()
        elif choice == "2":
            value = not bootstrap.splash_enabled()
            preferences.set_value("splash", value)
            flash = ok(f"Splash logo {'enabled' if value else 'disabled'}.")
        elif choice == "3":
            value = not history.is_enabled()
            history.set_enabled(value)
            preferences.set_value("history", value)
            flash = ok(f"History {'enabled' if value else 'disabled'}.")
        elif choice == "4":
            value = not theme.scrollback_cleaning()
            theme.set_scrollback_cleaning(value)
            preferences.set_value("scrollback", value)
            flash = ok(f"Scrollback cleaning {'enabled' if value else 'disabled'}.")
        elif choice == "5":
            locations_page()
        else:
            flash = warn("Invalid selection.")


def help_screen():
    keys_table = render.kv_table([
        ("1 – 9, d", "Pick an operation: no ENTER needed"),
        ("0 / q", "Exit"),
        ("ENTER / Esc", "Go back one page"),
        ("Ctrl+C", "Cancel the current operation"),
        ("s · j · o", "After a result: save a report, show JSON, open a link"),
    ])

    tips = render.kv_table([
        ("Smart search", "Paste anything and the type is detected for you"),
        ("Prefixes", "Force a type: domain:john.smith  user:jdoe  name:Alice  ip:1.1.1.1"),
        ("Your own IP", "In IP Lookup just press ENTER"),
        ("Scrolling up", "Only the current page is kept (Settings → Clean scrollback to change it)"),
        ("Command line", "shockwavetr --help  (scriptable, with --json)"),
    ])

    render.emit(render.section("Keys", keys_table), render.section("Tips", tips))
    render.notice_panel("Responsible use", NOTICE, style="sw.border")
    theme.console.print()
    pause()
    return None


ACTIONS = {
    "1": ("Smart search", smart_screen),
    "2": ("IP Lookup", ip_screen),
    "3": ("Domain Lookup", domain_screen),
    "4": ("Phone Analysis", phone_screen),
    "5": ("Username Search", username_screen),
    "6": ("Name Search", name_screen),
    "7": ("Network Info", network_screen),
    "8": ("History", history_screen),
    "9": ("Settings", settings_screen),
    "d": ("Diagnostics", diagnostics_screen),
    "h": ("Help", help_screen),
    "?": ("Help", help_screen),
}

EXIT_KEYS = {"0", "00", "q", "exit"}

MENU_ROWS = [
    ("LOOKUPS", [
        ("1", "Smart search", "Paste anything: IP, domain, phone, @user or name"),
        ("2", "IP Lookup", "Location, network and reverse DNS"),
        ("3", "Domain Lookup", "DNS, hosting, TLS certificate, email security"),
        ("4", "Phone Analysis", "Validation, type, region, carrier"),
        ("5", "Username Search", "22 public platforms"),
        ("6", "Name Search", "Exact-match search links"),
    ]),
    ("TOOLS", [
        ("7", "Network Info", "Public IP, interfaces, gateway"),
        ("8", "History", "Browse and reopen past searches"),
        ("9", "Settings", "Theme, splash, history"),
        ("d", "Diagnostics", "Connectivity, dependencies, terminal"),
    ]),
]


def menu_panel():
    table = Table.grid(padding=(0, 2), expand=True)
    table.add_column(style="sw.accent2", justify="right", width=3)
    table.add_column(style="bold", no_wrap=True, min_width=17)
    table.add_column(style="sw.muted", overflow="fold", ratio=1)

    for position, (heading, rows) in enumerate(MENU_ROWS):
        if position:
            table.add_row("", "", "")

        table.add_row("", Text(heading, style="sw.label"), "")

        for key, name, description in rows:
            table.add_row(key, name, description)

    return Panel(table, title=Text("OPERATIONS", style="sw.title"), title_align="left",
                 border_style="sw.border", box=box.ROUNDED, padding=(0, 2))


def show_home(flash=None):
    footer = Text.assemble(("h", "sw.accent2"), (" help    ", "sw.muted"),
                           ("0", "sw.accent2"), (" exit", "sw.muted"), justify="center")

    render.emit(branding.title_block(), branding.tagline(), Text(""), menu_panel(), footer)
    show_flash(flash)
    theme.console.print()


def show_notice_once():
    """The responsible-use notice, shown until it has been accepted."""
    if preferences.get("notice_ack"):
        return

    clear()
    render.emit(branding.title_block(), branding.tagline(), Text(""))
    render.notice_panel("Before you start", NOTICE)
    theme.console.print()

    pause("Press ENTER to accept and continue")
    preferences.set_value("notice_ack", True)


def show_splash():
    if bootstrap.splash_enabled() and branding.splash_fits():
        clear()
        branding.splash()
        theme.console.print()
        pause("Press ENTER to continue")


def error_page(title, message, hint=None):
    page(title)
    render.error_panel(message, hint=hint)
    theme.console.print()
    pause()


def run_screen(title, action):
    """Run one screen on a clean page. Returns a flash message for the menu, or None."""
    page(title)

    try:
        result = action()
    except KeyboardInterrupt:
        return warn("Cancelled.")
    except (ValueError, IPLookupError) as error:
        error_page(title, str(error))
        return None
    except Exception as error:  # a lookup must never crash the menu
        error_page(title, f"Unexpected error: {error}", hint="Run with --debug for the full traceback.")
        return None

    if isinstance(result, Result):
        present(result)

    return None


def run(show_splash_screen=True):
    """Main menu loop."""
    show_notice_once()

    if show_splash_screen:
        show_splash()

    allowed = set(ACTIONS) | EXIT_KEYS
    flash = None

    while True:
        clear()
        show_home(flash)
        flash = None

        try:
            choice = choose_key("Select", allowed).lower()
        except KeyboardInterrupt:
            choice = "0"

        if choice in EXIT_KEYS:
            clear()
            say("ShockwaveTR closed. Goodbye.", "sw.accent")
            return

        selected = ACTIONS.get(choice) or ACTIONS.get(choice.lstrip("0"))

        if selected:
            flash = run_screen(*selected)
        elif choice:
            flash = warn("Invalid selection.")
