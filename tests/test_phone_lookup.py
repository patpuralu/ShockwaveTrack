"""Phone lookup tests (libphonenumber works offline)."""

import unittest
from unittest import mock

from shockwavetr.modules import phone_lookup


class TestPhoneLookup(unittest.TestCase):

    def setUp(self):
        patch = mock.patch.object(phone_lookup, "save_history")
        self.save = patch.start()
        self.addCleanup(patch.stop)

    def test_international_number(self):
        result = phone_lookup.lookup_phone("+34 612 345 678")

        self.assertEqual(result["country_code"], 34)
        self.assertEqual(result["region_code"], "ES")
        self.assertEqual(result["type"], "Mobile")
        self.assertEqual(result["e164_format"], "+34612345678")
        self.assertTrue(result["valid"])
        self.assertTrue(result["note"])
        self.save.assert_called_once()

    def test_mobile_dialing_format(self):
        result = phone_lookup.lookup_phone("+34 612 345 678")

        self.assertEqual(result["mobile_dialing"].replace(" ", ""), "612345678")

    def test_mobile_dialing_from_abroad_keeps_the_prefix(self):
        result = phone_lookup.lookup_phone("+1 650 253 0000")

        self.assertIn("650", result["mobile_dialing"])

    def test_national_number_needs_region(self):
        self.assertEqual(
            phone_lookup.lookup_phone("612345678", "es")["e164_format"], "+34612345678"
        )

        with self.assertRaisesRegex(ValueError, "country code"):
            phone_lookup.lookup_phone("612345678")

    def test_unknown_region(self):
        with self.assertRaisesRegex(ValueError, "region"):
            phone_lookup.lookup_phone("612345678", "ZZ")

    def test_invalid_numbers(self):
        for value in ("12345", "+34 000", "abc", ""):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    phone_lookup.lookup_phone(value, "ES")

        self.save.assert_not_called()


if __name__ == "__main__":
    unittest.main()
