# cookiecutter-hooks

Shared library for cookiecutter post-generation hooks.

## Overview

This library provides common utilities used by cookiecutter templates in this repository. It extracts duplicated code from individual template hooks into a single, tested library.

The library includes:

- **File managers** for copying shared scripts, configs, and rendering templates
- **Base hook class** for standardized post-generation hooks
- **Modular script composer** for composing scripts from base + validation modules
- **Template context builder** for building rendering context from multiple sources

## Installation

```bash
cd scripts/cookiecutter-hooks
poetry install
```

## Quick Start

### Using BasePostGenHook (Recommended)

The recommended way to create a template hook is to extend `BasePostGenHook`:

```python
from cookiecutter_hooks.base_hook import BasePostGenHook, TemplateSpec


class MyTemplateHook(BasePostGenHook):
    def get_shared_scripts(self) -> list[str]:
        return ["check-remote-ahead.sh", "run-in-env.sh"]

    def get_shared_configs(self) -> list[str]:
        return ["poetry.toml"]

    def get_shared_templates(self) -> list[TemplateSpec]:
        return [
            TemplateSpec("spack-ensure", "scripts/spack-ensure.sh",
                        modules=self.get_toolchain().validation_modules),
        ]

    def get_justfile_modules(self) -> list[str]:
        return ["common", "prek-hooks", "spack-env"]
```

### Using Individual Managers

You can also use the managers directly:

```python
from pathlib import Path
from cookiecutter_hooks.shared_scripts import SharedScriptManager
from cookiecutter_hooks.shared_configs import SharedConfigManager
from cookiecutter_hooks.shared_templates import SharedTemplateManager

root = Path.cwd()

# Copy shared scripts
script_manager = SharedScriptManager(root)
script_manager.copy_files(["check-remote-ahead.sh", "run-in-env.sh"], "scripts")

# Copy shared configs
config_manager = SharedConfigManager(root)
config_manager.copy_file("poetry.toml", ".")

# Render shared templates
template_manager = SharedTemplateManager(root, cookiecutter_context={"project_name": "my-project"})
template_manager.render_template("ensure-environment.sh.j2", "scripts/ensure-environment.sh")
```

## API Reference

### Base Hook (`cookiecutter_hooks.base_hook`)

- `BasePostGenHook`: Abstract base class for post-generation hooks
- `TemplateSpec`: Specification for rendering a shared template

### File Managers

#### SharedFileManager (`cookiecutter_hooks.shared_file_manager`)

Abstract base class for file managers:

- `copy_file(file_name, target_subdir) -> bool`: Copy a single file
- `copy_files(file_names, target_subdir) -> CopyResult`: Copy multiple files
- `copied_files`: Property returning list of copied file paths
- `errors`: Property returning list of error messages

#### SharedScriptManager (`cookiecutter_hooks.shared_scripts`)

Copies identical shell scripts from `scripts/shared-scripts/`:

- `get_available_files() -> dict[str, str]`: Available scripts
- `verify_checksums() -> VerifyResult`: Verify copied scripts match manifest

#### SharedConfigManager (`cookiecutter_hooks.shared_configs`)

Copies static config files from `scripts/shared-configs/`:

- `get_available_files() -> dict[str, str]`: Available configs

#### SharedTemplateManager (`cookiecutter_hooks.shared_templates`)

Renders Jinja2 templates from `scripts/shared-templates/`:

- `get_available_templates() -> dict[str, TemplateInfo]`: Available templates
- `render_template(template_name, output_path, extra_context) -> RenderResult`: Render a template
- `render_modular_script(script_name, output_path, validation_modules, extra_context) -> RenderResult`: Render a modular script

### Modular Script Composer (`cookiecutter_hooks.modular_script_composer`)

- `ModularScriptComposer`: Composes modular scripts from base + validation modules
- `compose(script_name, validation_modules, context) -> str`: Compose a script

### Template Context (`cookiecutter_hooks.template_context`)

- `Toolchain`: Toolchain configuration dataclass
- `TemplateContextBuilder`: Builds rendering context from multiple sources

### Core Module (`cookiecutter_hooks.core`)

- `is_monorepo_context() -> bool`: Check if running in monorepo-builder context
- `run(cmd, env) -> tuple[int, str]`: Run a command and return (returncode, output)
- `ensure_trailing_newlines(root, files) -> list[str]`: Ensure files have exactly one trailing newline

### Git Module (`cookiecutter_hooks.git`)

- `git_init(root) -> tuple[bool, str]`: Initialize a git repository if none exists
- `ensure_executable_scripts(root, patterns) -> list[str]`: Make shell scripts executable

### Logging Module (`cookiecutter_hooks.logging`)

- `PostGenLogger`: Class for collecting and writing post-generation log messages

### Justfile Modules (`cookiecutter_hooks.justfile_modules`)

- `JustfileModuleManager`: Manages justfile module imports

## Directory Structure

```
cookiecutter_hooks/
├── __init__.py              # Package exports
├── base_hook.py             # BasePostGenHook class
├── shared_file_manager.py   # Base class for file managers
├── shared_scripts.py        # SharedScriptManager
├── shared_configs.py        # SharedConfigManager
├── shared_templates.py      # SharedTemplateManager
├── modular_script_composer.py # ModularScriptComposer
├── template_context.py      # TemplateContextBuilder, Toolchain
├── justfile_modules.py      # JustfileModuleManager
├── core.py                  # Core utilities
├── git.py                   # Git utilities
├── logging.py               # PostGenLogger
├── verify_manifest.py       # Checksum verification
└── hooks/                   # Template-specific hook implementations
    └── simple_python_1.py
```

## Running Tests

```bash
cd scripts/cookiecutter-hooks
poetry run pytest -v
```

## See Also

- [Shared Infrastructure Documentation](../../docs/shared-infrastructure.md)
- [shared-scripts/README.md](../shared-scripts/README.md)
- [shared-configs/README.md](../shared-configs/README.md)
- [shared-templates/README.md](../shared-templates/README.md)

## License

MIT
