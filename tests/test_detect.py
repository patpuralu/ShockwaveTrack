"""Target detection tests."""

import unittest

from shockwavetr.core.detect import detect_target


class TestDetect(unittest.TestCase):

    def kind(self, text):
        return detect_target(text).kind

    def test_ip_addresses(self):
        self.assertEqual(self.kind("8.8.8.8"), "ip")
        self.assertEqual(self.kind("2001:4860:4860::8888"), "ip")
        self.assertEqual(self.kind("http://8.8.8.8/x"), "ip")

    def test_domains_and_urls(self):
        for text in ("example.com", "sub.example.co.uk", "EXAMPLE.org", "foo.es"):
            with self.subTest(text=text):
                self.assertEqual(self.kind(text), "domain")

        found = detect_target("https://Example.com:8080/a?b=1")

        self.assertEqual((found.kind, found.value), ("domain", "example.com"))

    def test_email_looks_up_the_domain_and_says_so(self):
        found = detect_target("jane@example.com")

        self.assertEqual((found.kind, found.value), ("domain", "example.com"))
        self.assertIn("jane", found.note)

    def test_phone_numbers(self):
        international = detect_target("+34 612 345 678")
        national = detect_target("612345678")

        self.assertEqual(international.kind, "phone")
        self.assertFalse(international.needs_region)
        self.assertEqual(national.kind, "phone")
        self.assertTrue(national.needs_region)

    def test_usernames(self):
        self.assertEqual(detect_target("@alice"), ("username", "alice", None, False))
        self.assertEqual(self.kind("alice_01"), "username")

    def test_dotted_name_with_unknown_ending_is_a_username_with_a_hint(self):
        found = detect_target("john.smith")

        self.assertEqual(found.kind, "username")
        self.assertIn("domain:john.smith", found.note)

    def test_names(self):
        self.assertEqual(self.kind("Jane Doe"), "name")
        self.assertEqual(self.kind("José Luis García"), "name")

    def test_prefixes_override_guessing(self):
        self.assertEqual(detect_target("domain:john.smith").kind, "domain")
        self.assertEqual(detect_target("user:alice").kind, "username")
        self.assertEqual(detect_target("name:alice").kind, "name")
        self.assertEqual(detect_target("tel:612345678").needs_region, True)

    def test_url_scheme_is_not_mistaken_for_a_prefix(self):
        self.assertEqual(detect_target("domain://example.com").kind, "domain")

    def test_unusable_input(self):
        for text in ("", "   ", None, "!!!", "#$%"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                detect_target(text)


if __name__ == "__main__":
    unittest.main()
