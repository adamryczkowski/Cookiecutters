"""Root file generator for monorepos.

This module provides the main orchestrator for generating all
root-level files in a monorepo.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from ruamel.yaml.comments import CommentedMap, CommentedSeq

from monorepo_builder.config.gitignore_processor import GitignoreProcessor
from monorepo_builder.config.justfile_processor import JustfileProcessor
from monorepo_builder.config.yaml_processor import YAMLProcessor
from monorepo_builder.core.exceptions import InvalidConfigurationError
from monorepo_builder.metadata.writer import MetadataWriter
from monorepo_builder.output.readme import ReadmeGenerator
from monorepo_builder.output.shared_recipes import SharedRecipesGenerator

if TYPE_CHECKING:
    from monorepo_builder.core.models import MonorepoConfig


@dataclass
class GeneratedFiles:
    """Container for paths to all generated files.

    Attributes:
        justfile: Path to the root justfile.
        pre_commit_config: Path to .pre-commit-config.yaml.
        gitignore: Path to .gitignore.
        editorconfig: Path to .editorconfig.
        monorepo_yaml: Path to .monorepo.yaml.
        common_just: Path to scripts/common.just.
        readme: Path to README.md.
        docs_dir: Path to docs/ directory (if created).
        github_dir: Path to .github/ directory (if created).
    """

    justfile: Path
    pre_commit_config: Path
    gitignore: Path
    editorconfig: Path
    monorepo_yaml: Path
    common_just: Path
    readme: Path
    docs_dir: Path | None = None
    github_dir: Path | None = None


class RootFileGenerator:
    """Generates all root-level monorepo files.

    This class orchestrates the generation of all root-level files
    needed for a monorepo, including:
    - Root justfile with module declarations
    - Root .pre-commit-config.yaml with common hooks
    - Root .gitignore with common patterns
    - .editorconfig for consistent editor settings
    - .monorepo.yaml metadata file
    - scripts/common.just with shared recipes
    - README.md with documentation

    Attributes:
        justfile_processor: Processor for justfile operations.
        yaml_processor: Processor for YAML file operations.
        gitignore_processor: Processor for .gitignore operations.
        metadata_writer: Writer for .monorepo.yaml.
        shared_recipes_generator: Generator for scripts/common.just.
        readme_generator: Generator for README.md.
    """

    def __init__(
        self,
        justfile_processor: JustfileProcessor | None = None,
        yaml_processor: YAMLProcessor | None = None,
        gitignore_processor: GitignoreProcessor | None = None,
        metadata_writer: MetadataWriter | None = None,
        shared_recipes_generator: SharedRecipesGenerator | None = None,
        readme_generator: ReadmeGenerator | None = None,
    ) -> None:
        """Initialize the root file generator.

        Args:
            justfile_processor: Optional justfile processor instance.
            yaml_processor: Optional YAML processor instance.
            gitignore_processor: Optional gitignore processor instance.
            metadata_writer: Optional metadata writer instance.
            shared_recipes_generator: Optional shared recipes generator instance.
            readme_generator: Optional README generator instance.
        """
        self._justfile_processor = justfile_processor or JustfileProcessor()
        self._yaml_processor = yaml_processor or YAMLProcessor()
        self._gitignore_processor = gitignore_processor or GitignoreProcessor()
        self._metadata_writer = metadata_writer or MetadataWriter()
        self._shared_recipes_generator = shared_recipes_generator or SharedRecipesGenerator()
        self._readme_generator = readme_generator or ReadmeGenerator()

    def generate_all(self, config: MonorepoConfig, output_dir: Path) -> GeneratedFiles:
        """Generate all root-level files for a monorepo.

        Args:
            config: The monorepo configuration.
            output_dir: The directory where files will be generated.

        Returns:
            GeneratedFiles containing paths to all generated files.

        Raises:
            InvalidConfigurationError: If any file cannot be generated.
        """
        # Ensure output directory exists
        output_dir.mkdir(parents=True, exist_ok=True)

        # Generate all files
        justfile_path = self._generate_justfile(config, output_dir)
        pre_commit_path = self._generate_pre_commit_config(config, output_dir)
        gitignore_path = self._generate_gitignore(config, output_dir)
        editorconfig_path = self._generate_editorconfig(config, output_dir)
        monorepo_yaml_path = self._metadata_writer.write_from_config(config)
        common_just_path = self._shared_recipes_generator.generate_to_file(config, output_dir)
        readme_path = self._readme_generator.generate_to_file(config, output_dir)

        # Generate optional directories
        docs_dir = self._generate_docs_dir(config, output_dir)
        github_dir = self._generate_github_dir(config, output_dir)

        return GeneratedFiles(
            justfile=justfile_path,
            pre_commit_config=pre_commit_path,
            gitignore=gitignore_path,
            editorconfig=editorconfig_path,
            monorepo_yaml=monorepo_yaml_path,
            common_just=common_just_path,
            readme=readme_path,
            docs_dir=docs_dir,
            github_dir=github_dir,
        )

    def _generate_justfile(self, config: MonorepoConfig, output_dir: Path) -> Path:
        """Generate the root justfile.

        Args:
            config: The monorepo configuration.
            output_dir: The output directory.

        Returns:
            Path to the generated justfile.
        """
        content = self._justfile_processor.generate_root_justfile(config)
        justfile_path = output_dir / "justfile"

        try:
            justfile_path.write_text(content, encoding="utf-8")
        except Exception as e:
            raise InvalidConfigurationError(
                f"Failed to write justfile: {e}",
                field="path",
                value=str(justfile_path),
            ) from e

        return justfile_path

    def _generate_pre_commit_config(self, config: MonorepoConfig, output_dir: Path) -> Path:
        """Generate the root .pre-commit-config.yaml.

        Args:
            config: The monorepo configuration.
            output_dir: The output directory.

        Returns:
            Path to the generated pre-commit config.
        """
        content = self._generate_pre_commit_content(config)
        config_path = output_dir / ".pre-commit-config.yaml"

        self._yaml_processor.write(config_path, content)
        return config_path

    def _generate_pre_commit_content(self, config: MonorepoConfig) -> CommentedMap:
        """Generate the content for .pre-commit-config.yaml.

        Args:
            config: The monorepo configuration.

        Returns:
            CommentedMap with the pre-commit configuration.
        """
        data = CommentedMap()
        data.yaml_set_start_comment(
            f"Pre-commit configuration for {config.name} monorepo\n"
            "See https://pre-commit.com for more information"
        )

        repos = CommentedSeq()

        # Add common hooks
        repos.append(self._create_pre_commit_hooks_repo())
        repos.append(self._create_ruff_repo())
        repos.append(self._create_prettier_repo())
        repos.append(self._create_shfmt_repo())
        repos.append(self._create_taplo_repo())

        data["repos"] = repos
        return data

    def _create_pre_commit_hooks_repo(self) -> CommentedMap:
        """Create the pre-commit-hooks repository entry."""
        repo = CommentedMap()
        repo["repo"] = "https://github.com/pre-commit/pre-commit-hooks"
        repo["rev"] = "v5.0.0"

        hooks = CommentedSeq()
        for hook_id in [
            "trailing-whitespace",
            "end-of-file-fixer",
            "check-yaml",
            "check-toml",
            "check-json",
            "check-added-large-files",
            "check-merge-conflict",
            "detect-private-key",
        ]:
            hook = CommentedMap()
            hook["id"] = hook_id
            hooks.append(hook)

        repo["hooks"] = hooks
        return repo

    def _create_ruff_repo(self) -> CommentedMap:
        """Create the ruff repository entry."""
        repo = CommentedMap()
        repo["repo"] = "https://github.com/astral-sh/ruff-pre-commit"
        repo["rev"] = "v0.8.6"

        hooks = CommentedSeq()

        # Ruff linter
        ruff_hook = CommentedMap()
        ruff_hook["id"] = "ruff"
        ruff_hook["args"] = ["--fix"]
        hooks.append(ruff_hook)

        # Ruff formatter
        ruff_format_hook = CommentedMap()
        ruff_format_hook["id"] = "ruff-format"
        hooks.append(ruff_format_hook)

        repo["hooks"] = hooks
        return repo

    def _create_prettier_repo(self) -> CommentedMap:
        """Create the prettier repository entry."""
        repo = CommentedMap()
        repo["repo"] = "https://github.com/pre-commit/mirrors-prettier"
        repo["rev"] = "v4.0.0-alpha.8"

        hooks = CommentedSeq()
        hook = CommentedMap()
        hook["id"] = "prettier"
        hook["types_or"] = ["markdown", "yaml", "json"]
        hooks.append(hook)

        repo["hooks"] = hooks
        return repo

    def _create_shfmt_repo(self) -> CommentedMap:
        """Create the shfmt repository entry."""
        repo = CommentedMap()
        repo["repo"] = "https://github.com/scop/pre-commit-shfmt"
        repo["rev"] = "v3.10.0-1"

        hooks = CommentedSeq()
        hook = CommentedMap()
        hook["id"] = "shfmt"
        hook["args"] = ["-i", "2", "-ci", "-bn"]
        hooks.append(hook)

        repo["hooks"] = hooks
        return repo

    def _create_taplo_repo(self) -> CommentedMap:
        """Create the taplo repository entry."""
        repo = CommentedMap()
        repo["repo"] = "https://github.com/ComPWA/mirrors-taplo"
        repo["rev"] = "v0.9.3"

        hooks = CommentedSeq()
        hook = CommentedMap()
        hook["id"] = "taplo-format"
        hooks.append(hook)

        repo["hooks"] = hooks
        return repo

    def _generate_gitignore(self, config: MonorepoConfig, output_dir: Path) -> Path:
        """Generate the root .gitignore.

        Args:
            config: The monorepo configuration.
            output_dir: The output directory.

        Returns:
            Path to the generated .gitignore.
        """
        subproject_paths = [str(sp.path) for sp in config.subprojects]
        content = self._gitignore_processor.generate_root_gitignore(subproject_paths)
        gitignore_path = output_dir / ".gitignore"

        try:
            gitignore_path.write_text(content, encoding="utf-8")
        except Exception as e:
            raise InvalidConfigurationError(
                f"Failed to write .gitignore: {e}",
                field="path",
                value=str(gitignore_path),
            ) from e

        return gitignore_path

    def _generate_editorconfig(self, config: MonorepoConfig, output_dir: Path) -> Path:
        """Generate the .editorconfig file.

        Args:
            config: The monorepo configuration.
            output_dir: The output directory.

        Returns:
            Path to the generated .editorconfig.
        """
        content = self._generate_editorconfig_content(config)
        editorconfig_path = output_dir / ".editorconfig"

        try:
            editorconfig_path.write_text(content, encoding="utf-8")
        except Exception as e:
            raise InvalidConfigurationError(
                f"Failed to write .editorconfig: {e}",
                field="path",
                value=str(editorconfig_path),
            ) from e

        return editorconfig_path

    def _generate_editorconfig_content(self, config: MonorepoConfig) -> str:
        """Generate the content for .editorconfig.

        Args:
            config: The monorepo configuration.

        Returns:
            The .editorconfig content as a string.
        """
        return f"""\
