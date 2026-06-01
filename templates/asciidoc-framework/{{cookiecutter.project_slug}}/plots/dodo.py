"""doit task definitions for multi-environment plot generation.

This module provides incremental build support for Python-generated plots.
It discovers all environment subdirectories (default/, py311/, etc.) and
generates tasks for each plot module found.

Architecture:
- Each subdirectory under plots/ is a Pixi environment
- Each environment has src/ (plot modules) and tests/ (pytest tests)
- Plots are output to docs/images/plots/{env_name}/{plot_name}.svg
- AsciiDoc references: image::plots/{env_name}/{plot_name}.svg[]

Usage:
    pixi run doit              # Generate changed plots only
    pixi run doit plots        # Generate all plots
    pixi run doit test         # Run all tests
    pixi run doit list_plots   # List all discovered plots
    pixi run doit -e py311 plots  # Generate plots for py311 environment only
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Generator

# =============================================================================
# Configuration
# =============================================================================

# Root directory (where this dodo.py lives)
PLOTS_ROOT = Path(__file__).parent.resolve()

# Project root (parent of plots/)
PROJECT_ROOT = PLOTS_ROOT.parent

# Output directory for generated plots
OUTPUT_BASE = PROJECT_ROOT / "docs" / "images" / "plots"


# =============================================================================
# Environment Discovery
# =============================================================================


def discover_environments() -> list[str]:
    """Discover all environment subdirectories.

    An environment is a directory that contains a src/ subdirectory.
    Returns a list of environment names (directory names).
    """
    environments = []
    for path in PLOTS_ROOT.iterdir():
        if path.is_dir() and (path / "src").is_dir():
            environments.append(path.name)
    return sorted(environments)


def get_environment_src_dir(env_name: str) -> Path:
    """Get the src/ directory for an environment."""
    return PLOTS_ROOT / env_name / "src"


def get_environment_tests_dir(env_name: str) -> Path:
    """Get the tests/ directory for an environment."""
    return PLOTS_ROOT / env_name / "tests"


def get_environment_output_dir(env_name: str) -> Path:
    """Get the output directory for an environment's plots."""
    return OUTPUT_BASE / env_name


# =============================================================================
# Plot Discovery
# =============================================================================


def discover_plot_modules(env_name: str) -> Generator[Path, None, None]:
    """Discover all plot modules in an environment.

    A plot module is a .py file in the environment's src/ directory
    that contains a generate_and_save() function.
    """
    src_dir = get_environment_src_dir(env_name)
    if not src_dir.exists():
        return

    for py_file in src_dir.glob("*.py"):
        if py_file.name.startswith("_"):
            continue
        # Check if it has generate_and_save function
        module = load_plot_module(py_file)
        if module and hasattr(module, "generate_and_save"):
            yield py_file


def load_plot_module(module_path: Path) -> object | None:
    """Dynamically load a plot module.

    The module's containing ``src/`` directory is prepended to ``sys.path`` so
    that sibling helpers (e.g. ``_save_svg``) can be imported by plain
    absolute imports. Without this, modules loaded via
    ``spec_from_file_location`` have no package context and ``from _foo
    import bar`` fails with ImportError.
    """
    src_dir = str(module_path.parent)
    added = False
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)
        added = True
    spec = importlib.util.spec_from_file_location(
        module_path.stem,
        module_path,
    )
    if spec is None or spec.loader is None:
        if added:
            sys.path.remove(src_dir)
        return None
    try:
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_path.stem] = module
        spec.loader.exec_module(module)
        return module
    except Exception as e:
        print(f"Warning: Failed to load {module_path}: {e}")
        return None


def get_plot_output_path(env_name: str, module_path: Path) -> Path:
    """Get the output path for a plot.

    Convention: plots/{env_name}/src/{name}.py -> docs/images/plots/{env_name}/{name}.svg

    If the module defines get_output_path(), use that instead.
    """
    module = load_plot_module(module_path)
    if module and hasattr(module, "get_output_path"):
        # Module defines custom output path
        custom_path = module.get_output_path()
        if isinstance(custom_path, Path):
            return custom_path
        return Path(custom_path)

    # Default convention
    output_dir = get_environment_output_dir(env_name)
    return output_dir / f"{module_path.stem}.svg"


def get_plot_dependencies(module_path: Path) -> list[str]:
    """Get file dependencies for a plot module.

    Returns a list of file paths that the plot depends on.
    Always includes the module itself.
    """
    deps = [str(module_path)]

    # Check for DEPENDENCIES constant in module
    module = load_plot_module(module_path)
    if module and hasattr(module, "DEPENDENCIES"):
        module_deps = module.DEPENDENCIES
        if isinstance(module_deps, (list, tuple)):
            deps.extend(str(d) for d in module_deps)

    return deps


# =============================================================================
# Task Helpers
# =============================================================================


