"""Logo, title and the top bar. Pure presentation, no logic."""

import textwrap

from rich import box
from rich.align import Align
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from shockwavetr import settings
from shockwavetr.ui import theme

ART = r"""
                 %#.                     /&,                                  #/                     .#*
                 ,@@#                    .&@%,                              (&%.                    #&#
                  (@&&#.                  (@&&#.                          /&&@/                  .#&&&*
                  /@&&&@%                 .%&&&&&.                      #&&&&%.                 %&&&&%.
                   %&&&@&@#                (@&&&&@#.                  *&&@&&&*               .#&&&&&@*
                   ,&&&&@&&&&               @&&&&&&@#               /&&&&&&&%               @&@&&&&@%
                    &&&@&&&@&&&&&@@%/.      ,@&&&&&&&&&&&&&&&&&&&&&&@&&&@&&@,      .(&@@&&&@&&&&&&&@,
                     @&&&&&&&&&&&&&&&&&&@*   #&&&&&&&&&&&&&&@&&&&&&&&&&&&&@#   %&&&&&&&&&&&&&&&&&&@#
                     (&&&&&&&&&&@&&&&&&&&%.  ,@&&&&&@&&&@%%%%%%&&&&&&&&&@&&,  *%&&&&&&&&&&&&&&&&&&&,
                     ,@&&&&@&.,*(%&@@@&&&&/   (&&&&&&&&&&#     (&&&&&&&&&@#   /&&&@@@&%#*,./@&&&&@#.
                      (&&&&&@%(/.      .,//   *&&&&&&&&&&&/   /&&&&&&&&@&&,  ./*.       .*/&&&&&&&*
                      ,%&&&@&&&&&@&&@&%#/,     %&&&&&&&&&&&, ,&&&&&&&&&&@#    .*((#&&@&&&&&&@&@&&%
                       #&&&&&@&&&&&&&&&&&&&&.  .@&&&&&&&&&&@#&&&&&&&&&&&@,  *@&&&&&&&&@&&&&&&&&&@,
                       .@&&&&&(  .,*(&@@@&&@(   %@&&&&&&&&&&&&&&&&&&&&&@#   @&&&@@&#/,.  .%&&&&@#
                        .@&&&&&&@%,        .**   (@&&&@&@&&&&&&&&@&@@&@/   *.         .%&&&&&&@(
                          #&&&&@&&&&@&&&@@&*.      (&&@&@&&&&&&&&&@&@*       *%@&&&&&&&&&&&&&&*
                           /@&&@@&&&&&&&&&&&&&@&&&,  /&&&&&&&&&&&&&.  *&&@&&@&&&&&&&&&&&&&&@#
                             #&&&&/,(%&&&@&&@&&&&&@&,  /&&&&&&&&%, .#&&&@&&@&&&&@&%#**%&&&%.
                          (/  ,&@@&@#.      ,/(#&&&&&&(  *&@@&%. ,%@&@&@%#(*.       /&&@@(   /*
                          /&&.  (@&&&@&/         *@@%&&@#. ,#. *@&&&&&%,         ,%&&&&%   ,&%.
                           %&&(  .%&&&&&&&%/      .&&&&@&&%, *%&&&&&@#       ,#&&&&&&&/  .#&@*
                           /&&&&.  (&@&&&&@@&&&#,   %@&@&&&@&@&&&&@&/    #%&&&@&&&&@%.  .@&&@.
                            @&&&@#   %&&@&@&@&&&&&@&(%&&&&&&&&&&&&&#%%&&&&&&&&&&@&&*   (@&&@(
                            *@&&&&&,  /@%@&@&&&&&&&&@&&&&&&&&&&&&&&&&&&&&&&&&&&&&%   ,&&&&&&.
                             @@&&&&@&   @@&@&&&&&&&&&&@&&&&&&&&&&&&&&&&&&&&&&&&@.   @&&&@&@(
                             /&&&&&&@&/  ,&@&&&&&&&&&&&&&&&&&&&&&&&&&&&@&&@@(   /&&&&&&&&,
                             ,@&&&&@&&@&.  #&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&,   %&&&&&&&&#
                              #&&&&&&&&&@(  .&@&&&&&&&&&&&&&&&&&&&&&&&&@&/   *&&&&&&&&&&*
                              /&&&&&&&&&&&&,  (&&&&&&&&&&&&&&&&&&&&&&&&%,  .%&@&&&&&&&&%.
                               %&&&&&&&&&&&@#  ,@&&&&&&&&&&&&&&&&&&&&@/   #&&&&&&&&&&&@
                               (&&&&&&&&&&&&&&*  (&@&&&@&&&&&&&&@&@&@&%.  *&&&&&&&&&&&&@@.
                                @@&&&&&&&&&&&&@#  .%@&&&&&&&&&&&&@&&@*   #&@&&&&&&&@&&@@(
                                  ,#@@@&&@&&@&&@@/  /@&&&@&&&&&&&&@#   /&&@&&&&&&&@@%/.
                                        .(&@&&&&@@%. .%&&@&&&&&&&&*  .#&&&&&&@%*
                                              ,(&@&@(  /&@&&&&&@(   /&&&&*.
                                                    ,*. .%@&@&&,  .*.
                                                          *&@(


                                                     @CODE BY PATPURALU
"""

