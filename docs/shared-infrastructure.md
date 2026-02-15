# Shared Infrastructure for Cookiecutter Templates

This document describes the shared infrastructure used to deduplicate common functionality across Cookiecutter templates. The infrastructure provides a single source of truth for shell scripts, configuration files, and Jinja2 templates that are shared across multiple templates.

## Overview

The deduplication system uses a layered approach:

| File Type | Strategy | Manager Class |
|-----------|----------|---------------|
| Identical scripts (e.g., `check-remote-ahead.sh`) | Copy from central location | `SharedScriptManager` |
| Static configs (e.g., `poetry.toml`) | Copy from central location | `SharedConfigManager` |
| Modular scripts (e.g., `spack-ensure.sh`) | Compose from base + validation modules | `ModularScriptComposer` |
| Parameterized files (e.g., `spack.yaml`) | Render from Jinja2 templates | `SharedTemplateManager` |
| Justfile recipes | Include from modules | `JustfileModuleManager` |

**Key Principles**:

1. **Generation-time resolution** — All shared content is resolved when the template is generated, keeping generated projects self-contained
2. **Single source of truth** — Each shared file exists in exactly one location
3. **Explicit opt-in** — Validation modules must be explicitly declared in `template-meta.toml`
4. **Monorepo requirement** — Templates must be used from the Cookiecutters monorepo (no standalone distribution)

## Directory Structure

```
scripts/
├── cookiecutter-hooks/           # Hook library
│   └── cookiecutter_hooks/
│       ├── base_hook.py          # BasePostGenHook class
│       ├── shared_file_manager.py # Base class for file managers
│       ├── shared_scripts.py     # SharedScriptManager
│       ├── shared_configs.py     # SharedConfigManager
│       ├── shared_templates.py   # SharedTemplateManager
│       ├── modular_script_composer.py # ModularScriptComposer
│       ├── template_context.py   # TemplateContextBuilder, Toolchain
│       ├── justfile_modules.py   # JustfileModuleManager
│       └── hooks/                # Template-specific hook implementations
│           └── simple_python_1.py
├── shared-scripts/               # Identical shell scripts
│   ├── check-remote-ahead.sh
│   ├── run-in-env.sh
│   ├── mamba-ensure.sh
│   ├── rust-ensure.sh
│   └── manifest.json             # Checksums for verification
├── shared-configs/               # Static configuration files
│   └── poetry.toml
├── shared-templates/             # Jinja2 templates
│   ├── spack-ensure/             # Modular spack-ensure components
│   │   ├── base.sh.j2            # Common Spack installation
│   │   ├── python-validation.sh.j2
│   │   ├── cpp-validation.sh.j2
│   │   ├── main_skeleton.sh.j2
│   │   └── main_fragments/       # Fragments for main() composition
│   ├── ensure-environment.sh.j2
│   ├── spack.yaml.j2
│   └── environment.yml.j2
└── justfile-modules/             # Reusable justfile recipes
    ├── common.just
    ├── prek-hooks.just
    ├── spack-env.just
    ├── python-poetry.just
    └── ...
```

## Manager Classes

### SharedFileManager (Base Class)

Abstract base class providing common infrastructure for copying files from central locations.

```python
from cookiecutter_hooks.shared_file_manager import SharedFileManager, CopyResult

class MyManager(SharedFileManager):
    def get_default_source_dir(self) -> Path:
        return Path(__file__).parent.parent.parent / "my-source"

    def get_available_files(self) -> dict[str, str]:
        return {"file.txt": "Description of file"}
```

**Key Methods**:

- `copy_file(file_name, target_subdir)` — Copy a single file
- `copy_files(file_names, target_subdir)` — Copy multiple files, returns `CopyResult`
- `copied_files` — Property returning list of copied file paths
- `errors` — Property returning list of error messages

### SharedScriptManager

Copies identical shell scripts from `scripts/shared-scripts/` and makes them executable.

```python
from cookiecutter_hooks.shared_scripts import SharedScriptManager

manager = SharedScriptManager(project_root)

# Available scripts
print(manager.get_available_files())
# {'check-remote-ahead.sh': 'Check if remote branch is ahead',
#  'run-in-env.sh': 'Run command in project environment',
#  'mamba-ensure.sh': 'Ensure mamba environment is ready',
#  'rust-ensure.sh': 'Ensure Rust toolchain is ready'}

# Copy scripts
result = manager.copy_files(
    ["check-remote-ahead.sh", "run-in-env.sh"],
    "scripts"
)

# Verify checksums (optional)
verify_result = manager.verify_checksums()
```