def make_plot_action(env_name: str, module_path: Path) -> callable:
    """Create an action function for generating a plot."""

    def action() -> bool:
        """Generate the plot and return True for doit compatibility."""
        module = load_plot_module(module_path)
        if module is None:
            print(f"Error: Could not load module {module_path}")
            return False

        if not hasattr(module, "generate_and_save"):
            print(f"Error: Module {module_path} has no generate_and_save function")
            return False

        try:
            # Ensure output directory exists
            output_path = get_plot_output_path(env_name, module_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # Generate the plot
            result = module.generate_and_save()

            # Handle different return types
            if isinstance(result, Path):
                return True
            if isinstance(result, bool):
                return result
            return True
        except Exception as e:
            print(f"Error generating plot {module_path.stem}: {e}")
            return False

    return action


# =============================================================================
# doit Tasks
# =============================================================================


def task_output_dirs() -> dict:
    """Create output directories for all environments."""
    environments = discover_environments()
    output_dirs = [get_environment_output_dir(env) for env in environments]

    def create_dirs() -> None:
        for output_dir in output_dirs:
            output_dir.mkdir(parents=True, exist_ok=True)

    return {
        "actions": [create_dirs],
        "targets": [str(d) for d in output_dirs],
        "uptodate": [all(d.exists() for d in output_dirs)],
        "verbosity": 2,
    }


def task_plots() -> Generator[dict, None, None]:
    """Generate all plots across all environments.

    This task discovers all environment subdirectories and generates
    a sub-task for each plot module found.
    """
    environments = discover_environments()

    for env_name in environments:
        for module_path in discover_plot_modules(env_name):
            output_path = get_plot_output_path(env_name, module_path)
            dependencies = get_plot_dependencies(module_path)

            task_name = f"{env_name}:{module_path.stem}"

            yield {
                "name": task_name,
                "actions": [make_plot_action(env_name, module_path)],
                "file_dep": dependencies,
                "targets": [str(output_path)],
                "task_dep": ["output_dirs"],
                "verbosity": 2,
                "doc": f"Generate {env_name}/{module_path.stem} plot",
            }


def task_test() -> Generator[dict, None, None]:
    """Run pytest for all environments."""
    environments = discover_environments()

    for env_name in environments:
        tests_dir = get_environment_tests_dir(env_name)
        if not tests_dir.exists():
            continue

        # Check if there are any test files
        test_files = list(tests_dir.glob("test_*.py"))
        if not test_files:
            continue

        def run_tests(env: str = env_name, tests: Path = tests_dir) -> bool:
            """Run pytest for an environment."""
            try:
                result = subprocess.run(
                    ["pytest", str(tests), "-v", "--tb=short"],
                    cwd=str(PLOTS_ROOT),
                    capture_output=False,
                    check=False,
                )
                return result.returncode == 0
            except Exception as e:
                print(f"Error running tests for {env}: {e}")
                return False

        yield {
            "name": env_name,
            "actions": [run_tests],
            "file_dep": [str(f) for f in test_files],
            "verbosity": 2,
            "doc": f"Run tests for {env_name} environment",
        }


def task_typecheck() -> Generator[dict, None, None]:
    """Run mypy for all environments."""
    environments = discover_environments()

    for env_name in environments:
        src_dir = get_environment_src_dir(env_name)
        if not src_dir.exists():
            continue

        def run_mypy(env: str = env_name, src: Path = src_dir) -> bool:
            """Run mypy for an environment.

            Run from the environment directory (e.g. ``plots/default``) so that
            ``[tool.mypy]`` in that environment's ``pyproject.toml`` — including
            ``mypy_path = "src"`` — is picked up and resolved correctly.
            """
            env_dir = src.parent
            try:
                result = subprocess.run(
                    ["mypy", "src"],
                    cwd=str(env_dir),
                    capture_output=False,
                    check=False,
                )
                return result.returncode == 0
            except Exception as e:
                print(f"Error running mypy for {env}: {e}")
                return False

        yield {
            "name": env_name,
            "actions": [run_mypy],
            "verbosity": 2,
            "doc": f"Type check {env_name} environment",
        }


def task_validate_plots() -> dict:
    """Validate all plots: generate, test, and typecheck."""

    def validate() -> bool:
        """Run full validation."""
        environments = discover_environments()
        if not environments:
            print("No environments found. Create plots/default/src/ to get started.")
            return True

        # Check that all expected outputs exist
        all_valid = True
        for env_name in environments:
            output_dir = get_environment_output_dir(env_name)
            for module_path in discover_plot_modules(env_name):
                output_path = get_plot_output_path(env_name, module_path)
                if not output_path.exists():
                    print(f"Missing: {output_path}")
                    all_valid = False
                elif output_path.stat().st_size == 0:
                    print(f"Empty: {output_path}")
                    all_valid = False

        return all_valid

    return {
        "actions": [validate],
        "task_dep": ["plots", "test", "typecheck"],
        "verbosity": 2,
        "doc": "Validate all plots (generate + test + typecheck)",
    }


def task_list_plots() -> dict:
    """List all discovered plots."""

    def list_plots() -> None:
        """Print all discovered plots."""
        environments = discover_environments()

        if not environments:
            print("No environments found.")
            print("Create plots/default/src/ to get started.")
            return

        print("Discovered plots:")
        print("=" * 60)

        for env_name in environments:
            print(f"\n[{env_name}]")
            output_dir = get_environment_output_dir(env_name)

            for module_path in discover_plot_modules(env_name):
                output_path = get_plot_output_path(env_name, module_path)
                rel_output = output_path.relative_to(PROJECT_ROOT)
                status = "✓" if output_path.exists() else "○"
                print(f"  {status} {module_path.stem}")
                print(f"      → {rel_output}")
                print(f"      AsciiDoc: image::plots/{env_name}/{module_path.stem}.svg[]")

    return {
        "actions": [list_plots],
        "verbosity": 2,
        "doc": "List all discovered plots with their output paths",
    }


def task_clean_plots() -> dict:
    """Clean all generated plot files."""

    def clean() -> None:
        """Remove all generated plots."""
        import shutil

        if OUTPUT_BASE.exists():
            shutil.rmtree(OUTPUT_BASE)
            print(f"Removed: {OUTPUT_BASE}")

    return {
        "actions": [clean],
        "verbosity": 2,
        "doc": "Remove all generated plot files",
    }
