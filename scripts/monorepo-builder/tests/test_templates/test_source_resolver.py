"""Tests for template source resolution functionality."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from monorepo_builder.core.exceptions import TemplateSourceError
from monorepo_builder.core.models import TemplateSourceConfig
from monorepo_builder.templates.source_resolver import TemplateSourceResolver


class TestTemplateSourceResolver:
    """Tests for TemplateSourceResolver."""

    def test_resolve_local_path_exists(self, tmp_path: Path) -> None:
        """Should resolve existing local path."""
        # Arrange
        templates_dir = tmp_path / "templates"
        templates_dir.mkdir()

        source = TemplateSourceConfig(type="local", path=str(templates_dir))
        resolver = TemplateSourceResolver()

        # Act
        result = resolver.resolve(source)

        # Assert
        assert result == templates_dir

    def test_resolve_local_path_not_exists(self) -> None:
        """Should raise error for non-existent local path."""
        # Arrange
        source = TemplateSourceConfig(type="local", path="/nonexistent/path")
        resolver = TemplateSourceResolver()

        # Act & Assert
        with pytest.raises(TemplateSourceError) as exc_info:
            resolver.resolve(source)

        assert "does not exist" in str(exc_info.value)

    def test_resolve_local_path_none_raises_error(self) -> None:
        """Should raise error when local source has no path."""
        # Arrange
        source = TemplateSourceConfig(type="local", path=None)
        resolver = TemplateSourceResolver()

        # Act & Assert
        with pytest.raises(TemplateSourceError) as exc_info:
            resolver.resolve(source)

        assert "path" in str(exc_info.value).lower()

    def test_resolve_git_clones_repository(self, tmp_path: Path) -> None:
        """Should clone Git repository and return templates path."""
        # Arrange
        cache_dir = tmp_path / "cache"
        repo_dir = tmp_path / "repo"
        templates_dir = repo_dir / "templates"
        templates_dir.mkdir(parents=True)

        source = TemplateSourceConfig(
            type="git",
            url="https://github.com/user/Cookiecutters.git",
        )
        resolver = TemplateSourceResolver(cache_dir=cache_dir)

        # Mock cookiecutter's determine_repo_dir
        with patch(
            "monorepo_builder.templates.source_resolver.determine_repo_dir"
        ) as mock_determine:
            mock_determine.return_value = (str(repo_dir), False)

            # Act
            result = resolver.resolve(source)

        # Assert
        assert result == templates_dir
        mock_determine.assert_called_once()

    def test_resolve_git_with_checkout(self, tmp_path: Path) -> None:
        """Should pass checkout parameter to determine_repo_dir."""
        # Arrange
        cache_dir = tmp_path / "cache"
        repo_dir = tmp_path / "repo"
        templates_dir = repo_dir / "templates"
        templates_dir.mkdir(parents=True)

        source = TemplateSourceConfig(
            type="git",
            url="https://github.com/user/Cookiecutters.git",
            checkout="v1.0.0",
        )
        resolver = TemplateSourceResolver(cache_dir=cache_dir)

        with patch(
            "monorepo_builder.templates.source_resolver.determine_repo_dir"
        ) as mock_determine:
            mock_determine.return_value = (str(repo_dir), False)

            # Act
            resolver.resolve(source)

        # Assert - verify checkout was passed
        call_kwargs = mock_determine.call_args[1]
        assert call_kwargs["checkout"] == "v1.0.0"

    def test_resolve_git_repo_is_templates_dir(self, tmp_path: Path) -> None:
        """Should use repo root if no templates/ subdirectory exists."""
        # Arrange
        cache_dir = tmp_path / "cache"
        repo_dir = tmp_path / "repo"
        repo_dir.mkdir(parents=True)
        # No templates/ subdirectory - repo itself contains templates

        source = TemplateSourceConfig(
            type="git",
            url="https://github.com/user/Cookiecutters.git",
        )
        resolver = TemplateSourceResolver(cache_dir=cache_dir)

        with patch(
            "monorepo_builder.templates.source_resolver.determine_repo_dir"
        ) as mock_determine:
            mock_determine.return_value = (str(repo_dir), False)

            # Act
            result = resolver.resolve(source)

        # Assert - should return repo root since no templates/ exists
        assert result == repo_dir

    def test_resolve_github_type_same_as_git(self, tmp_path: Path) -> None:
        """Should handle 'github' type the same as 'git'."""
        # Arrange
        cache_dir = tmp_path / "cache"
        repo_dir = tmp_path / "repo"
        templates_dir = repo_dir / "templates"
        templates_dir.mkdir(parents=True)

        source = TemplateSourceConfig(
            type="github",
            url="https://github.com/user/Cookiecutters.git",
        )
        resolver = TemplateSourceResolver(cache_dir=cache_dir)

        with patch(
            "monorepo_builder.templates.source_resolver.determine_repo_dir"
        ) as mock_determine:
            mock_determine.return_value = (str(repo_dir), False)

            # Act
            result = resolver.resolve(source)

        # Assert
        assert result == templates_dir

    def test_resolve_git_url_none_raises_error(self, tmp_path: Path) -> None:
        """Should raise error when git source has no URL."""
        # Arrange
        source = TemplateSourceConfig(type="git", url=None)
        resolver = TemplateSourceResolver(cache_dir=tmp_path / "cache")

        # Act & Assert
        with pytest.raises(TemplateSourceError) as exc_info:
            resolver.resolve(source)

        assert "url" in str(exc_info.value).lower()

    def test_resolve_unknown_type_raises_error(self) -> None:
        """Should raise error for unknown source type."""
        # Arrange - create a source with an invalid type by bypassing validation
        source = MagicMock(spec=TemplateSourceConfig)
        source.type = "unknown"
        resolver = TemplateSourceResolver()

        # Act & Assert
        with pytest.raises(TemplateSourceError) as exc_info:
            resolver.resolve(source)

        assert "Unknown source type" in str(exc_info.value)

    def test_cache_dir_created_if_not_exists(self, tmp_path: Path) -> None:
        """Should create cache directory if it doesn't exist."""
        # Arrange
        cache_dir = tmp_path / "nonexistent" / "cache"
        assert not cache_dir.exists()

        # Act
        resolver = TemplateSourceResolver(cache_dir=cache_dir)

        # Assert
        assert cache_dir.exists()
        assert resolver.cache_dir == cache_dir

    def test_default_cache_dir(self) -> None:
        """Should use default cache directory in user's home."""
        # Act
        resolver = TemplateSourceResolver()

        # Assert
        expected = Path.home() / ".cache" / "monorepo-builder"
        assert resolver.cache_dir == expected