# EditorConfig for {config.name}
# https://editorconfig.org

root = true

[*]
charset = utf-8
end_of_line = lf
insert_final_newline = true
trim_trailing_whitespace = true
indent_style = space
indent_size = 4

[*.{{py,pyi}}]
indent_size = 4

[*.{{js,ts,jsx,tsx,json,yaml,yml,toml,md,css,scss,html}}]
indent_size = 2

[*.{{sh,bash}}]
indent_size = 2

[Makefile]
indent_style = tab

[justfile]
indent_size = 4

[*.just]
indent_size = 4
"""

    def update_justfile_modules(self, config: MonorepoConfig, justfile_path: Path) -> None:
        """Update the module declarations in an existing justfile.

        This method adds or removes module declarations to match
        the current subproject configuration.

        Args:
            config: The monorepo configuration.
            justfile_path: Path to the justfile to update.

        Raises:
            InvalidConfigurationError: If the justfile cannot be updated.
        """
        content = self._justfile_processor.read(justfile_path)
        existing_modules = set(self._justfile_processor.get_modules(content))
        desired_modules = {sp.name for sp in config.subprojects}

        # Add missing modules
        for module in desired_modules - existing_modules:
            content = self._justfile_processor.add_module_to_content(content, module)

        # Remove extra modules
        for module in existing_modules - desired_modules:
            content = self._justfile_processor.remove_module_from_content(content, module)

        self._justfile_processor.write(justfile_path, content)

    def add_subproject_to_root(
        self, config: MonorepoConfig, subproject_name: str, output_dir: Path
    ) -> None:
        """Add a new subproject to existing root files.

        This method updates the root justfile, .monorepo.yaml, and README
        to include a new subproject.

        Args:
            config: The updated monorepo configuration (including new subproject).
            subproject_name: Name of the new subproject.
            output_dir: The monorepo root directory.

        Raises:
            InvalidConfigurationError: If files cannot be updated.
        """
        # Find the subproject to get its path
        subproject = config.get_subproject(subproject_name)

        # Update justfile
        justfile_path = output_dir / "justfile"
        if justfile_path.exists() and subproject:
            # When the subproject path differs from its name, we must include
            # the path in the module declaration so just can find the justfile.
            subproject_path_str = str(subproject.path)
            if subproject_path_str != subproject_name:
                self._justfile_processor.add_module(
                    justfile_path, subproject_name, subproject_path_str
                )
            else:
                self._justfile_processor.add_module(justfile_path, subproject_name)

        # Update .monorepo.yaml
        self._metadata_writer.write_from_config(config)

        # Regenerate README
        self._readme_generator.generate_to_file(config, output_dir)

    def _generate_docs_dir(self, config: MonorepoConfig, output_dir: Path) -> Path | None:
        """Generate the docs/ directory with standard subdirectories.

        Creates the following structure:
        - docs/architecture/ - Architecture decision records (ADRs)
        - docs/api/ - API documentation
        - docs/guides/ - User and developer guides

        Args:
            config: The monorepo configuration.
            output_dir: The output directory.

        Returns:
            Path to the docs/ directory if created, None otherwise.
        """
        if not config.create_docs_dir:
            return None

        docs_dir = output_dir / "docs"
        subdirs = ["architecture", "api", "guides"]

        try:
            docs_dir.mkdir(parents=True, exist_ok=True)
            for subdir in subdirs:
                (docs_dir / subdir).mkdir(exist_ok=True)
                # Create a .gitkeep file to ensure the directory is tracked
                gitkeep = docs_dir / subdir / ".gitkeep"
                if not gitkeep.exists():
                    gitkeep.touch()

            # Create a README.md in the docs directory
            readme_path = docs_dir / "README.md"
            if not readme_path.exists():
                readme_content = f"""\