### SharedConfigManager

Copies static configuration files from `scripts/shared-configs/`.

```python
from cookiecutter_hooks.shared_configs import SharedConfigManager

manager = SharedConfigManager(project_root)

# Available configs
print(manager.get_available_files())
# {'poetry.toml': 'Poetry configuration for in-project virtualenvs'}

# Copy config
manager.copy_file("poetry.toml", ".")
```

### SharedTemplateManager

Renders Jinja2 templates from `scripts/shared-templates/` with context from cookiecutter variables and template metadata.

```python
from cookiecutter_hooks.shared_templates import SharedTemplateManager

manager = SharedTemplateManager(
    project_root,
    cookiecutter_context={"project_name": "my-project", "_python_version": "3.12"}
)

# Available templates
print(manager.get_available_templates())
# {'spack-ensure': TemplateInfo(description='Spack environment setup (modular)', ...),
#  'ensure-environment.sh.j2': TemplateInfo(...),
#  'spack.yaml.j2': TemplateInfo(...),
#  'environment.yml.j2': TemplateInfo(...)}

# Render a simple template
result = manager.render_template(
    "ensure-environment.sh.j2",
    "scripts/ensure-environment.sh",
    extra_context={"package_managers": ["spack", "mamba"]}
)

# Render a modular script (spack-ensure.sh)
result = manager.render_modular_script(
    "spack-ensure",
    "scripts/spack-ensure.sh",
    validation_modules=["python-validation"],  # Opt-in modules
    extra_context={}
)
```

### ModularScriptComposer

Composes modular scripts from base + opt-in validation modules. Used internally by `SharedTemplateManager` for modular templates like `spack-ensure`.

```python
from cookiecutter_hooks.modular_script_composer import ModularScriptComposer

composer = ModularScriptComposer()

# Compose spack-ensure.sh with Python validation
script = composer.compose(
    "spack-ensure",
    validation_modules=["python-validation"],
    context={"cookiecutter": {"_python_version": "3.12"}}
)

# Compose with multiple validation modules (for hybrid templates like nanobind)
script = composer.compose(
    "spack-ensure",
    validation_modules=["python-validation", "cpp-validation"],
    context={"cookiecutter": {"_python_version": "3.12", "_gcc_version": "14"}}
)

# Compose base-only (no validation)
script = composer.compose(
    "spack-ensure",
    validation_modules=[],  # Empty = no validation
    context={}
)
```

**Composition Order**: Modules are always composed in deterministic order:
1. `base` (always included)
2. `python-validation` (if requested)
3. `cpp-validation` (if requested)

### TemplateContextBuilder

Builds rendering context from multiple sources (cookiecutter variables, template-meta.toml).

```python
from cookiecutter_hooks.template_context import TemplateContextBuilder, Toolchain

builder = TemplateContextBuilder(project_root)

# Load toolchain from template-meta.toml
toolchain = Toolchain.from_template_meta(meta_path)
print(toolchain.primary_language)      # "python"
print(toolchain.package_managers)      # ["spack"]
print(toolchain.validation_modules)    # ["python-validation"]

# Build full context
context = builder.build_context(
    cookiecutter_context={"project_name": "my-project"},
    toolchain=toolchain,
    extra_context={"custom_var": "value"}
)
```

## Creating a New Template Hook

Template hooks use `BasePostGenHook` to standardize the post-generation process.

### Step 1: Create Hook Implementation

Create a new file in `scripts/cookiecutter-hooks/cookiecutter_hooks/hooks/`:

```python
# scripts/cookiecutter-hooks/cookiecutter_hooks/hooks/my_template.py
"""Hook implementation for my-template."""

from cookiecutter_hooks.base_hook import BasePostGenHook, TemplateSpec


class MyTemplateHook(BasePostGenHook):
    """Post-generation hook for my-template."""

    def get_shared_scripts(self) -> list[str]:
        """Return list of shared scripts to copy."""
        return ["check-remote-ahead.sh", "run-in-env.sh"]

    def get_shared_configs(self) -> list[str]:
        """Return list of shared configs to copy."""
        return ["poetry.toml"]

    def get_shared_templates(self) -> list[TemplateSpec]:
        """Return list of shared templates to render."""
        return [
            TemplateSpec(
                "spack-ensure",
                "scripts/spack-ensure.sh",
                modules=self.get_toolchain().validation_modules,
            ),
            TemplateSpec(
                "ensure-environment.sh.j2",
                "scripts/ensure-environment.sh",
            ),
        ]

    def get_justfile_modules(self) -> list[str]:
        """Return list of justfile modules to copy."""
        return ["common", "prek-hooks", "spack-env", "python-poetry"]
```

