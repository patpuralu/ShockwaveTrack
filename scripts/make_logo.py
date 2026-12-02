"""Regenerate the README logo from the ASCII art used by the app.

    python scripts/make_logo.py

Writes docs/logo-dark.svg, docs/logo-light.svg (the README picks one with
prefers-color-scheme) and, when cairosvg is installed, docs/social-preview.png
(1280x640, for GitHub: Settings -> Social preview).
"""

import sys
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shockwavetr.ui import branding  # noqa: E402

DOCS = ROOT / "docs"
FONT = "'DejaVu Sans Mono', Menlo, Consolas, 'Courier New', monospace"
CHAR_RATIO = 0.6  # width of a monospace character relative to its font size

PALETTES = {
    "dark": {
        "emblem": "#c77dff",
        "wordmark": ["#f72585", "#d946ef", "#a855f7", "#7c3aed"],
        "tagline": "#8b8b9c",
    },
    "light": {
        "emblem": "#7b2cbf",
        "wordmark": ["#d6195f", "#b42fcf", "#8b3fe0", "#5b21b6"],
        "tagline": "#5f5f70",
    },
}


def ascii_block(lines, x, y, char_w, line_h, fills):
    """One <text> per row. Each row is placed and sized exactly, so the art
    keeps its shape even where the viewer's monospace font is a bit different."""
    size = char_w / CHAR_RATIO
    out = []

    for index, line in enumerate(lines):
        stripped = line.strip(" ")

        if not stripped:
            continue

        indent = len(line) - len(line.lstrip(" "))
        fill = fills[min(index, len(fills) - 1)] if isinstance(fills, list) else fills

        out.append(
            f'<text x="{x + indent * char_w:.2f}" y="{y + (index + 1) * line_h - line_h * 0.22:.2f}" '
            f'font-size="{size:.2f}" textLength="{len(stripped) * char_w:.2f}" '
            f'lengthAdjust="spacingAndGlyphs" fill="{fill}" xml:space="preserve" '
            f'style="white-space:pre">{escape(stripped)}</text>'
        )

    return "\n".join(out)


def wrap(width, height, body, background=None):
    bg = f'<rect width="{width}" height="{height}" fill="{background}"/>\n' if background else ""

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="ShockwaveTR logo" '
        f'font-family="{FONT}">\n<title>ShockwaveTR</title>\n{bg}{body}\n</svg>\n'
    )


def hero(palette):
    """Emblem, wordmark and tagline stacked and centred."""
    art, title = branding.block(branding.ART), branding.block(branding.TITLE)

    emblem_w, emblem_lh = 4.2, 7.6
    word_w, word_lh = 8.6, 16.0
    width = 640
    top = 8

    emblem_width = len(art[0]) * emblem_w
    word_width = len(title[0]) * word_w

    y_word = top + len(art) * emblem_lh + 12
    y_tag = y_word + len(title) * word_lh + 24
    height = int(y_tag + 14)

    body = "\n".join([
        ascii_block(art, (width - emblem_width) / 2, top, emblem_w, emblem_lh, palette["emblem"]),
        ascii_block(title, (width - word_width) / 2, y_word, word_w, word_lh, palette["wordmark"]),
        f'<text x="{width / 2}" y="{y_tag:.2f}" font-size="12.5" text-anchor="middle" '
        f'fill="{palette["tagline"]}" letter-spacing="1.2" xml:space="preserve" '
        f'style="white-space:pre">{escape(branding.TAGLINE)}</text>',
    ])

    return wrap(width, height, body)


def social_preview():
    """1280x640 card for GitHub's social preview (dark)."""
    palette = PALETTES["dark"]
    art, title = branding.block(branding.ART), branding.block(branding.TITLE)

    emblem_w, emblem_lh = 6.2, 11.2
    word_w, word_lh = 9.5, 19.0

    emblem_x, emblem_y = 36, (640 - len(art) * emblem_lh) / 2
    word_x = 612
    word_y = 640 / 2 - 96
    below = word_y + 4 * word_lh

    body = "\n".join([
        ascii_block(art, emblem_x, emblem_y, emblem_w, emblem_lh, palette["emblem"]),
        ascii_block(title, word_x, word_y, word_w, word_lh, palette["wordmark"]),
        f'<text x="{word_x}" y="{below + 40}" font-size="15" fill="{palette["tagline"]}" '
        'letter-spacing="1.4" xml:space="preserve" style="white-space:pre">'
        f"{escape(branding.TAGLINE)}</text>",
        f'<text x="{word_x}" y="{below + 100}" font-size="23" fill="#e8e8f0">'
        "Open source intelligence toolkit</text>",
        f'<text x="{word_x}" y="{below + 130}" font-size="23" fill="#e8e8f0">for the terminal</text>',
        f'<text x="{word_x}" y="{below + 178}" font-size="16" fill="{palette["tagline"]}">'
        "github.com/patpuralu/ShockwaveTrack</text>",
    ])

    return wrap(1280, 640, body, background="#0d0d14")


if __name__ == "__main__":
    DOCS.mkdir(exist_ok=True)

    for name, palette in PALETTES.items():
        (DOCS / f"logo-{name}.svg").write_text(hero(palette), encoding="utf-8")
        print("wrote", f"docs/logo-{name}.svg")

    card = social_preview()

    try:
        import cairosvg
    except ImportError:
        print("cairosvg not installed: skipped docs/social-preview.png")
    else:
        cairosvg.svg2png(bytestring=card.encode("utf-8"), write_to=str(DOCS / "social-preview.png"))
        print("wrote docs/social-preview.png")
