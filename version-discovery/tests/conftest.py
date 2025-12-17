"""Pytest configuration and fixtures."""

from pathlib import Path

import pytest


@pytest.fixture
def sample_metafile_content() -> str:
    """Sample metafile content for testing."""
    return """
[template]
name = "test-template"
version = "1.0.0"
description = "A test template"

[tools.python]
version = ">=3.10"
required = true

[tools.cmake]
version = ">=3.20"
required = false

[tools.ninja]
version = ">=1.10"
required = false
"""


@pytest.fixture
def sample_metafile(tmp_path: Path, sample_metafile_content: str) -> Path:
    """Create a sample metafile for testing."""
    metafile_path = tmp_path / "template-meta.toml"
    metafile_path.write_text(sample_metafile_content)
    return metafile_path


@pytest.fixture
def minimal_metafile_content() -> str:
    """Minimal valid metafile content."""
    return """
[template]
name = "minimal"

[tools.python]
version = ">=3.10"
"""


@pytest.fixture
def minimal_metafile(tmp_path: Path, minimal_metafile_content: str) -> Path:
    """Create a minimal metafile for testing."""
    metafile_path = tmp_path / "minimal-meta.toml"
    metafile_path.write_text(minimal_metafile_content)
    return metafile_path
