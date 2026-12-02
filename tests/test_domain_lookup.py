"""Domain lookup tests (no internet)."""

import os
import shutil
import socket
import ssl
import subprocess
import tempfile
import threading
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from shockwavetr import settings
from shockwavetr.core import dns_tools
from shockwavetr.core.http import redact
from shockwavetr.modules import domain_lookup as dl


class TestLookupDomain(unittest.TestCase):

    def run_lookup(self, value, txt=None, dmarc=None, tls=None):
        txt = txt or []

        with mock.patch.object(dl, "resolve_domain",
                               return_value={"ipv4": ["93.184.216.34"], "ipv6": []}) as resolve, \
                mock.patch.object(dl, "get_server_information", return_value={"country": "US"}), \
                mock.patch.object(dl, "get_whois_information", return_value={"available": False}), \
                mock.patch.object(dl, "get_dns_records",
                                  return_value={"A": ["93.184.216.34"], "TXT": txt}), \
                mock.patch.object(dl, "get_dmarc_records", return_value=dmarc or []), \
                mock.patch.object(dl, "get_tls_info", return_value=tls or {"available": False}), \
                mock.patch.object(dl.dns_tools, "make_resolver", return_value=object()), \
                mock.patch.object(dl, "save_history") as save:
            result = dl.lookup_domain(value)

        return result, resolve, save

    def test_plain_domain(self):
        result, _, save = self.run_lookup("Example.COM")

        self.assertEqual(result["domain"], "example.com")
        self.assertEqual(result["server_information"], {"country": "US"})
        self.assertEqual(set(result), {"domain", "addresses", "server_information", "whois",
                                       "tls", "email_security", "dns_records"})
        save.assert_called_once()

    def test_url_is_accepted(self):
        result, resolve, _ = self.run_lookup("https://www.example.com:443/login?x=1")

        self.assertEqual(result["domain"], "www.example.com")
        resolve.assert_called_once_with("www.example.com")

    def test_email_security_is_derived_from_txt_and_dmarc(self):
        result, _, _ = self.run_lookup(
            "example.com",
            txt=['"v=spf1 include:_spf.example.com -all"'],
            dmarc=['"v=DMARC1; p=quarantine"'],
        )

        self.assertEqual(result["email_security"]["spf"]["policy"], "-all")
        self.assertEqual(result["email_security"]["dmarc"]["policy"], "quarantine")

    def test_tls_result_is_passed_through(self):
        result, _, _ = self.run_lookup("example.com", tls={"available": True, "valid": True})

        self.assertTrue(result["tls"]["valid"])

    def test_invalid_domain(self):
        for value in ("not a domain", "localhost", "", "http://"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                dl.lookup_domain(value)


class TestEmailSecurity(unittest.TestCase):

    def test_spf_qualifiers(self):
        cases = {
            "v=spf1 -all": ("-all", "strict"),
            "v=spf1 a mx ~all": ("~all", "soft fail"),
            "v=spf1 ?all": ("?all", "neutral"),
            "v=spf1 +all": ("+all", "permissive"),
            "v=spf1 all": ("+all", "permissive"),
        }

        for record, (policy, word) in cases.items():
            with self.subTest(record=record):
                spf = dl.analyze_email_security([f'"{record}"'], [])["spf"]

                self.assertEqual(spf["policy"], policy)
                self.assertIn(word, spf["assessment"])

    def test_spf_without_all_mechanism(self):
        spf = dl.analyze_email_security(['"v=spf1 include:x.com"'], [])["spf"]

        self.assertTrue(spf["present"])
        self.assertIsNone(spf["policy"])

    def test_split_txt_strings_are_joined(self):
        spf = dl.analyze_email_security(['"v=spf1 include:a.com " "-all"'], [])["spf"]

        self.assertEqual(spf["policy"], "-all")

    def test_unrelated_txt_records_are_ignored(self):
        result = dl.analyze_email_security(['"google-site-verification=abc"'], [])

        self.assertFalse(result["spf"]["present"])
        self.assertFalse(result["dmarc"]["present"])

    def test_dmarc_policies(self):
        for policy, word in (("reject", "strict"), ("quarantine", "moderate"), ("none", "monitoring")):
            with self.subTest(policy=policy):
                dmarc = dl.analyze_email_security(
                    [], [f'"v=DMARC1; p={policy}; rua=mailto:r@example.com"']
                )["dmarc"]

                self.assertEqual(dmarc["policy"], policy)
                self.assertIn(word, dmarc["assessment"])
                self.assertEqual(dmarc["reports_to"], "mailto:r@example.com")


@contextmanager
def tls_server(directory):
    """A local TLS server with a throw-away self-signed certificate."""
    key, cert = Path(directory) / "key.pem", Path(directory) / "cert.pem"

    subprocess.run(
        ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", str(key),
         "-out", str(cert), "-days", "2", "-subj", "/CN=localhost/O=Shockwave Test",
         "-addext", "subjectAltName=DNS:localhost,DNS:alt.localhost"],
        check=True, capture_output=True,
    )

    server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server_context.load_cert_chain(cert, key)

    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    listener.settimeout(5)

    def serve():
        try:
            connection, _ = listener.accept()
            with server_context.wrap_socket(connection, server_side=True):
                pass
        except (OSError, ssl.SSLError):
            pass

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()

    try:
        yield listener.getsockname()[1], cert
    finally:
        listener.close()
        thread.join(timeout=5)


