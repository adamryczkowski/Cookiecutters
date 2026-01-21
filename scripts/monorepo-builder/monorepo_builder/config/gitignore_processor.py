"""Gitignore file processor.

This module provides functionality for manipulating .gitignore files,
including merging patterns from multiple sources and deduplication.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from monorepo_builder.core.exceptions import InvalidConfigurationError


@dataclass
class GitignoreSection:
    """Represents a section in a .gitignore file.

    A section consists of an optional comment header followed by
    one or more patterns.

    Attributes:
        header: Optional comment header for the section.
        patterns: List of gitignore patterns in this section.
    """

    header: str | None
    patterns: list[str]


class GitignoreProcessor:
    """Processes .gitignore files.

    This class provides methods to read, write, and merge .gitignore
    files while preserving comments and section structure.
    """

    def read(self, path: Path) -> str:
        """Read a .gitignore file.

        Args:
            path: Path to the .gitignore file.

        Returns:
            The file content as a string.

        Raises:
            InvalidConfigurationError: If the file cannot be read.
        """
        if not path.exists():
            raise InvalidConfigurationError(
                f".gitignore file not found: {path}",
                field="path",
                value=str(path),
            )

        try:
            return path.read_text(encoding="utf-8")
        except Exception as e:
            raise InvalidConfigurationError(
                f"Failed to read .gitignore file: {e}",
                field="path",
                value=str(path),
            ) from e

    def write(self, path: Path, content: str) -> None:
        """Write content to a .gitignore file.

        Args:
            path: Path to write the .gitignore file to.
            content: The file content.

        Raises:
            InvalidConfigurationError: If the file cannot be written.
        """
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        except Exception as e:
            raise InvalidConfigurationError(
                f"Failed to write .gitignore file: {e}",
                field="path",
                value=str(path),
            ) from e

    def parse_sections(self, content: str) -> list[GitignoreSection]:
        """Parse .gitignore content into sections.

        A section starts with a comment line and includes all following
        patterns until the next section or end of file.

        Args:
            content: The .gitignore content.

        Returns:
            List of GitignoreSection objects.
        """
        sections: list[GitignoreSection] = []
        current_header: str | None = None
        current_patterns: list[str] = []

        for line in content.split("\n"):
            stripped = line.strip()

            # Skip empty lines between sections
            if not stripped:
                if current_patterns:
                    current_patterns.append("")
                continue

            # Check if this is a comment (potential section header)
            if stripped.startswith("#"):
                # If we have accumulated patterns, save the current section
                if current_patterns:
                    sections.append(
                        GitignoreSection(
                            header=current_header,
                            patterns=self._clean_patterns(current_patterns),
                        )
                    )
                    current_patterns = []

                current_header = stripped
            else:
                # This is a pattern
                current_patterns.append(stripped)

        # Don't forget the last section
        if current_patterns or current_header:
            sections.append(
                GitignoreSection(
                    header=current_header,
                    patterns=self._clean_patterns(current_patterns),
                )
            )

        return sections

    def _clean_patterns(self, patterns: list[str]) -> list[str]:
        """Remove trailing empty strings from a pattern list.

        Args:
            patterns: List of patterns.

        Returns:
            Cleaned list of patterns.
        """
        while patterns and not patterns[-1]:
            patterns.pop()
        return patterns

    def get_patterns(self, content: str) -> set[str]:
        """Extract all unique patterns from .gitignore content.

        Args:
            content: The .gitignore content.

        Returns:
            Set of unique patterns (excluding comments and empty lines).
        """
        patterns: set[str] = set()

        for line in content.split("\n"):
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                patterns.add(stripped)

        return patterns

    def add_pattern(self, path: Path, pattern: str) -> None:
        """Add a pattern to a .gitignore file if not already present.

        Args:
            path: Path to the .gitignore file.
            pattern: Pattern to add.

        Raises:
            InvalidConfigurationError: If the file cannot be modified.
        """
        if path.exists():
            content = self.read(path)
            existing_patterns = self.get_patterns(content)

            if pattern in existing_patterns:
                return

            # Add the pattern at the end
            if not content.endswith("\n"):
                content += "\n"
            content += pattern + "\n"
        else:
            content = pattern + "\n"

        self.write(path, content)

    def add_patterns(
        self,
        path: Path,
        patterns: list[str],
        section_header: str | None = None,
    ) -> None:
        """Add multiple patterns to a .gitignore file.

        Args:
            path: Path to the .gitignore file.
            patterns: List of patterns to add.
            section_header: Optional comment header for the new section.

        Raises:
            InvalidConfigurationError: If the file cannot be modified.
        """
        if path.exists():
            content = self.read(path)
            existing_patterns = self.get_patterns(content)

            # Filter out patterns that already exist
            new_patterns = [p for p in patterns if p not in existing_patterns]

            if not new_patterns:
                return

            # Add the new patterns
            if not content.endswith("\n"):
                content += "\n"

            if section_header:
                content += f"\n{section_header}\n"

            for pattern in new_patterns:
                content += pattern + "\n"
        else:
            content = ""
            if section_header:
                content = section_header + "\n"
            for pattern in patterns:
                content += pattern + "\n"

        self.write(path, content)

    def remove_pattern(self, path: Path, pattern: str) -> None:
        """Remove a pattern from a .gitignore file.

        Args:
            path: Path to the .gitignore file.
            pattern: Pattern to remove.

        Raises:
            InvalidConfigurationError: If the file cannot be modified.
        """
        content = self.read(path)
        lines = content.split("\n")

        # Remove the pattern line
        new_lines = [line for line in lines if line.strip() != pattern]

        self.write(path, "\n".join(new_lines))

    def merge(self, base_content: str, additional_content: str) -> str:
        """Merge two .gitignore contents, avoiding duplicates.

        Args:
            base_content: The base .gitignore content.
            additional_content: Additional content to merge.

        Returns:
            Merged .gitignore content.
        """
        base_patterns = self.get_patterns(base_content)
        additional_sections = self.parse_sections(additional_content)

        result = base_content
        if not result.endswith("\n"):
            result += "\n"

        for section in additional_sections:
            # Filter out patterns that already exist
            new_patterns = [p for p in section.patterns if p and p not in base_patterns]

            if not new_patterns:
                continue

            # Add the section
            if section.header:
                result += f"\n{section.header}\n"

            for pattern in new_patterns:
                result += pattern + "\n"
                base_patterns.add(pattern)

        return result

    def merge_files(self, base_path: Path, additional_path: Path) -> str:
        """Merge two .gitignore files.

        Args:
            base_path: Path to the base .gitignore file.
            additional_path: Path to the additional .gitignore file.

        Returns:
            Merged .gitignore content.

        Raises:
            InvalidConfigurationError: If either file cannot be read.
        """
        base_content = self.read(base_path)
        additional_content = self.read(additional_path)
        return self.merge(base_content, additional_content)

    def generate_root_gitignore(self, subproject_paths: list[str]) -> str:
        """Generate a root .gitignore for a monorepo.

        This creates a minimal root .gitignore that covers common
        patterns not specific to any subproject.

        Args:
            subproject_paths: List of subproject directory paths.

        Returns:
            Generated .gitignore content.
        """
        lines = [
            "# IDE / OS files",
            ".vscode/",
            ".idea/",
            ".DS_Store",
            "Thumbs.db",
            "",
            "# Logs",
            "*.log",
            "",
            "# Environment files",
            ".env",
            ".env.*",
            "!.env.example",
            "",
            "# Node.js",
            "node_modules/",
            "",
            "# Monorepo metadata",
            "# (uncomment if you don't want to track this)",
            "# .monorepo.yaml",
        ]

        return "\n".join(lines) + "\n"
