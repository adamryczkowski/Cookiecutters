"""Default environment plot modules.

This package contains plot modules for the default Python environment.
Each module should define a generate_and_save() function that creates
and saves a plot to the output directory.

Plot Output Convention:
    plots/default/src/{name}.py -> docs/images/plots/default/{name}.svg

AsciiDoc Reference:
    image::plots/default/{name}.svg[Alt text]

Example module structure:
    def generate_and_save() -> Path:
        '''Generate and save the plot.'''
        fig = create_figure()
        output_path = get_output_path()
        save_svg(fig, output_path)
        return output_path

    def get_output_path() -> Path:
        '''Return the output path for this plot.'''
        return Path(__file__).parents[3] / "docs" / "images" / "plots" / "default" / "example.svg"
"""

from __future__ import annotations

import re
from pathlib import Path

import matplotlib.pyplot as plt


def save_svg(fig: plt.Figure, output_path: Path) -> None:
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

    # Strip clip-path attributes that prawn-svg cannot resolve.
    svg_text = output_path.read_text()
    svg_text = re.sub(r'\s*clip-path="url\(#[^"]*\)"', "", svg_text)
    output_path.write_text(svg_text)