@unittest.skipUnless(shutil.which("openssl"), "openssl is needed to build a test certificate")
class TestTLS(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_trusted_certificate_details(self):
        with tls_server(self.tmp.name) as (port, cert):
            context = ssl.create_default_context(cafile=str(cert))
            info = dl.get_tls_info("localhost", port=port, timeout=5, context=context)

        self.assertTrue(info["valid"])
        self.assertEqual(info["subject"], "localhost")
        self.assertEqual(info["issuer"], "Shockwave Test")
        self.assertEqual(info["alt_names"], ["localhost", "alt.localhost"])
        self.assertIn(info["days_left"], (0, 1, 2))
        self.assertTrue(info["tls_version"].startswith("TLS"))
        self.assertLess(info["not_before"], info["not_after"])

    def test_untrusted_certificate_is_reported_with_the_reason(self):
        with tls_server(self.tmp.name) as (port, _):
            info = dl.get_tls_info("localhost", port=port, timeout=5)

        self.assertTrue(info["available"])
        self.assertFalse(info["valid"])
        self.assertIn("self", info["error"].lower())

    def test_no_tls_service(self):
        listener = socket.socket()
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        listener.close()  # nothing is listening any more

        info = dl.get_tls_info("127.0.0.1", port=port, timeout=2)

        self.assertFalse(info["available"])
        self.assertIn(str(port), info["message"])


class TestDNSTools(unittest.TestCase):

    def test_query_without_resolver_returns_nothing(self):
        self.assertEqual(dns_tools.query(None, "example.com", "A"), [])

    def test_query_swallows_dns_errors(self):
        import dns.resolver

        resolver = mock.Mock()
        resolver.resolve.side_effect = dns.resolver.NXDOMAIN()

        self.assertEqual(dns_tools.query(resolver, "nope.example", "A"), [])

    def test_reverse_lookup_strips_the_trailing_dot(self):
        with mock.patch.object(dns_tools, "make_resolver", return_value=object()), \
                mock.patch.object(dns_tools, "query", return_value=["dns.google."]) as query:
            self.assertEqual(dns_tools.reverse_lookup("8.8.8.8"), "dns.google")

        self.assertEqual(str(query.call_args[0][1]), "8.8.8.8.in-addr.arpa.")

    def test_reverse_lookup_handles_missing_dnspython_and_bad_input(self):
        with mock.patch.object(dns_tools, "make_resolver", return_value=None):
            self.assertIsNone(dns_tools.reverse_lookup("8.8.8.8"))

        self.assertIsNone(dns_tools.reverse_lookup("not-an-ip"))


class TestWhois(unittest.TestCase):

    def test_not_configured(self):
        with mock.patch.object(settings, "WHOISXML_API_KEY", ""):
            result = dl.get_whois_information("example.com")

        self.assertFalse(result["available"])
        self.assertIn("not configured", result["message"])

    def test_api_key_never_leaks_through_errors(self):
        error = Exception(
            "401 Client Error: Unauthorized for url: "
            "https://www.whoisxmlapi.com/whoisserver/WhoisService"
            "?apiKey=SECRET123&domainName=example.com&outputFormat=JSON"
        )

        with mock.patch.object(settings, "WHOISXML_API_KEY", "SECRET123"), \
                mock.patch.object(dl, "get", side_effect=error):
            result = dl.get_whois_information("example.com")

        self.assertFalse(result["available"])
        self.assertNotIn("SECRET123", result["message"])
        self.assertIn("apiKey=***", result["message"])

    def test_api_error_payload(self):
        response = mock.Mock()
        response.json.return_value = {"ErrorMessage": {"msg": "Access restricted"}}

        with mock.patch.object(settings, "WHOISXML_API_KEY", "k"), \
                mock.patch.object(dl, "get", return_value=response):
            result = dl.get_whois_information("example.com")

        self.assertFalse(result["available"])
        self.assertEqual(result["message"], "Access restricted")

    def test_registry_data_is_used_as_fallback(self):
        response = mock.Mock()
        response.json.return_value = {"WhoisRecord": {
            "registrarName": "Example Registrar",
            "registryData": {"createdDate": "2000-01-01", "expiresDate": "2030-01-01"},
        }}

        with mock.patch.object(settings, "WHOISXML_API_KEY", "k"), \
                mock.patch.object(dl, "get", return_value=response):
            result = dl.get_whois_information("example.com")

        self.assertTrue(result["available"])
        self.assertEqual(result["registrar"], "Example Registrar")
        self.assertEqual(result["creation_date"], "2000-01-01")


class TestSecretsHandling(unittest.TestCase):

    def test_redact(self):
        self.assertEqual(redact("x?apiKey=abc&y=1"), "x?apiKey=***&y=1")
        self.assertEqual(redact("token=abc"), "token=***")
        self.assertEqual(redact("nothing here"), "nothing here")

    def test_placeholder_key_from_env_example_is_ignored(self):
        for value in ("YOUR_API_KEY_HERE", "YOUR_API_KEY", "", "  "):
            with self.subTest(value=value), mock.patch.dict(os.environ, {"K": value}):
                self.assertEqual(settings._env_key("K"), "")

        with mock.patch.dict(os.environ, {"K": " real-key "}):
            self.assertEqual(settings._env_key("K"), "real-key")

    def test_bad_numbers_in_env_fall_back_to_default(self):
        with mock.patch.dict(os.environ, {"N": "abc"}):
            self.assertEqual(settings._env_int("N", 7), 7)

        with mock.patch.dict(os.environ, {"N": "-3"}):
            self.assertEqual(settings._env_int("N", 7), 7)


if __name__ == "__main__":
    unittest.main()
