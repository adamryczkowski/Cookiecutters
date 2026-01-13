# Markdownlint Integration Report

**Date:** January 13, 2025
**Author:** Research conducted via web search and source code analysis

## Executive Summary

This report investigates the feasibility of adding markdownlint to the project validation process for cookiecutter templates. The investigation revealed that **markdownlint is already fully integrated** into both:

1. **The monorepo's validation workflow** via prek/pre-commit (excludes templates directory for the monorepo itself)
2. **All 10 cookiecutter templates** - each template includes markdownlint in its `.pre-commit-config.yaml` and has a `.markdownlint.yaml` configuration file

This report documents the current setup and provides recommendations for maintaining consistency.

## 1. Overview of Markdownlint

### 1.1 What is Markdownlint?

Markdownlint is a static analysis tool for Node.js that enforces standards and consistency for Markdown files. It provides:

- **60+ built-in rules** covering headings, lists, code blocks, links, tables, whitespace, and more
- **CommonMark and GitHub Flavored Markdown (GFM) support** including autolinks, tables, footnotes, and math syntax
- **Configurable rules** via YAML, JSON, or JavaScript configuration files
- **Inline configuration** via HTML comments to disable/enable rules per-file or per-line
- **Auto-fix capability** for many rules via the `--fix` flag
- **Custom rules support** for project-specific requirements

### 1.2 Key Components

