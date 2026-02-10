"""Tests for the bar chart plot module."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Add the src directory to the path so we can import the module
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from bar_chart import create_figure, generate_and_save, get_output_path


class TestBarChartPlot:
    """Tests for the bar chart plot module."""

    def test_create_figure_returns_figure(self) -> None:
        """Test that create_figure returns a matplotlib Figure."""
        import matplotlib.pyplot as plt

        fig = create_figure()
        assert isinstance(fig, plt.Figure)
        plt.close(fig)

    def test_create_figure_has_axes(self) -> None:
        """Test that the figure has at least one axes."""
        import matplotlib.pyplot as plt

        fig = create_figure()
        assert len(fig.axes) >= 1
        plt.close(fig)

    def test_create_figure_has_bars(self) -> None:
        """Test that the figure contains bar patches."""
        import matplotlib.pyplot as plt

        fig = create_figure()
        ax = fig.axes[0]
        # Check for bar patches (BarContainer or Rectangle patches)
        patches = ax.patches
        assert len(patches) > 0, "Figure should contain bar patches"
        plt.close(fig)

    def test_get_output_path_returns_path(self) -> None:
        """Test that get_output_path returns a Path object."""
        path = get_output_path()
        assert isinstance(path, Path)

    def test_get_output_path_is_svg(self) -> None:
        """Test that the output path has .svg extension."""
        path = get_output_path()
        assert path.suffix == ".svg"

    def test_get_output_path_in_correct_directory(self) -> None:
        """Test that the output path is in the correct directory structure."""
        path = get_output_path()
        # Should be in docs/images/plots/default/
        assert "docs" in path.parts
        assert "images" in path.parts
        assert "plots" in path.parts
        assert "default" in path.parts

    def test_generate_and_save_creates_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that generate_and_save creates the output file."""
        import matplotlib.pyplot as plt

        # Monkeypatch the output path to use tmp_path
        test_output = tmp_path / "test_bar_chart.svg"
        monkeypatch.setattr("bar_chart.get_output_path", lambda: test_output)

        result = generate_and_save()
        assert result.exists()
        assert result.stat().st_size > 0
        plt.close("all")

    def test_generate_and_save_returns_path(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that generate_and_save returns the output path."""
        import matplotlib.pyplot as plt

        test_output = tmp_path / "test_bar_chart.svg"
        monkeypatch.setattr("bar_chart.get_output_path", lambda: test_output)

        result = generate_and_save()
        assert isinstance(result, Path)
        assert result == test_output
        plt.close("all")
