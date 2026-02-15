"""Concrete hook implementations for cookiecutter templates."""

from cookiecutter_hooks.hooks.bash import BashHook
from cookiecutter_hooks.hooks.mcp_server_python import McpServerPythonHook
from cookiecutter_hooks.hooks.simple_cpp23 import SimpleCpp23Hook
from cookiecutter_hooks.hooks.simple_python_1 import SimplePython1Hook
from cookiecutter_hooks.hooks.simple_rust import SimpleRustHook

__all__ = [
    "BashHook",
    "McpServerPythonHook",
    "SimpleCpp23Hook",
    "SimplePython1Hook",
    "SimpleRustHook",
]
