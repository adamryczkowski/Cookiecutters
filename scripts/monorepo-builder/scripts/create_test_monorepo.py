#!/usr/bin/env python3
"""Script to create a test monorepo for comparison with complex-python-1 template.

This script creates a monorepo with two Python subprojects (lib and app)
to compare with the complex-python-1 template output.
"""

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


def create_test_monorepo(output_dir: Path) -> None:
    """Create a test monorepo similar to complex-python-1 template output."""
    monorepo_path = output_dir / "test-monorepo"

    # Configuration similar to complex-python-1 template
    config = MonorepoConfig(
        name="test-monorepo",
        path=monorepo_path,
        subprojects=[
            SubprojectConfig(
                name="project_lib",
                template="simple-python-1",
                path=Path("project_lib"),
                dependencies=[],
                template_context={
                    "project_name": "project_lib",
                    "project_description": "A library subproject",
                    "author_name": "Test Author",
                    "author_email": "test@example.com",
                },
            ),
            SubprojectConfig(
                name="project_app",
                template="simple-python-1",
                path=Path("project_app"),
                dependencies=["project_lib"],
                template_context={
                    "project_name": "project_app",
                    "project_description": "An application subproject",
                    "author_name": "Test Author",
                    "author_email": "test@example.com",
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

    print(f"Using templates from: {templates_dir}")
    print(f"Creating monorepo at: {monorepo_path}")

    # Create the builder
    discovery = TemplateDiscovery(templates_dir)
    builder = MonorepoBuilder(discovery=discovery)

    # Create the monorepo
    result = builder.create_monorepo(config, show_progress=False)

    if result.success:
        print(f"\n✓ Monorepo created successfully at: {result.monorepo_path}")
        print("\nGenerated files:")
        if result.generated_files:
            print(f"  • {result.generated_files.justfile.name}")
            print(f"  • {result.generated_files.pre_commit_config.name}")
            print(f"  • {result.generated_files.gitignore.name}")
            print(f"  • {result.generated_files.editorconfig.name}")
            print(f"  • {result.generated_files.monorepo_yaml.name}")
            print(f"  • {result.generated_files.readme.name}")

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


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Create a test monorepo")
    parser.add_argument(
        "output_dir",
        type=Path,
        help="Directory where the monorepo will be created",
    )
    args = parser.parse_args()

    create_test_monorepo(args.output_dir)
