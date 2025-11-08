from __future__ import annotations
from {{cookiecutter.project_lib_name}} import greet


def app_greet(name: str) -> str:
    return greet(name)

__all__ = ["app_greet"]

