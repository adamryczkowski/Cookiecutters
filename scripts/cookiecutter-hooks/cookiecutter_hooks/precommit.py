"""Pre-commit configuration management for cookiecutter templates.

This module provides functionality to merge pre-commit configuration fragments
and generate complete .pre-commit-config.yaml files for generated projects.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Sequence

# Path to precommit fragments relative to this package
FRAGMENTS_DIR = Path(__file__).parent.parent.parent.parent / "precommit-fragments"


def _load_yaml(path: Path) -> dict[str, Any]:
    """Load a YAML file and return its contents as a dictionary.

    Uses a simple YAML parser that handles the subset of YAML used in
    pre-commit config fragments. For full YAML support, PyYAML would be needed.
    """
    # Import yaml lazily to avoid hard dependency
    try:
        import yaml

        with path.open() as f:
            return yaml.safe_load(f) or {}
    except ImportError:
        # Fallback: read raw content for later processing
        return {"_raw_content": path.read_text(), "_path": str(path)}


def _dump_yaml(data: dict[str, Any]) -> str:
    """Dump a dictionary to YAML string."""
    try:
        import yaml

        return yaml.dump(data, default_flow_style=False, sort_keys=False, indent=2)
    except ImportError:
        # This shouldn't happen in normal usage
        raise RuntimeError("PyYAML is required for YAML generation")


class PrecommitConfigManager:
    """Manages pre-commit configuration for generated projects.

    This class handles loading pre-commit config fragments, merging them,
    and generating complete .pre-commit-config.yaml files.
    """

    # Available fragments and their descriptions
    AVAILABLE_FRAGMENTS = {
        "base": "Base hooks (pre-commit-hooks, ripsecrets)",
        "python": "Python hooks (ruff, pyright, poetry-check)",
        "cpp": "C++ hooks (cmake-format, clang-format)",
        "rust": "Rust hooks (cargo fmt, clippy, check)",
        "shell": "Shell hooks (shfmt)",
        "docs": "Documentation hooks (markdownlint, codespell, typos)",
        "yaml": "YAML hooks (yamlfix, yamllint)",
        "toml": "TOML hooks (taplo)",
        "local-common": "Common local hooks (shellcheck, format-justfiles)",
    }

    def __init__(
        self,
        project_root: Path,
        fragments_source: Path | None = None,
    ):
        """Initialize the PrecommitConfigManager.

        Args:
            project_root: Root directory of the generated project.
            fragments_source: Source directory containing pre-commit fragments.
                             Defaults to the bundled fragments directory.
        """
        self._project_root = project_root
        self._fragments_source = fragments_source or FRAGMENTS_DIR
        self._loaded_fragments: list[str] = []
        self._errors: list[str] = []
        self._merged_repos: list[dict[str, Any]] = []

    @property
    def project_root(self) -> Path:
        """Return the project root directory."""
        return self._project_root

    @property
    def config_path(self) -> Path:
        """Return the path to the .pre-commit-config.yaml file."""
        return self._project_root / ".pre-commit-config.yaml"

    @property
    def loaded_fragments(self) -> list[str]:
        """Return list of fragments that were loaded."""
        return self._loaded_fragments.copy()

    @property
    def errors(self) -> list[str]:
        """Return list of errors encountered during operations."""
        return self._errors.copy()

    def get_fragment_path(self, fragment_name: str) -> Path:
        """Get the source path for a fragment.

        Args:
            fragment_name: Name of the fragment (without .yaml extension).

        Returns:
            Path to the fragment file.
        """
        return self._fragments_source / f"{fragment_name}.yaml"

    def fragment_exists(self, fragment_name: str) -> bool:
        """Check if a fragment exists in the source directory.

        Args:
            fragment_name: Name of the fragment (without .yaml extension).

        Returns:
            True if the fragment exists, False otherwise.
        """
        return self.get_fragment_path(fragment_name).exists()

    def load_fragments(self, fragments: Sequence[str]) -> list[str]:
        """Load specified fragments and merge their repos.

        Args:
            fragments: List of fragment names to load (without .yaml extension).

        Returns:
            List of messages describing the operations performed.
        """
        messages: list[str] = []
        self._merged_repos = []
        self._loaded_fragments = []

        for fragment_name in fragments:
            fragment_path = self.get_fragment_path(fragment_name)

            if not fragment_path.exists():
                error_msg = f"Fragment not found: {fragment_name}"
                self._errors.append(error_msg)
                messages.append(error_msg)
                continue

            try:
                data = _load_yaml(fragment_path)

                # Handle raw content (when PyYAML is not available)
                if "_raw_content" in data:
                    error_msg = f"PyYAML required to parse fragment: {fragment_name}"
                    self._errors.append(error_msg)
                    messages.append(error_msg)
                    continue

                repos = data.get("repos", [])
                self._merged_repos.extend(repos)
                self._loaded_fragments.append(fragment_name)
                messages.append(
                    f"Loaded fragment: {fragment_name} ({len(repos)} repos)"
                )

            except Exception as e:  # noqa: BLE001
                error_msg = f"Failed to load {fragment_name}: {e}"
                self._errors.append(error_msg)
                messages.append(error_msg)

        return messages

    def add_local_hooks(self, hooks: list[dict[str, Any]]) -> None:
        """Add custom local hooks to the configuration.

        Args:
            hooks: List of hook definitions to add to the local repo.
        """
        # Find existing local repo or create new one
        local_repo = None
        for repo in self._merged_repos:
            if repo.get("repo") == "local":
                local_repo = repo
                break

        if local_repo is None:
            local_repo = {"repo": "local", "hooks": []}
            self._merged_repos.append(local_repo)

        local_repo["hooks"].extend(hooks)

    def generate_config(
        self,
        fail_fast: bool = False,
        extra_options: dict[str, Any] | None = None,
    ) -> str:
        """Generate the complete pre-commit config YAML.

        Args:
            fail_fast: Whether to set fail_fast option.
            extra_options: Additional top-level options to include.

        Returns:
            YAML string of the complete configuration.
        """
        config: dict[str, Any] = {"fail_fast": fail_fast}

        if extra_options:
            config.update(extra_options)

        config["repos"] = self._merged_repos

        return _dump_yaml(config)

    def write_config(
        self,
        fail_fast: bool = False,
        extra_options: dict[str, Any] | None = None,
    ) -> str:
        """Write the pre-commit config to the project.

        Args:
            fail_fast: Whether to set fail_fast option.
            extra_options: Additional top-level options to include.

        Returns:
            Message describing the operation.
        """
        try:
            yaml_content = self.generate_config(fail_fast, extra_options)
            # Add YAML document marker
            full_content = "---\n" + yaml_content
            self.config_path.write_text(full_content)
            return f"Wrote pre-commit config to {self.config_path}"
        except Exception as e:  # noqa: BLE001
            error_msg = f"Failed to write config: {e}"
            self._errors.append(error_msg)
            return error_msg

    def get_summary(self) -> list[str]:
        """Get a summary of all operations.

        Returns:
            List of summary messages.
        """
        summary: list[str] = []

        if self._loaded_fragments:
            summary.append(f"Loaded {len(self._loaded_fragments)} fragment(s)")
        if self._merged_repos:
            summary.append(f"Total repos: {len(self._merged_repos)}")
        if self._errors:
            summary.append(f"Encountered {len(self._errors)} error(s)")

        return summary


def get_fragments_for_template(template_type: str) -> list[str]:
    """Get the recommended fragments for a template type.

    Args:
        template_type: Type of template (e.g., "python", "cpp", "rust", "bash").

    Returns:
        List of fragment names to use.
    """
    # Base fragments used by all templates
    base_fragments = ["base", "shell", "yaml", "local-common"]

    if template_type == "python":
        return base_fragments + ["python", "toml", "docs"]
    elif template_type == "cpp":
        return base_fragments + ["cpp", "docs"]
    elif template_type == "rust":
        return base_fragments + ["rust", "toml", "docs"]
    elif template_type == "bash":
        return base_fragments + ["docs"]
    elif template_type == "nodejs":
        # Node.js projects typically use prettier via local hooks
        return base_fragments
    elif template_type == "asciidoc":
        return base_fragments + ["toml", "docs"]
    else:
        return base_fragments


def merge_fragments(
    fragments: Sequence[str],
    fragments_source: Path | None = None,
) -> list[dict[str, Any]]:
    """Merge multiple fragments and return the combined repos list.

    This is a convenience function for simple merging without writing to disk.

    Args:
        fragments: List of fragment names to merge.
        fragments_source: Source directory for fragments.

    Returns:
        List of merged repo configurations.
    """
    source = fragments_source or FRAGMENTS_DIR
    merged_repos: list[dict[str, Any]] = []

    for fragment_name in fragments:
        fragment_path = source / f"{fragment_name}.yaml"
        if fragment_path.exists():
            data = _load_yaml(fragment_path)
            if "_raw_content" not in data:
                merged_repos.extend(data.get("repos", []))

    return merged_repos
