#!/usr/bin/env python3
from __future__ import annotations

import os
import re
from pathlib import Path

# Cookiecutter context - these are replaced by cookiecutter during generation
USE_SPACK = "{{ cookiecutter._use_spack }}"


def is_monorepo_context() -> bool:
    return os.environ.get("MONOREPO_BUILDER") == "1"


def should_use_spack() -> bool:
    return str(USE_SPACK).lower() in ("true", "yes", "1")


def remove_shell_hooks_from_precommit(root: Path, lines: list[str]) -> None:
    """Remove shfmt and shellcheck hooks from .pre-commit-config.yaml when no shell scripts exist."""
    precommit_file = root / ".pre-commit-config.yaml"
    if not precommit_file.exists():
        return

    content = precommit_file.read_text()

    # Remove the shfmt repo block
    # Pattern matches the entire shfmt repo section
    shfmt_pattern = r"\n  # =+\n  # Shell/Bash\n  # =+\n  - repo: https://github\.com/scop/pre-commit-shfmt\n    rev: [^\n]+\n    hooks:\n      - id: shfmt\n"
    content = re.sub(shfmt_pattern, "\n", content)

    # Remove the shellcheck local hook
    # Pattern matches the shellcheck hook in local hooks section
    shellcheck_pattern = r"      # ShellCheck \(local installation, no Docker\)\n      - id: shellcheck\n        name: ShellCheck \(local\)\n        entry: shellcheck\n        language: system\n        types: \[shell\]\n\n"
    content = re.sub(shellcheck_pattern, "", content)

    precommit_file.write_text(content)
    lines.append("Removed shfmt and shellcheck hooks (no shell scripts)")


def main() -> None:
    root = Path.cwd()
    log = root / ".cookiecutter_postgen.log"
    lines: list[str] = []
    lines.append(f"post-gen at: {root}")

    # Slidev uses either Spack OR mise for Node.js/pnpm management:
    # - _use_spack=true: Use Spack (keep spack.yaml, remove mise.toml)
    # - _use_spack=false: Use mise (keep mise.toml, remove spack.yaml)
    if should_use_spack():
        # Using Spack - remove mise.toml
        mise_file = root / "mise.toml"
        if mise_file.exists():
            mise_file.unlink()
            lines.append("Removed mise.toml: OK (using Spack for Node.js)")
        lines.append("Using Spack for Node.js management")
    else:
        # Using mise - remove Spack files
        spack_files = [
            root / "spack.yaml",
            root / "scripts" / "spack-ensure.sh",
        ]
        for f in spack_files:
            if f.exists():
                f.unlink()
                lines.append(f"Removed {f.name}: OK (using mise for Node.js)")
        # Remove scripts directory if empty
        scripts_dir = root / "scripts"
        if scripts_dir.exists() and not any(scripts_dir.iterdir()):
            scripts_dir.rmdir()
            lines.append("Removed empty scripts directory")
            # Also remove shell-related hooks from pre-commit config
            remove_shell_hooks_from_precommit(root, lines)
        lines.append("Using mise for Node.js management")

    # Short reminder
    lines.append("Next steps:")
    lines.append("  1) just setup      # install dependencies and pre-commit hooks")
    lines.append("  2) just dev        # start development server")
    lines.append("  3) just build      # build for production")
    lines.append("  4) just validate   # run pre-commit hooks on all files")

    try:
        log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except Exception:
        pass


if __name__ == "__main__":
    main()
