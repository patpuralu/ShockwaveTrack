"""Command line entry point.

Run without arguments for the interactive menu, or use a sub-command for
scripting::

    shockwavetr search 8.8.8.8
    shockwavetr ip 8.8.8.8 --json
    shockwavetr domain https://example.com -o report.md
"""

import argparse
import sys
from contextlib import nullcontext

from shockwavetr import bootstrap, settings
from shockwavetr.core import history, report
from shockwavetr.core.detect import detect_target
from shockwavetr.core.logger import setup_logging
from shockwavetr.modules.ip_lookup import IPLookupError
from shockwavetr.runner import run_lookup
from shockwavetr.ui import render, theme

EPILOG = (
    "Responsible use: only query public information for legitimate purposes. "
    "Do not use results to harass, surveil or dox anyone, and never treat a "
    "match as proof of identity."
)


def _common_flags():
    """Flags accepted both before and after the sub-command."""
    parent = argparse.ArgumentParser(add_help=False)

    # SUPPRESS keeps the sub-parser from overwriting a flag given earlier.
    for flag, text in (
        ("--json", "print the result as JSON"),
        ("--no-color", "disable coloured output"),
        ("--no-history", "do not save this query to the local history"),
        ("--debug", "show debug logs and full tracebacks"),
    ):
        parent.add_argument(flag, action="store_true", default=argparse.SUPPRESS, help=text)

    parent.add_argument(
        "-o", "--output", metavar="FILE", default=argparse.SUPPRESS,
        help="also write the result to FILE (.json, or .md for a Markdown report)",
    )

    return parent


def build_parser():
    common = _common_flags()

    parser = argparse.ArgumentParser(
        prog="shockwavetr",
        description="ShockwaveTR - open source intelligence terminal toolkit.",
        epilog=EPILOG,
        parents=[common],
    )
    parser.add_argument(
        "--version", action="version", version=f"ShockwaveTR {settings.APP_VERSION}"
    )
    parser.add_argument(
        "--no-splash", action="store_true", help="skip the logo when the menu starts"
    )

    commands = parser.add_subparsers(dest="command", metavar="command")

    def add(name, help_text):
        return commands.add_parser(name, help=help_text, parents=[common], epilog=EPILOG)

    search = add("search", "auto-detect what a target is and look it up")
    search.add_argument("target", nargs="+",
                        help="IP, domain/URL, phone, @username or name "
                             "(prefix with domain: user: name: ip: phone: to force a type)")
    search.add_argument("--region", help="region code when a phone number has no +country code")

    ip = add("ip", "look up a public IP address (yours if omitted)")
    ip.add_argument("target", nargs="?", help="IPv4 or IPv6 address; leave empty for your own public IP")

    phone = add("phone", "analyse a phone number")
    phone.add_argument("number", help="phone number, e.g. '+34 600 000 000'")
    phone.add_argument("--region", help="region code for national numbers, e.g. ES")

    domain = add("domain", "look up a domain name")
    domain.add_argument("domain", help="domain or URL")

    username = add("username", "search username(s) across platforms")
    username.add_argument("usernames", nargs="+", help="one or more usernames")

    name = add("name", "build search links for a name")
    name.add_argument("name", help="full name")
    name.add_argument("--context", help="extra context (job, school...)")
    name.add_argument("--location", help="city or country")
    name.add_argument("--keywords", help="comma separated keywords")

    add("network", "show local and public network information")
    add("doctor", "check dependencies, terminal and Internet access")

    hist = add("history", "show or clear the local search history")
    hist.add_argument("category", nargs="?", choices=history.CATEGORIES)
    hist.add_argument("--clear", action="store_true", help="delete the history")

    return parser


def busy(message, quiet):
    """A spinner on interactive terminals; nothing when piping or --json."""
    if quiet or not theme.console.is_terminal:
        return nullcontext()

    return render.working(message)


def execute(args, quiet=False):
    """Run a sub-command. Returns ``(kind, data)``."""
    command = args.command

    if command == "search":
        text = " ".join(args.target)
        detection = detect_target(text)

        if detection.note and not quiet:
            print(f"note: {detection.note}", file=sys.stderr)

        region = getattr(args, "region", None)

        if detection.needs_region and not region:
            raise ValueError(
                "This looks like a phone number without a country code. "
                "Add --region ES (or similar), or write it as +34 600 000 000."
            )

        kind, value = detection.kind, detection.value
    else:
        kind, region = command, getattr(args, "region", None)
        value = {
            "ip": getattr(args, "target", None),
            "phone": getattr(args, "number", None),
            "domain": getattr(args, "domain", None),
            "username": ",".join(getattr(args, "usernames", [])),
            "name": getattr(args, "name", None),
        }.get(command)

    if kind == "history":
        if args.clear:
            ok = history.clear_history(args.category)
            return "message", {"cleared": ok, "category": args.category or "all"}

        categories = [args.category] if args.category else history.CATEGORIES
        return "history", {c: history.load_history(c) for c in categories}

    extra = {}

    if kind == "name":
        extra = {"context": getattr(args, "context", None),
                 "location": getattr(args, "location", None),
                 "keywords": getattr(args, "keywords", None)}

    if kind == "username" and not quiet and theme.console.is_terminal:
        with render.progress_bar("Checking platforms") as callback:
            return kind, run_lookup(kind, value, progress=callback)

    with busy(f"Looking up {value}" if value else "Working", quiet):
        return kind, run_lookup(kind, value, region, **extra)


def output(kind, data, as_json):
    """Print a command result."""
    if as_json:
        print(report.to_json(data))
        return

    if kind == "username":
        for result in data.values():
            render.render_result("username", result)
    elif kind == "history":
        populated = {category: entries for category, entries in data.items() if entries}

        if not populated:
            render.render_history([])

        for category, entries in populated.items():
            render.render_history(entries[::-1], render.HISTORY_KINDS.get(category))
    elif kind == "message":
        print("History cleared." if data["cleared"] else "Could not clear history.")
    else:
        render.render_result(kind, data)


def main(argv=None):
    args = build_parser().parse_args(argv)

    debug = getattr(args, "debug", False)
    as_json = getattr(args, "json", False)
    output_path = getattr(args, "output", None)

    setup_logging(debug)
    bootstrap.apply_preferences()

    if getattr(args, "no_color", False):
        theme.set_color(False)

    if getattr(args, "no_history", False):
        history.set_enabled(False)

    if not args.command:
        if as_json or output_path:
            print("error: --json and --output need a command, "
                  "e.g. 'shockwavetr ip 8.8.8.8 --json'", file=sys.stderr)
            return 2

        from shockwavetr.ui.menu import run  # imported lazily: the menu pulls the whole UI

        try:
            run(show_splash_screen=not args.no_splash)
        except KeyboardInterrupt:
            print("\n[!] ShockwaveTR interrupted by user.")
            return 130

        return 0

    try:
        kind, data = execute(args, quiet=as_json)
        output(kind, data, as_json)

        if kind == "doctor" and data["summary"]["bad"]:
            return 1

        if output_path and kind != "message":
            written = report.write_output(kind, data, output_path)
            print(f"Saved to {written}", file=sys.stderr)

        return 0

    except KeyboardInterrupt:
        print("\n[!] Interrupted by user.", file=sys.stderr)
        return 130

    except BrokenPipeError:
        # Output piped into `head` and similar: not an error.
        sys.stderr.close()
        return 0

    except (ValueError, IPLookupError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    except Exception as error:
        if debug:
            raise

        print(f"error: unexpected failure: {error} (use --debug for details)", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
