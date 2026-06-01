"""Example plot module demonstrating the plot generation pattern.

This module creates a simple sine wave plot to demonstrate:
- The generate_and_save() function pattern
- Output path conventions
- Matplotlib figure creation and saving

AsciiDoc Reference:
    image::plots/default/example.svg[Example sine wave plot]
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import matplotlib.pyplot as plt
import numpy as np

from _save_svg import save_svg

if TYPE_CHECKING:
    from matplotlib.figure import Figure

# =============================================================================
# Configuration
# =============================================================================

# Output path follows convention: docs/images/plots/{env_name}/{module_name}.svg
OUTPUT_DIR = Path(__file__).parents[3] / "docs" / "images" / "plots" / "default"


# =============================================================================
# Plot Generation
# =============================================================================


def create_figure() -> Figure:
    """Create the example figure.

    Returns:
        A matplotlib Figure object.
    """
    # Create figure with a clean style
    fig, ax = plt.subplots(figsize=(8, 5))

    # Generate data
    x = np.linspace(0, 2 * np.pi, 100)
    y_sin = np.sin(x)
    y_cos = np.cos(x)

    # Plot
    ax.plot(x, y_sin, label="sin(x)", linewidth=2, color="#2563eb")
    ax.plot(x, y_cos, label="cos(x)", linewidth=2, color="#dc2626")

    # Styling
    ax.set_xlabel("x (radians)")
    ax.set_ylabel("y")
    ax.set_title("Trigonometric Functions")
    ax.legend()
    ax.grid(True, alpha=0.3)
    ax.set_xlim(0, 2 * np.pi)
    ax.set_ylim(-1.2, 1.2)

    # Set x-axis ticks to multiples of π
    ax.set_xticks([0, np.pi / 2, np.pi, 3 * np.pi / 2, 2 * np.pi])
    ax.set_xticklabels(["0", "π/2", "π", "3π/2", "2π"])

    fig.tight_layout()
    return fig


def get_output_path() -> Path:
    """Return the output path for this plot.

    Returns:
        Path to the output SVG file.
    """
    return OUTPUT_DIR / "example.svg"


def generate_and_save() -> Path:
    """Generate and save the plot.

    This is the main entry point called by doit.

    Returns:
        Path to the saved plot file.
    """
    # Ensure output directory exists
    output_path = get_output_path()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Create and save figure (prawn-svg-compatible for asciidoctor-pdf)
    fig = create_figure()
    save_svg(fig, output_path)

    print(f"Generated: {output_path}")
    return output_path


# =============================================================================
# CLI Entry Point
# =============================================================================

if __name__ == "__main__":
    generate_and_save()
