"""Concrete hook implementations for cookiecutter templates."""

from cookiecutter_hooks.hooks.asciidoc_framework import AsciidocFrameworkHook
from cookiecutter_hooks.hooks.bash import BashHook
from cookiecutter_hooks.hooks.complex_python_1 import ComplexPython1Hook
from cookiecutter_hooks.hooks.flutter_cpp_ffi import FlutterCppFfiHook
from cookiecutter_hooks.hooks.mcp_server_python import McpServerPythonHook
from cookiecutter_hooks.hooks.nanobind_cpp23_poetry import NanobindCpp23PoetryHook
from cookiecutter_hooks.hooks.simple_cpp23 import SimpleCpp23Hook
from cookiecutter_hooks.hooks.simple_python_1 import SimplePython1Hook
from cookiecutter_hooks.hooks.simple_rust import SimpleRustHook
from cookiecutter_hooks.hooks.slidev_presentation import SlidevPresentationHook
from cookiecutter_hooks.hooks.streamlit_component import StreamlitComponentHook

__all__ = [
    "AsciidocFrameworkHook",
    "BashHook",
    "ComplexPython1Hook",
    "FlutterCppFfiHook",
    "McpServerPythonHook",
    "NanobindCpp23PoetryHook",
    "SimpleCpp23Hook",
    "SimplePython1Hook",
    "SimpleRustHook",
    "SlidevPresentationHook",
    "StreamlitComponentHook",
]