# {config.name} Documentation

This directory contains project-wide documentation.

## Structure

- `architecture/` - Architecture Decision Records (ADRs)
- `api/` - API documentation
- `guides/` - User and developer guides
"""
                readme_path.write_text(readme_content, encoding="utf-8")

        except Exception as e:
            raise InvalidConfigurationError(
                f"Failed to create docs directory: {e}",
                field="path",
                value=str(docs_dir),
            ) from e

        return docs_dir

    def _generate_github_dir(self, config: MonorepoConfig, output_dir: Path) -> Path | None:
        """Generate the .github/ directory with workflow templates.

        Creates the following structure:
        - .github/workflows/ - GitHub Actions workflow files
        - .github/ISSUE_TEMPLATE/ - Issue templates
        - .github/PULL_REQUEST_TEMPLATE.md - PR template

        Args:
            config: The monorepo configuration.
            output_dir: The output directory.

        Returns:
            Path to the .github/ directory if created, None otherwise.
        """
        if not config.create_github_dir:
            return None

        github_dir = output_dir / ".github"

        try:
            github_dir.mkdir(parents=True, exist_ok=True)
            (github_dir / "workflows").mkdir(exist_ok=True)
            (github_dir / "ISSUE_TEMPLATE").mkdir(exist_ok=True)

            # Create a basic CI workflow
            ci_workflow_path = github_dir / "workflows" / "ci.yml"
            if not ci_workflow_path.exists():
                ci_workflow_content = self._generate_ci_workflow_content(config)
                ci_workflow_path.write_text(ci_workflow_content, encoding="utf-8")

            # Create a PR template
            pr_template_path = github_dir / "PULL_REQUEST_TEMPLATE.md"
            if not pr_template_path.exists():
                pr_template_content = """\
