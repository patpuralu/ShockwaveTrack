"""History tests (always run against a temporary directory)."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from shockwavetr import settings
from shockwavetr.core import history


class HistoryTestCase(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        patches = [
            mock.patch.object(settings, "HISTORY_DIR", self.tmp.name),
            mock.patch.object(settings, "HISTORY_MAX_ENTRIES", 5),
            mock.patch.object(history, "_enabled", True),
        ]

        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

        self.dir = Path(self.tmp.name)


class TestHistory(HistoryTestCase):

    def test_round_trip(self):
        self.assertTrue(history.save_history("ip_lookup", "8.8.8.8", {"a": 1}))

        entries = history.load_history("ip_lookup")

        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["query"], "8.8.8.8")
        self.assertEqual(entries[0]["results"], {"a": 1})

    def test_entries_are_capped(self):
        for index in range(8):
            history.save_history("name_search", f"query {index}", {})

        entries = history.load_history("name_search")

        self.assertEqual(len(entries), 5)
        self.assertEqual(entries[-1]["query"], "query 7")
        self.assertEqual(entries[0]["query"], "query 3")

    def test_disabled_history_writes_nothing(self):
        with mock.patch.object(history, "_enabled", False):
            self.assertFalse(history.save_history("ip_lookup", "8.8.8.8", {}))

        self.assertEqual(list(self.dir.glob("*.json")), [])

    def test_corrupt_file_is_moved_aside(self):
        (self.dir / "ip_lookup.json").write_text("{not json", encoding="utf-8")

        self.assertTrue(history.save_history("ip_lookup", "1.1.1.1", {}))

        self.assertEqual(len(history.load_history("ip_lookup")), 1)
        self.assertTrue((self.dir / "ip_lookup.corrupt").exists())

    def test_category_cannot_escape_directory(self):
        history.save_history("../../evil", "x", {})

        self.assertEqual([p.name for p in self.dir.glob("*.json")], ["evil.json"])

    def test_legacy_names_are_mapped(self):
        history.save_history("ip_tracker", "8.8.8.8", {})

        self.assertTrue((self.dir / "ip_lookup.json").exists())

    def test_unserialisable_values_do_not_crash(self):
        self.assertTrue(history.save_history("ip_lookup", "x", {"obj": object()}))

    def test_clear_one_and_all(self):
        history.save_history("ip_lookup", "a", {})
        history.save_history("name_search", "b", {})

        self.assertTrue(history.clear_history("ip_lookup"))
        self.assertEqual(history.load_history("ip_lookup"), [])
        self.assertEqual(len(history.load_history("name_search")), 1)

        self.assertTrue(history.clear_history())
        self.assertEqual(list(self.dir.glob("*.json")), [])

    def test_file_is_valid_json(self):
        history.save_history("ip_lookup", "a", {"é": "ñ"})

        data = json.loads((self.dir / "ip_lookup.json").read_text(encoding="utf-8"))

        self.assertEqual(data[0]["results"], {"é": "ñ"})


if __name__ == "__main__":
    unittest.main()
