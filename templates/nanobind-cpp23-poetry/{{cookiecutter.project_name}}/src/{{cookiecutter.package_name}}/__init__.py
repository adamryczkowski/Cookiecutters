from importlib.metadata import PackageNotFoundError, version

from ._{{ cookiecutter.package_name }}_impl import Greeter, add  # type: ignore[attr-defined]

__all__ = ["add", "Greeter", "__version__"]

try:
    __version__ = version("{{ cookiecutter.package_name }}")
except PackageNotFoundError:  # pragma: no cover
    __version__ = "0.0.0"