## Description

<!-- Describe your changes here -->

## Type of Change

- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Checklist

- [ ] I have tested my changes locally
- [ ] I have updated the documentation (if applicable)
- [ ] I have added tests (if applicable)
"""
                pr_template_path.write_text(pr_template_content, encoding="utf-8")

            # Create a bug report issue template
            bug_template_path = github_dir / "ISSUE_TEMPLATE" / "bug_report.md"
            if not bug_template_path.exists():
                bug_template_content = """\
---
name: Bug Report
about: Report a bug to help us improve
title: "[BUG] "
labels: bug
assignees: ''
---

## Description

<!-- A clear description of the bug -->

## Steps to Reproduce

1.
2.
3.

## Expected Behavior

<!-- What you expected to happen -->

## Actual Behavior

<!-- What actually happened -->

## Environment

- OS:
- Python version:
"""
                bug_template_path.write_text(bug_template_content, encoding="utf-8")

        except Exception as e:
            raise InvalidConfigurationError(
                f"Failed to create .github directory: {e}",
                field="path",
                value=str(github_dir),
            ) from e

        return github_dir

    def _generate_ci_workflow_content(self, config: MonorepoConfig) -> str:
        """Generate the content for the CI workflow file.

        Args:
            config: The monorepo configuration.

        Returns:
            The CI workflow content as a string.
        """
        return f"""\
name: CI

on:
  push:
    branches: [main, master]
  pull_request:
    branches: [main, master]

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "{config.environment.python_version}"

      - name: Install just
        uses: extractions/setup-just@v2

      - name: Install prek
        run: pipx install prek

      - name: Run validation
        run: just validate
"""
