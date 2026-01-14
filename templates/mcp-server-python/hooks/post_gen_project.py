#!/usr/bin/env python3
"""Post-generation hook for the MCP server template.

This script runs after cookiecutter generates the project.
It performs initial setup tasks like:
- Making scripts executable
- Initializing git repository (unless in monorepo context)
- Running initial setup commands
"""

import os
import subprocess
import sys
from pathlib import Path


def is_monorepo_context() -> bool:
    """Check if running in monorepo-builder context.

    When MONOREPO_BUILDER=1 is set, the template is being generated
    as a subproject within a monorepo. In this case, git init should
    be skipped because the monorepo has its own git repository.
    """
    return os.environ.get("MONOREPO_BUILDER") == "1"


def make_scripts_executable() -> None:
    """Make all shell scripts executable."""
    scripts_dir = Path("scripts")
    if scripts_dir.exists():
        for script in scripts_dir.glob("*.sh"):
            script.chmod(script.stat().st_mode | 0o755)
            print(f"Made {script} executable")


def remove_files(files: list[str]) -> None:
    """Remove specified files from the project."""
    for file_path in files:
        full_path = Path(file_path)
        if full_path.exists():
            try:
                full_path.unlink()
                print(f"Removed: {file_path}")
            except Exception as e:
                print(f"Failed to remove {file_path}: {e}")


def handle_mamba_feature() -> None:
    """Handle optional mamba feature - remove files if not enabled."""
    use_mamba = "{{ cookiecutter.use_mamba }}"
    if use_mamba.lower() not in ("y", "yes", "true", "1"):
        mamba_files = [
            "environment.yml",
            "scripts/mamba-ensure.sh",
        ]
        remove_files(mamba_files)


def init_git_repo() -> None:
    """Initialize a git repository if git is available.

    Skips initialization when running in monorepo context (MONOREPO_BUILDER=1).
    """
    # Skip git init when running in monorepo context
    if is_monorepo_context():
        print("Skipping git init (monorepo context)")
        return

    try:
        subprocess.run(
            ["git", "init"],
            check=True,
            capture_output=True,
            text=True,
        )
        print("Initialized git repository")

        # Create initial .gitkeep files for empty directories
        for empty_dir in [
            "{{ cookiecutter.package_name }}/resources",
            "{{ cookiecutter.package_name }}/services",
            "{{ cookiecutter.package_name }}/models",
            "tests/e2e",
        ]:
            dir_path = Path(empty_dir)
            if dir_path.exists():
                gitkeep = dir_path / ".gitkeep"
                # Check if directory is empty (only has __init__.py or nothing)
                files = list(dir_path.iterdir())
                if len(files) <= 1:  # Only __init__.py or empty
                    gitkeep.touch()

    except FileNotFoundError:
        print("Git not found, skipping repository initialization")
    except subprocess.CalledProcessError as e:
        print(f"Failed to initialize git repository: {e}")


def print_next_steps() -> None:
    """Print next steps for the user."""
    project_slug = "{{ cookiecutter._project_slug }}"

    print("\n" + "=" * 60)
    print(f"✓ Project '{project_slug}' created successfully!")
    print("=" * 60)
    print("\nNext steps:")
    print(f"  cd {project_slug}")
    print("  just setup        # Install dependencies and pre-commit hooks")
    print("  just test         # Run tests")
    print("  just serve        # Start MCP server (stdio mode)")
    print("  just dev          # Start in development mode with FastMCP tools")
    print("\nFor HTTP mode (shared server):")
    print("  just serve-http   # Start on port {{ cookiecutter.mcp_server_port }}")
    print("\nDocumentation:")
    print("  See README.md for full documentation")
    print("=" * 60 + "\n")


def main() -> int:
    """Run post-generation tasks."""
    print("\nRunning post-generation setup...")

    # Cookiecutter runs the hook from within the generated project directory
    # so we don't need to change directory

    # Handle optional features
    handle_mamba_feature()

    make_scripts_executable()
    init_git_repo()
    print_next_steps()

    return 0


if __name__ == "__main__":
    sys.exit(main())