### Step 2: Create Hook Entry Point

Create `hooks/post_gen_project.py` in your template:

```python
#!/usr/bin/env python3
"""Post-generation hook for my-template.

This hook is executed by cookiecutter after project generation.
It uses the shared hook infrastructure from cookiecutter_hooks.
"""

import sys
from pathlib import Path

# Add cookiecutter_hooks to path (monorepo requirement)
HOOKS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "scripts" / "cookiecutter-hooks"
sys.path.insert(0, str(HOOKS_DIR))

from cookiecutter_hooks.hooks.my_template import MyTemplateHook

# Capture cookiecutter context via Jinja2 templating
COOKIECUTTER_CONTEXT = {
    "project_name": "{{ cookiecutter.project_name }}",
    "_python_version": "{{ cookiecutter._python_version }}",
    # ... other variables
}

if __name__ == "__main__":
    project_root = Path.cwd()
    hook = MyTemplateHook(project_root, COOKIECUTTER_CONTEXT)
    sys.exit(hook.run())
```

### Step 3: Configure template-meta.toml

Add validation module configuration to your template's `template-meta.toml`:

```toml
[template]
is_monorepo_template = false
dependency_format = "poetry"

[environment]
tools = ["spack"]

[environment.spack]
categories = ["python"]

[environment.mise]
categories = []

# NEW: Opt-in validation modules
[environment.validation]
modules = ["python-validation"]  # or ["python-validation", "cpp-validation"] for hybrid
```

## Adding New Shared Scripts

### Step 1: Add Script to shared-scripts/

```bash
# Create the script
cp my-script.sh scripts/shared-scripts/
chmod +x scripts/shared-scripts/my-script.sh
```

### Step 2: Update manifest.json

```bash
# Regenerate manifest with checksums
cd scripts/shared-scripts
sha256sum *.sh | python3 -c '
import sys, json
files = {}
for line in sys.stdin:
    hash, name = line.strip().split()
    files[name] = {"sha256": hash}
print(json.dumps({"files": files}, indent=2))
' > manifest.json
```

### Step 3: Register in SharedScriptManager

Edit `scripts/cookiecutter-hooks/cookiecutter_hooks/shared_scripts.py`:

```python
AVAILABLE_SCRIPTS: ClassVar[dict[str, str]] = {
    "check-remote-ahead.sh": "Check if remote branch is ahead",
    "run-in-env.sh": "Run command in project environment",
    "mamba-ensure.sh": "Ensure mamba environment is ready",
    "rust-ensure.sh": "Ensure Rust toolchain is ready",
    "my-script.sh": "Description of my script",  # ADD THIS
}
```

## Adding New Shared Templates

### Step 1: Create Template File

```bash
# Create the template
cat > scripts/shared-templates/my-template.sh.j2 << 'EOF'
#!/usr/bin/env bash
# Generated from shared-templates/my-template.sh.j2

PROJECT_NAME="{{ cookiecutter.project_name }}"
PYTHON_VERSION="{{ cookiecutter._python_version }}"

echo "Project: $PROJECT_NAME"
echo "Python: $PYTHON_VERSION"
EOF
```

### Step 2: Register in SharedTemplateManager

Edit `scripts/cookiecutter-hooks/cookiecutter_hooks/shared_templates.py`:

```python
AVAILABLE_TEMPLATES: ClassVar[dict[str, TemplateInfo]] = {
    # ... existing templates ...
    "my-template.sh.j2": TemplateInfo(
        description="My custom template",
        output_executable=True,
        required_context=["project_name"],
        optional_context=["_python_version"],
    ),
}
```

## ModularScriptComposer for spack-ensure.sh

The `spack-ensure.sh` script is composed from modular components to handle different template requirements:

### Directory Structure

```
scripts/shared-templates/spack-ensure/
├── base.sh.j2                    # Common Spack installation (~150 lines)
├── python-validation.sh.j2       # Python version validation
├── cpp-validation.sh.j2          # C++ compiler validation
├── main_skeleton.sh.j2           # main() function skeleton
└── main_fragments/               # Fragments for main() composition
    ├── python-validation.sh.j2   # Python validation call
    └── cpp-validation.sh.j2      # C++ validation calls
```