class TestTemplateSourceResolverGitIntegration:
    """Integration tests for Git repository resolution.

    These tests verify the integration with cookiecutter's repository module.
    They are marked as integration tests and may be skipped in CI.
    """

    def test_resolve_git_handles_clone_error(self, tmp_path: Path) -> None:
        """Should wrap cookiecutter errors in TemplateSourceError."""
        # Arrange
        from cookiecutter.exceptions import RepositoryNotFound

        source = TemplateSourceConfig(
            type="git",
            url="https://github.com/nonexistent/repo.git",
        )
        resolver = TemplateSourceResolver(cache_dir=tmp_path / "cache")

        with patch(
            "monorepo_builder.templates.source_resolver.determine_repo_dir"
        ) as mock_determine:
            mock_determine.side_effect = RepositoryNotFound("Not found")

            # Act & Assert
            with pytest.raises(TemplateSourceError) as exc_info:
                resolver.resolve(source)

            assert "repository" in str(exc_info.value).lower()

    def test_resolve_git_handles_generic_error(self, tmp_path: Path) -> None:
        """Should wrap generic errors in TemplateSourceError."""
        # Arrange
        source = TemplateSourceConfig(
            type="git",
            url="https://github.com/user/Cookiecutters.git",
        )
        resolver = TemplateSourceResolver(cache_dir=tmp_path / "cache")

        with patch(
            "monorepo_builder.templates.source_resolver.determine_repo_dir"
        ) as mock_determine:
            mock_determine.side_effect = OSError("Network error")

            # Act & Assert
            with pytest.raises(TemplateSourceError) as exc_info:
                resolver.resolve(source)

            assert (
                "Network error" in str(exc_info.value)
                or "failed" in str(exc_info.value).lower()
            )
