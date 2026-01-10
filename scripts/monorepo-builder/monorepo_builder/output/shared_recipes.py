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

        # Add Spack-related recipes
        if config.environment.use_spack:
            lines.extend(
                [
                    "# Check if Spack is available",
                    "[private]",
                    "check-spack:",
                    "    #!/usr/bin/env bash",
                    "    if ! command -v spack >/dev/null 2>&1; then",
                    '        echo "[ERROR] Spack is not installed" >&2',
                    '        echo "[INFO] Install from: https://spack.readthedocs.io/en/latest/getting_started.html" >&2',
                    "        exit 1",
                    "    fi",
                    '    echo "[OK] Spack is available: $(spack --version)"',
                    "",
                    "# Check if Spack environment is active",
                    "[private]",
                    "check-spack-env:",
                    "    #!/usr/bin/env bash",
                    '    if [[ -z "${SPACK_ENV:-}" ]]; then',
                    '        echo "[WARN] Spack environment is not active" >&2',
                    '        echo "[INFO] Run: spack env activate -d ." >&2',
                    "    else",
                    '        echo "[OK] Spack environment active: $SPACK_ENV"',
                    "    fi",
                    "",
                ]
            )

        # Add mise-related recipes
        if config.environment.use_mise:
            lines.extend(
                [
                    "# Check if mise is available and configured",
                    "[private]",
                    "check-mise:",
                    "    #!/usr/bin/env bash",
                    "    if ! command -v mise >/dev/null 2>&1; then",
                    '        echo "[ERROR] mise is not installed" >&2',
                    '        echo "[INFO] Install from: https://mise.jdx.dev/getting-started.html" >&2',
                    "        exit 1",
                    "    fi",
                    '    echo "[OK] mise is available: $(mise --version)"',
                    "",
                    "# Check if mise is activated in current shell",
                    "[private]",
                    "check-mise-activated:",
                    "    #!/usr/bin/env bash",
                    '    if [[ -z "${MISE_SHELL:-}" ]]; then',
                    '        echo "[WARN] mise is not activated in this shell" >&2',
                    '        echo "[INFO] Run: eval "$(mise activate bash)"" >&2',
                    "    else",
                    '        echo "[OK] mise is activated"',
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
                "    else",
                '        echo "[OK] Python $actual"',
                "    fi",
                "",
                "# Check all environment tools",
                "[private]",
                "check-env:",
                "    #!/usr/bin/env bash",
                '    echo "==> Checking environment tools"',
            ]
        )

        # Add conditional checks based on config
        if config.environment.use_spack:
            lines.append("    just check-spack || true")
            lines.append("    just check-spack-env || true")
        if config.environment.use_mise:
            lines.append("    just check-mise || true")
            lines.append("    just check-mise-activated || true")
        lines.append("    just check-python || true")
        lines.append('    echo "==> Environment check complete"')
        lines.append("")

        # Add build recipes
        lines.extend(
            [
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
