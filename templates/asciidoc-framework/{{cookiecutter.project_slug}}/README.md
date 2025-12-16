# {{ cookiecutter.project_title }}

{{ cookiecutter.project_description }}

This project is generated from the "asciidoc-framework" Cookiecutter template. It scaffolds an AsciiDoc documentation workspace with a reproducible toolchain, offline diagram support, and a consistent set of just recipes.

- Primary docs entrypoint: docs/index.adoc
- Central attributes: docs/includes/attributes.adoc
- PDF and HTML builds are supported; PDF is the default/mandatory output.

## Quick start

1) Install toolchain via mise and gems via Bundler:

```bash
mise trust -y .
mise install
just setup
```

2) Build outputs:

```bash
# Build PDF (default) and HTML
just build

# Or build individually
just build-pdf
just build-html
```

3) Preview locally (HTML):

```bash
just serve
```

4) Optional: Run lightweight checks:

```bash
just lint
just check   # lint + build
```

## Development workflow

- Manage runtimes with mise (.mise.toml pins Ruby and related tooling as needed).
- Gems are installed in an isolated vendor/bundle directory and invoked with bundle exec from the provided scripts.
- Complex shell logic is delegated to scripts/:
  - build-html.sh / build-pdf.sh
  - serve.sh / watch.sh
  - setup.sh
  - lint.sh / check.sh

The justfile recipes call these scripts to keep commands maintainable and consistent.

## Pre-commit integration (optional)

If you enable pre-commit (initialize_precommit = "y" during generation) and initialize a Git repository, you can install hooks:

```bash
pre-commit install --install-hooks
just validate
```

This will run formatting and quick lint checks over the repository and then perform a build to ensure the documentation compiles.

## Project structure

- docs/
  - index.adoc               # Main document
  - includes/
    - attributes.adoc        # Shared attributes (revdate, icons, stem, etc.)
  - images/                  # Place images and diagrams here (kept in VCS via .gitkeep)
- scripts/
  - setup.sh, build-*.sh, serve.sh, watch.sh, lint.sh, check.sh
- justfile                   # Primary interface for common tasks
- mise.toml                  # Toolchain pinning (Ruby, etc.)
- typos.toml                 # Example typo checker configuration (adjust as desired)
- .editorconfig              # Consistent editor settings

## Notes

- Diagrams render offline via asciidoctor-diagram; no external services (e.g., Kroki) are required.
- Ensure any diagram backends you choose (e.g., PlantUML, Graphviz) are available locally. The template prefers provisioning via mise when possible.

## References

- AsciiDoc syntax quick reference: https://docs.asciidoctor.org/asciidoc/latest/syntax-quick-reference/
- AsciiMath reference: https://asciimath.org/
- Asciidoctor PDF: https://docs.asciidoctor.org/pdf-converter/latest/
- Asciidoctor Diagram: https://github.com/asciidoctor/asciidoctor-diagram