### Composition Rules

1. **Base is always included** — Contains Spack installation, color output, logging functions
2. **Validation modules are opt-in** — Templates explicitly declare which modules they need
3. **Deterministic order** — Modules are always composed in the same order
4. **Deduplication** — Shared sections (color output, logging) only appear in base

### Example Compositions

| Template | validation_modules | Result |
|----------|-------------------|--------|
| simple-python-1 | `[]` | Base only (no validation) |
| mcp-server-python | `["python-validation"]` | Base + Python validation |
| simple-cpp23 | `["cpp-validation"]` | Base + C++ validation |
| nanobind-cpp23-poetry | `["python-validation", "cpp-validation"]` | Base + Python + C++ validation |

## Monorepo Builder Integration

When templates are used via the monorepo builder, the `MONOREPO_BUILDER=1` environment variable is set. Hooks can check this to skip shared script copying (since the monorepo builder handles this at the root level).

```python
def run(self, skip_shared_scripts: bool = False) -> int:
    # In monorepo context, skip shared scripts
    if self._is_monorepo_context():
        skip_shared_scripts = True

    # ... rest of hook logic
```

The monorepo builder uses `SharedRecipesGenerator` to copy shared scripts to the monorepo root once, rather than duplicating them in each subproject.

## CI/Validation

The shared infrastructure is validated by:

1. **Unit tests** — Each manager class has comprehensive tests in `scripts/cookiecutter-hooks/tests/`
2. **Integration tests** — Template generation tests verify shared scripts are copied correctly
3. **Pre-commit hooks** — `just validate` runs all checks including:
   - Python type checking (pyright)
   - Linting (ruff)
   - Shell script validation (shellcheck)
   - Formatting checks

Run validation:

```bash
# Full validation
just validate

# Run tests for cookiecutter-hooks
cd scripts/cookiecutter-hooks
poetry run pytest -v
```

## Troubleshooting

### "File not found" errors

Ensure you're running from the Cookiecutters monorepo. The shared infrastructure requires the monorepo directory structure.

### Checksum verification failures

If `verify_checksums()` fails, the shared script may have been modified. Either:
1. Update the script in `shared-scripts/` and regenerate `manifest.json`
2. Or restore the original script

### Missing validation modules

If a template needs validation but isn't getting it, check:
1. `template-meta.toml` has `[environment.validation].modules` configured
2. The hook's `get_shared_templates()` passes `modules=self.get_toolchain().validation_modules`

### Hook import errors

Ensure the hook's `post_gen_project.py` adds the correct path to `sys.path`:

```python
HOOKS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "scripts" / "cookiecutter-hooks"
sys.path.insert(0, str(HOOKS_DIR))
```

## Environment Variables

The shared infrastructure uses several environment variables to configure hook behavior:

| Variable | Description | Default |
|----------|-------------|---------|
| `COOKIECUTTER_REPO_ROOT` | Root of Cookiecutters repository | Auto-detected from hook path |
| `SHARED_TEMPLATES_DIR` | Override shared templates location | `{repo_root}/scripts/shared-templates` |
| `MONOREPO_BUILDER` | Set to "1" in monorepo context | Not set |

### COOKIECUTTER_REPO_ROOT

Set by the justfile when running cookiecutter commands. Allows hooks to locate shared scripts and templates.

```bash
# From justfile - automatically set when using `just new <template>`
export COOKIECUTTER_REPO_ROOT := justfile_directory()
```

When running cookiecutter directly (not via justfile), set this manually:

```bash
COOKIECUTTER_REPO_ROOT="$(pwd)" cookiecutter templates/simple-python-1
```

### SHARED_TEMPLATES_DIR

Optional override for the shared templates directory location. Defaults to `{COOKIECUTTER_REPO_ROOT}/scripts/shared-templates`. Useful for:

- Testing hooks with mock templates
- Running hooks outside the standard repository structure
- CI/CD environments with different directory layouts

```bash
# Override templates location for testing
SHARED_TEMPLATES_DIR="/path/to/test/templates" cookiecutter templates/simple-python-1
```

### MONOREPO_BUILDER

Set to "1" when templates are invoked via the monorepo builder. Hooks check this to skip shared script copying (since the monorepo builder handles this at the root level).

```python
# In BasePostGenHook
def _is_monorepo_context(self) -> bool:
    return os.environ.get("MONOREPO_BUILDER") == "1"
```
