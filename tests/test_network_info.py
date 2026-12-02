"""Network information tests (parsers and subnet maths, no system calls)."""

import unittest
from unittest import mock

from shockwavetr.modules import network_info as ni

WINDOWS_ROUTES = """\
===========================================================================
IPv4 Route Table
===========================================================================
Active Routes:
Network Destination        Netmask          Gateway       Interface  Metric
          0.0.0.0          0.0.0.0      192.168.1.1    192.168.1.50     25
          0.0.0.0          0.0.0.0         10.8.0.1        10.8.0.2      5
        127.0.0.0        255.0.0.0         On-link         127.0.0.1    331
      192.168.1.0    255.255.255.0         On-link    192.168.1.50    281
"""

WINDOWS_SINGLE = """\
Network Destination        Netmask          Gateway       Interface  Metric
          0.0.0.0          0.0.0.0      192.168.1.1    192.168.1.50     25
"""

LINUX_ROUTES = """\
default via 192.168.1.1 dev eth0 proto dhcp metric 100
default via 10.0.0.1 dev wlan0 proto dhcp metric 600
"""

MACOS_ROUTE = """\
   route to: default
destination: default
       mask: default
    gateway: 192.168.0.1
  interface: en0
"""


class TestGatewayParsing(unittest.TestCase):

    def test_windows_reads_the_gateway_column(self):
        # Regression: v2.0 read the netmask column and never found a gateway.
        self.assertEqual(ni.parse_gateway_windows(WINDOWS_SINGLE), "192.168.1.1")

    def test_windows_prefers_lowest_metric(self):
        self.assertEqual(ni.parse_gateway_windows(WINDOWS_ROUTES), "10.8.0.1")

    def test_windows_no_default_route(self):
        self.assertIsNone(ni.parse_gateway_windows("0.0.0.0 0.0.0.0 On-link 1.2.3.4 10"))

    def test_linux_prefers_lowest_metric(self):
        self.assertEqual(ni.parse_gateway_linux(LINUX_ROUTES), "192.168.1.1")

    def test_linux_without_metric(self):
        self.assertEqual(ni.parse_gateway_linux("default via 10.1.1.1 dev eth0"), "10.1.1.1")

    def test_linux_empty(self):
        self.assertIsNone(ni.parse_gateway_linux(""))

    def test_macos(self):
        self.assertEqual(ni.parse_gateway_macos(MACOS_ROUTE), "192.168.0.1")

    def test_command_failure_returns_none(self):
        with mock.patch.object(ni, "_run", side_effect=OSError("no such command")):
            self.assertIsNone(ni.get_default_gateway())


IP_ADDR = """\
1: lo    inet 127.0.0.1/8 scope host lo\\       valid_lft forever preferred_lft forever
2: wlan0    inet 192.168.1.5/24 brd 192.168.1.255 scope global dynamic wlan0\\       valid_lft 86000sec
3: rmnet0    inet 10.4.7.9/21 scope global rmnet0\\       valid_lft forever
4: dummy    inet6 fe80::1/64 scope link
"""


class TestIpAddrFallback(unittest.TestCase):

    def test_parse_ip_addr(self):
        self.assertEqual(ni.parse_ip_addr(IP_ADDR), [
            ("wlan0", "192.168.1.5", "255.255.255.0"),
            ("rmnet0", "10.4.7.9", "255.255.248.0"),
        ])

    def test_garbage_is_ignored(self):
        self.assertEqual(ni.parse_ip_addr("nothing useful\n\n3: x inet 1.2.3.4/99"), [])

    def test_used_when_psutil_is_missing(self):
        import sys

        with mock.patch.dict(sys.modules, {"psutil": None}), \
                mock.patch.object(ni, "_run", return_value=IP_ADDR), \
                mock.patch.object(ni.os, "name", "posix"), \
                mock.patch.object(ni.sys, "platform", "linux"):
            interfaces = ni.get_local_interfaces()

        self.assertEqual([i["interface"] for i in interfaces], ["wlan0", "rmnet0"])
        self.assertEqual(interfaces[1]["cidr"], 21)

    def test_failing_ip_command_falls_through(self):
        import sys

        with mock.patch.dict(sys.modules, {"psutil": None}), \
                mock.patch.object(ni, "_run", side_effect=OSError("no ip command")), \
                mock.patch.object(ni.socket, "getaddrinfo", return_value=[]):
            self.assertEqual(ni.get_local_interfaces(), [])


class TestSubnets(unittest.TestCase):

    def test_networks_larger_than_a_slash_24_list_their_subnets(self):
        info = ni.describe_network("eth0", "10.0.0.5", "255.255.254.0")

        self.assertEqual(info["subnets_24_total"], 2)
        self.assertEqual(info["subnets_24"], ["10.0.0.0/24", "10.0.1.0/24"])

    def test_the_list_is_capped(self):
        info = ni.describe_network("eth0", "10.0.0.5", "255.0.0.0")

        self.assertEqual(info["subnets_24_total"], 65536)
        self.assertEqual(len(info["subnets_24"]), ni.MAX_SUBNETS_LISTED)

    def test_a_slash_24_or_smaller_has_none(self):
        for mask in ("255.255.255.0", "255.255.255.128"):
            with self.subTest(mask=mask):
                info = ni.describe_network("eth0", "10.0.0.5", mask)

                self.assertIsNone(info["subnets_24_total"])
                self.assertEqual(info["subnets_24"], [])


class TestDescribeNetwork(unittest.TestCase):

    def test_slash_24(self):
        info = ni.describe_network("eth0", "192.168.1.50", "255.255.255.0")

        self.assertEqual(info["network"], "192.168.1.0")
        self.assertEqual(info["broadcast"], "192.168.1.255")
        self.assertEqual(info["first_host"], "192.168.1.1")
        self.assertEqual(info["last_host"], "192.168.1.254")
        self.assertEqual(info["usable_hosts"], 254)
        self.assertEqual(info["cidr"], 24)

    def test_slash_31_has_two_usable_addresses(self):
        info = ni.describe_network("ppp0", "10.0.0.1", "255.255.255.254")

        self.assertEqual(info["usable_hosts"], 2)
        self.assertEqual(info["first_host"], "10.0.0.0")
        self.assertEqual(info["last_host"], "10.0.0.1")

    def test_slash_32_is_a_single_host(self):
        info = ni.describe_network("lo", "10.0.0.5", "255.255.255.255")

        self.assertEqual(info["usable_hosts"], 1)
        self.assertEqual(info["first_host"], "10.0.0.5")
        self.assertIsNone(info["broadcast"])

    def test_unknown_mask_is_not_guessed(self):
        info = ni.describe_network("eth0", "10.0.0.5")

        self.assertIsNone(info["cidr"])
        self.assertIsNone(info["network"])

    def test_garbage_mask_is_handled(self):
        self.assertIsNone(ni.describe_network("eth0", "10.0.0.5", "nonsense")["cidr"])


if __name__ == "__main__":
    unittest.main()
