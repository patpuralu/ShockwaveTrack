"""Documentation tests: the README and .env.example must match the code."""

import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from shockwavetr import cli, settings

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
ENV_EXAMPLE = (ROOT / ".env.example").read_text(encoding="utf-8")
SETTINGS_SOURCE = (ROOT / "shockwavetr" / "settings.py").read_text(encoding="utf-8")


def env_variables():
    """Every environment variable the code reads."""
    return sorted(set(re.findall(r'"(SHOCKWAVE_[A-Z_]+|WHOISXML_API_KEY)"', SETTINGS_SOURCE)))


class TestReadmeLinks(unittest.TestCase):

    def test_every_local_file_it_references_exists(self):
        refs = set(re.findall(r'(?:src|srcset|href)="((?:docs|scripts)/[^"#]+)"', README))
        refs |= set(re.findall(r"\]\(((?:docs|scripts)/[^)#]+|LICENSE|SECURITY\.md|CONTRIBUTING\.md)\)", README))

        self.assertTrue(refs, "the README should reference its images")

        for ref in sorted(refs):
            with self.subTest(ref=ref):
                self.assertTrue((ROOT / ref).exists(), f"{ref} is referenced but missing")

    def test_in_page_links_point_to_real_headings(self):
        anchors = set(re.findall(r'href="#([\w-]+)"', README)) | set(re.findall(r"\]\(#([\w-]+)\)", README))
        headings = {
            re.sub(r"[^\w\- ]", "", title).strip().lower().replace(" ", "-")
            for title in re.findall(r"^#{1,4} (.+)$", README, re.M)
        }

        for anchor in sorted(anchors - {""}):
            with self.subTest(anchor=anchor):
                self.assertIn(anchor, headings)

    def test_code_fences_are_balanced(self):
        self.assertEqual(README.count("```") % 2, 0)

    def test_details_blocks_are_balanced(self):
        self.assertEqual(README.count("<details>"), README.count("</details>"))

    def test_version_badge_matches_the_code(self):
        self.assertIn(f"version-{settings.APP_VERSION}", README)
        self.assertEqual(settings.APP_VERSION, "2.0")

    def test_license_is_mit(self):
        self.assertIn("MIT License", (ROOT / "LICENSE").read_text(encoding="utf-8"))
        self.assertIn("MIT", README)


class TestReadmeMatchesTheCode(unittest.TestCase):

    def test_every_command_is_documented(self):
        parser = cli.build_parser()
        commands = next(a for a in parser._actions if getattr(a, "choices", None)).choices

        for command in commands:
            with self.subTest(command=command):
                self.assertRegex(README, rf"shockwavetr {command}\b")

    def test_every_flag_is_documented(self):
        for flag in ("--json", "--output", "--no-color", "--no-history", "--no-splash", "--debug", "--region"):
            with self.subTest(flag=flag):
                self.assertIn(flag, README)

    def test_every_environment_variable_is_documented_in_the_readme(self):
        for name in env_variables():
            with self.subTest(name=name):
                self.assertIn(f"`{name}`", README)

    def test_every_environment_variable_is_in_env_example(self):
        for name in env_variables():
            with self.subTest(name=name):
                self.assertIn(name, ENV_EXAMPLE)

    def test_every_theme_is_documented(self):
        from shockwavetr.ui import theme

        for mode in theme.THEMES:
            with self.subTest(mode=mode):
                self.assertIn(f"`{mode}`", README)
                self.assertIn(mode, ENV_EXAMPLE)

    def test_every_menu_operation_is_documented(self):
        from shockwavetr.ui import menu

        for _, rows in menu.MENU_ROWS:
            for _, name, _ in rows:
                with self.subTest(name=name):
                    self.assertIn(name.split()[0], README)

    def test_the_platform_count_is_right(self):
        from shockwavetr.modules.username_search import PLATFORMS

        self.assertIn(f"{len(PLATFORMS)} platforms", README)

    def test_the_readme_is_in_english(self):
        # The project is documented in English only.
        self.assertNotRegex(README, r"\b(instalación|configuración|ejemplo|usuario)\b")


