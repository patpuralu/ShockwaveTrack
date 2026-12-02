"""Name search tests."""

import unittest
from unittest import mock
from urllib.parse import parse_qs, urlparse

from shockwavetr.modules import name_search


class TestNameSearch(unittest.TestCase):

    def test_query_is_an_exact_match_with_extras(self):
        query = name_search.build_search_query(
            "John Smith", context="engineer", location="Valencia", keywords="python, linux"
        )

        self.assertEqual(query, '"John Smith" engineer Valencia python linux')

    def test_quotes_and_control_characters_are_removed(self):
        query = name_search.build_search_query('John "The Man"\n Smith')

        self.assertEqual(query, '"John The Man Smith"')

    def test_search_operators_cannot_break_out_of_the_quotes(self):
        query = name_search.build_search_query('x" OR site:example.com "y')

        self.assertEqual(query.count('"'), 2)

    def test_invalid_name_is_rejected(self):
        for value in ("", "   ", "12345", None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    name_search.build_search_query(value)

    def test_overlong_name_is_rejected(self):
        with self.assertRaises(ValueError):
            name_search.build_search_query("A" * 500)

    def test_extra_fields_are_length_limited(self):
        query = name_search.build_search_query("John", context="x" * 500)

        self.assertLessEqual(len(query), len('"John" ') + name_search.MAX_FIELD_LENGTH)

    def test_links(self):
        with mock.patch.object(name_search, "save_history") as save:
            result = name_search.search_name("John Smith", location="Valencia")

        self.assertEqual(set(result["search_engines"]), set(name_search.SEARCH_ENGINES))
        self.assertEqual(set(result["targeted_sources"]), set(name_search.SOURCES))

        github = parse_qs(urlparse(result["targeted_sources"]["GitHub"]).query)["q"][0]
        self.assertTrue(github.startswith("site:github.com "))
        self.assertIn('"John Smith"', github)
        save.assert_called_once()

    def test_engine_and_source_filters(self):
        links = name_search.generate_search_links("x", ["Bing", "Nope"])
        sources = name_search.generate_source_searches("x", ["Reddit", "Nope"])

        self.assertEqual(list(links), ["Bing"])
        self.assertEqual(list(sources), ["Reddit"])


if __name__ == "__main__":
    unittest.main()
