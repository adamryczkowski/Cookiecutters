# {{ cookiecutter.project_name }}

A Slidev presentation-as-code template generated via Cookiecutter. This deck demonstrates core Slidev capabilities: Markdown-first authoring, themes, code highlighting, live editors, animations, math, and diagrams.

## Prerequisites

- Node.js >= 18
- pnpm

## Install

- `pnpm install`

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
- `just update-pre-commit` — bump hook revisions (no-op if not configured).

See the project justfile: [justfile](justfile).

## References

- [Slidev Guide](https://sli.dev/guide/)
- [Syntax Guide](https://sli.dev/guide/syntax)
- [Themes Gallery](https://sli.dev/resources/theme-gallery)
- [Slidev CLI (@slidev/cli)](https://www.npmjs.com/package/@slidev/cli)
- [Source (starter demo)](https://github.com/slidevjs/slidev/tree/main/demo/starter)
