"""Username search tests (no network)."""

import unittest
from types import SimpleNamespace
from unittest import mock

import requests

from shockwavetr.modules import username_search as us


def response(url, status=200, text=""):
    return SimpleNamespace(url=url, status_code=status, text=text)


class TestClassify(unittest.TestCase):

    URL = "https://github.com/someone"
    CONFIG = {"check": "status"}

    def test_404_is_not_found(self):
        self.assertEqual(us.classify_response(self.CONFIG, self.URL, response(self.URL, 404))[0], "not_found")

    def test_200_is_found(self):
        self.assertEqual(us.classify_response(self.CONFIG, self.URL, response(self.URL))[0], "found")

    def test_marker_turns_200_into_not_found(self):
        config = {"check": "marker", "marker": "Profile Could Not Be Found"}
        resp = response(self.URL, 200, "<p>profile could not be found</p>")

        self.assertEqual(us.classify_response(config, self.URL, resp)[0], "not_found")

    def test_marker_absent_is_found(self):
        config = {"check": "marker", "marker": "gone"}

        self.assertEqual(us.classify_response(config, self.URL, response(self.URL, 200, "hello"))[0], "found")

    def test_blocked_is_unknown(self):
        for code in (401, 403, 429, 503):
            with self.subTest(code=code):
                status, reason = us.classify_response(self.CONFIG, self.URL, response(self.URL, code))
                self.assertEqual(status, "unknown")
                self.assertTrue(reason)

    def test_redirect_to_other_host_is_unknown(self):
        resp = response("https://consent.youtube.com/m?continue=x", 200)

        status, reason = us.classify_response(self.CONFIG, "https://www.youtube.com/@a", resp)

        self.assertEqual(status, "unknown")
        self.assertIn("consent.youtube.com", reason)

    def test_www_prefix_is_ignored(self):
        resp = response("https://www.reddit.com/user/a/", 200)

        self.assertEqual(us.classify_response(self.CONFIG, "https://reddit.com/user/a/", resp)[0], "found")


class TestCheckProfile(unittest.TestCase):

    def test_manual_platform_makes_no_request(self):
        with mock.patch.object(us, "get", side_effect=AssertionError("no request expected")):
            result = us.check_profile("LinkedIn", "someone")

        self.assertEqual(result["status"], "manual")
        self.assertEqual(result["url"], "https://www.linkedin.com/in/someone/")

    def test_invalid_format_for_platform_is_skipped(self):
        with mock.patch.object(us, "get", side_effect=AssertionError("no request expected")):
            result = us.check_profile("Tumblr", "under_score")  # '_' is not valid in a subdomain

        self.assertEqual(result["status"], "skipped")

    def test_network_error_is_unknown(self):
        with mock.patch.object(us, "get", side_effect=requests.ConnectionError("boom")):
            result = us.check_profile("GitHub", "someone")

        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["reason"], "Could not connect")

    def test_unexpected_error_text_is_redacted(self):
        with mock.patch.object(us, "get", side_effect=RuntimeError("bad ?token=SECRET")):
            result = us.check_profile("GitHub", "someone")

        self.assertNotIn("SECRET", result["reason"])


class TestSearch(unittest.TestCase):

    @staticmethod
    def fake_get(url, **kwargs):
        # GitHub exists, everything else is a 404.
        return response(url, 200 if url.startswith("https://github.com/") else 404)

    def test_summary_counts_add_up(self):
        with mock.patch.object(us, "get", side_effect=self.fake_get), \
                mock.patch.object(us, "save_history") as save:
            summary = us.search_username("someone")

        self.assertEqual(summary["platforms_checked"], len(us.PLATFORMS))
        self.assertEqual(summary["found"], 1)
        self.assertEqual(sum(summary[s] for s in us.STATUSES), len(us.PLATFORMS))
        self.assertEqual([r["platform"] for r in summary["results"]],
                         sorted((r["platform"] for r in summary["results"]), key=str.lower))
        save.assert_called_once()

    def test_progress_callback_reports_every_platform(self):
        calls = []

        with mock.patch.object(us, "get", side_effect=self.fake_get), \
                mock.patch.object(us, "save_history"):
            us.search_username("someone", progress=lambda d, t, r: calls.append((d, t, r["platform"])))

        self.assertEqual([c[0] for c in calls], list(range(1, len(us.PLATFORMS) + 1)))
        self.assertTrue(all(c[1] == len(us.PLATFORMS) for c in calls))
        self.assertEqual({c[2] for c in calls}, set(us.PLATFORMS))

    def test_invalid_username_raises(self):
        with self.assertRaises(ValueError):
            us.search_username("not valid!")

    def test_multiple_usernames_dedupe_and_report_errors(self):
        with mock.patch.object(us, "search_username", side_effect=lambda u, progress=None: {"username": u}) as search:
            results = us.search_usernames("a, b ,a,")

        self.assertEqual(list(results), ["a", "b"])
        self.assertEqual(search.call_count, 2)

    def test_bad_entry_does_not_stop_the_others(self):
        with mock.patch.object(us, "get", side_effect=self.fake_get), \
                mock.patch.object(us, "save_history"):
            results = us.search_usernames("good,bad name")

        self.assertIn("error", results["bad name"])
        self.assertEqual(results["good"]["found"], 1)

    def test_empty_and_too_many(self):
        with self.assertRaises(ValueError):
            us.search_usernames(" , ")

        with self.assertRaises(ValueError):
            us.search_usernames(",".join(f"user{i}" for i in range(50)))


if __name__ == "__main__":
    unittest.main()
