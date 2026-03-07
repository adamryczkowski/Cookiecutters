# Tool Provisioning Architecture

## Overview

This document describes the architecture for tool provisioning in cookiecutter templates. The system uses a **tiered approach** where system-installed tools are preferred over Spack-managed tools, with Spack serving as a **last-resort provisioning engine**.

## Design Goals

1. **Minimize build times** - Use already-installed tools when possible
2. **Reproducibility** - Ensure consistent tool versions across environments
3. **Flexibility** - Support both system tools and Spack-managed tools
4. **Simplicity** - Reduce complexity in generated projects
5. **Skip Spack when possible** - If all tools are satisfied by system PATH, skip Spack entirely

## Tool Classification

Tools are classified into two categories:

### 1. Endpoint Tools

Endpoint tools are **not dependencies of other Spack packages**. They are used directly by the project but don't affect the build of other tools.

Examples:
- `node-js` - Used for JavaScript/TypeScript projects
- `ruby` - Used for documentation (Asciidoctor)
- `plantuml` - Used for diagram generation

**Behavior**: For endpoint tools, the system prefers system PATH versions over Spack-installed versions, as long as the version satisfies the constraint.

### 2. Dependency Tools

Dependency tools are **used by Spack to build other packages**. Their versions affect the build of other tools in the dependency chain.

Examples:
- `gcc` / `llvm` - Compilers used to build other packages
- `python` - Used as a build dependency for many packages
- `cmake` - Used to configure builds

**Behavior**: For dependency tools, the system prefers Spack-installed versions to ensure consistency in the Spack environment.

## Version Selection Algorithm

### Phase 1: Template Instantiation

When a template is instantiated, the `template-versions` command selects versions for all tools:

```
┌─────────────────────────────────────────────────────────────────┐
│                    Version Selection Flow                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  For each tool in cookiecutter.json:                            │
│                                                                  │
│  1. Read default version and flags                              │
│     └─ _node_version: "24.2.0"                                  │
│     └─ _node_use_system: true  (endpoint tool)                  │
│                                                                  │
│  2. Discover available versions from all sources:               │
│     ├─ system_path (e.g., mise, nvm, brew, system packages)     │
│     ├─ spack_installed                                          │
│     ├─ spack_buildcache                                         │
│     ├─ spack_repository                                         │
│     └─ brew (Homebrew formulae)                                 │
│                                                                  │
│  3. Filter by version constraint (>= default version)           │
│                                                                  │
│  4. Select best version based on tool type:                     │
│                                                                  │
│     IF endpoint tool (use_system = true):                       │
│     ├─ Prefer: system_path (highest compatible)                 │
│     ├─ Then: spack_installed                                    │
│     ├─ Then: spack_buildcache                                   │
│     └─ Last: spack_repository (safe version)                    │
│                                                                  │
│     IF dependency tool (use_system = false):                    │
│     ├─ Prefer: spack_installed                                  │
│     ├─ Then: spack_buildcache                                   │
│     ├─ Then: system_path                                        │
│     └─ Last: spack_repository (safe version)                    │
│                                                                  │
│  5. Output selected version and source                          │
│     └─ _node_version=25.2.1 _node_source=system_path            │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Phase 2: Project Setup (spack-ensure.sh)

When the generated project runs `just install-deps`, the `spack-ensure.sh` script:

```
┌─────────────────────────────────────────────────────────────────┐
│                    Project Setup Flow                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  1. Create deps/bin directory for tool symlinks                 │
│                                                                  │
│  2. For each tool:                                              │
│                                                                  │
│     IF source = system_path:                                    │
│     ├─ Verify tool is still available in PATH                   │
│     ├─ Verify version still satisfies constraint                │
│     ├─ Create symlink: deps/bin/node -> /path/to/node           │
│     └─ Skip Spack installation for this tool                    │
│                                                                  │
│     IF source = spack_installed or spack_buildcache:            │
│     ├─ Add to spack.yaml specs                                  │
│     └─ Install via Spack                                        │
│                                                                  │
│     IF source = spack_repository:                               │
│     ├─ Add to spack.yaml specs                                  │
│     └─ Build from source via Spack                              │
│                                                                  │
│  3. Generate activation script                                  │
│     └─ Adds deps/bin and .spack-env/view/bin to PATH            │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Configuration

### Template Configuration (cookiecutter.json)

```json
{
  "_node_version": "24.2.0",
  "_node_use_system": true,
  "_node_source": "",

  "_gcc_version": "15.2.0",
  "_gcc_use_system": false,
  "_gcc_source": "",

  "_use_spack": true
}
```

### Output Variables

The `template-versions` command outputs additional variables:

- `_*_source`: The source of the selected version (`system_path`, `spack_installed`, `spack_buildcache`, `spack_repository`, or `default`)
- `_use_spack`: Boolean indicating whether Spack is needed for any tool

