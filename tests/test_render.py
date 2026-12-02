"""Rendering tests: every screen, every theme, several terminal widths."""

import unittest

from rich.text import Text

from shockwavetr.ui import branding, render, theme
from tests.support import UITestCase

SAMPLES = {
    "ip": {"ip": "8.8.8.8", "type": "IPv4", "country": "United States", "region": "California",
           "city": "Mountain View", "flag": "🇺🇸", "latitude": 37.4, "longitude": -122.08,
           "maps_url": "https://maps.example/x", "isp": "Google LLC", "organization": "Google LLC",
           "asn": 15169, "domain": "google.com", "reverse_dns": "dns.google",
           "timezone_id": "America/Los_Angeles", "timezone_abbreviation": "PST",
           "timezone_utc": "-08:00", "local_time": "2026-11-30 11:15", "capital": "Washington D.C.", "is_eu": False,
           "borders": ["CA", "MX"], "continent": "North America"},
    "network": {"hostname": "box", "public_ip": None, "gateway": "10.0.0.1",
                "interfaces": [{"interface": "eth0", "ip": "10.0.0.2", "cidr": 24,
                                "network": "10.0.0.0", "first_host": "10.0.0.1",
                                "last_host": "10.0.0.254", "usable_hosts": 254,
                                "netmask": "255.255.255.0", "broadcast": "10.0.0.255"},
                               {"interface": "wlan0", "ip": "10.0.0.9", "cidr": 22, "network": "10.0.0.0",
                                "first_host": "10.0.0.1", "last_host": "10.0.3.254", "usable_hosts": 1022,
                                "subnets_24_total": 4, "subnets_24": ["10.0.0.0/24", "10.0.1.0/24"]},
                               {"interface": "lo2", "ip": "10.1.1.1"}]},
    "doctor": {"checks": [{"name": "Python", "state": "ok", "detail": "3.12"},
                          {"name": "psutil", "state": "warn", "detail": "optional"},
                          {"name": "DNS resolution", "state": "bad", "detail": "offline"}],
               "summary": {"ok": 1, "warn": 1, "bad": 1}},
    "phone": {"input": "+34612345678", "valid": True, "possible": True, "type": "Mobile",
              "country_code": 34, "region_code": "ES", "location": "Spain", "carrier": "Syma",
              "international_format": "+34 612 34 56 78", "e164_format": "+34612345678",
              "national_format": "612 34 56 78", "mobile_dialing": "612 34 56 78", "timezones": ["Europe/Madrid"], "note": "A note."},
    "domain": {"domain": "example.com",
               "addresses": {"ipv4": ["1.2.3.4"], "ipv6": []},
               "server_information": {"country": "US", "isp": "Edge"},
               "whois": {"available": False, "message": "No key."},
               "tls": {"available": True, "valid": True, "subject": "example.com", "issuer": "DigiCert",
                       "not_before": "2026-01-01T00:00:00+00:00", "not_after": "2027-01-01T00:00:00+00:00",
                       "days_left": 40, "alt_names": ["a.com", "b.com"], "alt_names_total": 9,
                       "tls_version": "TLSv1.3"},
               "email_security": {"spf": {"present": True, "policy": "-all", "assessment": "strict"},
                                  "dmarc": {"present": True, "policy": "reject", "assessment": "strict",
                                            "reports_to": "mailto:d@example.com"}},
               "dns_records": {"A": ["1.2.3.4"], "MX": [], "TXT": ['"[bold red]x[/] v=spf1 -all"']}},
    "username": {"username": "alice", "platforms_checked": 4, "found": 1, "not_found": 2,
                 "unknown": 1, "manual": 1, "skipped": 1,
                 "results": [
                     {"platform": "GitHub", "url": "https://github.com/alice", "status": "found"},
                     {"platform": "Reddit", "url": "u", "status": "not_found"},
                     {"platform": "Behance", "url": "u", "status": "not_found"},
                     {"platform": "X", "url": "https://x.com/alice", "status": "manual"},
                     {"platform": "Quora", "url": "u", "status": "unknown", "reason": "Blocked (HTTP 403)"},
                     {"platform": "Tumblr", "url": "u", "status": "skipped", "reason": "Bad format"}]},
    "name": {"name": "Jane Doe", "query": '"Jane Doe"',
             "search_engines": {"Google": "https://g.example/?q=1"},
             "targeted_sources": {"GitHub": "https://g.example/?q=2"}},
}


