# Shared Templates

This directory contains Jinja2 templates for files that have **parameterized variations** across Cookiecutter templates. These templates are rendered at generation time by `SharedTemplateManager`.

## Directory Structure

```
shared-templates/
├── spack-ensure/                 # Modular spack-ensure components
│   ├── base.sh.j2                # Common Spack installation
│   ├── python-validation.sh.j2  # Python version validation (opt-in)
│   ├── cpp-validation.sh.j2     # C++ compiler validation (opt-in)
│   ├── main_skeleton.sh.j2      # main() function skeleton
│   └── main_fragments/          # Fragments for main() composition
│       ├── python-validation.sh.j2
│       └── cpp-validation.sh.j2
├── ensure-environment.sh.j2     # Environment activation script
├── spack.yaml.j2                # Spack environment specification
├── environment.yml.j2           # Conda environment file
└── tests/                       # Test fixtures
```

## Available Templates

| Template | Type | Description |
|----------|------|-------------|
| `spack-ensure` | Modular | Spack environment setup (composed from base + validation modules) |
| `ensure-environment.sh.j2` | Simple | Environment activation script |
| `spack.yaml.j2` | Simple | Spack environment specification |
| `environment.yml.j2` | Simple | Conda environment file |

## Usage

### Simple Templates

```python
from cookiecutter_hooks.shared_templates import SharedTemplateManager

manager = SharedTemplateManager(
    project_root,
    cookiecutter_context={"project_name": "my-project", "_python_version": "3.12"}
)

result = manager.render_template(
    "ensure-environment.sh.j2",
    "scripts/ensure-environment.sh",
    extra_context={"package_managers": ["spack", "mamba"]}
)
```

### Modular Templates (spack-ensure)

```python
result = manager.render_modular_script(
    "spack-ensure",
    "scripts/spack-ensure.sh",
    validation_modules=["python-validation"],  # Opt-in modules
)
```

## Modular Script Composition

The `spack-ensure/` directory contains a modular script that can be composed with different validation modules:

### Composition Order

1. `base.sh.j2` — Always included (Spack installation, logging, color output)
2. `python-validation.sh.j2` — Python version validation (if requested)
3. `cpp-validation.sh.j2` — C++ compiler validation (if requested)

### Validation Modules

Validation modules are **opt-in**. Templates must explicitly declare which modules they need in `template-meta.toml`:

```toml
[environment.validation]
modules = ["python-validation"]  # or ["python-validation", "cpp-validation"]
```

### Example Compositions

| Template | Modules | Result |
|----------|---------|--------|
| simple-python-1 | `[]` | Base only |
| mcp-server-python | `["python-validation"]` | Base + Python |
| simple-cpp23 | `["cpp-validation"]` | Base + C++ |
| nanobind-cpp23-poetry | `["python-validation", "cpp-validation"]` | Base + Python + C++ |

## Adding a New Template

### Simple Template

1. Create the template file (e.g., `my-template.sh.j2`)
2. Register in `SharedTemplateManager.AVAILABLE_TEMPLATES`:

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

### Modular Template

1. Create a directory (e.g., `my-script/`)
2. Add `base.sh.j2` with common functionality
3. Add validation modules (e.g., `my-validation.sh.j2`)
4. Add `main_fragments/` with main() contributions
5. Update `ModularScriptComposer.COMPOSITION_ORDER`
6. Register in `SharedTemplateManager.AVAILABLE_TEMPLATES` with `is_modular=True`

## Template Context

Templates have access to:

- `cookiecutter` — Dict of cookiecutter variables
- `toolchain` — Toolchain configuration from template-meta.toml
- Any `extra_context` provided during rendering

Example template:

```jinja2
#!/usr/bin/env bash
# Project: {{ cookiecutter.project_name }}
# Python: {{ cookiecutter._python_version }}

{% if "spack" in toolchain.package_managers %}
source scripts/spack-ensure.sh
{% endif %}
```

## Guidelines

- Use templates for files that need **parameterization**
- For identical files, use `shared-scripts/` or `shared-configs/` instead
- Keep templates focused and well-documented
- Test templates with different context combinations
