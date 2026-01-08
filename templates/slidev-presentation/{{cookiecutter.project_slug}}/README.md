# {{ cookiecutter.project_name }}

A Slidev presentation-as-code template generated via Cookiecutter. This deck demonstrates core Slidev capabilities: Markdown-first authoring, themes, code highlighting, live editors, animations, math, and diagrams.

## Prerequisites

- [mise](https://mise.jdx.dev/) (recommended) - manages Node.js and pnpm automatically
- Or: Node.js >= 18 and pnpm (if using Spack mode)

## Install

```bash
just setup
```

This will:

- Install Node.js and pnpm via mise (or use Spack if configured)
- Install npm dependencies
- Set up pre-commit hooks

## Develop

- Start dev server: `pnpm dev`

The entry file is [slides.md](slides.md).

## Build and Export

- Build SPA: `pnpm build`
- Export to PDF/PNG/PPTX: `pnpm export`

## Lint / Validate

If pre-commit is configured, run:

- `just validate`

## Just recipes

- `just setup` — print next steps, install pre-commit hooks if available.
- `just test` — lightweight smoke check for required files.
- `just validate` — run pre-commit on all files if configured.

See the project justfile: [justfile](justfile).

## Upgrading Dependencies

The project provides recipes to upgrade various dependency categories. You can upgrade all dependencies at once or selectively upgrade specific categories.

### Upgrade all dependencies

To upgrade all project dependencies (Spack environment, npm packages, and pre-commit hooks):

```bash
just upgrade-dependencies
```

### Upgrade individual dependency categories

#### mise dependencies (Node.js, pnpm)

Upgrades mise-managed tools (Node.js, pnpm) to their latest versions as specified in `mise.toml`:

```bash
just upgrade-mise-dependencies
```

> __Note:__ This is only applicable when not using Spack mode. Edit `mise.toml` to change version constraints.

#### Spack dependencies

Re-concretizes and reinstalls the Spack environment to pick up updates within version constraints. This does not change pinned versions in `spack.yaml`; edit that file manually to upgrade major versions.

```bash
just upgrade-spack-dependencies
```

> __Note:__ This is only applicable when using Spack mode.

#### npm/pnpm dependencies

Upgrades npm packages to their latest compatible versions:

```bash
just upgrade-npm-dependencies
```

> __Note:__ This upgrades dependencies within their version constraints. To upgrade to a new major version, edit `package.json` first.

#### Pre-commit hooks

Updates `.pre-commit-config.yaml` with the newest hook versions (pinned to commit hashes for reproducibility):

```bash
just upgrade-pre-commit-dependencies
```

> __Note:__ Upgrading pre-commit hooks may introduce new linting rules that require code changes. Run `just validate` after upgrading to check for any issues.

## References

- [Slidev Guide](https://sli.dev/guide/)
- [Syntax Guide](https://sli.dev/guide/syntax)
- [Themes Gallery](https://sli.dev/resources/theme-gallery)
- [Slidev CLI (@slidev/cli)](https://www.npmjs.com/package/@slidev/cli)
- [Source (starter demo)](https://github.com/slidevjs/slidev/tree/main/demo/starter)