| Component | Description | Version |
|-----------|-------------|---------|
| [markdownlint](https://github.com/DavidAnson/markdownlint) | Core library (Node.js) | v0.40.0 |
| [markdownlint-cli](https://github.com/igorshubovych/markdownlint-cli) | Traditional CLI | v0.47.0 |
| [markdownlint-cli2](https://github.com/DavidAnson/markdownlint-cli2) | Configuration-based CLI | v0.20.0 |
| [vscode-markdownlint](https://marketplace.visualstudio.com/items?itemName=DavidAnson.vscode-markdownlint) | VS Code extension | - |

### 1.3 Comparison with Other Markdown Linters

| Feature | markdownlint | remark-lint | mdl (Ruby) |
|---------|--------------|-------------|------------|
| Language | Node.js | Node.js | Ruby |
| Rules | 60+ | 80+ (plugins) | 40+ |
| Parser | micromark | remark | - |
| CommonMark | ✅ | ✅ | ✅ |
| GFM Support | ✅ | ✅ | Partial |
| Pre-commit | ✅ | ✅ | ✅ |
| Auto-fix | ✅ | ✅ | ❌ |
| Custom Rules | ✅ | ✅ | ✅ |

**Key Differences:**
- **markdownlint** is the most widely adopted (8.8k+ dependents for cli2), with excellent pre-commit integration
- **remark-lint** is more modular but requires more configuration
- **mdl** (Ruby) is the original inspiration but lacks auto-fix capability

## 2. Current Integration Status

### 2.1 Existing Configuration

The project **already has markdownlint integrated** via prek (pre-commit compatible):

**[`.pre-commit-config.yaml`](.pre-commit-config.yaml:51):**
```yaml
- repo: https://github.com/igorshubovych/markdownlint-cli
  rev: v0.47.0
  hooks:
    - id: markdownlint
      exclude: ^templates/
```

**[`.markdownlint.yaml`](.markdownlint.yaml:1):**
```yaml
# Disabled rules for documentation flexibility
MD013: false  # Line length
MD060: false  # Table column style
MD032: false  # Blank lines around lists
MD031: false  # Blank lines around fences
MD022: false  # Blank lines around headings
MD058: false  # Blank lines around tables
MD024: false  # Duplicate headings
MD034: false  # Bare URLs
MD040: false  # Fenced code without language
MD012: false  # Multiple blank lines
MD029: false  # Ordered list prefix
```

### 2.2 Validation Workflow (prek)

The project uses **prek** (v0.2.27), a Rust-based reimplementation of pre-commit that is:
- Fully compatible with `.pre-commit-config.yaml` format
- Faster and more disk-efficient than pre-commit
- Supports monorepo/workspace mode

Validation is triggered via:
```bash
just validate  # Runs format + all hooks
just format    # Runs formatting hooks only
```

### 2.3 Current Scope

| Scope | Validated | Notes |
|-------|-----------|-------|
| Root docs (`docs/*.md`, `README.md`) | ✅ | Full validation |
| Template markdown files (monorepo) | ❌ | Excluded via `^templates/` |
| Generated projects from templates | ✅ | Each template includes markdownlint |

### 2.4 Template Integration Status

All 10 cookiecutter templates include markdownlint in their pre-commit configuration:

| Template | Pre-commit Hook | Config File |
|----------|-----------------|-------------|
| asciidoc-framework | ✅ `markdownlint-cli` | `.markdownlint.yaml` |
| bash | ✅ `markdownlint-cli` | `.markdownlint.yaml` |
| complex-python-1 | ✅ `markdownlint-cli` | `.markdownlint.yaml` |
| flutter-cpp-ffi | ✅ `markdownlint-cli` | `.markdownlint.yaml` |
| mcp-server-python | ✅ `markdownlint-cli` | `.markdownlint.yaml` |
| nanobind-cpp23-poetry | ✅ `markdownlint-cli` | `.markdownlint.yaml` |
| simple-cpp23 | ✅ `markdownlint-cli` | `.markdownlint.yaml` |
| simple-python-1 | ✅ `markdownlint-cli` | `.markdownlint.yaml` |
| simple-rust | ✅ `markdownlint-cli` | `.markdownlint.yaml` |
| slidev-presentation | ✅ `markdownlint` (local) | `.markdownlint.json` |

**Common configuration across templates:**
```yaml
# Disabled rules for project documentation
MD013: false  # Line length
MD032: false  # Blank lines around lists
MD034: false  # Bare URLs
MD040: false  # Fenced code language requirement
```

## 3. Integration Options for Templates

### 3.1 Option A: Remove Template Exclusion (Simple)

**Approach:** Remove `exclude: ^templates/` from the markdownlint hook.

**Pros:**
- Zero configuration changes
- Immediate validation of all markdown files

**Cons:**
- Templates contain Jinja2 syntax (`{{ cookiecutter.* }}`) that may trigger false positives
- Some templates (e.g., slidev-presentation) have special markdown syntax

**Recommendation:** ❌ Not recommended without additional configuration.

### 3.2 Option B: Separate Configuration for Templates (Recommended)

**Approach:** Create a template-specific markdownlint configuration with relaxed rules.

**Implementation:**
1. Create `templates/.markdownlint.yaml` with template-specific rules
2. Add a separate hook entry for templates with different configuration

```yaml
# In .pre-commit-config.yaml
- repo: https://github.com/igorshubovych/markdownlint-cli
  rev: v0.47.0
  hooks:
    - id: markdownlint
      name: markdownlint (docs)
      exclude: ^templates/
    - id: markdownlint
      name: markdownlint (templates)
      files: ^templates/.*\.md$
      args: [--config, templates/.markdownlint.yaml]
```

**Template-specific configuration (`templates/.markdownlint.yaml`):**
```yaml
---
# Relaxed rules for cookiecutter templates
# Jinja2 syntax may trigger false positives

# Inherit from root config
default: true

# Disable rules that conflict with Jinja2/cookiecutter syntax
MD041: false  # First line should be heading (templates may have frontmatter)
MD033: false  # Inline HTML (Jinja2 looks like HTML)

# Keep structural rules enabled
MD001: true   # Heading increment
MD003: true   # Heading style
MD004: true   # Unordered list style
MD007: true   # Unordered list indentation
MD009: true   # Trailing spaces
MD010: true   # Hard tabs
MD047: true   # Single trailing newline
```

**Pros:**
- Validates templates with appropriate rules
- Avoids false positives from Jinja2 syntax
- Maintains consistency in documentation structure

**Cons:**
- Requires maintaining two configurations
- Some rules may still need fine-tuning

**Recommendation:** ✅ Recommended approach.

### 3.3 Option C: Use markdownlint-cli2 Instead

**Approach:** Migrate from markdownlint-cli to markdownlint-cli2 for better configuration.

**Pre-commit hook configuration:**
```yaml
- repo: https://github.com/DavidAnson/markdownlint-cli2
  rev: v0.20.0
  hooks:
    - id: markdownlint-cli2
```

**Benefits of markdownlint-cli2:**
- Configuration-based (prioritizes speed and simplicity)
- Supports `.markdownlint-cli2.jsonc` for glob patterns
- Better monorepo support with per-directory configs
- Docker image available for CI

**Example `.markdownlint-cli2.jsonc`:**
```jsonc
{
  "globs": ["**/*.md"],
  "ignores": ["node_modules/**"],
  "config": {
    "default": true,
    "MD013": false
  },
  "customRules": [],
  "fix": false
}
```

**Recommendation:** ⚠️ Consider for future migration, but not urgent.

## 4. Dependencies and Requirements

### 4.1 Node.js and npm

Markdownlint requires Node.js. Current options:

| Method | Pros | Cons |
|--------|------|------|
| System Node.js | Simple, no extra deps | Version may vary |
| prek `language: node` | Automatic management | Requires prek node support |
| npx | No installation needed | Slower first run |
| Docker | Isolated, reproducible | Requires Docker |

**Current Status:** prek handles Node.js hooks via its `language: node` support, which automatically manages the Node.js environment.

### 4.2 Pre-commit Hook Options

From [`markdownlint-cli2/.pre-commit-hooks.yaml`](ref/markdownlint-cli2/.pre-commit-hooks.yaml:1):

```yaml
- id: markdownlint-cli2
  language: node
  types: [markdown]

- id: markdownlint-cli2-docker
  language: docker_image
  entry: davidanson/markdownlint-cli2:v0.20.0

- id: markdownlint-cli2-rules-docker
  language: docker_image
  entry: davidanson/markdownlint-cli2-rules:v0.20.0
```

## 5. Benefits and Drawbacks

### 5.1 Benefits of Extending to Templates

| Benefit | Impact |
|---------|--------|
| **Consistent documentation** | All README.md files follow same standards |
| **Catch errors early** | Broken links, heading issues detected before generation |
| **Better accessibility** | Proper heading hierarchy (MD001) improves screen reader experience |
| **Reduced maintenance** | Automated checks vs manual review |
| **Template quality** | Generated projects start with well-formatted docs |

### 5.2 Potential Drawbacks

| Drawback | Mitigation |
|----------|------------|
| **False positives from Jinja2** | Use template-specific config with relaxed rules |
| **Slower validation** | Minimal impact (markdown linting is fast) |
| **Configuration complexity** | Use hierarchical configs (root + templates) |
| **Special markdown syntax** | Disable conflicting rules per-template if needed |

### 5.3 Template-Specific Considerations

| Template | Markdown Files | Special Considerations |
|----------|----------------|------------------------|
| simple-python-1 | README.md, docs/README.md | Standard markdown |
| complex-python-1 | README.md | Standard markdown |
| simple-cpp23 | README.md, TEMPLATE_FEATURES.md | Standard markdown |
| slidev-presentation | README.md, slides.md | Slidev frontmatter, slide separators |
| asciidoc-framework | README.md | Also has README.adoc |
| bash | README.md, TEMPLATE_FEATURES.md | Standard markdown |
| mcp-server-python | README.md | Standard markdown |

**Note:** The `slidev-presentation` template's `slides.md` uses special Slidev syntax (frontmatter, `---` separators) that may require additional rule exceptions.

## 6. Recommendations

### 6.1 Short-term (Immediate)

1. **Keep current setup** for root documentation
2. **Add template validation** using Option B (separate configuration)
3. **Create `templates/.markdownlint.yaml`** with relaxed rules for Jinja2 compatibility

### 6.2 Medium-term

1. **Test validation** on all template markdown files
2. **Fine-tune rules** based on false positive analysis
3. **Add per-template overrides** if needed (e.g., for slidev)

### 6.3 Long-term

1. **Consider migrating to markdownlint-cli2** for better configuration options
2. **Evaluate custom rules** for cookiecutter-specific patterns
3. **Add markdownlint to generated projects** via template hooks

## 7. Implementation Steps

### Step 1: Create Template Configuration

```bash
# Create template-specific markdownlint config
cat > templates/.markdownlint.yaml << 'EOF'
---
# Markdownlint configuration for cookiecutter templates
# Relaxed rules to accommodate Jinja2 syntax

# Disable rules that conflict with Jinja2/cookiecutter
MD013: false  # Line length (templates may have long Jinja2 expressions)
MD033: false  # Inline HTML (Jinja2 {{ }} looks like HTML to parser)
MD041: false  # First line heading (templates may have frontmatter)

# Keep important structural rules
MD001: true   # Heading levels increment
MD003: true   # Heading style consistency
MD009: true   # Trailing spaces
MD010: true   # Hard tabs
MD047: true   # Single trailing newline
EOF
```

### Step 2: Update Pre-commit Configuration

Add a second markdownlint hook for templates in [`.pre-commit-config.yaml`](.pre-commit-config.yaml:51):

```yaml
# After existing markdownlint hook
- id: markdownlint
  name: markdownlint (templates)
  files: ^templates/.*\.md$
  args: [--config, templates/.markdownlint.yaml]
```

### Step 3: Test and Validate

```bash
# Run validation on templates only
npx markdownlint-cli --config templates/.markdownlint.yaml "templates/**/*.md"

# Or via prek
just validate
```

## 8. Sources

1. [markdownlint npm package](https://www.npmjs.com/package/markdownlint) - Official npm documentation
2. [markdownlint-cli2 GitHub](https://github.com/DavidAnson/markdownlint-cli2) - CLI2 repository and pre-commit hooks
3. [markdownlint Rules](ref/markdownlint/doc/Rules.md) - Complete rules documentation (cloned to ref/)
4. [remark-lint comparison](https://github.com/remarkjs/remark-lint/blob/main/doc/comparison-to-markdownlint.md) - Comparison with remark-lint
5. [prek PyPI](https://pypi.org/project/prek/) - prek documentation and features
6. [pre-commit hooks](https://github.com/DavidAnson/markdownlint-cli2/blob/main/.pre-commit-hooks.yaml) - Pre-commit hook definitions

## 9. Conclusion

Markdownlint is already integrated into the project's validation workflow but currently excludes templates. Extending validation to templates is **feasible and recommended** using a separate configuration file with relaxed rules to accommodate Jinja2 syntax. The implementation is straightforward and provides significant benefits for template documentation quality.

The recommended approach (Option B) balances validation coverage with practical considerations for cookiecutter template syntax, ensuring that generated projects start with well-formatted documentation.
