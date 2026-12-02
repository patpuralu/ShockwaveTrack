"""Runner tests."""

import unittest
from unittest import mock

from shockwavetr import runner


class TestRunner(unittest.TestCase):

    def test_ip_without_a_target_uses_your_own_public_ip(self):
        for empty in (None, "", "   "):
            with self.subTest(value=empty), \
                    mock.patch.object(runner, "get_public_ip", return_value="203.0.113.9"), \
                    mock.patch.object(runner, "lookup_ip", return_value={"ip": "203.0.113.9"}) as lookup:
                runner.run_lookup("ip", empty)

            lookup.assert_called_once_with("203.0.113.9")

    def test_offline_gives_a_helpful_error(self):
        with mock.patch.object(runner, "get_public_ip", return_value=None):
            with self.assertRaisesRegex(ValueError, "offline"):
                runner.run_lookup("ip", "")

    def test_an_explicit_ip_does_not_look_up_your_own(self):
        with mock.patch.object(runner, "get_public_ip") as own, \
                mock.patch.object(runner, "lookup_ip", return_value={}) as lookup:
            runner.run_lookup("ip", "8.8.8.8")

        own.assert_not_called()
        lookup.assert_called_once_with("8.8.8.8")

    def test_doctor_and_network(self):
        with mock.patch.object(runner, "run_checks", return_value={"checks": []}) as checks:
            self.assertEqual(runner.run_lookup("doctor"), {"checks": []})

        checks.assert_called_once()

    def test_unknown_kind(self):
        with self.assertRaises(ValueError):
            runner.run_lookup("nope")


if __name__ == "__main__":
    unittest.main()
