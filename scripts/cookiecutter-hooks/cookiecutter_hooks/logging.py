"""Logging utilities for cookiecutter post-generation hooks."""

from __future__ import annotations

from pathlib import Path


class PostGenLogger:
    """Logger for post-generation hook operations.

    Collects log messages and writes them to a file when done.
    """

    def __init__(self, root: Path, log_filename: str = ".cookiecutter_postgen.log"):
        """Initialize the logger.

        Args:
            root: Root directory of the generated project.
            log_filename: Name of the log file to create.
        """
        self._root = root
        self._log_path = root / log_filename
        self._messages: list[str] = []
        self._messages.append(f"post-gen at: {root}")

    def log(self, message: str) -> None:
        """Add a message to the log."""
        self._messages.append(message)

    def log_all(self, messages: list[str]) -> None:
        """Add multiple messages to the log."""
        self._messages.extend(messages)

    def add_next_steps(self, steps: list[str]) -> None:
        """Add "Next steps" section to the log.

        Args:
            steps: List of step descriptions (without numbering).
        """
        self._messages.append("Next steps:")
        for i, step in enumerate(steps, 1):
            self._messages.append(f"  {i}) {step}")

    def write(self) -> bool:
        """Write the log to the log file.

        Returns:
            True if successful, False otherwise.
        """
        try:
            self._log_path.write_text(
                "\n".join(self._messages) + "\n", encoding="utf-8"
            )
            return True
        except Exception:  # noqa: BLE001
            return False

    @property
    def messages(self) -> list[str]:
        """Return a copy of the current log messages."""
        return self._messages.copy()
