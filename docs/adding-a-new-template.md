# Adding a New Template -- Checklist

This document serves as a step-by-step checklist for adding a new cookiecutter
template to this repository.

## Architecture Overview

Each template follows the **thin-wrapper pattern**:

1. **Template directory** (`templates/<name>/`) -- Contains cookiecutter template
   files, `cookiecutter.json`, and a `hooks/` directory with the thin wrapper.
2. **Hook class** (`scripts/cookiecutter-hooks/cookiecutter_hooks/hooks/<name>.py`) --
   Contains the actual post-generation logic as a subclass of `BasePostGenHook`.
3. **Thin wrapper** (`templates/<name>/hooks/post_gen_project.py`) -- Bridges
   cookiecutter's Jinja2 context into the centralized hook class via `sys.path`
   manipulation.

## Checklist

### 1. Create the template directory

```
templates/<template-name>/
  cookiecutter.json
  template-meta.toml
  hooks/
    post_gen_project.py    # thin wrapper
  {{cookiecutter.<slug_var>}}/
    ...template files...
```

### 2. Define `cookiecutter.json`

- Use string `"y"` / `"n"` for boolean toggles (NOT Python `true`/`false`).
- Prefix private/internal variables with `_` (e.g., `_use_spack`, `_python_version`).
- Standard toggle names (use these exact names when applicable):
  - `_use_spack` -- Spack environment manager toggle
  - `_use_direnv` -- direnv toggle
  - `_use_brew` -- Homebrew toggle
  - `_use_mamba` -- Mamba/Conda toggle
  - `_use_mise` -- mise toggle
- Exception: `asciidoc-framework` uses `_need_spack` / `_need_mise` because
  these are computed dynamically from `_*_source` variables by version-discovery.
  If your template has similar computed toggles, use `_need_` prefix and document why.

### 3. Create `template-meta.toml`

Required sections:
```toml
[template]
is_monorepo_template = false
dependency_format = "poetry"  # or "cmake", "npm", "cargo", "none"

[environment]
tools = ["spack"]  # list tools used: "spack", "mise", "mamba", "brew", "none"

[environment.spack]
categories = ["python"]

[environment.mise]
categories = []

# Add [tools.*] version constraints for version discovery
[tools.python]
version_constraint = ">=3.12,<3.14"
```

### 4. Create the hook class

Create `scripts/cookiecutter-hooks/cookiecutter_hooks/hooks/<template_name>.py`:

```python
"""Hook implementation for <template-name> template."""

from __future__ import annotations

from cookiecutter_hooks.base_hook import BasePostGenHook


class <ClassName>Hook(BasePostGenHook):
    """Post-generation hook for <template-name> template."""

    def get_shared_scripts(self) -> list[str]:
        """Return list of shared scripts to copy."""
        return ["check-remote-ahead.sh", "run-in-env.sh"]

    def get_files_to_remove(self) -> list[str]:
        """Return list of files to remove based on feature toggles."""
        files = []

        if not self._is_feature_enabled("_use_direnv"):
            files.extend(self.DIRENV_FILES)

        if not self._is_feature_enabled("_use_spack"):
            files.extend(self.SPACK_FILES)

        return files

    def get_next_steps(self) -> list[str]:
        """Return list of next step instructions for the user."""
        return ["just setup", "just test"]
```

Available file group constants from `BasePostGenHook`:
- `self.SPACK_FILES` -- `["spack.yaml", "scripts/spack-ensure.sh"]`
- `self.DIRENV_FILES` -- `[".envrc"]`
- `self.BREW_FILES` -- `["Brewfile", "scripts/brew-ensure.sh"]`
- `self.MAMBA_FILES` -- `["environment.yml", "scripts/mamba-ensure.sh"]`

### 5. Register the hook in `__init__.py`

Add the import to `scripts/cookiecutter-hooks/cookiecutter_hooks/hooks/__init__.py`.

### 6. Create the thin wrapper

Create `templates/<name>/hooks/post_gen_project.py`:

```python
#!/usr/bin/env python3
"""Post-generation hook for <template-name> template."""

import sys
from pathlib import Path

TEMPLATE_DIR = Path("{{ cookiecutter._repo_dir }}")
HOOKS_DIR = TEMPLATE_DIR.parent.parent / "scripts" / "cookiecutter-hooks"
sys.path.insert(0, str(HOOKS_DIR))

try:
    from cookiecutter_hooks.hooks.<module_name> import <ClassName>Hook
except ImportError as e:
    print(
        "ERROR: cookiecutter-hooks package not installed.\n"
        "Install with: pip install -e scripts/cookiecutter-hooks\n"
        f"Original error: {e}",
        file=sys.stderr,
    )
    sys.exit(1)

COOKIECUTTER_CONTEXT = {
    # Include ALL variables from cookiecutter.json that the hook or
    # template rendering might need. Every toggle MUST be here.
    "project_name": "{{ cookiecutter.project_name }}",
    "_use_spack": "{{ cookiecutter._use_spack }}",
    "_use_direnv": "{{ cookiecutter._use_direnv }}",
}

if __name__ == "__main__":
    project_root = Path.cwd()
    hook = <ClassName>Hook(project_root, COOKIECUTTER_CONTEXT)
    sys.exit(hook.run())
```

**Critical**: Every toggle variable in `cookiecutter.json` that is checked by
`_is_feature_enabled()` in the hook MUST be included in `COOKIECUTTER_CONTEXT`.
Forgetting this causes the toggle to always evaluate as disabled.

### 7. Write tests

Add tests to `scripts/cookiecutter-hooks/tests/test_hooks.py`:

```python
class Test<ClassName>Hook:
    """Tests for <ClassName>Hook."""

    def test_get_shared_scripts(self, tmp_project: Path) -> None:
        ...

    def test_get_files_to_remove_all_disabled(self, tmp_project: Path) -> None:
        ...

    def test_get_files_to_remove_all_enabled(self, tmp_project: Path) -> None:
        ...

    def test_get_next_steps(self, tmp_project: Path) -> None:
        ...
```

### 8. Run validation

```bash
cd scripts/cookiecutter-hooks && poetry run pytest
```

## Common Mistakes to Avoid

1. **Missing toggle in thin wrapper** -- If `cookiecutter.json` has `_use_spack`
   but the thin wrapper's `COOKIECUTTER_CONTEXT` does not include it, the hook
   will never see the value and will always treat it as disabled.

2. **Incomplete file removal** -- If you add `spack.yaml` to your template,
   remember to also remove `scripts/spack-ensure.sh` when spack is disabled.
   Use `self.SPACK_FILES` to avoid this.

3. **Boolean types in cookiecutter.json** -- Use string `"y"` / `"n"`, not
   Python booleans `true` / `false`. The `_is_feature_enabled()` method handles
   string comparison.

4. **Missing template-meta.toml tool constraints** -- Add `[tools.*]` sections
   with `version_constraint` for each tool your template declares.
