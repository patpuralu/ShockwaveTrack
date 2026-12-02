"""IP lookup tests (no network)."""

import unittest
from unittest import mock

from shockwavetr.core.geoip import GeoIPError
from shockwavetr.modules import ip_lookup

SAMPLE = {
    "success": True,
    "type": "IPv4",
    "country": "United States",
    "country_code": "US",
    "city": "Mountain View",
    "latitude": 37.4,
    "longitude": -122.08,
    "flag": {"emoji": "🇺🇸"},
    "connection": {"asn": 15169, "org": "Google LLC", "isp": "Google LLC", "domain": "google.com"},
    "timezone": {"id": "America/Los_Angeles", "abbr": "PST", "utc": "-08:00"},
}


class TestIPLookup(unittest.TestCase):

    def setUp(self):
        patch = mock.patch.object(ip_lookup, "reverse_lookup", return_value="dns.google")
        self.reverse = patch.start()
        self.addCleanup(patch.stop)

    def test_reverse_dns_is_included(self):
        with mock.patch.object(ip_lookup, "fetch_geoip", return_value=SAMPLE), \
                mock.patch.object(ip_lookup, "save_history"):
            result = ip_lookup.lookup_ip("8.8.8.8")

        self.assertEqual(result["reverse_dns"], "dns.google")
        self.reverse.assert_called_once()

    def test_reverse_dns_is_not_attempted_for_private_addresses(self):
        with self.assertRaises(ip_lookup.IPLookupError):
            ip_lookup.lookup_ip("10.0.0.1")

        self.reverse.assert_not_called()

    def test_local_time_comes_from_the_utc_offset(self):
        from datetime import datetime, timedelta, timezone

        sample = {**SAMPLE, "timezone": {"id": "Asia/Tokyo", "offset": 32400, "utc": "+09:00"}}

        with mock.patch.object(ip_lookup, "fetch_geoip", return_value=sample), \
                mock.patch.object(ip_lookup, "save_history"):
            result = ip_lookup.lookup_ip("8.8.8.8")

        expected = datetime.now(timezone.utc) + timedelta(hours=9)
        got = datetime.strptime(result["local_time"], "%Y-%m-%d %H:%M")

        self.assertLess(abs((got - expected.replace(tzinfo=None)).total_seconds()), 120)

    def test_missing_offset_gives_no_local_time(self):
        with mock.patch.object(ip_lookup, "fetch_geoip", return_value=SAMPLE), \
                mock.patch.object(ip_lookup, "save_history"):
            self.assertIsNone(ip_lookup.lookup_ip("8.8.8.8")["local_time"])

    def test_maps_fields(self):
        with mock.patch.object(ip_lookup, "fetch_geoip", return_value=SAMPLE), \
                mock.patch.object(ip_lookup, "save_history") as save:
            result = ip_lookup.lookup_ip(" 8.8.8.8 ")

        self.assertEqual(result["ip"], "8.8.8.8")
        self.assertEqual(result["country_code"], "US")
        self.assertEqual(result["organization"], "Google LLC")
        self.assertEqual(result["timezone_id"], "America/Los_Angeles")
        self.assertEqual(result["flag"], "🇺🇸")
        self.assertIn("37.4,-122.08", result["maps_url"])
        save.assert_called_once()

    def test_missing_coordinates_give_no_map_link(self):
        sample = {**SAMPLE, "latitude": None, "longitude": None}

        with mock.patch.object(ip_lookup, "fetch_geoip", return_value=sample), \
                mock.patch.object(ip_lookup, "save_history"):
            self.assertIsNone(ip_lookup.lookup_ip("8.8.8.8")["maps_url"])

    def test_private_loopback_and_multicast_are_explained(self):
        cases = {
            "192.168.1.1": "Private",
            "127.0.0.1": "Loopback",
            "224.0.0.1": "Multicast",
        }

        for address, expected in cases.items():
            with self.subTest(address=address), \
                    mock.patch.object(ip_lookup, "fetch_geoip") as fetch:
                with self.assertRaisesRegex(ip_lookup.IPLookupError, expected):
                    ip_lookup.lookup_ip(address)

                fetch.assert_not_called()

    def test_invalid_input(self):
        for value in ("999.1.1.1", "", "example.com", None):
            with self.subTest(value=value):
                with self.assertRaises(ip_lookup.IPLookupError):
                    ip_lookup.lookup_ip(value)

    def test_service_error_becomes_lookup_error(self):
        with mock.patch.object(ip_lookup, "fetch_geoip", side_effect=GeoIPError("rate limited")):
            with self.assertRaisesRegex(ip_lookup.IPLookupError, "rate limited"):
                ip_lookup.lookup_ip("8.8.8.8")

    def test_ipv6(self):
        with mock.patch.object(ip_lookup, "fetch_geoip", return_value=SAMPLE), \
                mock.patch.object(ip_lookup, "save_history"):
            self.assertEqual(
                ip_lookup.lookup_ip("2001:4860:4860::8888")["ip"], "2001:4860:4860::8888"
            )


if __name__ == "__main__":
    unittest.main()
