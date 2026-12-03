"""Diagnostics tests (no real network)."""

import socket
import unittest
from pathlib import Path
from unittest import mock

import requests

from shockwavetr import settings
from shockwavetr.modules import diagnostics as dx
from tests.support import UITestCase


class TestChecks(UITestCase):

    def test_python_version(self):
        self.assertEqual(dx.check_python()["state"], "ok")

        with mock.patch.object(dx.platform, "python_version_tuple", return_value=("3", "7", "1")), \
                mock.patch.object(dx.platform, "python_version", return_value="3.7.1"):
            result = dx.check_python()

        self.assertEqual(result["state"], "bad")
        self.assertIn("needs 3.9+", result["detail"])

    def test_dependencies_are_reported_with_versions(self):
        results = {item["name"]: item for item in dx.check_dependencies()}

        self.assertEqual(set(results), {"requests", "phonenumbers", "dnspython", "python-dotenv", "rich", "psutil"})
        self.assertTrue(all(item["state"] == "ok" for item in results.values()))
        self.assertRegex(results["rich"]["detail"], r"^\d+\.\d+")

    def test_missing_required_dependency_is_a_problem_and_optional_is_a_warning(self):
        real_import = dx.importlib.import_module

        def fake_import(name, *args):
            if name in ("dns", "psutil"):
                raise ImportError(name)

            return real_import(name, *args)

        with mock.patch.object(dx.importlib, "import_module", side_effect=fake_import):
            results = {item["name"]: item for item in dx.check_dependencies()}

        self.assertEqual(results["dnspython"]["state"], "bad")
        self.assertIn("pip install dnspython", results["dnspython"]["detail"])
        self.assertEqual(results["psutil"]["state"], "warn")
        self.assertIn("fallback", results["psutil"]["detail"])

    def test_terminal_report(self):
        self.use_console(color=True)
        good = dx.check_terminal()
        self.assertEqual(good["state"], "ok")
        self.assertIn("truecolor colour", good["detail"])

        self.use_console(color=False)
        plain = dx.check_terminal()
        self.assertEqual(plain["state"], "warn")
        self.assertIn("no colour", plain["detail"])

        self.use_console(encoding="ascii")
        self.assertIn("ASCII only", dx.check_terminal()["detail"])

    def test_data_folder(self):
        with mock.patch.object(settings, "DATA_DIR", self.tmp.name):
            self.assertEqual(dx.check_data_folder()["state"], "ok")

        blocker = Path(self.tmp.name) / "blocker"
        blocker.write_text("x")                      # a folder inside a file can't exist on any OS

        with mock.patch.object(settings, "DATA_DIR", str(blocker / "data")):
            self.assertEqual(dx.check_data_folder()["state"], "bad")

    def test_whois_key(self):
        with mock.patch.object(settings, "WHOISXML_API_KEY", "k"):
            self.assertEqual(dx.check_whois_key()["state"], "ok")

        with mock.patch.object(settings, "WHOISXML_API_KEY", ""):
            self.assertEqual(dx.check_whois_key()["state"], "warn")


class TestNetworkChecks(unittest.TestCase):

    def good_response(self):
        response = mock.Mock()
        response.json.return_value = {"success": True}
        response.text = "1.2.3.4"

        return response

    def test_all_reachable(self):
        with mock.patch.object(dx.socket, "getaddrinfo", return_value=[]), \
                mock.patch.object(dx, "get", return_value=self.good_response()):
            results = dx.check_network()

        self.assertEqual([item["state"] for item in results], ["ok", "ok", "ok"])
        self.assertTrue(all(item["detail"].endswith(" ms") for item in results))

    def test_offline_is_explained_in_plain_words(self):
        with mock.patch.object(dx.socket, "getaddrinfo", side_effect=socket.gaierror(-2, "x")), \
                mock.patch.object(dx, "get", side_effect=requests.exceptions.ConnectionError(
                    "Failed to resolve (name resolution)")):
            results = dx.check_network()

        self.assertEqual([item["state"] for item in results], ["bad", "bad", "bad"])
        self.assertIn("offline", results[0]["detail"])
        self.assertIn("offline", results[1]["detail"])

    def test_service_errors(self):
        broken = mock.Mock()
        broken.json.return_value = {"success": False}
        broken.text = ""

        with mock.patch.object(dx.socket, "getaddrinfo", return_value=[]), \
                mock.patch.object(dx, "get", return_value=broken):
            results = dx.check_network()

        self.assertEqual(results[1]["detail"], "The service answered with an error")
        self.assertEqual(results[2]["detail"], "Empty answer")


class TestRunChecks(UITestCase):

    def test_summary_counts_and_skipping_the_network(self):
        data = dx.run_checks(network=False)
        names = [item["name"] for item in data["checks"]]

        self.assertNotIn("DNS resolution", names)
        self.assertEqual(sum(data["summary"].values()), len(data["checks"]))

    def test_includes_network_checks_by_default(self):
        fake = [{"name": "DNS resolution", "state": "bad", "detail": "x"}]

        with mock.patch.object(dx, "check_network", return_value=fake):
            data = dx.run_checks()

        self.assertIn("DNS resolution", [item["name"] for item in data["checks"]])
        self.assertGreaterEqual(data["summary"]["bad"], 1)


if __name__ == "__main__":
    unittest.main()
