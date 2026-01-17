"""Playbook A: Full Template Test.

Tests the entire template generation and setup process inside the container:
1. Spawn a new Ubuntu 24.04 LXD container
2. Install bare minimum: just command runner
3. Copy the Cookiecutter source to the container
4. Run just setup inside the container
5. Run just test-the-template <template-name> inside the container
"""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from lxd_tests.container_manager import LXDContainerManager


@pytest.mark.requires_lxd
@pytest.mark.slow
class TestFullTemplate:
    """Test templates using Playbook A: Full Template Test."""

    def test_template_in_container(
        self,
        container_manager: LXDContainerManager,
        cookiecutter_source: Path,
        template_name: str,
    ):
        """Test a template end-to-end in a fresh Ubuntu 24.04 container."""
        container_name = f"test-{template_name}-{int(time.time())}"

        # Step 1: Create container
        container = container_manager.create_container(container_name)

        # Step 2: Install just and dependencies
        container_manager.install_just(container)

        # Step 3: Copy Cookiecutter source
        remote_path = "/home/ubuntu/Cookiecutters"
        container_manager.push_directory(container, cookiecutter_source, remote_path)

        # Fix ownership (files are pushed as root)
        container_manager.execute_command(
            container,
            ["chown", "-R", "ubuntu:ubuntu", remote_path],
        )

        # Step 4: Run just setup
        exit_code, stdout, stderr = container_manager.execute_command(
            container,
            ["just", "setup"],
            cwd=remote_path,
            env={"HOME": "/home/ubuntu", "USER": "ubuntu"},
        )
        assert exit_code == 0, f"just setup failed:\nstdout: {stdout}\nstderr: {stderr}"

        # Step 5: Run just test-the-template
        exit_code, stdout, stderr = container_manager.execute_command(
            container,
            ["just", "test-the-template", template_name],
            cwd=remote_path,
            env={"HOME": "/home/ubuntu", "USER": "ubuntu"},
        )
        assert exit_code == 0, (
            f"just test-the-template {template_name} failed:\nstdout: {stdout}\nstderr: {stderr}"
        )
