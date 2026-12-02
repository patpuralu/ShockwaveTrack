"""Report export tests."""

import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from shockwavetr.core import report

NOW = datetime(2026, 11, 29, 15, 30, 0)

IP = {"ip": "8.8.8.8", "country": "United States", "is_eu": False, "borders": ["CA", "MX"],
      "maps_url": "https://maps.example/x", "missing": None}

USER = {"username": "alice", "found": 1, "results": [
    {"platform": "GitHub", "url": "https://github.com/alice", "status": "found"},
    {"platform": "X", "url": "https://x.com/alice", "status": "manual"},
    {"platform": "Reddit", "url": "https://reddit.com/user/alice", "status": "not_found"},
]}


class TestReport(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_slugify_is_filename_safe(self):
        self.assertEqual(report.slugify("../../etc/passwd"), "etc-passwd")
        self.assertEqual(report.slugify("Jane Doe!"), "Jane-Doe")
        self.assertEqual(report.slugify("***"), "result")
        self.assertLessEqual(len(report.slugify("a" * 200)), 40)

    def test_markdown_report(self):
        text = report.to_markdown("ip", IP, now=NOW)

        self.assertTrue(text.startswith("# ShockwaveTR report — IP lookup"))
        self.assertIn("**Subject:** 8.8.8.8", text)
        self.assertIn("2026-11-29", text)
        self.assertIn("**Is Eu:** no", text)
        self.assertIn("CA, MX", text)
        self.assertIn("**Missing:** —", text)
        self.assertIn("not proof of identity", text)

    def test_summary_comes_before_nested_sections(self):
        text = report.to_markdown("domain", {"domain": "x.com", "whois": {"available": False}})

        self.assertLess(text.index("## Summary"), text.index("## Whois"))

    def test_lists_of_records_become_tables_and_pipes_are_escaped(self):
        text = report.to_markdown("username", USER, now=NOW)

        self.assertIn("| platform | url | status |", text)
        self.assertIn("| GitHub | https://github.com/alice | found |", text)

        piped = report.to_markdown("x", {"rows": [{"a": "1|2"}]})
        self.assertIn("1\\|2", piped)

    def test_multi_username_data(self):
        text = report.to_markdown("username", {"alice": USER, "bob": {**USER, "username": "bob"}})

        self.assertIn("@alice", text)
        self.assertIn("@bob", text)

    def test_save_report_writes_file_with_sensible_name(self):
        path = report.save_report("ip", IP, "md", self.tmp.name, now=NOW)

        self.assertEqual(path.name, "ip_8.8.8.8_20261129-153000.md")
        self.assertTrue(path.read_text(encoding="utf-8").startswith("# ShockwaveTR report"))

    def test_save_json_round_trips(self):
        path = report.save_report("ip", {"é": "ñ"}, "json", self.tmp.name, now=NOW)

        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"é": "ñ"})

    def test_unknown_format_is_rejected(self):
        with self.assertRaises(ValueError):
            report.save_report("ip", IP, "pdf", self.tmp.name)

    def test_write_output_picks_format_from_extension(self):
        md = report.write_output("ip", IP, Path(self.tmp.name) / "sub" / "r.md")
        js = report.write_output("ip", IP, Path(self.tmp.name) / "r.json")

        self.assertTrue(md.read_text(encoding="utf-8").startswith("# "))
        self.assertEqual(json.loads(js.read_text(encoding="utf-8"))["ip"], "8.8.8.8")

    def test_links(self):
        self.assertEqual(report.extract_links("ip", IP), [("Google Maps (approximate)", "https://maps.example/x")])

        links = report.extract_links("username", USER)
        self.assertEqual([label for label, _ in links], ["GitHub", "X (verify manually)"])

        many = report.extract_links("username", {"alice": USER, "bob": {**USER, "username": "bob"}})
        self.assertTrue(all(" · " in label for label, _ in many))

        name = report.extract_links("name", {"search_engines": {"Bing": "u1"}, "targeted_sources": {"GitHub": "u2"}})
        self.assertEqual(len(name), 2)

        self.assertEqual(report.extract_links("phone", {}), [])


if __name__ == "__main__":
    unittest.main()
