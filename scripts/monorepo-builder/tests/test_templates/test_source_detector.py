"""Tests for template source detection functionality."""

from __future__ import annotations

from pathlib import Path

import pytest

from monorepo_builder.core.models import (
    MonorepoMetadata,
    TemplateSourceConfig,
)
from monorepo_builder.templates.source_detector import (
    FALLBACK_TEMPLATES_PATH,
    TemplateSourceDetector,
    TemplateSourceError,
)


class TestTemplateSourceDetector:
    """Tests for TemplateSourceDetector."""

    def test_detect_from_metadata_with_local_source(self) -> None:
        """Should detect local source from MonorepoMetadata."""
        # Arrange
        metadata = MonorepoMetadata(
            name="test-monorepo",
            template_source=TemplateSourceConfig(
                type="local",
                path="/home/user/Cookiecutters/templates",
            ),
            projects={},
        )

        # Act
        detector = TemplateSourceDetector()
        source = detector.detect_from_metadata(metadata)

        # Assert
        assert source is not None
        assert source.type == "local"
        assert source.path == "/home/user/Cookiecutters/templates"

    def test_detect_from_metadata_with_git_source(self) -> None:
        """Should detect git source from MonorepoMetadata."""
        # Arrange
        metadata = MonorepoMetadata(
            name="test-monorepo",
            template_source=TemplateSourceConfig(
                type="git",
                url="https://github.com/user/Cookiecutters.git",
                checkout="main",
            ),
            projects={},
        )

        # Act
        detector = TemplateSourceDetector()
        source = detector.detect_from_metadata(metadata)

        # Assert
        assert source is not None
        assert source.type == "git"
        assert source.url == "https://github.com/user/Cookiecutters.git"
        assert source.checkout == "main"

    def test_detect_from_metadata_returns_none_when_no_source(self) -> None:
        """Should return None when metadata has no template_source field."""
        # Arrange
        metadata = MonorepoMetadata(
            name="test-monorepo",
            projects={},
            # No template_source field
        )

        # Act
        detector = TemplateSourceDetector()
        result = detector.detect_from_metadata(metadata)

        # Assert
        assert result is None

    def test_detect_uses_fallback_when_no_metadata_source(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Should use fallback location when metadata has no source info."""
        # Arrange
        metadata = MonorepoMetadata(
            name="test-monorepo",
            projects={},
        )
        fallback_dir = tmp_path / ".local" / "share" / "Cookiecutters" / "templates"
        fallback_dir.mkdir(parents=True)
        monkeypatch.setattr(
            "monorepo_builder.templates.source_detector.FALLBACK_TEMPLATES_PATH",
            fallback_dir,
        )

        # Act
        detector = TemplateSourceDetector()
        source = detector.detect(metadata)

        # Assert
        assert source.type == "local"
        assert source.path == str(fallback_dir)

    def test_detect_prefers_metadata_over_fallback(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Should prefer metadata source over fallback location."""
        # Arrange
        fallback_dir = tmp_path / ".local" / "share" / "Cookiecutters" / "templates"
        fallback_dir.mkdir(parents=True)
        monkeypatch.setattr(
            "monorepo_builder.templates.source_detector.FALLBACK_TEMPLATES_PATH",
            fallback_dir,
        )

        metadata_path = "/custom/path/to/templates"
        metadata = MonorepoMetadata(
            name="test-monorepo",
            template_source=TemplateSourceConfig(
                type="local",
                path=metadata_path,
            ),
            projects={},
        )

        # Act
        detector = TemplateSourceDetector()
        source = detector.detect(metadata)

        # Assert
        assert source.type == "local"
        assert source.path == metadata_path

    def test_detect_raises_error_when_no_source_available(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Should raise clear error when neither metadata nor fallback available."""
        # Arrange
        metadata = MonorepoMetadata(
            name="test-monorepo",
            projects={},
        )
        nonexistent_fallback = tmp_path / "nonexistent" / "path"
        monkeypatch.setattr(
            "monorepo_builder.templates.source_detector.FALLBACK_TEMPLATES_PATH",
            nonexistent_fallback,
        )

        # Act & Assert
        detector = TemplateSourceDetector()
        with pytest.raises(TemplateSourceError) as exc_info:
            detector.detect(metadata)

        assert "Template source not found" in str(exc_info.value)
        assert str(nonexistent_fallback) in str(exc_info.value)

    def test_error_includes_suggestions(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Should include actionable suggestions in error message."""
        # Arrange
        metadata = MonorepoMetadata(
            name="test-monorepo",
            projects={},
        )
        nonexistent_fallback = tmp_path / "nonexistent" / "path"
        monkeypatch.setattr(
            "monorepo_builder.templates.source_detector.FALLBACK_TEMPLATES_PATH",
            nonexistent_fallback,
        )

        # Act & Assert
        detector = TemplateSourceDetector()
        with pytest.raises(TemplateSourceError) as exc_info:
            detector.detect(metadata)

        error = exc_info.value
        assert len(error.suggestions) > 0
        # Should suggest cloning/symlinking to fallback location
        assert any(
            "symlink" in s.lower() or "clone" in s.lower() for s in error.suggestions
        )
        # Should suggest specifying --templates-dir
        assert any("--templates-dir" in s for s in error.suggestions)


class TestTemplateSourceError:
    """Tests for TemplateSourceError exception."""

    def test_error_message(self) -> None:
        """Should have correct message attribute."""
        error = TemplateSourceError("Test error message")
        assert error.message == "Test error message"
        assert str(error) == "Test error message"

    def test_error_with_source(self) -> None:
        """Should store source configuration."""
        source = TemplateSourceConfig(type="local", path="/some/path")
        error = TemplateSourceError("Test error", source=source)
        assert error.source == source

    def test_error_with_suggestions(self) -> None:
        """Should store suggestions list."""
        suggestions = ["Try this", "Or try that"]
        error = TemplateSourceError("Test error", suggestions=suggestions)
        assert error.suggestions == suggestions

    def test_error_default_suggestions(self) -> None:
        """Should have default suggestions when none provided."""
        error = TemplateSourceError("Test error")
        assert len(error.suggestions) > 0


class TestFallbackTemplatesPath:
    """Tests for the FALLBACK_TEMPLATES_PATH constant."""

    def test_fallback_path_follows_xdg_convention(self) -> None:
        """Should follow XDG Base Directory specification."""
        # The fallback path should be under ~/.local/share
        assert ".local" in str(FALLBACK_TEMPLATES_PATH)
        assert "share" in str(FALLBACK_TEMPLATES_PATH)
        assert "Cookiecutters" in str(FALLBACK_TEMPLATES_PATH)
        assert "templates" in str(FALLBACK_TEMPLATES_PATH)

    def test_fallback_path_is_absolute(self) -> None:
        """Should be an absolute path."""
        assert FALLBACK_TEMPLATES_PATH.is_absolute()

    def test_fallback_path_ends_with_templates(self) -> None:
        """Should end with 'templates' directory."""
        assert FALLBACK_TEMPLATES_PATH.name == "templates"
