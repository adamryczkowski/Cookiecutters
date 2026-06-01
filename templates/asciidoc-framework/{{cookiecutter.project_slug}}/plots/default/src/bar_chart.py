"""Example bar chart plot module.

This module demonstrates a bar chart visualization using matplotlib.
It serves as a second example plot for the asciidoc-framework template.

Usage:
    from bar_chart import generate_and_save
    output_path = generate_and_save()
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import matplotlib.pyplot as plt
import numpy as np

from _save_svg import save_svg

if TYPE_CHECKING:
    from matplotlib.figure import Figure

# Output path convention: docs/images/plots/{env_name}/{module_name}.svg
# This module is in plots/default/src/, so output goes to docs/images/plots/default/
OUTPUT_DIR = Path(__file__).parent.parent.parent.parent / "docs" / "images" / "plots" / "default"


def get_output_path() -> Path:
    """Return the output path for this plot.

    Convention: plots/{env}/src/{name}.py -> docs/images/plots/{env}/{name}.svg
    """
    return OUTPUT_DIR / "bar_chart.svg"


def create_figure() -> Figure:
    """Create the bar chart figure.

    Returns:
        matplotlib Figure object containing the bar chart.
    """
    # Sample data: programming language popularity
    languages = ["Python", "JavaScript", "Java", "C++", "Rust", "Go"]
    popularity = [28.5, 22.3, 15.8, 10.2, 8.7, 7.5]
    colors = ["#3776ab", "#f7df1e", "#ed8b00", "#00599c", "#ce412b", "#00add8"]

    fig, ax = plt.subplots(figsize=(8, 5))

    # Create horizontal bar chart
    y_pos = np.arange(len(languages))
    bars = ax.barh(y_pos, popularity, color=colors, edgecolor="white", linewidth=0.7)

    # Customize the chart
    ax.set_yticks(y_pos)
    ax.set_yticklabels(languages)
    ax.invert_yaxis()  # Labels read top-to-bottom
    ax.set_xlabel("Popularity (%)")
    ax.set_title("Programming Language Popularity", fontsize=14, fontweight="bold")

    # Add value labels on bars
    for bar, value in zip(bars, popularity, strict=False):
        width = bar.get_width()
        ax.text(
            width + 0.5,
            bar.get_y() + bar.get_height() / 2,
            f"{value}%",
            ha="left",
            va="center",
            fontsize=10,
        )

    # Set x-axis limit to accommodate labels
    ax.set_xlim(0, max(popularity) + 5)

    # Remove top and right spines
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    return fig


def generate_and_save() -> Path:
    """Generate the bar chart and save it to the output path.

    This is the main entry point called by doit.

    Returns:
        Path to the generated SVG file.
    """
    output_path = get_output_path()

    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Create and save the figure (prawn-svg-compatible for asciidoctor-pdf)
    fig = create_figure()
    save_svg(fig, output_path)

    print(f"Generated: {output_path}")
    return output_path


if __name__ == "__main__":
    generate_and_save()
