"""Interactive version selection for template tools.

This module provides interactive version selection dialogs that match
the experience of using `just apply-the-template` for standalone projects.

When adding a subproject to a monorepo, users should be asked the same
questions about tool versions (Python, GCC, LLVM, Node.js, etc.) as when
creating a standalone project using the same cookiecutter template.
"""

from __future__ import annotations

import logging
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from rich.console import Console

if TYPE_CHECKING:
    from monorepo_builder.templates.discovery import TemplateInfo

logger = logging.getLogger(__name__)


@dataclass
class VersionSelectionResult:
    """Result of a version selection dialog.

    Attributes:
        version: The selected version string (e.g., "3.12", "15.2.0")
        path: Path to the tool binary, if available
        source: Source of the version (e.g., "system_path", "spack_installed")
        use_spack: Whether Spack should be used for this tool
    """

    version: str
    path: str = ""
    source: str = ""
    use_spack: bool = False


@dataclass
class TemplateVersionSelections:
    """All version selections for a template.

    This contains all the tool version selections made by the user
    for a specific template. These are used to populate the template
    context variables (e.g., _python_version, _gcc_version).

    Attributes:
        python: Python version selection, if applicable
        gcc: GCC version selection, if applicable
        llvm: LLVM/Clang version selection, if applicable
        cmake: CMake version selection, if applicable
        ninja: Ninja version selection, if applicable
        node: Node.js version selection, if applicable
        ruby: Ruby version selection, if applicable
        openjdk: OpenJDK version selection, if applicable
        graphviz: Graphviz version selection, if applicable
        plantuml: PlantUML version selection, if applicable
    """

    python: VersionSelectionResult | None = None
    gcc: VersionSelectionResult | None = None
    llvm: VersionSelectionResult | None = None
    cmake: VersionSelectionResult | None = None
    ninja: VersionSelectionResult | None = None
    node: VersionSelectionResult | None = None
    ruby: VersionSelectionResult | None = None
    openjdk: VersionSelectionResult | None = None
    graphviz: VersionSelectionResult | None = None
    plantuml: VersionSelectionResult | None = None

    def to_template_context(self) -> dict[str, str]:
        """Convert selections to template context variables.

        Returns:
            Dictionary of template variable names to values.
            Variable names use underscore prefix (private variables).

            In addition to version variables for cookiecutter, this also
            includes special keys for .project-config file generation:
            - __python_path__: Path to Python binary
            - __python_use_spack__: Whether to use Spack for Python
            - __node_path__: Path to Node.js binary
            - __node_use_spack__: Whether to use Spack for Node.js
        """
        context: dict[str, str] = {}

        if self.python:
            context["_python_version"] = self.python.version
            # Store path and use_spack for .project-config generation
            context["__python_path__"] = self.python.path or ""
            context["__python_use_spack__"] = (
                "true" if self.python.use_spack else "false"
            )

        if self.gcc:
            context["_gcc_version"] = self.gcc.version

        if self.llvm:
            context["_llvm_version"] = self.llvm.version

        if self.cmake:
            context["_cmake_version"] = self.cmake.version

        if self.ninja:
            context["_ninja_version"] = self.ninja.version

        if self.node:
            context["_node_version"] = self.node.version
            # Store path and use_spack for .project-config generation
            context["__node_path__"] = self.node.path or ""
            context["__node_use_spack__"] = "true" if self.node.use_spack else "false"

        if self.ruby:
            context["_ruby_version"] = self.ruby.version
            if self.ruby.path and self.ruby.source in ("system_path", "mise"):
                # Extract prefix from path for external registration
                import os

                context["_ruby_external_prefix"] = os.path.dirname(
                    os.path.dirname(self.ruby.path)
                )
            else:
                context["_ruby_external_prefix"] = ""

        if self.openjdk:
            context["_openjdk_version"] = self.openjdk.version
            if self.openjdk.path and self.openjdk.source in (
                "system_path",
                "mise",
                "spack_installed",
            ):
                import os

                context["_openjdk_external_prefix"] = os.path.dirname(
                    os.path.dirname(self.openjdk.path)
                )
            else:
                context["_openjdk_external_prefix"] = ""

        if self.graphviz:
            context["_graphviz_version"] = self.graphviz.version
            if self.graphviz.path and self.graphviz.source in (
                "system_path",
                "mise",
                "spack_installed",
            ):
                import os

                context["_graphviz_external_prefix"] = os.path.dirname(
                    os.path.dirname(self.graphviz.path)
                )
            else:
                context["_graphviz_external_prefix"] = ""

        if self.plantuml:
            context["_plantuml_version"] = self.plantuml.version
            context["_plantuml_external_prefix"] = ""

        return context

    @property
    def use_spack(self) -> bool:
        """Check if any selection requires Spack."""
        selections = [
            self.python,
            self.gcc,
            self.llvm,
            self.cmake,
            self.ninja,
            self.node,
            self.ruby,
            self.openjdk,
            self.graphviz,
            self.plantuml,
        ]
        return any(s and s.use_spack for s in selections)


