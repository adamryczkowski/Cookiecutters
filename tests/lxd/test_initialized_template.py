"""Playbook B: Initialized Template Test.

Tests a pre-initialized template as if a user had cloned it from git:
1. Initialize the specific template locally
2. Spawn a new Ubuntu 24.04 LXD container
3. Install bare minimum: just command runner
4. Copy the initialized template to the container
5. Run just setup inside the container
6. Run just validate inside the container
"""

from __future__ import annotations

import subprocess
import tempfile
import time
from pathlib import Path

import pytest

from lxd_tests.container_manager import LXDContainerManager


def get_auto_versions(template_name: str) -> dict[str, str]:
    """Get auto-selected versions for templates that require them."""
    versions = {}

    if template_name in ("simple-python-1", "mcp-server-python", "complex-python-1"):
        versions["_python_version"] = "3.12"
        versions["_project_slug"] = "test-project"
    elif template_name == "simple-cpp23":
        versions["_gcc_version"] = "14"
        versions["_llvm_version"] = "18"
        versions["_cmake_version"] = "3.28"
        versions["_ninja_version"] = "1.11"
    elif template_name == "nanobind-cpp23-poetry":
        versions["_python_version"] = "3.12"
        versions["_gcc_version"] = "14"
        versions["_llvm_version"] = "18"
        versions["_cmake_version"] = "3.28"
        versions["_ninja_version"] = "1.11"
    elif template_name == "simple-rust":
        versions["_rust_version"] = "1.85"
    elif template_name == "slidev-presentation":
        versions["_node_version"] = "22"
    elif template_name == "streamlit-component":
        versions["_python_version"] = "3.12"
        versions["_node_version"] = "22"
        versions["_streamlit_version"] = "1.53.0"
        versions["_project_slug"] = "test-component"
    elif template_name == "asciidoc-framework":
        versions["_ruby_version"] = "3.3"
        versions["_openjdk_version"] = "21"
        versions["_graphviz_version"] = "12"
        versions["_plantuml_version"] = "1.2025.1"

    return versions


def initialize_template(templates_dir: Path, template_name: str, output_dir: Path) -> Path:
    """Initialize a template locally using cookiecutter."""
    template_path = templates_dir / template_name
    extra_context = get_auto_versions(template_name)

    cmd = [
        "cookiecutter",
        str(template_path),
        "--no-input",
        "-o",
        str(output_dir),
    ]
    for key, value in extra_context.items():
        cmd.append(f"{key}={value}")

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"cookiecutter failed: {result.stderr}")

    generated = list(output_dir.iterdir())
    if not generated:
        raise RuntimeError("No project generated")

    return generated[0]


def init_git_repo(project_dir: Path):
    """Initialize a git repository in the project directory."""
    subprocess.run(["git", "init"], cwd=project_dir, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=project_dir,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test User"],
        cwd=project_dir,
        check=True,
        capture_output=True,
    )
    subprocess.run(["git", "add", "-A"], cwd=project_dir, check=True, capture_output=True)


@pytest.mark.requires_lxd
@pytest.mark.slow
class TestInitializedTemplate:
    """Test templates using Playbook B: Initialized Template Test."""

    def test_initialized_template_in_container(
        self,
        container_manager: LXDContainerManager,
        templates_dir: Path,
        template_name: str,
    ):
        """Test an initialized template in a fresh Ubuntu 24.04 container."""
        container_name = f"test-init-{template_name}-{int(time.time())}"

        # Step 1: Initialize template locally
        with tempfile.TemporaryDirectory() as tmpdir:
            try:
                project_dir = initialize_template(templates_dir, template_name, Path(tmpdir))
            except RuntimeError as e:
                pytest.fail(str(e))

            # Initialize git repo (required for prek/validate)
            init_git_repo(project_dir)

            # Step 2: Create container
            container = container_manager.create_container(container_name)

            # Step 3: Install just and dependencies
            container_manager.install_just(container)

            # Step 4: Copy initialized template
            remote_path = f"/home/ubuntu/{project_dir.name}"
            container_manager.push_directory(container, project_dir, remote_path)

            # Fix ownership (files are pushed as root)
            container_manager.execute_command(
                container,
                ["chown", "-R", "ubuntu:ubuntu", remote_path],
            )

            # Step 5: Run just setup
            exit_code, stdout, stderr = container_manager.execute_command(
                container,
                ["just", "setup"],
                cwd=remote_path,
                env={"HOME": "/home/ubuntu", "USER": "ubuntu"},
            )
            assert exit_code == 0, f"just setup failed:\nstdout: {stdout}\nstderr: {stderr}"

            # Step 6: Run just validate
            exit_code, stdout, stderr = container_manager.execute_command(
                container,
                ["just", "validate"],
                cwd=remote_path,
                env={"HOME": "/home/ubuntu", "USER": "ubuntu"},
            )
            assert exit_code == 0, f"just validate failed:\nstdout: {stdout}\nstderr: {stderr}"
