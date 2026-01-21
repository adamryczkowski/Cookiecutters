"""Template adapters for monorepo context.

This module provides adapters that modify generated templates to work
properly within a monorepo structure. Each adapter handles template-specific
adaptations such as modifying justfiles, pre-commit configs, and pyproject.toml.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING

from monorepo_builder.config.justfile_processor import JustfileProcessor
from monorepo_builder.config.toml_processor import TOMLProcessor
from monorepo_builder.config.yaml_processor import YAMLProcessor
from monorepo_builder.templates.discovery import TemplateCategory

if TYPE_CHECKING:
    from monorepo_builder.core.models import SubprojectConfig

logger = logging.getLogger(__name__)


class TemplateAdapter(ABC):
    """Base class for template adapters.

    Template adapters modify generated projects to work within a monorepo
    context. This includes:
    - Adding orphan: true to pre-commit configs
    - Modifying justfiles to work as modules
    - Adjusting paths in configuration files
    """

    def __init__(self) -> None:
        """Initialize the adapter with processors."""
        self._yaml_processor = YAMLProcessor()
        self._toml_processor = TOMLProcessor()
        self._justfile_processor = JustfileProcessor()

    @abstractmethod
    def adapt(
        self,
        subproject_path: Path,
        config: SubprojectConfig,
        monorepo_path: Path,
        dependency_paths: dict[str, Path] | None = None,
    ) -> None:
        """Adapt a generated subproject for monorepo context.

        Args:
            subproject_path: Path to the generated subproject directory.
            config: Configuration for the subproject.
            monorepo_path: Path to the monorepo root.
            dependency_paths: Mapping of dependency names to their paths
                relative to monorepo root.
        """

    def adapt_pre_commit_config(self, subproject_path: Path) -> None:
        """Add orphan: true to pre-commit config if it exists.

        This prevents the subproject's pre-commit config from interfering
        with the root monorepo pre-commit config.

        Args:
            subproject_path: Path to the subproject directory.
        """
        pre_commit_path = subproject_path / ".pre-commit-config.yaml"
        if pre_commit_path.exists():
            logger.info("Adding orphan mode to %s", pre_commit_path)
            self._yaml_processor.add_orphan_mode(pre_commit_path)

    def adapt_justfile(self, subproject_path: Path) -> None:
        """Adapt justfile for use as a module.

        Currently, justfiles work as modules without modification in most cases.
        This method can be overridden for template-specific adaptations.

        Args:
            subproject_path: Path to the subproject directory.
        """
        justfile_path = subproject_path / "justfile"
        if not justfile_path.exists():
            logger.debug("No justfile found at %s", justfile_path)
            return

        # Read the justfile
        content = self._justfile_processor.read(justfile_path)

        # Apply any necessary modifications
        modified_content = self._modify_justfile_for_module(content)

        if modified_content != content:
            logger.info("Adapted justfile at %s for module use", justfile_path)
            self._justfile_processor.write(justfile_path, modified_content)

    def _modify_justfile_for_module(self, content: str) -> str:
        """Modify justfile content for use as a module.

        Override this method in subclasses to apply template-specific
        modifications to justfiles.

        Args:
            content: Original justfile content.

        Returns:
            Modified justfile content.
        """
        # Default implementation: no modifications needed
        return content


class PythonTemplateAdapter(TemplateAdapter):
    """Adapter for Python-based templates.

    Handles adaptations for:
    - simple-python-1
    - mcp-server-python
    """

    def adapt(
        self,
        subproject_path: Path,
        config: SubprojectConfig,
        monorepo_path: Path,
        dependency_paths: dict[str, Path] | None = None,
    ) -> None:
        """Adapt a Python subproject for monorepo context.

        Args:
            subproject_path: Path to the generated subproject directory.
            config: Configuration for the subproject.
            monorepo_path: Path to the monorepo root.
            dependency_paths: Mapping of dependency names to their paths
                relative to monorepo root.
        """
        logger.info("Adapting Python subproject at %s", subproject_path)

        # Add orphan mode to pre-commit config
        self.adapt_pre_commit_config(subproject_path)

        # Adapt justfile for module use
        self.adapt_justfile(subproject_path)

        # Add path dependencies for subproject dependencies
        self._add_path_dependencies(subproject_path, config, monorepo_path, dependency_paths)

        # Create .project-config file with Python path and Spack settings
        self._create_project_config(subproject_path, config)

    def _create_project_config(
        self,
        subproject_path: Path,
        config: SubprojectConfig,
    ) -> None:
        """Create .project-config file for Python subproject.

        This file contains machine-specific settings like the Python path
        and whether to use Spack, matching the behavior of apply-the-template.

        Args:
            subproject_path: Path to the subproject directory.
            config: Configuration for the subproject.
        """
        # Extract Python path and use_spack from template_context
        # These are stored with special __ prefix by VersionSelectionPrompter
        python_path = config.template_context.get("__python_path__", "")
        use_spack = config.template_context.get("__python_use_spack__", "false")

        # Only create .project-config if we have version selection info
        if "__python_path__" not in config.template_context:
            logger.debug(
                "No Python version selection info in template_context, "
                "skipping .project-config creation"
            )
            return

        project_config_path = subproject_path / ".project-config"
        logger.info("Creating .project-config at %s", project_config_path)

        content = [
            "# Machine-specific project configuration",
            "# Generated by monorepo-builder - add to .gitignore",
            "# Edit manually or re-run monorepo-builder to change",
            f'PYTHON_PATH="{python_path}"',
            f'USE_SPACK="{use_spack}"',
        ]

        project_config_path.write_text("\n".join(content) + "\n")

    def _add_path_dependencies(
        self,
        subproject_path: Path,
        config: SubprojectConfig,
        monorepo_path: Path,
        dependency_paths: dict[str, Path] | None = None,
    ) -> None:
        """Add path-based dependencies to pyproject.toml.

        Args:
            subproject_path: Path to the subproject directory.
            config: Configuration for the subproject.
            monorepo_path: Path to the monorepo root.
            dependency_paths: Mapping of dependency names to their paths
                relative to monorepo root.
        """
        if not config.dependencies:
            return

        pyproject_path = subproject_path / "pyproject.toml"
        if not pyproject_path.exists():
            logger.warning("No pyproject.toml found at %s", pyproject_path)
            return

        dependency_paths = dependency_paths or {}

        for dep_name in config.dependencies:
            # Look up the dependency path from the mapping, or fall back to dep_name
            dep_rel_path = dependency_paths.get(dep_name, Path(dep_name))
            dep_abs_path = monorepo_path / dep_rel_path

            if dep_abs_path.exists():
                # Calculate relative path from this subproject to the dependency
                try:
                    # Use os.path.relpath for proper relative path calculation
                    rel_path = Path("..") / dep_rel_path
                    logger.info(
                        "Adding path dependency %s -> %s (path: %s)",
                        config.name,
                        dep_name,
                        rel_path,
                    )
                    # Convert dep_name to package name (replace hyphens with underscores)
                    package_name = dep_name.replace("-", "_")
                    self._toml_processor.add_path_dependency(
                        pyproject_path,
                        package_name,
                        str(rel_path),
                    )
                except Exception as e:
                    logger.warning(
                        "Failed to add path dependency %s: %s",
                        dep_name,
                        e,
                    )
            else:
                logger.warning(
                    "Dependency '%s' not found at expected path %s",
                    dep_name,
                    dep_abs_path,
                )


class CppTemplateAdapter(TemplateAdapter):
    """Adapter for C++-based templates.

    Handles adaptations for:
    - simple-cpp23
    """

    def adapt(
        self,
        subproject_path: Path,
        config: SubprojectConfig,
        monorepo_path: Path,
        dependency_paths: dict[str, Path] | None = None,
    ) -> None:
        """Adapt a C++ subproject for monorepo context.

        Args:
            subproject_path: Path to the generated subproject directory.
            config: Configuration for the subproject.
            monorepo_path: Path to the monorepo root.
            dependency_paths: Mapping of dependency names to their paths
                relative to monorepo root (unused for C++ templates).
        """
        logger.info("Adapting C++ subproject at %s", subproject_path)

        # Add orphan mode to pre-commit config
        self.adapt_pre_commit_config(subproject_path)

        # Adapt justfile for module use
        self.adapt_justfile(subproject_path)


class MixedTemplateAdapter(TemplateAdapter):
    """Adapter for mixed Python/C++ templates.

    Handles adaptations for:
    - nanobind-cpp23-poetry
    """

    def adapt(
        self,
        subproject_path: Path,
        config: SubprojectConfig,
        monorepo_path: Path,
        dependency_paths: dict[str, Path] | None = None,
    ) -> None:
        """Adapt a mixed Python/C++ subproject for monorepo context.

        Args:
            subproject_path: Path to the generated subproject directory.
            config: Configuration for the subproject.
            monorepo_path: Path to the monorepo root.
            dependency_paths: Mapping of dependency names to their paths
                relative to monorepo root (unused for mixed templates).
        """
        logger.info("Adapting mixed Python/C++ subproject at %s", subproject_path)

        # Add orphan mode to pre-commit config
        self.adapt_pre_commit_config(subproject_path)

        # Adapt justfile for module use
        self.adapt_justfile(subproject_path)


class ShellTemplateAdapter(TemplateAdapter):
    """Adapter for shell/bash templates.

    Handles adaptations for:
    - bash
    """

    def adapt(
        self,
        subproject_path: Path,
        config: SubprojectConfig,
        monorepo_path: Path,
        dependency_paths: dict[str, Path] | None = None,
    ) -> None:
        """Adapt a shell subproject for monorepo context.

        Args:
            subproject_path: Path to the generated subproject directory.
            config: Configuration for the subproject.
            monorepo_path: Path to the monorepo root.
            dependency_paths: Mapping of dependency names to their paths
                relative to monorepo root (unused for shell templates).
        """
        logger.info("Adapting shell subproject at %s", subproject_path)

        # Add orphan mode to pre-commit config
        self.adapt_pre_commit_config(subproject_path)

        # Adapt justfile for module use
        self.adapt_justfile(subproject_path)


class DocumentationTemplateAdapter(TemplateAdapter):
    """Adapter for documentation templates.

    Handles adaptations for:
    - asciidoc-framework
    """

    def adapt(
        self,
        subproject_path: Path,
        config: SubprojectConfig,
        monorepo_path: Path,
        dependency_paths: dict[str, Path] | None = None,
    ) -> None:
        """Adapt a documentation subproject for monorepo context.

        Args:
            subproject_path: Path to the generated subproject directory.
            config: Configuration for the subproject.
            monorepo_path: Path to the monorepo root.
            dependency_paths: Mapping of dependency names to their paths
                relative to monorepo root (unused for documentation templates).
        """
        logger.info("Adapting documentation subproject at %s", subproject_path)

        # Add orphan mode to pre-commit config
        self.adapt_pre_commit_config(subproject_path)

        # Adapt justfile for module use
        self.adapt_justfile(subproject_path)


class PresentationTemplateAdapter(TemplateAdapter):
    """Adapter for presentation templates.

    Handles adaptations for:
    - slidev-presentation
    """

    def adapt(
        self,
        subproject_path: Path,
        config: SubprojectConfig,
        monorepo_path: Path,
        dependency_paths: dict[str, Path] | None = None,
    ) -> None:
        """Adapt a presentation subproject for monorepo context.

        Args:
            subproject_path: Path to the generated subproject directory.
            config: Configuration for the subproject.
            monorepo_path: Path to the monorepo root.
            dependency_paths: Mapping of dependency names to their paths
                relative to monorepo root (unused for presentation templates).
        """
        logger.info("Adapting presentation subproject at %s", subproject_path)

        # Add orphan mode to pre-commit config
        self.adapt_pre_commit_config(subproject_path)

        # Adapt justfile for module use
        self.adapt_justfile(subproject_path)

        # Create .project-config file with Node.js path and Spack settings
        self._create_project_config(subproject_path, config)

    def _create_project_config(
        self,
        subproject_path: Path,
        config: SubprojectConfig,
    ) -> None:
        """Create .project-config file for presentation subproject.

        This file contains machine-specific settings like the Node.js path
        and whether to use Spack, matching the behavior of apply-the-template.

        Args:
            subproject_path: Path to the subproject directory.
            config: Configuration for the subproject.
        """
        # Extract Node.js path and use_spack from template_context
        # These are stored with special __ prefix by VersionSelectionPrompter
        node_path = config.template_context.get("__node_path__", "")
        use_spack = config.template_context.get("__node_use_spack__", "false")

        # Only create .project-config if we have version selection info
        if "__node_path__" not in config.template_context:
            logger.debug(
                "No Node.js version selection info in template_context, "
                "skipping .project-config creation"
            )
            return

        project_config_path = subproject_path / ".project-config"
        logger.info("Creating .project-config at %s", project_config_path)

        content = [
            "# Machine-specific project configuration",
            "# Generated by monorepo-builder - add to .gitignore",
            "# Edit manually or re-run monorepo-builder to change",
            f'NODE_PATH="{node_path}"',
            f'USE_SPACK="{use_spack}"',
        ]

        project_config_path.write_text("\n".join(content) + "\n")


class MobileTemplateAdapter(TemplateAdapter):
    """Adapter for mobile/Flutter templates.

    Handles adaptations for:
    - flutter-cpp-ffi
    """

    def adapt(
        self,
        subproject_path: Path,
        config: SubprojectConfig,
        monorepo_path: Path,
        dependency_paths: dict[str, Path] | None = None,
    ) -> None:
        """Adapt a mobile subproject for monorepo context.

        Args:
            subproject_path: Path to the generated subproject directory.
            config: Configuration for the subproject.
            monorepo_path: Path to the monorepo root.
            dependency_paths: Mapping of dependency names to their paths
                relative to monorepo root (unused for mobile templates).
        """
        logger.info("Adapting mobile subproject at %s", subproject_path)

        # Add orphan mode to pre-commit config
        self.adapt_pre_commit_config(subproject_path)

        # Adapt justfile for module use
        self.adapt_justfile(subproject_path)


# Mapping from template category to adapter class
_CATEGORY_ADAPTERS: dict[TemplateCategory, type[TemplateAdapter]] = {
    TemplateCategory.PYTHON: PythonTemplateAdapter,
    TemplateCategory.CPP: CppTemplateAdapter,
    TemplateCategory.MIXED: MixedTemplateAdapter,
    TemplateCategory.SHELL: ShellTemplateAdapter,
    TemplateCategory.DOCUMENTATION: DocumentationTemplateAdapter,
    TemplateCategory.PRESENTATION: PresentationTemplateAdapter,
    TemplateCategory.MOBILE: MobileTemplateAdapter,
}

# Mapping from specific template names to adapter classes (for overrides)
_TEMPLATE_ADAPTERS: dict[str, type[TemplateAdapter]] = {
    "simple-python-1": PythonTemplateAdapter,
    "mcp-server-python": PythonTemplateAdapter,
    "simple-cpp23": CppTemplateAdapter,
    "nanobind-cpp23-poetry": MixedTemplateAdapter,
    "bash": ShellTemplateAdapter,
    "asciidoc-framework": DocumentationTemplateAdapter,
    "slidev-presentation": PresentationTemplateAdapter,
    "flutter-cpp-ffi": MobileTemplateAdapter,
}


def get_adapter_for_template(template_name: str) -> TemplateAdapter:
    """Get the appropriate adapter for a template.

    Args:
        template_name: Name of the template.

    Returns:
        An instance of the appropriate TemplateAdapter subclass.
    """
    if template_name in _TEMPLATE_ADAPTERS:
        adapter_class = _TEMPLATE_ADAPTERS[template_name]
    else:
        # Default to Python adapter as fallback
        logger.warning(
            "No specific adapter for template '%s', using Python adapter",
            template_name,
        )
        adapter_class = PythonTemplateAdapter

    return adapter_class()


def get_adapter_for_category(category: TemplateCategory) -> TemplateAdapter:
    """Get the appropriate adapter for a template category.

    Args:
        category: The template category.

    Returns:
        An instance of the appropriate TemplateAdapter subclass.
    """
    adapter_class = _CATEGORY_ADAPTERS.get(category, PythonTemplateAdapter)
    return adapter_class()


class AdapterRegistry:
    """Registry for template adapters.

    Provides a centralized way to get adapters for templates and
    adapt generated subprojects.
    """

    def __init__(self) -> None:
        """Initialize the adapter registry."""
        self._adapters: dict[str, TemplateAdapter] = {}

    def get_adapter(self, template_name: str) -> TemplateAdapter:
        """Get an adapter for a template, caching instances.

        Args:
            template_name: Name of the template.

        Returns:
            An instance of the appropriate TemplateAdapter.
        """
        if template_name not in self._adapters:
            self._adapters[template_name] = get_adapter_for_template(template_name)
        return self._adapters[template_name]

    def adapt_subproject(
        self,
        subproject_path: Path,
        config: SubprojectConfig,
        monorepo_path: Path,
        dependency_paths: dict[str, Path] | None = None,
    ) -> None:
        """Adapt a generated subproject for monorepo context.

        Args:
            subproject_path: Path to the generated subproject directory.
            config: Configuration for the subproject.
            monorepo_path: Path to the monorepo root.
            dependency_paths: Mapping of dependency names to their paths
                relative to monorepo root.
        """
        adapter = self.get_adapter(config.template)
        adapter.adapt(subproject_path, config, monorepo_path, dependency_paths)
