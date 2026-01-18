"""README generator for monorepos.

This module provides functionality for generating the root README.md
file that documents the monorepo structure and usage.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from monorepo_builder.core.exceptions import InvalidConfigurationError
from monorepo_builder.core.models import MonorepoConfig
from monorepo_builder.graph.dependency import DependencyGraph
from monorepo_builder.graph.topological import TopologicalSorter


class ReadmeGenerator:
    """Generates README.md for a monorepo.

    This class creates a comprehensive README.md file that documents:
    - The monorepo structure and purpose
    - List of subprojects with descriptions
    - Dependency relationships
    - Common commands and usage instructions
    - Development setup instructions
    """

    def generate(self, config: MonorepoConfig) -> str:
        """Generate the content for README.md.

        Args:
            config: The monorepo configuration.

        Returns:
            Generated README.md content as a string.
        """
        sections = [
            self._generate_header(config),
            self._generate_overview(config),
            self._generate_structure(config),
            self._generate_subprojects(config),
            self._generate_dependencies(config),
            self._generate_commands(config),
            self._generate_development(config),
            self._generate_footer(config),
        ]

        return "\n".join(sections)

    def _generate_header(self, config: MonorepoConfig) -> str:
        """Generate the README header section."""
        return f"""# {config.name}

A monorepo containing multiple related projects.
"""

    def _generate_overview(self, config: MonorepoConfig) -> str:
        """Generate the overview section."""
        project_count = len(config.subprojects)
        templates_used = sorted({sp.template for sp in config.subprojects})

        lines = [
            "## Overview",
            "",
            f"This monorepo contains **{project_count}** subprojects "
            f"built from the following templates:",
            "",
        ]

        for template in templates_used:
            lines.append(f"- `{template}`")

        lines.append("")
        return "\n".join(lines)

    def _generate_structure(self, config: MonorepoConfig) -> str:
        """Generate the directory structure section."""
        lines = [
            "## Directory Structure",
            "",
            "```",
            f"{config.name}/",
            "├── .monorepo.yaml          # Monorepo configuration",
            "├── .pre-commit-config.yaml # Pre-commit hooks",
            "├── .gitignore              # Git ignore patterns",
            "├── .editorconfig           # Editor configuration",
            "├── justfile                # Root command runner",
            "├── README.md               # This file",
            "├── scripts/",
            "│   └── common.just         # Shared justfile recipes",
        ]

        # Add subproject directories
        for i, sp in enumerate(config.subprojects):
            prefix = "└──" if i == len(config.subprojects) - 1 else "├──"
            lines.append(f"{prefix} {sp.path}/")

        lines.extend(["```", ""])
        return "\n".join(lines)

    def _generate_subprojects(self, config: MonorepoConfig) -> str:
        """Generate the subprojects section."""
        lines = [
            "## Subprojects",
            "",
        ]

        for sp in config.subprojects:
            lines.extend(
                [
                    f"### {sp.name}",
                    "",
                    f"- **Path**: `{sp.path}/`",
                    f"- **Template**: `{sp.template}`",
                ]
            )

            if sp.dependencies:
                deps_str = ", ".join(f"`{d}`" for d in sp.dependencies)
                lines.append(f"- **Dependencies**: {deps_str}")

            lines.append("")

        return "\n".join(lines)

    def _generate_dependencies(self, config: MonorepoConfig) -> str:
        """Generate the dependencies section."""
        # Build dependency graph
        graph = DependencyGraph()
        for sp in config.subprojects:
            graph.add_project(sp.name, sp.dependencies)

        # Get build order
        sorter = TopologicalSorter(graph)
        try:
            build_order = sorter.sort()
        except Exception:
            build_order = [sp.name for sp in config.subprojects]

        lines = [
            "## Dependencies",
            "",
            "Projects are built in the following order (dependencies first):",
            "",
        ]

        for i, project in enumerate(build_order, 1):
            lines.append(f"{i}. `{project}`")

        lines.append("")

        # Add dependency diagram if there are dependencies
        has_dependencies = any(sp.dependencies for sp in config.subprojects)
        if has_dependencies:
            lines.extend(
                [
                    "### Dependency Graph",
                    "",
                    "```",
                ]
            )

            for sp in config.subprojects:
                if sp.dependencies:
                    for dep in sp.dependencies:
                        lines.append(f"{sp.name} --> {dep}")
                else:
                    lines.append(f"{sp.name} (no dependencies)")

            lines.extend(["```", ""])

        return "\n".join(lines)

    def _generate_commands(self, config: MonorepoConfig) -> str:
        """Generate the commands section."""
        return """## Commands