TITLE = r"""
   ______ ______  _______ ___      _____ _   ______   _________
  / __/ // / __ \/ ___/ //_/ | /| / / _ | | / / __/__/_  __/ _ \
 _\ \/ _  / /_/ / /__/ ,<  | |/ |/ / __ | |/ / _//___// / / , _/
/___/_//_/\____/\___/_/|_| |__/|__/_/ |_|___/___/    /_/ /_/|_|
"""

TAGLINE = "PUBLIC INFORMATION  ·  NETWORK ANALYSIS  ·  OSINT"


def block(raw):
    """Lines of an ASCII block, dedented and padded to one common width.

    Centring a multi-line Text line by line shifts every row by a different
    amount and warps the art. Equal-width rows centred as one piece stay intact.
    """
    lines = [line.rstrip() for line in textwrap.dedent(raw.strip("\n")).splitlines()]

    while lines and not lines[0].strip():
        lines.pop(0)

    while lines and not lines[-1].strip():
        lines.pop()

    width = max(len(line) for line in lines)

    return [line.ljust(width) for line in lines]


def title_block():
    """The figlet title as one centred block, with a gradient when the theme has one."""
    gradient = theme.gradient()
    lines = block(TITLE)
    text = Text(no_wrap=True, overflow="crop")

    for index, line in enumerate(lines):
        style = f"bold {gradient[min(index, len(gradient) - 1)]}" if gradient else "sw.accent"
        text.append(line + ("\n" if index < len(lines) - 1 else ""), style=style)

    return Align.center(text)


def tagline():
    return Align.center(Text(TAGLINE, style="sw.muted", no_wrap=True))


def top_bar(*crumbs):
    """One compact header: brand on the left, breadcrumb on the right."""
    left = Text.assemble(("SHOCKWAVE", "sw.title"), ("·", "sw.muted"), ("TR", "sw.accent2"),
                         (f"  v{settings.APP_VERSION}", "sw.muted"))
    right = Text(justify="right")

    for index, crumb in enumerate(("Home",) + crumbs):
        if index:
            right.append(f" {theme.glyph('arrow')} ", style="sw.muted")

        right.append(crumb, style="sw.accent2" if index == len(crumbs) else "sw.muted")

    grid = Table.grid(expand=True)
    grid.add_column(ratio=1)
    grid.add_column(justify="right", ratio=2)
    grid.add_row(left, right)

    return Panel(grid, box=box.ROUNDED, border_style="sw.border", padding=(0, 1))


def splash_fits():
    """The full logo needs a big terminal; skip it otherwise."""
    lines = block(ART)
    size = theme.console.size

    return size.width >= len(lines[0]) + 2 and size.height >= len(lines) + 9


def splash():
    """The original Shockwave art, centred as one block, plus the title."""
    art = Text("\n".join(block(ART)), style="sw.accent", no_wrap=True, overflow="crop")

    theme.console.print(Align.center(art))
    theme.console.print()
    theme.console.print(title_block())
    theme.console.print(tagline())