class TestRenderers(UITestCase):

    def test_every_renderer_in_every_theme_width_and_color_mode(self):
        for mode in theme.THEMES:
            theme.set_theme(mode)

            for width in (50, 100, 150):
                for color in (False, True):
                    for kind, data in SAMPLES.items():
                        with self.subTest(mode=mode, width=width, color=color, kind=kind):
                            self.use_console(width=width, color=color)
                            render.render_result(kind, data)
                            self.assertTrue(self.output().strip())

    def test_no_screen_truncates_text_at_any_width(self):
        # Regression: a label column too narrow turned "Default gateway" into "Default gatew…".
        for width in (60, 80, 100, 140):
            for kind, data in SAMPLES.items():
                with self.subTest(width=width, kind=kind):
                    self.use_console(width=width)
                    render.render_result(kind, data)

                    self.assertNotIn("…", self.output())

    def test_ip_content(self):
        render.render_result("ip", SAMPLES["ip"])
        out = self.output()

        for expected in ("IP LOOKUP", "8.8.8.8", "Mountain View, California, United States",
                         "Google LLC · AS15169", "dns.google", "approximate", "Open in Google Maps"):
            self.assertIn(expected, out)

    def test_ip_shows_local_time_and_phone_shows_mobile_dialing(self):
        render.render_result("ip", SAMPLES["ip"])
        self.assertIn("2026-11-30 11:15", self.output())

        self.use_console()
        render.render_result("phone", SAMPLES["phone"])
        self.assertIn("Mobile dialing", self.output())

    def test_network_shows_mask_broadcast_and_range_per_interface(self):
        render.render_result("network", SAMPLES["network"])
        out = self.output()

        for expected in ("Interface · eth0", "Subnet mask", "255.255.255.0", "Broadcast", "10.0.0.255",
                         "Usable hosts", "254", "10.0.0.1 – 10.0.0.254"):
            self.assertIn(expected, out)

    def test_network_lists_the_24_subnets_of_bigger_networks(self):
        render.render_result("network", SAMPLES["network"])
        out = self.output()

        self.assertEqual(out.count("Subnets /24"), 1)       # only wlan0 is bigger than a /24
        self.assertIn("4: 10.0.0.0/24, 10.0.1.0/24", out)
        self.assertIn("+2 more", out)

    def test_no_label_is_truncated(self):
        # Regression: "Default gateway" rendered as "Default gatew…".
        render.render_result("network", SAMPLES["network"])

        self.assertNotIn("…", self.output())
        self.assertIn("Gateway", self.output())

    def test_many_interfaces_are_capped(self):
        many = {"hostname": "h", "interfaces": [{"interface": f"if{i}", "ip": f"10.0.{i}.1"} for i in range(12)]}
        render.render_result("network", many)

        self.assertIn("+4 more interfaces", self.output())

    def test_doctor(self):
        render.render_result("doctor", SAMPLES["doctor"])
        out = self.output()

        for expected in ("DIAGNOSTICS", "✔ OK", "▲ WARNING", "✖ PROBLEM", "1 problems", "failed check"):
            self.assertIn(expected, out)

        self.use_console()
        render.render_result("doctor", {"checks": [], "summary": {"ok": 0, "warn": 0, "bad": 0}})
        self.assertNotIn("failed check", self.output())

    def test_empty_fields_are_hidden_in_secondary_panels(self):
        render.render_result("ip", {"ip": "1.1.1.1", "country": "Australia"})

        self.assertNotIn("Postal code", self.output())

    def test_domain_content_and_statuses(self):
        render.render_result("domain", SAMPLES["domain"])
        out = self.output()

        for expected in ("TRUSTED", "p=reject", "-all", "40 days left", "+7 more", "DNS records"):
            self.assertIn(expected, out)

    def test_untrusted_and_missing_tls(self):
        bad = {**SAMPLES["domain"], "tls": {"available": True, "valid": False,
                                            "error": "self-signed certificate"}}
        render.render_result("domain", bad)
        self.assertIn("NOT TRUSTED", self.output())
        self.assertIn("self-signed certificate", self.output())

        self.use_console()
        render.render_result("domain", {**SAMPLES["domain"],
                                        "tls": {"available": False, "message": "No TLS service"}})
        self.assertIn("No TLS service", self.output())

    def test_external_text_cannot_inject_markup(self):
        render.render_result("domain", SAMPLES["domain"])

        self.assertIn("[bold red]x[/] v=spf1 -all", self.output())

    def test_username_puts_findings_first_and_collapses_not_found(self):
        render.render_result("username", SAMPLES["username"])
        out = self.output()

        self.assertLess(out.index("GitHub"), out.index("Quora"))
        self.assertIn("Not found (2): Behance", out)
        self.assertNotIn("NOT FOUND", out)
        self.assertIn("1 found", out)

    def test_status_is_readable_without_colour(self):
        render.render_result("username", SAMPLES["username"])
        out = self.output()

        self.assertNotIn("\x1b", out)
        self.assertIn("✔ FOUND", out)
        self.assertIn("↗ CHECK MANUALLY", out)
        self.assertIn("? UNKNOWN", out)

    def test_ascii_fallback_for_limited_terminals(self):
        self.use_console(encoding="ascii")
        render.render_result("username", SAMPLES["username"])
        out = self.output()

        self.assertNotIn("✔", out)
        self.assertIn("+ FOUND", out)
        self.assertIn("> CHECK MANUALLY", out)

    def test_offline_hint_when_most_platforms_are_unreachable(self):
        data = {**SAMPLES["username"], "platforms_checked": 10, "found": 0, "not_found": 0, "manual": 0,
                "skipped": 0, "unknown": 8,
                "results": [{"platform": f"P{i}", "url": "u", "status": "unknown",
                             "reason": "Could not resolve the host name (offline?)"} for i in range(8)]}
        render.render_result("username", data)

        self.assertIn("could not be reached", self.output())

        self.use_console()
        render.render_result("username", SAMPLES["username"])
        self.assertNotIn("could not be reached", self.output())

    def test_username_error_entry(self):
        render.render_username({"error": "Invalid username: x y"})

        self.assertIn("Invalid username", self.output())

    def test_content_is_centred_in_wide_terminals(self):
        self.use_console(width=140)
        render.render_result("phone", SAMPLES["phone"])

        first = self.output().splitlines()[0]

        self.assertEqual(len(first) - len(first.lstrip()), 20)

    def test_narrow_terminals_stack_panels(self):
        self.use_console(width=60)
        render.render_result("phone", SAMPLES["phone"])
        out = self.output()

        self.assertLessEqual(max(len(line) for line in out.splitlines()), 60)
        self.assertIn("Formats", out)

    def test_history_table(self):
        entries = [{"timestamp": "2026-11-29T13:01:22+00:00", "query": "8.8.8.8",
                    "results": {"city": "Mountain View", "country": "US", "isp": "Google"}}]
        render.render_history(entries, "ip")
        out = self.output()

        self.assertIn("2026-11-29 13:01", out)
        self.assertIn("Mountain View · US · Google", out)

        self.use_console()
        render.render_history([])
        self.assertIn("No history entries", self.output())

    def test_history_summaries_for_every_kind(self):
        self.assertEqual(render.summarize("phone", {"results": {"type": "Mobile", "location": "Spain"}}),
                         "Mobile · Spain")
        self.assertEqual(render.summarize("domain", {"results": {"addresses": {"ipv4": ["1.2.3.4"]}}}), "1.2.3.4")
        self.assertEqual(render.summarize("username", {"results": {"found": 2, "manual": 3}}),
                         "2 found, 3 to check")
        self.assertEqual(render.summarize("name", {"results": {"query": '"A"'}}), '"A"')
        self.assertEqual(render.summarize("ip", {"results": "not a dict"}), "")

    def test_unknown_kind_does_not_crash(self):
        render.render_result("nope", {})

        self.assertIn("No renderer", self.output())

    def test_error_panel_shows_message_and_hint(self):
        render.error_panel("Boom", hint="Try again")
        out = self.output()

        self.assertIn("ERROR", out)
        self.assertIn("Boom", out)
        self.assertIn("Try again", out)

    def test_progress_bar_and_spinner_work_on_any_terminal(self):
        with render.working("Doing"):
            pass

        with render.progress_bar("Checking") as callback:
            callback(1, 2, {"platform": "GitHub"})
            callback(2, 2, {"platform": "X"})


