"""Regenerate docs/screenshots/*.svg from sample data.

    python scripts/screenshots.py

The data is made up (example.com, documentation IP ranges...); nothing is queried.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shockwavetr.ui import branding, menu, render, theme  # noqa: E402
from tests.test_render import SAMPLES  # noqa: E402

OUT = ROOT / "docs" / "screenshots"
WIDTH = 100


def capture(name, draw, height=40):
    console = theme.make_console(
        width=WIDTH, height=height, force_terminal=True, color_system="truecolor",
        record=True, file=open("/dev/null", "w"),  # noqa: SIM115
    )
    theme.set_console(console)
    theme.set_theme("normal")
    draw()

    path = OUT / f"{name}.svg"
    path.write_text(console.export_svg(title="ShockwaveTR"), encoding="utf-8")
    print("wrote", path.relative_to(ROOT))


def screen(title, kind):
    def draw():
        render.emit(branding.top_bar(title))
        render.render_result(kind, SAMPLES[kind])

    return draw


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)

    capture("menu", menu.show_home)
    capture("ip", screen("IP Lookup", "ip"))
    capture("domain", screen("Domain Lookup", "domain"))
    capture("username", screen("Username Search", "username"))
