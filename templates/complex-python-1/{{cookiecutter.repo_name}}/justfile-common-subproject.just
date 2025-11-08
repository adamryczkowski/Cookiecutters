install-pipx:
    #!/usr/bin/env bash
    set -euo pipefail
    if ! command -v pipx &> /dev/null; then
      echo "pipx is not installed. It is recommended to install pipx using `pip install pipx`.";
      exit 1
    fi

install-poetry: install-pipx
    #!/usr/bin/env bash
    set -euo pipefail
    if ! command -v poetry &> /dev/null; then
      echo "Installing Poetry using pipx..."
      pipx install poetry
    else
      echo "Poetry is already installed."
    fi

install-coverage: install-pipx
    #!/usr/bin/env bash
    set -euo pipefail
    if ! command -v coverage &> /dev/null; then
      echo "Installing Coverage using pipx..."
      pipx install coverage
    else
      echo "Coverage is already installed."
    fi

# Updates all dependencies and installs code into the python environment
install-code: install-poetry
    #!/usr/bin/env bash
    set -euo pipefail
    poetry install --with testing

# Updates all project's dependencies using poetry
upgrade-all-dependencies: install-poetry
    #!/usr/bin/env bash
    set -euo pipefail
    poetry update

# Runs pytest with coverage
test: install-code install-coverage
    #!/usr/bin/env bash
    set -euo pipefail
    set -x
    echo "Running tests with coverage in directory: $(pwd)"
    if [[ -z "${ENV:-}" ]] && [ -f .env ]; then
        source .env
    fi

    poetry run coverage  run --source . --omit 'tests/*' -m pytest -W error::RuntimeWarning
    poetry run coverage report -m