**Important**: When `_use_spack=false`, the generated project should:
1. Skip Spack environment setup entirely
2. Create `deps/bin` with symlinks to system tools
3. Use a simpler activation script that only adds `deps/bin` to PATH

### Decision Logic for `_use_spack`

```
_use_spack = false  # Start with assumption that Spack is not needed

for each tool:
    if tool.source in (spack_installed, spack_buildcache, spack_repository):
        _use_spack = true  # At least one tool requires Spack
        break
```

### Tool Metadata (template.toml - future)

```toml
[tools.node-js]
version = ">=24.2.0"
use_system = true
spack_package = "node-js"
description = "Node.js runtime for Slidev"

[tools.gcc]
version = ">=15"
use_system = false
spack_package = "gcc"
description = "C/C++ compiler"
```

## Version Compatibility Rules

Different tools have different compatibility rules:

| Tool | Compatibility Rule | Example |
|------|-------------------|---------|
| gcc, llvm, clang | Major version match | 15.x.x matches 15 |
| python | Major.minor match | 3.12.x matches 3.12 |
| node-js | Major version match | 25.x.x matches 25 |
| ruby | Major.minor match | 3.4.x matches 3.4 |
| openjdk | Major version match | 21.x.x matches 21 |
| cmake, ninja | Major.minor match | 3.28.x matches 3.28 |

## Safe Repository Version Selection

When falling back to Spack repository versions (which require building from source), the system avoids the newest versions that may lack checksums:

```
┌─────────────────────────────────────────────────────────────────┐
│              Safe Repository Version Selection                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  For major-version tools (node-js, gcc, llvm):                  │
│  ├─ Group versions by major version                             │
│  ├─ Skip the highest major group (may lack checksums)           │
│  └─ Return highest from second-highest major group              │
│                                                                  │
│  Example: node-js versions [25.2.1, 25.1.0, 24.2.0, 24.1.0]     │
│  ├─ Groups: {25: [25.2.1, 25.1.0], 24: [24.2.0, 24.1.0]}        │
│  ├─ Skip: 25.x (newest, may lack checksums)                     │
│  └─ Return: 24.2.0 (highest from 24.x)                          │
│                                                                  │
│  For major.minor tools (python, ruby):                          │
│  ├─ Group versions by major.minor                               │
│  ├─ Skip the highest major.minor group                          │
│  └─ Return highest from second-highest group                    │
│                                                                  │
│  Example: ruby versions [3.4.7, 3.4.5, 3.3.5, 3.3.4]            │
│  ├─ Groups: {3.4: [3.4.7, 3.4.5], 3.3: [3.3.5, 3.3.4]}          │
│  ├─ Skip: 3.4.x (newest, may lack checksums)                    │
│  └─ Return: 3.3.5 (highest from 3.3.x)                          │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Directory Structure

Generated projects will have:

```
project/
├── deps/
│   └── bin/           # Symlinks to system tools
│       ├── node -> /home/user/.local/share/mise/installs/node/25.2.1/bin/node
│       └── npm -> /home/user/.local/share/mise/installs/node/25.2.1/bin/npm
├── .spack-env/        # Spack environment (for Spack-managed tools)
│   └── view/
│       └── bin/       # Spack-installed tools
├── .spack-activate.sh # Activation script (adds both to PATH)
└── spack.yaml         # Spack environment definition
```

## Activation Script

The generated `.spack-activate.sh` will:

```bash
#!/bin/bash
# Add project-local tools to PATH
export PATH="$PROJECT_ROOT/deps/bin:$PATH"

# Add Spack environment view to PATH (if Spack tools are used)
if [ -d "$PROJECT_ROOT/.spack-env/view/bin" ]; then
    export PATH="$PROJECT_ROOT/.spack-env/view/bin:$PATH"
fi
```

## Benefits

1. **Faster setup** - No Spack builds when system tools are available
2. **Skip Spack entirely** - When all tools come from system PATH, no Spack overhead
3. **Flexibility** - Works with mise, nvm, pyenv, system packages
4. **Reproducibility** - Version constraints ensure compatibility
5. **Fallback** - Spack provides tools when system doesn't have them
6. **Isolation** - Project-local deps/bin avoids conflicts

## Migration Path

### Current State
- All tools managed by Spack
- System PATH tools ignored
- Spack builds required even when tools exist

### Target State
- Endpoint tools use system PATH when available
- Dependency tools use Spack for consistency
- Spack only builds what's missing

### Implementation Steps

1. Add `use_system` flag to tool requirements model
2. Update `auto_select` algorithm to respect the flag
3. Update `template-versions` CLI to output source info
4. Modify `spack-ensure.sh` to create symlinks for system tools
5. Update templates to mark endpoint tools appropriately
6. Add tests for the new behavior
