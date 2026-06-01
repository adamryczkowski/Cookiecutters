"""Helper for saving prawn-svg-compatible SVGs from matplotlib figures.

Kept in its own module (rather than in ``__init__.py``) so that plot modules
can import it uniformly whether they are loaded as package members
(``import src.bar_chart``) or flat by ``sys.path.insert(0, src_dir)`` — which
is how ``plots/dodo.py`` (``importlib.util.spec_from_file_location`` with the
file's stem as the module name) and ``pytest`` both load them.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

import matplotlib.pyplot as plt

if TYPE_CHECKING:
    from matplotlib.figure import Figure


def save_svg(fig: Figure, output_path: Path) -> None:
    """Save a matplotlib figure as a prawn-svg-compatible SVG.

    asciidoctor-pdf uses prawn-svg to render SVGs inline. prawn-svg cannot
    handle two features that matplotlib emits by default:

    1. ``clip-path="url(#...)"`` attributes — prawn-svg fails to resolve the
       URI to a ``<clipPath>`` element and emits a warning per reference.
    2. ``<path>`` elements without a ``d`` attribute — these are generated when
       matplotlib converts font glyphs to paths (the default ``svg.fonttype:
       "path"`` mode). Setting ``svg.fonttype: "none"`` embeds text as
       ``<text>`` elements instead, avoiding empty paths entirely.

    This function saves with ``svg.fonttype: "none"`` and then strips all
    ``clip-path`` attributes from the resulting SVG.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with plt.rc_context({"svg.fonttype": "none"}):
        fig.savefig(output_path, format="svg", bbox_inches="tight")
    plt.close(fig)

    svg_text = output_path.read_text()
    svg_text = re.sub(r'\s*clip-path="url\(#[^"]*\)"', "", svg_text)
    output_path.write_text(svg_text)