class TestPrimitives(UITestCase):

    def test_value_text(self):
        for empty in (None, "", [], {}):
            self.assertEqual(render.value_text(empty).plain, "—")

        self.assertEqual(render.value_text(0).plain, "0")
        self.assertEqual(render.value_text(False).plain, "No")
        self.assertEqual(render.value_text(["a", "b"]).plain, "a, b")
        self.assertEqual(render.value_text({"k": 1}).plain, "k: 1")
        self.assertIsInstance(render.value_text(Text("x")), Text)

    def test_link_text_uses_label_but_links_the_url(self):
        text = render.link_text("https://example.com", "Open")

        self.assertEqual(text.plain, "Open")
        self.assertEqual(text.spans[-1].style.link, "https://example.com")

    def test_username_summary_always_shows_found(self):
        self.assertIn("0 found", render.username_summary({"found": 0}).plain)


class TestTheme(UITestCase):

    def test_switching_themes_changes_semantic_styles(self):
        theme.set_theme("normal")
        normal = theme.console.get_style("sw.ok")

        theme.set_theme("protanopia")
        safe = theme.console.get_style("sw.ok")

        theme.set_theme("normal")
        self.assertNotEqual(normal, safe)
        self.assertEqual(theme.console.get_style("sw.ok"), normal)

    def test_unknown_theme_is_rejected(self):
        self.assertFalse(theme.set_theme("neon"))
        self.assertEqual(theme.current_theme(), "normal")

    def test_colour_blind_themes_avoid_red_green_pairs(self):
        for mode in ("protanopia", "deuteranopia"):
            self.assertNotEqual(theme.THEMES[mode]["sw.ok"], theme.THEMES["normal"]["sw.ok"])
            self.assertNotEqual(theme.THEMES[mode]["sw.bad"], theme.THEMES["normal"]["sw.bad"])

    def test_status_colours_are_distinct_in_every_theme(self):
        # Regression: in protanopia "found" and "check manually" were the same blue.
        for mode, styles in theme.THEMES.items():
            if mode == "mono":
                continue  # weight and underline carry the meaning there

            with self.subTest(mode=mode):
                states = [styles[name] for name in ("sw.ok", "sw.bad", "sw.warn", "sw.accent2")]

                self.assertEqual(len(set(states)), 4)

    def test_every_theme_defines_the_same_styles(self):
        names = set(theme.THEMES["normal"])

        for mode, styles in theme.THEMES.items():
            with self.subTest(mode=mode):
                self.assertEqual(set(styles), names)
                self.assertIn(mode, theme.DESCRIPTIONS)

    def test_no_colour_switch(self):
        self.use_console(color=True)
        theme.set_color(False)
        render.render_result("phone", SAMPLES["phone"])

        out = self.output()

        # NO_COLOR removes colour, not weight: bold/underline stay (the mono theme relies on it).
        self.assertNotIn("38;", out)
        self.assertNotRegex(out, r"\x1b\[(?:\d+;)*(?:3[0-7]|9[0-7])m")

    def test_glyph_fallback_and_page_width(self):
        self.assertEqual(theme.glyph("ok"), "✔")

        self.use_console(encoding="ascii")
        self.assertEqual(theme.glyph("ok"), "+")

        self.use_console(width=300)
        self.assertEqual(theme.page_width(), theme.PAGE_WIDTH)

        self.use_console(width=10)
        self.assertEqual(theme.page_width(), theme.MIN_WIDTH)


