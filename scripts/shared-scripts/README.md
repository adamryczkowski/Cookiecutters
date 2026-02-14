# Shared Scripts

This directory contains shell scripts that are **identical** across multiple Cookiecutter templates. These scripts are copied to generated projects at generation time by `SharedScriptManager`.

## Available Scripts

| Script | Description |
|--------|-------------|
| `check-remote-ahead.sh` | Pre-commit hook to check if remote branch has commits not yet in local branch |
| `run-in-env.sh` | Wrapper script to run commands within the project environment |
| `mamba-ensure.sh` | Ensures mamba/micromamba is installed and environment is ready |
| `rust-ensure.sh` | Ensures Rust toolchain is installed and ready |

## Usage

These scripts are automatically copied by template hooks using `SharedScriptManager`:

```python
from cookiecutter_hooks.shared_scripts import SharedScriptManager

manager = SharedScriptManager(project_root)
manager.copy_files(["check-remote-ahead.sh", "run-in-env.sh"], "scripts")
```

## Adding a New Script

1. Add the script to this directory
2. Make it executable: `chmod +x script-name.sh`
3. Update `manifest.json` with the checksum (see below)
4. Register in `SharedScriptManager.AVAILABLE_SCRIPTS`

### Updating manifest.json

```bash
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

## Checksum Verification

The `manifest.json` file contains SHA-256 checksums for all scripts. This allows verification that copied scripts match the source:

```python
result = manager.verify_checksums()
print(result.valid)    # Scripts that match
print(result.invalid)  # Scripts that don't match
```

## Guidelines

- Scripts in this directory must be **identical** across all templates that use them
- If a script needs template-specific variations, use `shared-templates/` instead
- Keep scripts focused on a single responsibility
- Include clear comments explaining what the script does