This monorepo uses [just](https://github.com/casey/just) as a command runner.

### Monorepo-wide Commands

```bash
# Show all available commands
just --list

# Setup all projects (in dependency order)
just setup

# Run tests in all projects
just test

# Format all files
just format

# Validate all projects (format + lint)
just validate

# Clean all projects
just clean

# Add a new subproject to the monorepo
just add-subproject
```

### Adding New Subprojects

To add a new subproject to this monorepo, run:

```bash
just add-subproject
```

This will launch an interactive wizard that guides you through:
- Selecting a template for the new subproject
- Configuring the subproject name and path
- Specifying dependencies on existing subprojects

The command requires `monorepo-builder` to be installed. If not available,
it will attempt to run via `pipx`.

### Subproject Commands

Each subproject has its own justfile with project-specific commands.
Access them using the module syntax:

```bash
# Run a command in a specific subproject
just <subproject>::<command>

# Examples:
just lib-core::test
just app-main::setup
just docs::build
```

"""

    def _generate_development(self, config: MonorepoConfig) -> str:
        """Generate the development section."""
        lines = [
            "## Development",
            "",
            "### Prerequisites",
            "",
        ]

        # Add Python version
        lines.append(f"- Python {config.environment.python_version}")

        # Add mise if used
        if config.environment.use_mise:
            lines.append("- [mise](https://mise.jdx.dev/) for tool version management")

        # Add common tools
        lines.extend(
            [
                "- [just](https://github.com/casey/just) command runner",
                "- [pre-commit](https://pre-commit.com/) for git hooks",
                "",
                "### Getting Started",
                "",
                "1. Clone the repository:",
                "",
                "   ```bash",
                f"   git clone <repository-url> {config.name}",
                f"   cd {config.name}",
                "   ```",
                "",
            ]
        )

        if config.environment.use_mise:
            lines.extend(
                [
                    "2. Install tools with mise:",
                    "",
                    "   ```bash",
                    "   mise install",
                    "   ```",
                    "",
                    "3. Setup all projects:",
                    "",
                    "   ```bash",
                    "   just setup",
                    "   ```",
                    "",
                    "4. Install pre-commit hooks:",
                    "",
                    "   ```bash",
                    "   pre-commit install",
                    "   ```",
                    "",
                ]
            )
        else:
            lines.extend(
                [
                    "2. Setup all projects:",
                    "",
                    "   ```bash",
                    "   just setup",
                    "   ```",
                    "",
                    "3. Install pre-commit hooks:",
                    "",
                    "   ```bash",
                    "   pre-commit install",
                    "   ```",
                    "",
                ]
            )

        return "\n".join(lines)

    def _generate_footer(self, config: MonorepoConfig) -> str:
        """Generate the footer section."""
        timestamp = datetime.now().strftime("%Y-%m-%d")
        url = "https://github.com/example/cookiecutters"
        return f"""---

Generated by [cookiecutters-monorepo-builder]({url}) on {timestamp}.
"""

    def generate_to_file(self, config: MonorepoConfig, output_dir: Path) -> Path:
        """Generate README.md and write it to the output directory.

        Args:
            config: The monorepo configuration.
            output_dir: The monorepo root directory.

        Returns:
            Path to the generated README.md file.

        Raises:
            InvalidConfigurationError: If the file cannot be written.
        """
        content = self.generate(config)
        output_path = output_dir / "README.md"

        try:
            output_path.write_text(content, encoding="utf-8")
        except Exception as e:
            raise InvalidConfigurationError(
                f"Failed to write README.md: {e}",
                field="path",
                value=str(output_path),
            ) from e

        return output_path
