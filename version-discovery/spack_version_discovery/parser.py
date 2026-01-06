"""Parser for template metafiles."""

from pathlib import Path
from typing import Any

try:
    import tomllib
except ImportError:
    import tomli as tomllib  # type: ignore[import-not-found]

from spack_version_discovery.models import TemplateMetafile


class MetafileParseError(Exception):
    """Error parsing a metafile."""

    def __init__(self, path: Path, message: str) -> None:
        self.path = path
        self.message = message
        super().__init__(f"Error parsing {path}: {message}")


class MetafileParser:
    """Parser for template metafiles in TOML format."""

    def parse_file(self, path: Path) -> TemplateMetafile:
        """Parse a metafile from a file path.

        Args:
            path: Path to the TOML metafile

        Returns:
            Parsed TemplateMetafile

        Raises:
            MetafileParseError: If the file cannot be parsed
            FileNotFoundError: If the file does not exist
        """
        if not path.exists():
            raise FileNotFoundError(f"Metafile not found: {path}")

        try:
            with open(path, "rb") as f:
                data = tomllib.load(f)
        except tomllib.TOMLDecodeError as e:
            raise MetafileParseError(path, f"Invalid TOML: {e}") from e

        return self.parse_dict(data, path)

    def parse_string(self, content: str, source: str = "<string>") -> TemplateMetafile:
        """Parse a metafile from a string.

        Args:
            content: TOML content as a string
            source: Source identifier for error messages

        Returns:
            Parsed TemplateMetafile

        Raises:
            MetafileParseError: If the content cannot be parsed
        """
        try:
            data = tomllib.loads(content)
        except tomllib.TOMLDecodeError as e:
            raise MetafileParseError(Path(source), f"Invalid TOML: {e}") from e

        return self.parse_dict(data, Path(source))

    def parse_dict(
        self, data: dict[str, Any], source: Path | None = None
    ) -> TemplateMetafile:
        """Parse a metafile from a dictionary.

        Args:
            data: Dictionary containing metafile data
            source: Optional source path for error messages

        Returns:
            Parsed TemplateMetafile

        Raises:
            MetafileParseError: If the data is invalid
        """
        source = source or Path("<dict>")

        # Validate required sections
        if "template" not in data:
            raise MetafileParseError(source, "Missing required 'template' section")

        if "name" not in data["template"]:
            raise MetafileParseError(source, "Missing required 'template.name' field")

        try:
            return TemplateMetafile.from_dict(data)
        except ValueError as e:
            raise MetafileParseError(source, str(e)) from e


# Module-level convenience function
def parse_metafile(path: Path) -> TemplateMetafile:
    """Parse a metafile from a file path.

    This is a convenience function that creates a MetafileParser and parses the file.

    Args:
        path: Path to the TOML metafile

    Returns:
        Parsed TemplateMetafile
    """
    parser = MetafileParser()
    return parser.parse_file(path)
