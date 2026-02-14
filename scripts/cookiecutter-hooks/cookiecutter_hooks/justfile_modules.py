"""Justfile module management for cookiecutter templates.

This module provides functionality to copy and configure justfile modules
during project generation. It supports copying selected modules to the
generated project and configuring imports in the main justfile.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar

from .shared_file_manager import CopyResult, SharedFileManager

if TYPE_CHECKING:
    from collections.abc import Sequence

# Path to justfile modules relative to this package
MODULES_DIR = Path(__file__).parent.parent.parent / "justfile-modules"


class JustfileModuleManager(SharedFileManager):
    """Manages justfile modules for generated projects.

    This class handles copying justfile modules to generated projects
    and can optionally inline module content into the main justfile.

    Extends SharedFileManager to follow the same patterns as other
    file managers (SharedScriptManager, SharedConfigManager, etc.).
    """

    # Available modules and their descriptions
    AVAILABLE_MODULES: ClassVar[dict[str, str]] = {
        "common": "Base utilities (pipx, cleanup)",
        "prek-hooks": "Pre-commit/prek hook management",
        "spack-env": "Spack environment management",
        "mise-env": "mise tool version management",
        "mamba-env": "mamba/micromamba environment management",
        "python-poetry": "Poetry-based Python project recipes",
        "cpp-cmake": "CMake/Conan C++ project recipes",
        "rust-cargo": "Cargo Rust project recipes",
    }

    # Default target subdirectory for justfile modules
    DEFAULT_TARGET_SUBDIR = ".justfile-modules"

    def __init__(
        self,
        project_root: Path,
        modules_source: Path | None = None,
    ):
        """Initialize the JustfileModuleManager.

        Args:
            project_root: Root directory of the generated project.
            modules_source: Source directory containing justfile modules.
                           Defaults to the bundled modules directory.
        """
        # Initialize parent with source_dir parameter
        super().__init__(project_root, source_dir=modules_source)
        # Track copied modules by name (for backward compatibility)
        self._copied_modules: list[str] = []

    def get_default_source_dir(self) -> Path:
        """Return default source directory for justfile modules."""
        return MODULES_DIR

    def get_available_files(self) -> dict[str, str]:
        """Return dict of available modules and their descriptions."""
        return self.AVAILABLE_MODULES

    @property
    def project_root(self) -> Path:
        """Return the project root directory (for backward compatibility)."""
        return self._project_root

    @property
    def modules_dir(self) -> Path:
        """Return the target modules directory in the project."""
        return self._project_root / self.DEFAULT_TARGET_SUBDIR

    @property
    def copied_modules(self) -> list[str]:
        """Return list of module names that were copied."""
        return self._copied_modules.copy()

    def get_module_path(self, module_name: str) -> Path:
        """Get the source path for a module.

        Args:
            module_name: Name of the module (without .just extension).

        Returns:
            Path to the module file.
        """
        return self._source_dir / f"{module_name}.just"

    def module_exists(self, module_name: str) -> bool:
        """Check if a module exists in the source directory.

        Args:
            module_name: Name of the module (without .just extension).

        Returns:
            True if the module exists, False otherwise.
        """
        return self.get_module_path(module_name).exists()

    def copy_module(self, module_name: str) -> bool:
        """Copy a single module to the project.

        Uses SharedFileManager.copy_file() internally but handles
        the .just extension automatically.

        Args:
            module_name: Name of the module (without .just extension).

        Returns:
            True if copied successfully, False otherwise.
        """
        file_name = f"{module_name}.just"
        success = self.copy_file(file_name, self.DEFAULT_TARGET_SUBDIR)
        if success:
            self._copied_modules.append(module_name)
        return success

    def copy_modules(
        self,
        modules: Sequence[str],
        target_dir: Path | None = None,
    ) -> list[str]:
        """Copy specified modules to the project.

        This method maintains backward compatibility by returning a list
        of messages. For a more structured result, use copy_modules_with_result().

        Args:
            modules: List of module names to copy (without .just extension).
            target_dir: Target directory for modules. Defaults to .justfile-modules.

        Returns:
            List of messages describing the operations performed.
        """
        target = target_dir or self.modules_dir
        messages: list[str] = []

        # Create target directory if it doesn't exist
        if not target.exists():
            target.mkdir(parents=True)
            messages.append(f"Created directory: {target.relative_to(self._project_root)}")

        for module_name in modules:
            source_path = self.get_module_path(module_name)
            target_path = target / f"{module_name}.just"

            if not source_path.exists():
                error_msg = f"Module not found: {module_name}"
                self._errors.append(error_msg)
                messages.append(error_msg)
                continue

            try:
                shutil.copy2(source_path, target_path)
                self._copied_modules.append(module_name)
                self._copied_files.append(target_path)
                messages.append(f"Copied module: {module_name}.just")
            except Exception as e:  # noqa: BLE001
                error_msg = f"Failed to copy {module_name}: {e}"
                self._errors.append(error_msg)
                messages.append(error_msg)

        return messages

    def copy_modules_with_result(
        self,
        modules: Sequence[str],
    ) -> CopyResult:
        """Copy specified modules and return structured result.

        This method follows the SharedFileManager pattern by returning
        a CopyResult object with detailed information about the operation.

        Args:
            modules: List of module names to copy (without .just extension).

        Returns:
            CopyResult with copied paths, skipped files, and any errors.
        """
        copied: list[Path] = []
        skipped: list[str] = []
        errors: list[str] = []

        # Ensure target directory exists
        target = self.modules_dir
        if not target.exists():
            try:
                target.mkdir(parents=True)
            except PermissionError as e:
                return CopyResult(
                    copied=[],
                    skipped=list(modules),
                    errors=[f"Permission denied creating directory {target}: {e}"],
                )

        for module_name in modules:
            source_path = self.get_module_path(module_name)
            target_path = target / f"{module_name}.just"

            if not source_path.exists():
                errors.append(f"Module not found: {module_name}")
                self._errors.append(f"Module not found: {module_name}")
                continue

            try:
                shutil.copy2(source_path, target_path)
                copied.append(target_path)
                self._copied_modules.append(module_name)
                self._copied_files.append(target_path)
            except PermissionError as e:
                error_msg = f"Permission denied copying {module_name}: {e}"
                errors.append(error_msg)
                self._errors.append(error_msg)
            except OSError as e:
                error_msg = f"Error copying {module_name}: {e}"
                errors.append(error_msg)
                self._errors.append(error_msg)

        return CopyResult(copied=copied, skipped=skipped, errors=errors)

    def generate_imports(
        self,
        modules: Sequence[str],
        optional: Sequence[str] | None = None,
        relative_path: str = ".justfile-modules",
    ) -> str:
        """Generate import statements for the specified modules.

        Args:
            modules: List of required module names.
            optional: List of optional module names (use import?).
            relative_path: Relative path to the modules directory.

        Returns:
            String containing import statements.
        """
        lines: list[str] = []
        optional_set = set(optional or [])

        for module_name in modules:
            if module_name in optional_set:
                lines.append(f"import? '{relative_path}/{module_name}.just'")
            else:
                lines.append(f"import '{relative_path}/{module_name}.just'")

        # Add any optional modules not in the main list
        for module_name in optional_set:
            if module_name not in modules:
                lines.append(f"import? '{relative_path}/{module_name}.just'")

        return "\n".join(lines)

    def inline_module(self, module_name: str) -> str | None:
        """Read a module's content for inlining.

        Args:
            module_name: Name of the module (without .just extension).

        Returns:
            Content of the module file, or None if not found.
        """
        source_path = self.get_module_path(module_name)
        if not source_path.exists():
            return None

        try:
            return source_path.read_text()
        except Exception:  # noqa: BLE001
            return None

    def get_summary(self) -> list[str]:
        """Get a summary of all module operations.

        Returns:
            List of summary messages.
        """
        summary: list[str] = []

        if self._copied_modules:
            summary.append(f"Copied {len(self._copied_modules)} module(s)")
        if self._errors:
            summary.append(f"Encountered {len(self._errors)} error(s)")

        return summary


def get_modules_for_template(template_type: str) -> tuple[list[str], list[str]]:
    """Get the recommended modules for a template type.

    Args:
        template_type: Type of template (e.g., "python", "cpp", "rust", "bash").

    Returns:
        Tuple of (required_modules, optional_modules).
    """
    base_modules = ["common", "prek-hooks"]

    if template_type == "python":
        return (
            base_modules + ["python-poetry"],
            ["spack-env", "mamba-env"],
        )
    elif template_type == "cpp":
        return (
            base_modules + ["cpp-cmake", "spack-env"],
            [],
        )
    elif template_type == "rust":
        return (
            base_modules + ["rust-cargo"],
            ["spack-env", "mise-env"],
        )
    elif template_type == "bash":
        return (
            base_modules,
            [],
        )
    else:
        return (base_modules, [])
