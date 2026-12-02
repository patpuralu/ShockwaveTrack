"""HTTP helper tests."""

import unittest

import requests

from shockwavetr.core.http import friendly_error, redact


class TestFriendlyError(unittest.TestCase):

    def test_timeouts(self):
        self.assertEqual(friendly_error(requests.exceptions.ConnectTimeout("x")), "Timed out")
        self.assertEqual(friendly_error(requests.exceptions.ReadTimeout("x")), "Timed out")

    def test_offline_is_recognised(self):
        error = requests.exceptions.ConnectionError(
            "HTTPSConnectionPool(host='x.com', port=443): Max retries exceeded "
            "(Caused by NameResolutionError: Failed to resolve 'x.com' "
            "([Errno -3] Temporary failure in name resolution))"
        )

        self.assertEqual(friendly_error(error), "Could not resolve the host name (offline?)")

    def test_other_connection_errors(self):
        self.assertEqual(friendly_error(requests.exceptions.ConnectionError("refused")), "Could not connect")

    def test_tls_and_redirects(self):
        self.assertEqual(friendly_error(requests.exceptions.SSLError("bad")), "TLS / certificate error")
        self.assertEqual(friendly_error(requests.exceptions.TooManyRedirects("x")), "Too many redirects")

    def test_generic_errors_are_redacted_and_truncated(self):
        text = friendly_error(Exception("failed for url ?apiKey=SECRET123&x=1 " + "y" * 500))

        self.assertNotIn("SECRET123", text)
        self.assertLessEqual(len(text), 120)

    def test_connection_errors_never_leak_urls(self):
        error = requests.exceptions.ConnectionError("url: https://api/?apiKey=SECRET123")

        self.assertNotIn("SECRET123", friendly_error(error))
        self.assertNotIn("SECRET123", redact(error))


if __name__ == "__main__":
    unittest.main()
