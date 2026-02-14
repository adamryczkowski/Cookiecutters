# Shared Configs

This directory contains static configuration files that are **identical** across multiple Cookiecutter templates. These files are copied to generated projects at generation time by `SharedConfigManager`.

## Available Configs

| Config | Description |
|--------|-------------|
| `poetry.toml` | Poetry configuration for in-project virtualenvs |

## Usage

These configs are automatically copied by template hooks using `SharedConfigManager`:

```python
from cookiecutter_hooks.shared_configs import SharedConfigManager

manager = SharedConfigManager(project_root)
manager.copy_file("poetry.toml", ".")
```

## Adding a New Config

1. Add the config file to this directory
2. Register in `SharedConfigManager.AVAILABLE_CONFIGS`

```python
# In shared_configs.py
AVAILABLE_CONFIGS: ClassVar[dict[str, str]] = {
    "poetry.toml": "Poetry configuration for in-project virtualenvs",
    "my-config.toml": "Description of my config",  # ADD THIS
}
```

## Guidelines

- Configs in this directory must be **identical** across all templates that use them
- If a config needs template-specific variations, use `shared-templates/` instead
- Unlike scripts, config files are NOT made executable after copying
