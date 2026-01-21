"""Justfile processor for monorepo integration.

This module provides functionality for manipulating justfiles,
including adding module declarations and import statements.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from monorepo_builder.core.exceptions import InvalidConfigurationError
from monorepo_builder.core.models import MonorepoConfig


@dataclass
class JustfileSection:
    """Represents a section of a justfile.

    Attributes:
        content: The text content of the section.
        line_start: Starting line number (0-indexed).
        line_end: Ending line number (0-indexed, exclusive).
    """

    content: str
    line_start: int
    line_end: int


class JustfileProcessor:
    """Processes justfiles for monorepo integration.

    This class provides methods to parse and modify justfiles,
    including adding module declarations, import statements,
    and generating root justfiles for monorepos.
    """

    # Regex patterns for justfile elements
    # Module pattern: matches "mod name" or "mod name 'path'" or "mod name path"
    # The module name can contain letters, numbers, hyphens, and underscores
    # Note: We don't use $ anchor because it causes issues with findall in MULTILINE mode
    MODULE_PATTERN = re.compile(r"^mod\s+([a-zA-Z][a-zA-Z0-9_-]*)", re.MULTILINE)
    IMPORT_PATTERN = re.compile(r"^import\s+['\"](.+)['\"]", re.MULTILINE)
    SET_PATTERN = re.compile(r"^set\s+(\S+)\s*:=\s*(.+)", re.MULTILINE)
    RECIPE_PATTERN = re.compile(r"^([a-zA-Z_][a-zA-Z0-9_-]*)(?:\s+.*)?\s*:", re.MULTILINE)

    def read(self, path: Path) -> str:
        """Read a justfile.

        Args:
            path: Path to the justfile.

        Returns:
            The justfile content as a string.

        Raises:
            InvalidConfigurationError: If the file cannot be read.
        """
        if not path.exists():
            raise InvalidConfigurationError(
                f"Justfile not found: {path}",
                field="path",
                value=str(path),
            )

        try:
            return path.read_text(encoding="utf-8")
        except Exception as e:
            raise InvalidConfigurationError(
                f"Failed to read justfile: {e}",
                field="path",
                value=str(path),
            ) from e

    def write(self, path: Path, content: str) -> None:
        """Write content to a justfile.

        Args:
            path: Path to write the justfile to.
            content: The justfile content.

        Raises:
            InvalidConfigurationError: If the file cannot be written.
        """
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        except Exception as e:
            raise InvalidConfigurationError(
                f"Failed to write justfile: {e}",
                field="path",
                value=str(path),
            ) from e

    def get_modules(self, content: str) -> list[str]:
        """Extract module names from justfile content.

        Args:
            content: The justfile content.

        Returns:
            List of module names.
        """
        return [match.group(1) for match in self.MODULE_PATTERN.finditer(content)]

    def get_imports(self, content: str) -> list[str]:
        """Extract import paths from justfile content.

        Args:
            content: The justfile content.

        Returns:
            List of import paths.
        """
        return [match.group(1) for match in self.IMPORT_PATTERN.finditer(content)]

    def add_module(
        self,
        path: Path,
        module_name: str,
        module_path: str | None = None,
    ) -> None:
        """Add a module declaration to a justfile.

        Args:
            path: Path to the justfile.
            module_name: Name of the module to add.
            module_path: Optional path to the module (if different from name).

        Raises:
            InvalidConfigurationError: If the file cannot be modified.
        """
        content = self.read(path)
        new_content = self.add_module_to_content(content, module_name, module_path)
        self.write(path, new_content)

    def add_module_to_content(
        self,
        content: str,
        module_name: str,
        module_path: str | None = None,
    ) -> str:
        """Add a module declaration to justfile content.

        Args:
            content: The justfile content.
            module_name: Name of the module to add.
            module_path: Optional path to the module (if different from name).

        Returns:
            Modified justfile content.
        """
        # Check if module already exists
        existing_modules = self.get_modules(content)
        if module_name in existing_modules:
            return content

        # Build the module declaration
        if module_path:
            module_line = f"mod {module_name} '{module_path}'"
        else:
            module_line = f"mod {module_name}"

        # Find the best place to insert the module
        # After other mod declarations, or after imports, or after set statements
        lines = content.split("\n")
        insert_index = self._find_module_insert_position(lines)

        lines.insert(insert_index, module_line)
        return "\n".join(lines)

    def remove_module(self, path: Path, module_name: str) -> None:
        """Remove a module declaration from a justfile.

        Args:
            path: Path to the justfile.
            module_name: Name of the module to remove.

        Raises:
            InvalidConfigurationError: If the file cannot be modified.
        """
        content = self.read(path)
        new_content = self.remove_module_from_content(content, module_name)
        self.write(path, new_content)

    def remove_module_from_content(self, content: str, module_name: str) -> str:
        """Remove a module declaration from justfile content.

        Args:
            content: The justfile content.
            module_name: Name of the module to remove.

        Returns:
            Modified justfile content.
        """
        # Remove only the specific module line
        # Use word boundary (\b) after module name to avoid partial matches
        # [^\n]* matches any characters except newline (to end of line only)
        pattern = re.compile(
            rf"^mod\s+{re.escape(module_name)}\b[^\n]*\n?",
            re.MULTILINE,
        )
        return pattern.sub("", content)

    def add_import(self, path: Path, import_path: str) -> None:
        """Add an import statement to a justfile.

        Args:
            path: Path to the justfile.
            import_path: Path to import.

        Raises:
            InvalidConfigurationError: If the file cannot be modified.
        """
        content = self.read(path)
        new_content = self.add_import_to_content(content, import_path)
        self.write(path, new_content)

    def add_import_to_content(self, content: str, import_path: str) -> str:
        """Add an import statement to justfile content.

        Args:
            content: The justfile content.
            import_path: Path to import.

        Returns:
            Modified justfile content.
        """
        # Check if import already exists
        existing_imports = self.get_imports(content)
        if import_path in existing_imports:
            return content

        import_line = f"import '{import_path}'"

        # Find the best place to insert the import
        # After set statements, before mod declarations
        lines = content.split("\n")
        insert_index = self._find_import_insert_position(lines)

        lines.insert(insert_index, import_line)
        return "\n".join(lines)

    def remove_import(self, path: Path, import_path: str) -> None:
        """Remove an import statement from a justfile.

        Args:
            path: Path to the justfile.
            import_path: Path to remove.

        Raises:
            InvalidConfigurationError: If the file cannot be modified.
        """
        content = self.read(path)
        new_content = self.remove_import_from_content(content, import_path)
        self.write(path, new_content)

    def remove_import_from_content(self, content: str, import_path: str) -> str:
        """Remove an import statement from justfile content.

        Args:
            content: The justfile content.
            import_path: Path to remove.

        Returns:
            Modified justfile content.
        """
        pattern = re.compile(
            r"^import\s+['\"]" + re.escape(import_path) + r"['\"]\n?",
            re.MULTILINE,
        )
        return pattern.sub("", content)

    def _find_module_insert_position(self, lines: list[str]) -> int:
        """Find the best position to insert a module declaration.

        Module declarations must be placed at the top level of the justfile,
        after any existing mod/import/set statements, but before recipes.
        This method correctly handles multi-line recipe blocks (e.g., Python
        scripts) by tracking indentation to avoid confusing Python imports
        with justfile imports.

        Args:
            lines: List of lines in the justfile.

        Returns:
            Line index where the module should be inserted.
        """
        last_mod_index = -1
        last_import_index = -1
        last_set_index = -1
        in_recipe_block = False

        for i, line in enumerate(lines):
            # Check if this line starts a recipe block (has shebang or is indented)
            # Recipe blocks start after a line ending with `:` and continue
            # while lines are indented or empty
            if in_recipe_block:
                # We're in a recipe block - check if we've exited
                # A non-empty, non-indented line that's not a comment exits the block
                if line and not line[0].isspace() and not line.strip().startswith("#"):
                    in_recipe_block = False
                else:
                    # Still in recipe block, skip this line
                    continue

            stripped = line.strip()

            # Check if this line defines a recipe (ends with : and is not a set statement)
            # Recipe definitions look like: "recipe-name:" or "recipe-name arg:"
            # But not "set foo :=" which is a variable assignment
            if (
                stripped.endswith(":")
                and not stripped.startswith("set ")
                and not stripped.startswith("#")
            ):
                in_recipe_block = True
                continue

            # Only consider top-level statements (not indented)
            if line and not line[0].isspace():
                if stripped.startswith("mod "):
                    last_mod_index = i
                elif stripped.startswith("import "):
                    last_import_index = i
                elif stripped.startswith("set "):
                    last_set_index = i

        # Insert after last mod, or after last import, or after last set
        if last_mod_index >= 0:
            return last_mod_index + 1
        if last_import_index >= 0:
            return last_import_index + 1
        if last_set_index >= 0:
            return last_set_index + 1

        # Insert at the beginning if no suitable position found
        # but after any initial comments
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                return i

        return 0

    def _find_import_insert_position(self, lines: list[str]) -> int:
        """Find the best position to insert an import statement.

        Import statements must be placed at the top level of the justfile,
        after any existing import/set statements, but before mod declarations
        and recipes. This method correctly handles multi-line recipe blocks.

        Args:
            lines: List of lines in the justfile.

        Returns:
            Line index where the import should be inserted.
        """
        last_import_index = -1
        last_set_index = -1
        in_recipe_block = False

        for i, line in enumerate(lines):
            # Track recipe blocks to avoid confusing Python imports with justfile imports
            if in_recipe_block:
                if line and not line[0].isspace() and not line.strip().startswith("#"):
                    in_recipe_block = False
                else:
                    continue

            stripped = line.strip()

            # Check if this line defines a recipe
            if (
                stripped.endswith(":")
                and not stripped.startswith("set ")
                and not stripped.startswith("#")
            ):
                in_recipe_block = True
                continue

            # Only consider top-level statements (not indented)
            if line and not line[0].isspace():
                if stripped.startswith("import "):
                    last_import_index = i
                elif stripped.startswith("set "):
                    last_set_index = i

        # Insert after last import, or after last set
        if last_import_index >= 0:
            return last_import_index + 1
        if last_set_index >= 0:
            return last_set_index + 1

        # Insert at the beginning if no suitable position found
        # but after any initial comments
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                return i

        return 0

    def generate_root_justfile(self, config: MonorepoConfig) -> str:
        """Generate root justfile content for a monorepo.

        Args:
            config: The monorepo configuration.

        Returns:
            Generated justfile content.
        """
        lines = [
            "# Strict shell for all recipes",
            'set shell := ["bash", "-euo", "pipefail", "-c"]',
            "",
            "# Import shared recipes",
            "import 'scripts/common.just'",
            "",
            "# Declare subproject modules",
        ]

        # Add module declarations for each subproject
        for subproject in config.subprojects:
            # When the subproject path differs from its name, we must include
            # the path in the module declaration so just can find the justfile.
            # e.g., mod lib 'lib/simple' when lib is at path lib/simple
            subproject_path_str = str(subproject.path)
            if subproject_path_str != subproject.name:
                lines.append(f"mod {subproject.name} '{subproject_path_str}'")
            else:
                lines.append(f"mod {subproject.name}")

        lines.extend(
            [
                "",
                "# === Monorepo-wide commands ===",
                "",
                "# Show available commands",
                "[private]",
                "help:",
                "    just --list",
                "",
            ]
        )

        # Add environment setup recipes
        lines.extend(self._generate_environment_recipes(config))

        lines.extend(
            [
                "# Setup all projects in dependency order",
                "setup: setup-env",
                "    #!/usr/bin/env bash",
                "    set -euo pipefail",
                "    for project in $(just _get-ordered-projects); do",
                '      echo "==> Setting up $project"',
                '      just "${project}::setup"',
                "    done",
                "",
                "# Run tests in dependency order",
                "test:",
                "    #!/usr/bin/env bash",
                "    set -euo pipefail",
                "    for project in $(just _get-ordered-projects); do",
                '      echo "==> Testing $project"',
                '      just "${project}::test" || true',
                "    done",
                "",
                "# Run formatting on all files",
                "format:",
                "    #!/usr/bin/env bash",
                "    set -euo pipefail",
                '    echo "==> Running formatting hooks"',
                "    prek run --all-files end-of-file-fixer trailing-whitespace \\",
                "        ruff ruff-format shfmt yamlfix taplo-format || true",
                '    echo "==> Formatting complete"',
                "",
                "# Validate all projects",
                "validate: format",
                "    #!/usr/bin/env bash",
                "    set -euo pipefail",
                '    echo "==> Running all prek hooks"',
                "    prek run --all-files",
                "",
                "# Clean all projects",
                "clean:",
                "    #!/usr/bin/env bash",
                "    set -euo pipefail",
                "    for project in $(just _get-ordered-projects); do",
                '      echo "==> Cleaning $project"',
                '      just "${project}::clean" || true',
                "    done",
                "",
                "# Get projects in dependency order (topological sort)",
                "[private]",
                "_get-ordered-projects:",
                "    #!/usr/bin/env python3",
                "    import yaml",
                "    from pathlib import Path",
                "",
                "    config_path = Path('.monorepo.yaml')",
                "    if not config_path.exists():",
                "        print('')",
                "        exit(0)",
                "",
                "    with open(config_path) as f:",
                "        config = yaml.safe_load(f)",
                "",
                "    projects = config.get('projects', {})",
                "",
                "    # Simple topological sort",
                "    ordered = []",
                "    remaining = set(projects.keys())",
                "",
                "    while remaining:",
                "        for name in list(remaining):",
                "            deps = set(projects[name].get('dependencies', []))",
                "            if deps.issubset(set(ordered)):",
                "                ordered.append(name)",
                "                remaining.remove(name)",
                "                break",
                "        else:",
                "            # Circular dependency - just add remaining in any order",
                "            ordered.extend(remaining)",
                "            break",
                "",
                "    print(' '.join(ordered))",
            ]
        )

        # Add add-subproject recipe
        lines.extend(self._generate_add_subproject_recipe())

        return "\n".join(lines) + "\n"

    def _generate_add_subproject_recipe(self) -> list[str]:
        """Generate the add-subproject recipe for adding new subprojects.

        This recipe invokes monorepo-builder to add a new subproject
        to the existing monorepo, handling the case where monorepo-builder
        may not be installed.

        Returns:
            List of lines for the add-subproject recipe.
        """
        return [
            "",
            "# === Subproject Management ===",
            "",
            "# Add a new subproject to this monorepo",
            "add-subproject:",
            "    #!/usr/bin/env bash",
            "    set -euo pipefail",
            '    echo "==> Adding new subproject to monorepo"',
            "    if command -v monorepo-builder >/dev/null 2>&1; then",
            "        monorepo-builder add",
            "    elif command -v pipx >/dev/null 2>&1; then",
            '        echo "[INFO] monorepo-builder not found, running via pipx..."',
            "        pipx run monorepo-builder add",
            "    else",
            '        echo "[ERROR] monorepo-builder is not installed" >&2',
            '        echo "[INFO] Install with: pipx install monorepo-builder" >&2',
            '        echo "[INFO] Or run: pipx run monorepo-builder add" >&2',
            "        exit 1",
            "    fi",
        ]

    def _generate_environment_recipes(self, config: MonorepoConfig) -> list[str]:
        """Generate environment setup recipes based on configuration.

        Args:
            config: The monorepo configuration.

        Returns:
            List of lines for environment recipes.
        """
        lines: list[str] = []

        use_spack = config.environment.use_spack
        use_mise = config.environment.use_mise

        # Generate setup-env recipe that orchestrates all environment setup
        lines.extend(
            [
                "# === Environment Setup ===",
                "",
                "# Setup all environment tools (Spack, mise)",
                "setup-env:",
            ]
        )

        if use_spack:
            lines.append("    just _setup-spack")
        if use_mise:
            lines.append("    just _setup-mise")
        if not use_spack and not use_mise:
            lines.append('    @echo "No environment tools configured"')

        lines.append("")

        # Generate Spack setup recipe (conditional)
        if use_spack:
            lines.extend(
                [
                    "# Setup Spack environment (if spack.yaml exists)",
                    "[private]",
                    "_setup-spack:",
                    "    #!/usr/bin/env bash",
                    "    set -euo pipefail",
                    "    if [[ -f spack.yaml ]]; then",
                    '        echo "==> Setting up Spack environment"',
                    "        if ! command -v spack >/dev/null 2>&1; then",
                    '            echo "[ERROR] Spack is not installed" >&2',
                    "            exit 1",
                    "        fi",
                    "        spack env activate -d .",
                    "        spack concretize --fresh",
                    "        spack install",
                    '        echo "==> Spack environment ready"',
                    "    else",
                    '        echo "[INFO] No spack.yaml found, skipping Spack setup"',
                    "    fi",
                    "",
                ]
            )

        # Generate mise setup recipe (conditional)
        if use_mise:
            lines.extend(
                [
                    "# Setup mise environment (if mise.toml exists)",
                    "[private]",
                    "_setup-mise:",
                    "    #!/usr/bin/env bash",
                    "    set -euo pipefail",
                    "    if [[ -f mise.toml ]] || [[ -f .mise.toml ]]; then",
                    '        echo "==> Setting up mise environment"',
                    "        if ! command -v mise >/dev/null 2>&1; then",
                    '            echo "[ERROR] mise is not installed" >&2',
                    "            exit 1",
                    "        fi",
                    "        mise trust --all",
                    "        mise install",
                    '        echo "==> mise environment ready"',
                    "    else",
                    '        echo "[INFO] No mise.toml found, skipping mise setup"',
                    "    fi",
                    "",
                ]
            )

        return lines

    def generate_common_just(self) -> str:
        """Generate scripts/common.just with shared recipes.

        Returns:
            Generated common.just content.
        """
        return """\
# Common recipes shared across all subprojects
# This file is imported by the root justfile

# Check if a command exists
[private]
command-exists cmd:
    #!/usr/bin/env bash
    command -v {{ cmd }} >/dev/null 2>&1

# Print a section header
[private]
section-header msg:
    #!/usr/bin/env bash
    echo ""
    echo "==> {{ msg }}"
    echo ""
"""