class TestCommunityFiles(unittest.TestCase):
    """The files that fill GitHub's Issues, Pull requests and Security tabs."""

    def read(self, path):
        return (ROOT / path).read_text(encoding="utf-8")

    def test_every_community_file_exists(self):
        for path in (".github/ISSUE_TEMPLATE/bug_report.yml", ".github/ISSUE_TEMPLATE/feature_request.yml",
                     ".github/ISSUE_TEMPLATE/platform_request.yml", ".github/ISSUE_TEMPLATE/config.yml",
                     ".github/PULL_REQUEST_TEMPLATE.md", ".github/dependabot.yml", ".github/workflows/ci.yml",
                     "SECURITY.md", "CONTRIBUTING.md", "LICENSE"):
            with self.subTest(path=path):
                self.assertTrue((ROOT / path).exists())

    def test_bug_report_asks_for_the_doctor_output_and_warns_about_secrets(self):
        bug = self.read(".github/ISSUE_TEMPLATE/bug_report.yml")

        self.assertIn("shockwavetr doctor", bug)
        self.assertIn("Never paste API keys", bug)

    def test_blank_issues_are_off_and_security_goes_private(self):
        config = self.read(".github/ISSUE_TEMPLATE/config.yml")

        self.assertIn("blank_issues_enabled: false", config)
        self.assertIn("/security/advisories/new", config)

    def test_platform_request_matches_the_check_types_in_the_code(self):
        from shockwavetr.modules.username_search import PLATFORMS

        used = {config["check"] for config in PLATFORMS.values()}
        template = self.read("CONTRIBUTING.md")

        for check in used:
            with self.subTest(check=check):
                self.assertIn(f"`{check}`", template)

    def test_contributing_commands_are_the_real_ones(self):
        guide = self.read("CONTRIBUTING.md")

        self.assertIn("python -m unittest discover -s tests -t .", guide)
        self.assertIn("ruff check .", guide)
        self.assertIn("requirements.txt", guide)

    def test_the_security_policy_names_the_current_version(self):
        self.assertIn(f"({settings.APP_VERSION})", self.read("SECURITY.md"))

    def test_ci_has_least_privilege_and_covers_both_platforms(self):
        ci = self.read(".github/workflows/ci.yml")

        self.assertIn("contents: read", ci)
        self.assertIn("windows-latest", ci)
        self.assertIn("ubuntu-latest", ci)

    def test_dependabot_watches_python_and_the_actions(self):
        dependabot = self.read(".github/dependabot.yml")

        self.assertIn('package-ecosystem: "pip"', dependabot)
        self.assertIn('package-ecosystem: "github-actions"', dependabot)


class TestLogo(unittest.TestCase):

    def parse(self, name):
        return ET.parse(ROOT / "docs" / name).getroot()

    def test_logos_are_well_formed_svg_with_the_art_and_the_title(self):
        for variant in ("dark", "light"):
            with self.subTest(variant=variant):
                root = self.parse(f"logo-{variant}.svg")
                texts = [t.text or "" for t in root.iter("{http://www.w3.org/2000/svg}text")]

                self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")
                self.assertGreater(len(texts), 40)
                self.assertTrue(any("PUBLIC INFORMATION" in t for t in texts))
                self.assertTrue(any("@CODE BY PATPURALU" in t for t in texts))

    def test_logos_load_nothing_from_outside(self):
        for variant in ("dark", "light"):
            source = (ROOT / "docs" / f"logo-{variant}.svg").read_text(encoding="utf-8")

            self.assertNotRegex(source, r"https?://(?!www\.w3\.org)")
            self.assertNotIn("<script", source)

    def test_social_preview_is_1280_by_640(self):
        data = (ROOT / "docs" / "social-preview.png").read_bytes()

        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(int.from_bytes(data[16:20], "big"), 1280)
        self.assertEqual(int.from_bytes(data[20:24], "big"), 640)

    def test_light_and_dark_variants_differ(self):
        dark = (ROOT / "docs" / "logo-dark.svg").read_text(encoding="utf-8")
        light = (ROOT / "docs" / "logo-light.svg").read_text(encoding="utf-8")

        self.assertNotEqual(dark, light)


if __name__ == "__main__":
    unittest.main()
