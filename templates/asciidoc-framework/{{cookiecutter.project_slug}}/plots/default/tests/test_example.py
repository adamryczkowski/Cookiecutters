"""Tests for the example plot module."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Add src directory to path for imports
SRC_DIR = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(SRC_DIR))

from example import create_figure, generate_and_save, get_output_path


class TestExamplePlot:
    """Tests for the example plot module."""

    def test_create_figure_returns_figure(self) -> None:
        """Test that create_figure returns a matplotlib Figure."""
        import matplotlib.pyplot as plt

        fig = create_figure()
        assert fig is not None
        assert hasattr(fig, "savefig")
        plt.close(fig)

    def test_create_figure_has_axes(self) -> None:
        """Test that the figure has at least one axes."""
        import matplotlib.pyplot as plt

        fig = create_figure()
        assert len(fig.axes) > 0
        plt.close(fig)

    def test_get_output_path_returns_path(self) -> None:
        """Test that get_output_path returns a Path object."""
        output_path = get_output_path()
        assert isinstance(output_path, Path)

    def test_get_output_path_is_svg(self) -> None:
        """Test that the output path has .svg extension."""
        output_path = get_output_path()
        assert output_path.suffix == ".svg"

    def test_get_output_path_in_correct_directory(self) -> None:
        """Test that output path follows the convention."""
        output_path = get_output_path()
        # Should be in docs/images/plots/default/
        assert "plots" in output_path.parts
        assert "default" in output_path.parts

    def test_generate_and_save_creates_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that generate_and_save creates the output file."""
        import matplotlib.pyplot as plt

        # Monkeypatch the output path to use tmp_path
        test_output = tmp_path / "test_example.svg"

        def mock_get_output_path() -> Path:
            return test_output

        import example

        monkeypatch.setattr(example, "get_output_path", mock_get_output_path)

        # Generate the plot
        result = generate_and_save()

        # Verify file was created
        assert test_output.exists()
        assert test_output.stat().st_size > 0

    def test_generate_and_save_returns_path(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that generate_and_save returns the output path."""
        # Monkeypatch the output path to use tmp_path
        test_output = tmp_path / "test_example.svg"

        def mock_get_output_path() -> Path:
            return test_output

        import example

        monkeypatch.setattr(example, "get_output_path", mock_get_output_path)

        # Generate the plot
        result = generate_and_save()

        # Verify return value
        assert isinstance(result, Path)
        assert result == test_output
