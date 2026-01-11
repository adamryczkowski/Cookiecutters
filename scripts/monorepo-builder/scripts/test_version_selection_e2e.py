#!/usr/bin/env python3
"""End-to-end test script for version selection in monorepo creation.

This script creates a monorepo with two Python subprojects using different
Python versions, then verifies that:
1. .project-config files are created with correct PYTHON_PATH
2. `just setup` uses the correct Python versions
3. The venvs use the correct Python versions

Usage:
    poetry run python scripts/test_version_selection_e2e.py /tmp/test-output
"""

import os
import subprocess
import sys
from pathlib import Path

# Add the parent directory to the path so we can import monorepo_builder
sys.path.insert(0, str(Path(__file__).parent.parent))

from monorepo_builder.core.builder import MonorepoBuilder
from monorepo_builder.core.models import (
    EnvironmentConfig,
    MonorepoConfig,
    SubprojectConfig,
)
from monorepo_builder.templates.discovery import TemplateDiscovery


def find_python_versions() -> tuple[str, str]:
    """Find two different Python versions available on the system.

    Returns:
        Tuple of (python_path_1, python_path_2) for two different Python versions.
    """
    candidates = [
        "/usr/bin/python3.14",
        "/usr/bin/python3.13",
        "/usr/bin/python3.12",
        "/usr/bin/python3.11",
        "/usr/bin/python3.10",
    ]

    available = []
    for path in candidates:
        if Path(path).exists():
            available.append(path)
            if len(available) >= 2:
                break

    if len(available) < 2:
        print("Error: Need at least 2 different Python versions installed")
        print(f"Found: {available}")
        sys.exit(1)

    return available[0], available[1]


