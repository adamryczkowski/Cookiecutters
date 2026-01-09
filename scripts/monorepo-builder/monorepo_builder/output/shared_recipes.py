"""Shared recipes generator for monorepo justfiles.

This module provides functionality for generating the scripts/common.just
file containing shared recipes used across all subprojects.
"""

from __future__ import annotations

from pathlib import Path

from monorepo_builder.core.exceptions import InvalidConfigurationError
from monorepo_builder.core.models import MonorepoConfig


class SharedRecipesGenerator:
    """Generates scripts/common.just with shared recipes.

    This class creates a common.just file containing reusable recipes
    that can be imported by subproject justfiles and the root justfile.

    The generated file includes:
    - Utility recipes for common operations
    - Helper functions for build processes
    - Shared variables and settings
    """

    # Default path for the common.just file relative to monorepo root
    DEFAULT_PATH = "scripts/common.just"

    def generate(self, config: MonorepoConfig) -> str:
        """Generate the content for scripts/common.just.

        Args:
            config: The monorepo configuration.

        Returns:
            Generated common.just content as a string.
        """
        lines = [
            "# Common recipes shared across all subprojects",
            "# This file is imported by the root justfile",
            "#",
            f"# Monorepo: {config.name}",
            "",
            "# === Utility Recipes ===",
            "",
            "# Check if a command exists",
            "[private]",
            "command-exists cmd:",
            "    #!/usr/bin/env bash",
            "    command -v {{ cmd }} >/dev/null 2>&1",
            "",
            "# Print a section header",
            "[private]",
            "section-header msg:",
            "    #!/usr/bin/env bash",
            '    echo ""',
            '    echo "==> {{ msg }}"',
            '    echo ""',
            "",
            "# Print an info message",
            "[private]",
            "info msg:",
            "    #!/usr/bin/env bash",
            '    echo "[INFO] {{ msg }}"',
            "",
            "# Print a warning message",
            "[private]",
            "warn msg:",
            "    #!/usr/bin/env bash",
            '    echo "[WARN] {{ msg }}" >&2',
            "",
            "# Print an error message",
            "[private]",
            "error msg:",
            "    #!/usr/bin/env bash",
            '    echo "[ERROR] {{ msg }}" >&2',
            "",
            "# === Environment Recipes ===",
            "",
        ]

        # Add environment-specific recipes based on config
        if config.environment.use_mise:
            lines.extend(
                [
                    "# Check if mise is available and configured",
                    "[private]",
                    "check-mise:",
                    "    #!/usr/bin/env bash",
                    "    if ! command -v mise >/dev/null 2>&1; then",
                    '        echo "[ERROR] mise is not installed" >&2',
                    "        exit 1",
                    "    fi",
                    "",
                ]
            )

        # Add Python-related recipes
        lines.extend(
            [
                "# Check if Python is available at the expected version",
                "[private]",
                "check-python:",
                "    #!/usr/bin/env bash",
                f'    expected="{config.environment.python_version}"',
                '    actual=$(python3 --version 2>&1 | grep -oP "\\d+\\.\\d+")',
                '    if [[ "$actual" != "$expected" ]]; then',
                '        echo "[WARN] Expected Python $expected, got $actual" >&2',
                "    fi",
                "",
                "# === Build Recipes ===",
                "",
                "# Run a command in each subproject directory",
                "[private]",
                "for-each-project cmd:",
                "    #!/usr/bin/env bash",
                "    set -euo pipefail",
                "    for dir in */; do",
                '        if [[ -f "${dir}justfile" ]]; then',
                '            echo "==> Running in ${dir}"',
                '            (cd "$dir" && {{ cmd }})',
                "        fi",
                "    done",
                "",
            ]
        )

        return "\n".join(lines) + "\n"

    def generate_to_file(self, config: MonorepoConfig, output_dir: Path) -> Path:
        """Generate scripts/common.just and write it to the output directory.

        Args:
            config: The monorepo configuration.
            output_dir: The monorepo root directory.

        Returns:
            Path to the generated common.just file.

        Raises:
            InvalidConfigurationError: If the file cannot be written.
        """
        content = self.generate(config)
        output_path = output_dir / self.DEFAULT_PATH

        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(content, encoding="utf-8")
        except Exception as e:
            raise InvalidConfigurationError(
                f"Failed to write common.just: {e}",
                field="path",
                value=str(output_path),
            ) from e

        return output_path

    def get_import_statement(self) -> str:
        """Get the import statement for including common.just.

        Returns:
            The import statement to add to justfiles.
        """
        return f"import '{self.DEFAULT_PATH}'"
