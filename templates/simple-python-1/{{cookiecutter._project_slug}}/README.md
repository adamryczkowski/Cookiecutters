# {{cookiecutter.project_name}}

{{cookiecutter.project_description}}

## Features

- Spack-based system dependency management (Python runtime)
- Poetry-based Python dependency management and packaging
- Prek hooks (formatting, linting, security, type-checking, tests)
- Justfile with common developer tasks
- Pytest with coverage
- Docs scaffold in `docs/`

## Requirements

- Git (for Spack installation if not present)
- just (command runner)

The following are managed automatically by Spack (installed on first `just setup`):
- Python {{cookiecutter._python_version}}+

The following are installed via pipx/pip:
- Poetry 2.x
- prek

## Quickstart

Initialize the development environment:

```bash
just setup
```

Run tests with coverage:

```bash
just test
```

Run all prek hooks on all files:

```bash
just validate
```

Build a wheel in `dist/`:

```bash
just package
```

Clean build and temp artifacts:

```bash
just clean
```

## Spack Integration

This project uses [Spack](https://spack.io/) to manage system-level dependencies (like the Python interpreter). Spack is automatically installed to `~/.local/share/spack` if not already available.

To manually activate the Spack environment:

```bash
source .spack-activate.sh
```
{% if cookiecutter._use_direnv == 'y' %}

## Automatic Environment Activation (direnv)

This project includes a `.envrc` file for [direnv](https://direnv.net/) integration. When configured, direnv automatically activates the development environment when you enter the project directory.

### Setup

1. **Install direnv** (if not already installed):
   ```bash
   # Ubuntu/Debian
   sudo apt install direnv

   # macOS
   brew install direnv
   ```

2. **Hook direnv into your shell** (add to `~/.bashrc` or `~/.zshrc`):
   ```bash
   # For bash
   eval "$(direnv hook bash)"

   # For zsh
   eval "$(direnv hook zsh)"
   ```

3. **Restart your shell** or source your config file.

4. **Allow the .envrc file** (one-time per project):
   ```bash
   direnv allow
   ```

After setup, the environment will be automatically activated when you enter this directory and deactivated when you leave.
{% endif %}
## Upgrading Dependencies

The project provides recipes to upgrade various dependency categories. You can upgrade all dependencies at once or selectively upgrade specific categories.

### Upgrade all dependencies

To upgrade all project dependencies (Spack environment, Poetry packages, and pre-commit hooks):

```bash
just upgrade-dependencies
```

### Upgrade individual dependency categories

#### Spack dependencies

Re-concretizes and reinstalls the Spack environment to pick up updates within version constraints. This does not change pinned versions in `spack.yaml`; edit that file manually to upgrade major versions.

```bash
just upgrade-spack-dependencies
```

#### Poetry (pip) dependencies

Updates `pyproject.toml` dependencies to their latest compatible versions and regenerates the lock file:

```bash
just upgrade-pip-dependencies
```

> **Note:** This upgrades dependencies within their version constraints. To upgrade to a new major version, edit `pyproject.toml` first.

#### Prek hooks

Updates `.pre-commit-config.yaml` with the newest hook versions (pinned to commit hashes for reproducibility):

```bash
just upgrade-prek-dependencies
```

> **Note:** Upgrading prek hooks may introduce new linting rules that require code changes. Run `just validate` after upgrading to check for any issues.

## Project layout

```
{{cookiecutter.project_name}}/
├─ {{cookiecutter.package_name}}/
│  ├─ __init__.py
│  └─ core.py
├─ tests/
│  ├─ pytest.ini
│  └─ test-mock.py
├─ docs/
│  └─ README.md
├─ scripts/
│  └─ spack-ensure.sh
├─ .pre-commit-config.yaml
├─ .gitignore
├─ justfile
├─ pyproject.toml
├─ spack.yaml
└─ README.md
