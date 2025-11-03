# {{cookiecutter.project_name}}

{{cookiecutter.project_description}}

## Features

- Poetry-based dependency management and packaging
- Pre-commit hooks (formatting, linting, security, type-checking, tests)
- Justfile with common developer tasks
- Pytest with coverage
- Docs scaffold in `docs/`

## Requirements

- Python {{cookiecutter.python_version}}+
- Poetry 2.x
- pre-commit
- just

## Quickstart

Initialize the development environment:

```bash
just setup
```

Run tests with coverage:

```bash
just test
```

Run all pre-commit hooks on all files:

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
├─ .pre-commit-config.yaml
├─ .gitignore
├─ justfile
├─ pyproject.toml
└─ README.md