class TestBranding(UITestCase):

    def test_top_bar_shows_version_and_breadcrumb(self):
        render.emit(branding.top_bar("Settings", "Theme"))
        out = self.output()

        self.assertIn("SHOCKWAVE", out)
        self.assertIn("Home › Settings › Theme", out)

    def test_splash_only_when_it_fits(self):
        self.use_console(width=100, height=30)
        self.assertFalse(branding.splash_fits())

        self.use_console(width=160, height=70)
        self.assertTrue(branding.splash_fits())

        branding.splash()
        self.assertIn("PUBLIC INFORMATION", self.output())

    def render_block(self, renderable, width=100):
        self.use_console(width=width)
        render.emit(renderable)

        return [line for line in self.output().splitlines() if line.strip()]

    def test_title_is_shockwave_tr_not_track(self):
        lines = branding.block(branding.TITLE)

        self.assertEqual(len(lines), 4)
        self.assertLess(len(lines[0]), 70)            # SHOCKWAVE-TRACK was 80 columns wide

    def test_ascii_blocks_have_equal_width_rows(self):
        for raw in (branding.ART, branding.TITLE):
            rows = branding.block(raw)

            self.assertEqual(len({len(row) for row in rows}), 1)

    def test_title_is_centred_as_one_block(self):
        # Regression: lines were centred one by one, so every row shifted differently.
        rendered = self.render_block(branding.title_block())
        wanted = [row.rstrip() for row in branding.block(branding.TITLE)]
        offsets = {line.index(row) for line, row in zip(rendered, wanted)}

        self.assertEqual(len(offsets), 1)

    def test_splash_art_is_not_warped(self):
        self.use_console(width=118, height=62)
        branding.splash()
        lines = self.output().splitlines()
        art = [row.rstrip() for row in branding.block(branding.ART)]
        offsets = {line.index(row) for line, row in zip(lines, art) if row.strip()}

        self.assertEqual(len(offsets), 1)

    def test_title_block_in_every_theme(self):
        for mode in theme.THEMES:
            theme.set_theme(mode)
            self.assertTrue(self.render_block(branding.title_block()))


if __name__ == "__main__":
    unittest.main()