class VersionSelectionPrompter:
    """Prompts for interactive tool version selection.

    This class provides the same interactive version selection experience
    as `just apply-the-template` by calling the spack-version-discovery
    CLI tool.

    Attributes:
        console: Rich console for output
        version_discovery_path: Path to the version-discovery package
    """

    def __init__(
        self,
        console: Console | None = None,
        version_discovery_path: Path | None = None,
    ) -> None:
        """Initialize the prompter.

        Args:
            console: Optional Rich console for output
            version_discovery_path: Path to version-discovery package.
                If not provided, will try to find it relative to this file.
        """
        self.console = console or Console()

        if version_discovery_path:
            self.version_discovery_path = version_discovery_path
        else:
            # Try to find version-discovery relative to Cookiecutters root
            # This module is at: scripts/monorepo-builder/monorepo_builder/prompts/
            # version-discovery is at: version-discovery/
            module_path = Path(__file__).resolve()
            cookiecutters_root = module_path.parent.parent.parent.parent.parent
            self.version_discovery_path = cookiecutters_root / "version-discovery"

    def _run_version_discovery(
        self,
        tool_name: str,
        constraint: str,
    ) -> VersionSelectionResult | None:
        """Run the spack-version-discovery select command.

        This calls the CLI tool interactively to let the user select
        a version from the available options.

        Args:
            tool_name: Name of the tool (e.g., "python", "gcc", "node-js")
            constraint: Version constraint (e.g., ">=3.12", ">=14")

        Returns:
            VersionSelectionResult with the user's selection, or None if cancelled
        """
        if not self.version_discovery_path.exists():
            logger.warning(
                "version-discovery not found at %s", self.version_discovery_path
            )
            return None

        try:
            # Run the select command interactively
            # The command outputs the result in format: path:source:version
            result = subprocess.run(
                [
                    "poetry",
                    "run",
                    "spack-version-discovery",
                    "select",
                    tool_name,
                    "-c",
                    constraint,
                ],
                cwd=self.version_discovery_path,
                capture_output=True,
                text=True,
                check=False,
                # Allow stdin to pass through for interactive selection
                stdin=None,
            )

            if result.returncode != 0:
                logger.warning(
                    "version-discovery failed for %s: %s",
                    tool_name,
                    result.stderr,
                )
                return None

            # Parse the result (last line of output)
            output_lines = result.stdout.strip().split("\n")
            if not output_lines:
                return None

            result_line = output_lines[-1]
            if "Cancelled" in result_line or not result_line:
                return None

            # Parse format: path:source:version
            parts = result_line.split(":")
            if len(parts) >= 3:
                path = parts[0]
                source = parts[1]
                version = parts[2]

                # Determine if Spack should be used
                use_spack = source in ("spack_installed", "spack-install")

                return VersionSelectionResult(
                    version=version,
                    path=path,
                    source=source,
                    use_spack=use_spack,
                )

            return None

        except FileNotFoundError:
            logger.warning("poetry not found, cannot run version-discovery")
            return None
        except Exception as e:
            logger.warning("Error running version-discovery: %s", e)
            return None

    def _run_version_discovery_interactive(
        self,
        tool_name: str,
        constraint: str,
        display_name: str,
        min_version_note: str = "",
    ) -> VersionSelectionResult | None:
        """Run version discovery with interactive terminal.

        This method runs the version discovery command in a way that
        allows the user to interact with the selection menu.

        Args:
            tool_name: Name of the tool for spack-version-discovery
            constraint: Version constraint string
            display_name: Human-readable name for display
            min_version_note: Optional note about minimum version

        Returns:
            VersionSelectionResult or None if cancelled
        """
        self.console.print()
        self.console.print(f"[bold blue]=== {display_name} Selection ===[/bold blue]")
        if min_version_note:
            self.console.print(f"[dim]{min_version_note}[/dim]")
        self.console.print()

        if not self.version_discovery_path.exists():
            self.console.print(
                f"[yellow]Warning: version-discovery not found at "
                f"{self.version_discovery_path}[/yellow]"
            )
            return None

        try:
            # Run the select command with stdin/stdout connected to terminal
            # We capture only the last line (the result) while letting the
            # interactive menu display on the terminal
            import os
            import tempfile

            with tempfile.NamedTemporaryFile(mode="w+", delete=False) as result_file:
                result_path = result_file.name

            # Create a clean environment without VIRTUAL_ENV to avoid
            # poetry using the wrong virtual environment
            clean_env = os.environ.copy()
            # Remove virtual environment variables that might interfere
            clean_env.pop("VIRTUAL_ENV", None)
            clean_env.pop("POETRY_ACTIVE", None)

            # Use shell to pipe the result while keeping terminal interactive
            # The command changes to the version-discovery directory and runs
            # poetry run there, which will use the correct .venv
            cmd = (
                f"cd {self.version_discovery_path} && "
                f"poetry run spack-version-discovery select {tool_name} "
                f'-c "{constraint}" | tail -1 > {result_path}'
            )

            # Run with terminal attached and clean environment
            subprocess.run(
                ["bash", "-c", cmd],
                check=False,
                env=clean_env,
            )

            # Read the result
            with open(result_path) as f:
                result_line = f.read().strip()

            # Clean up
            Path(result_path).unlink(missing_ok=True)

            if not result_line or "Cancelled" in result_line:
                self.console.print("[yellow]Selection cancelled.[/yellow]")
                return None

            # Parse format: path:source:version
            parts = result_line.split(":")
            if len(parts) >= 3:
                path = parts[0]
                source = parts[1]
                version = parts[2]

                use_spack = source in ("spack_installed", "spack-install")

                if source == "spack-install":
                    self.console.print()
                    self.console.print(
                        f"[green]{display_name} {version} will be installed "
                        f"via Spack.[/green]"
                    )
                else:
                    self.console.print()
                    self.console.print(
                        f"[green]Selected {display_name}: {version} ({source})[/green]"
                    )
                    if path:
                        self.console.print(f"[dim]Path: {path}[/dim]")

                return VersionSelectionResult(
                    version=version,
                    path=path,
                    source=source,
                    use_spack=use_spack,
                )

            return None

        except Exception as e:
            logger.warning("Error running version-discovery: %s", e)
            self.console.print(f"[red]Error: {e}[/red]")
            return None

    def prompt_for_template(
        self,
        template: TemplateInfo,
    ) -> TemplateVersionSelections:
        """Prompt for all version selections required by a template.

        This method determines which tools the template needs based on
        its name and prompts the user to select versions for each.

        Args:
            template: The template to prompt for

        Returns:
            TemplateVersionSelections with all user selections
        """
        selections = TemplateVersionSelections()
        template_name = template.name.lower()

        # Determine which tools this template needs based on its name
        # This mirrors the logic in the apply-the-template justfile recipe

        if "simple-python-1" in template_name or "mcp-server-python" in template_name:
            # Python templates need Python version selection
            selections.python = self._run_version_discovery_interactive(
                tool_name="python",
                constraint=">=3.12",
                display_name="Python",
                min_version_note="Minimum version: Python 3.12+",
            )

        elif "complex-python-1" in template_name:
            # Complex Python template
            selections.python = self._run_version_discovery_interactive(
                tool_name="python",
                constraint=">=3.12",
                display_name="Python",
                min_version_note="Minimum version: Python 3.12+",
            )

        elif "simple-cpp23" in template_name:
            # C++23 template needs GCC, LLVM, CMake, Ninja
            self.console.print()
            self.console.print(
                "[bold blue]=== C++23 Build Environment Selection ===[/bold blue]"
            )
            self.console.print(
                "[dim]This template requires BOTH GCC and LLVM/Clang for "
                "matrix builds (gcc/llvm × Debug/Release).[/dim]"
            )

            selections.gcc = self._run_version_discovery_interactive(
                tool_name="gcc",
                constraint=">=14",
                display_name="GCC Compiler",
                min_version_note="Minimum version for C++23: GCC 14+",
            )

            selections.llvm = self._run_version_discovery_interactive(
                tool_name="llvm",
                constraint=">=18",
                display_name="LLVM/Clang Compiler",
                min_version_note="Minimum version for C++23: LLVM/Clang 18+",
            )

            selections.cmake = self._run_version_discovery_interactive(
                tool_name="cmake",
                constraint=">=3.28",
                display_name="CMake",
            )

            selections.ninja = self._run_version_discovery_interactive(
                tool_name="ninja",
                constraint=">=1.11",
                display_name="Ninja",
            )

        elif "nanobind-cpp23-poetry" in template_name:
            # Nanobind template needs Python + C++ tools
            self.console.print()
            self.console.print(
                "[bold blue]=== Nanobind C++23 Poetry Build Environment "
                "Selection ===[/bold blue]"
            )
            self.console.print(
                "[dim]This template requires Python, GCC, LLVM/Clang, "
                "CMake, and Ninja.[/dim]"
            )

            selections.python = self._run_version_discovery_interactive(
                tool_name="python",
                constraint=">=3.12",
                display_name="Python",
                min_version_note="Minimum version: Python 3.12+",
            )

            selections.gcc = self._run_version_discovery_interactive(
                tool_name="gcc",
                constraint=">=14",
                display_name="GCC Compiler",
                min_version_note="Minimum version for C++23: GCC 14+",
            )

            selections.llvm = self._run_version_discovery_interactive(
                tool_name="llvm",
                constraint=">=18",
                display_name="LLVM/Clang Compiler",
                min_version_note="Minimum version for C++23: LLVM/Clang 18+",
            )

            selections.cmake = self._run_version_discovery_interactive(
                tool_name="cmake",
                constraint=">=3.28",
                display_name="CMake",
            )

            selections.ninja = self._run_version_discovery_interactive(
                tool_name="ninja",
                constraint=">=1.11",
                display_name="Ninja",
            )

        elif "slidev-presentation" in template_name:
            # Slidev template needs Node.js
            selections.node = self._run_version_discovery_interactive(
                tool_name="node-js",
                constraint=">=18",
                display_name="Node.js",
                min_version_note="Supported Node.js versions: 18+ (LTS: 18, 20, 22, 24)",
            )

        elif "asciidoc-framework" in template_name:
            # AsciiDoc template needs Ruby, OpenJDK, Graphviz, PlantUML
            self.console.print()
            self.console.print(
                "[bold blue]=== AsciiDoc Tool Version Selection ===[/bold blue]"
            )
            self.console.print(
                "[dim]The asciidoc-framework template requires Ruby, OpenJDK, "
                "Graphviz, and PlantUML.[/dim]"
            )

            selections.ruby = self._run_version_discovery_interactive(
                tool_name="ruby",
                constraint=">=3.0",
                display_name="Ruby",
            )

            selections.openjdk = self._run_version_discovery_interactive(
                tool_name="openjdk",
                constraint=">=11",
                display_name="OpenJDK",
            )

            selections.graphviz = self._run_version_discovery_interactive(
                tool_name="graphviz",
                constraint=">=2.0",
                display_name="Graphviz",
            )

            # PlantUML: auto-select (typically only one version available)
            self.console.print()
            self.console.print("[bold blue]=== PlantUML Version ===[/bold blue]")
            self.console.print("[dim]Auto-selecting latest PlantUML version...[/dim]")
            # Use a default version since PlantUML is typically installed via Spack
            selections.plantuml = VersionSelectionResult(
                version="1.2025.1",
                use_spack=True,
            )
            self.console.print(
                f"[green]Selected PlantUML: {selections.plantuml.version}[/green]"
            )

        # Print configuration summary if any selections were made
        if any(
            [
                selections.python,
                selections.gcc,
                selections.llvm,
                selections.cmake,
                selections.ninja,
                selections.node,
                selections.ruby,
                selections.openjdk,
                selections.graphviz,
                selections.plantuml,
            ]
        ):
            self._print_summary(selections)

        return selections

    def _print_summary(self, selections: TemplateVersionSelections) -> None:
        """Print a summary of all version selections.

        Args:
            selections: The version selections to summarize
        """
        self.console.print()
        self.console.print("[bold]=== Configuration Summary ===[/bold]")
        self.console.print()

        if selections.python:
            self.console.print(
                f"  - Python {selections.python.version} "
                f"(source: {selections.python.source})"
            )

        if selections.gcc:
            self.console.print(
                f"  - GCC {selections.gcc.version} (source: {selections.gcc.source})"
            )

        if selections.llvm:
            self.console.print(
                f"  - LLVM/Clang {selections.llvm.version} "
                f"(source: {selections.llvm.source})"
            )

        if selections.cmake:
            self.console.print(
                f"  - CMake {selections.cmake.version} "
                f"(source: {selections.cmake.source})"
            )

        if selections.ninja:
            self.console.print(
                f"  - Ninja {selections.ninja.version} "
                f"(source: {selections.ninja.source})"
            )

        if selections.node:
            self.console.print(
                f"  - Node.js {selections.node.version} "
                f"(source: {selections.node.source})"
            )

        if selections.ruby:
            self.console.print(
                f"  - Ruby {selections.ruby.version} (source: {selections.ruby.source})"
            )

        if selections.openjdk:
            self.console.print(
                f"  - OpenJDK {selections.openjdk.version} "
                f"(source: {selections.openjdk.source})"
            )

        if selections.graphviz:
            self.console.print(
                f"  - Graphviz {selections.graphviz.version} "
                f"(source: {selections.graphviz.source})"
            )

        if selections.plantuml:
            self.console.print(
                f"  - PlantUML {selections.plantuml.version} "
                f"(will be installed via Spack)"
            )

        self.console.print()