def get_python_version(python_path: str) -> str:
    """Get the version string for a Python interpreter."""
    result = subprocess.run(
        [python_path, "--version"],
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def create_test_monorepo(output_dir: Path) -> Path:
    """Create a test monorepo with different Python versions for each subproject."""
    python1, python2 = find_python_versions()
    print("Using Python versions:")
    print(f"  simple: {python1} ({get_python_version(python1)})")
    print(f"  cli: {python2} ({get_python_version(python2)})")

    monorepo_path = output_dir / "my-monorepo"

    # Configuration with version selection context
    config = MonorepoConfig(
        name="my-monorepo",
        path=monorepo_path,
        subprojects=[
            SubprojectConfig(
                name="simple",
                template="simple-python-1",
                path=Path("lib/simple"),
                dependencies=[],
                template_context={
                    "project_description": "A simple Python project",
                    "author_name": "Test Author",
                    "author_email": "test@example.com",
                    # Version selection context - simulates user selecting Python
                    "__python_path__": python1,
                    "__python_use_spack__": "false",
                },
            ),
            SubprojectConfig(
                name="cli",
                template="simple-python-1",
                path=Path("cli"),
                dependencies=["simple"],
                template_context={
                    "project_description": "A CLI application",
                    "author_name": "Test Author",
                    "author_email": "test@example.com",
                    # Different Python version
                    "__python_path__": python2,
                    "__python_use_spack__": "false",
                },
            ),
        ],
        environment=EnvironmentConfig(
            python_version="3.12",
            use_mise=True,
            use_spack=False,
        ),
    )

    # Find templates directory
    templates_dir = Path(__file__).parent.parent.parent.parent / "templates"
    if not templates_dir.exists():
        print(f"Error: Templates directory not found at {templates_dir}")
        sys.exit(1)

    print(f"\nUsing templates from: {templates_dir}")
    print(f"Creating monorepo at: {monorepo_path}")

    # Create the builder
    discovery = TemplateDiscovery(templates_dir)
    builder = MonorepoBuilder(discovery=discovery)

    # Create the monorepo
    result = builder.create_monorepo(config, show_progress=False)

    if result.success:
        print(f"\n✓ Monorepo created successfully at: {result.monorepo_path}")
        print("\nSubprojects:")
        for name, gen_result in result.subproject_results.items():
            if gen_result.success:
                print(f"  • {name} ✓")
            else:
                print(f"  • {name} ✗ {gen_result.error}")
    else:
        print("\n✗ Monorepo creation failed:")
        for error in result.errors:
            print(f"  • {error}")
        sys.exit(1)

    return monorepo_path


def verify_project_configs(monorepo_path: Path) -> bool:
    """Verify that .project-config files were created with correct content."""
    print("\n=== Verifying .project-config files ===")

    simple_config = monorepo_path / "lib" / "simple" / ".project-config"
    cli_config = monorepo_path / "cli" / ".project-config"

    success = True

    for name, config_path in [("simple", simple_config), ("cli", cli_config)]:
        if not config_path.exists():
            print(f"✗ {name}: .project-config not found at {config_path}")
            success = False
            continue

        content = config_path.read_text()
        print(f"\n{name} .project-config:")
        for line in content.strip().split("\n"):
            if not line.startswith("#"):
                print(f"  {line}")

        if "PYTHON_PATH=" not in content:
            print(f"✗ {name}: PYTHON_PATH not found in .project-config")
            success = False
        else:
            print(f"✓ {name}: PYTHON_PATH found")

        if "USE_SPACK=" not in content:
            print(f"✗ {name}: USE_SPACK not found in .project-config")
            success = False
        else:
            print(f"✓ {name}: USE_SPACK found")

    return success


def run_git_init(monorepo_path: Path) -> bool:
    """Initialize git repository."""
    print("\n=== Initializing git repository ===")
    result = subprocess.run(
        ["git", "init"],
        cwd=monorepo_path,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"✗ git init failed: {result.stderr}")
        return False
    print("✓ git init succeeded")
    return True


def run_just_setup(monorepo_path: Path) -> bool:
    """Run just setup and capture output."""
    print("\n=== Running just setup ===")

    # Create a clean environment without VIRTUAL_ENV to avoid
    # Poetry using the wrong virtualenv
    clean_env = os.environ.copy()
    clean_env.pop("VIRTUAL_ENV", None)
    clean_env.pop("POETRY_ACTIVE", None)

    result = subprocess.run(
        ["just", "setup"],
        cwd=monorepo_path,
        capture_output=True,
        text=True,
        env=clean_env,
    )

    # Print output
    print(result.stdout)
    if result.stderr:
        print(result.stderr)

    if result.returncode != 0:
        print(f"✗ just setup failed with exit code {result.returncode}")
        return False

    print("✓ just setup succeeded")
    return True


def verify_venv_python_versions(monorepo_path: Path) -> bool:
    """Verify that the venvs use the correct Python versions."""
    print("\n=== Verifying venv Python versions ===")

    python1, python2 = find_python_versions()
    expected_simple = get_python_version(python1)
    expected_cli = get_python_version(python2)

    simple_venv = monorepo_path / "lib" / "simple" / ".venv" / "bin" / "python"
    cli_venv = monorepo_path / "cli" / ".venv" / "bin" / "python"

    success = True

    for name, venv_python, expected in [
        ("simple", simple_venv, expected_simple),
        ("cli", cli_venv, expected_cli),
    ]:
        if not venv_python.exists():
            print(f"✗ {name}: venv not found at {venv_python}")
            success = False
            continue

        result = subprocess.run(
            [str(venv_python), "--version"],
            capture_output=True,
            text=True,
        )
        actual = result.stdout.strip()

        if actual == expected:
            print(f"✓ {name}: {actual} (expected: {expected})")
        else:
            print(f"✗ {name}: {actual} (expected: {expected})")
            success = False

    return success


def main(output_dir: Path) -> None:
    """Run the full E2E test."""
    print("=" * 60)
    print("E2E Test: Version Selection in Monorepo Creation")
    print("=" * 60)

    # Clean up any existing test directory
    monorepo_path = output_dir / "my-monorepo"
    if monorepo_path.exists():
        import shutil

        shutil.rmtree(monorepo_path)
        print(f"Cleaned up existing directory: {monorepo_path}")

    # Create the monorepo
    monorepo_path = create_test_monorepo(output_dir)

    # Verify .project-config files
    if not verify_project_configs(monorepo_path):
        print("\n✗ FAILED: .project-config verification failed")
        sys.exit(1)

    # Initialize git
    if not run_git_init(monorepo_path):
        print("\n✗ FAILED: git init failed")
        sys.exit(1)

    # Run just setup
    if not run_just_setup(monorepo_path):
        print("\n✗ FAILED: just setup failed")
        sys.exit(1)

    # Verify venv Python versions
    if not verify_venv_python_versions(monorepo_path):
        print("\n✗ FAILED: venv Python version verification failed")
        sys.exit(1)

    print("\n" + "=" * 60)
    print("✓ ALL TESTS PASSED")
    print("=" * 60)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="E2E test for version selection in monorepo creation"
    )
    parser.add_argument(
        "output_dir",
        type=Path,
        help="Directory where the test monorepo will be created",
    )
    args = parser.parse_args()

    main(args.output_dir)
