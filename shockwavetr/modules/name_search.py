"""Name search: builds search-engine links, it does not scrape anything."""

import re
from urllib.parse import quote_plus

from shockwavetr.core.history import save_history
from shockwavetr.core.validation import validate_name

SEARCH_ENGINES = {
    "Google": "https://www.google.com/search?q={}",
    "Bing": "https://www.bing.com/search?q={}",
    "DuckDuckGo": "https://duckduckgo.com/?q={}",
}

SOURCES = {
    "GitHub": "site:github.com",
    "LinkedIn": "site:linkedin.com",
    "Instagram": "site:instagram.com",
    "Facebook": "site:facebook.com",
    "X": "site:x.com",
    "Reddit": "site:reddit.com",
    "YouTube": "site:youtube.com",
    "TikTok": "site:tiktok.com",
    "Medium": "site:medium.com",
    "Behance": "site:behance.net",
}

MAX_FIELD_LENGTH = 150


def _clean(value):
    """Strip quotes, control characters and extra spaces from user text."""
    value = re.sub(r'["\u201c\u201d\u0000-\u001f]', " ", str(value))
    return re.sub(r"\s+", " ", value).strip()[:MAX_FIELD_LENGTH]


def build_search_query(name, context=None, location=None, keywords=None):
    """Build an exact-match search query."""
    if not validate_name(name):
        raise ValueError("A valid name must be provided.")

    query_parts = [f'"{_clean(name)}"']

    for extra in (context, location):
        if extra and _clean(extra):
            query_parts.append(_clean(extra))

    if keywords:
        if isinstance(keywords, str):
            keywords = keywords.split(",")

        query_parts.extend(
            cleaned for cleaned in (_clean(keyword) for keyword in keywords) if cleaned
        )

    return " ".join(query_parts)


def generate_search_links(query, engines=None):
    """Generate one search URL per engine."""
    if engines is None:
        engines = list(SEARCH_ENGINES)

    encoded_query = quote_plus(query)

    return {
        engine: SEARCH_ENGINES[engine].format(encoded_query)
        for engine in engines
        if engine in SEARCH_ENGINES
    }


def generate_source_searches(query, selected_sources=None):
    """Generate a ``site:`` restricted Google search per platform."""
    if selected_sources is None:
        selected_sources = list(SOURCES)

    return {
        source: SEARCH_ENGINES["Google"].format(
            quote_plus(f"{SOURCES[source]} {query}")
        )
        for source in selected_sources
        if source in SOURCES
    }


def search_name(name, context=None, location=None, keywords=None,
                engines=None, sources=None):
    """Create a report of public search links for a name."""
    query = build_search_query(
        name=name, context=context, location=location, keywords=keywords
    )

    result = {
        "name": _clean(name),
        "query": query,
        "search_engines": generate_search_links(query, engines),
        "targeted_sources": generate_source_searches(query, sources),
    }

    save_history("name_search", result["name"], result)

    return result
