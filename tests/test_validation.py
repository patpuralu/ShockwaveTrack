"""Validation tests."""

import unittest

from shockwavetr.core.validation import (
    extract_domain,
    validate_domain,
    validate_ip,
    validate_name,
    validate_phone,
    validate_region,
    validate_username,
)


class TestValidation(unittest.TestCase):

    def test_valid_ipv4(self):
        self.assertTrue(validate_ip("8.8.8.8"))

    def test_valid_ipv6(self):
        self.assertTrue(validate_ip("2001:4860:4860::8888"))

    def test_invalid_ip(self):
        self.assertFalse(validate_ip("999.999.999.999"))

    def test_valid_domain(self):
        self.assertTrue(validate_domain("example.com"))

    def test_domain_with_subdomain(self):
        self.assertTrue(validate_domain("mail.example.com"))

    def test_idn_domain(self):
        self.assertTrue(validate_domain("bücher.example"))

    def test_invalid_domain(self):
        self.assertFalse(validate_domain("not a domain"))

    def test_domain_without_tld(self):
        self.assertFalse(validate_domain("localhost"))

    def test_domain_label_too_long(self):
        self.assertFalse(validate_domain("a" * 64 + ".com"))

    def test_extract_domain_from_url(self):
        self.assertEqual(
            extract_domain("https://Example.com:8080/path?q=1"), "example.com"
        )

    def test_extract_domain_plain_and_trailing_dot(self):
        self.assertEqual(extract_domain("  Example.com. "), "example.com")

    def test_extract_domain_with_path_and_no_scheme(self):
        self.assertEqual(extract_domain("example.com/some/page"), "example.com")

    def test_extract_domain_from_email(self):
        self.assertEqual(extract_domain("someone@example.com"), "example.com")

    def test_extract_domain_rejects_non_string(self):
        self.assertEqual(extract_domain(None), "")

    def test_valid_phone(self):
        self.assertTrue(validate_phone("+442083661177"))

    def test_invalid_phone(self):
        self.assertFalse(validate_phone("12345", "US"))

    def test_phone_with_region(self):
        self.assertTrue(validate_phone("612345678", "ES"))

    def test_region_codes(self):
        self.assertTrue(validate_region("es"))
        self.assertFalse(validate_region("ZZ"))
        self.assertFalse(validate_region(""))

    def test_valid_username(self):
        self.assertTrue(validate_username("patpuralu_01"))

    def test_long_username(self):
        self.assertTrue(validate_username("a" * 39))  # GitHub maximum

    def test_invalid_username(self):
        self.assertFalse(validate_username("user name!"))

    def test_valid_name(self):
        self.assertTrue(validate_name("John Smith"))

    def test_invalid_name(self):
        self.assertFalse(validate_name(""))

    def test_name_only_symbols(self):
        self.assertFalse(validate_name("123456"))


if __name__ == "__main__":
    unittest.main()
