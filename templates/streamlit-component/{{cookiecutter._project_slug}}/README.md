# {{ cookiecutter.project_name }}

{{ cookiecutter.project_description }}

## Features

- 🔢 **CounterButton** - A customizable button that tracks click counts
- 🎨 **Color Variants** - Primary, secondary, success, and danger styles
- 📏 **Size Variants** - Small, medium, and large sizes
- ♿ **Accessible** - Proper ARIA labels and keyboard support
- 🎬 **Animated** - Smooth click animations (respects `prefers-reduced-motion`)

## Installation

```bash
pip install {{ cookiecutter.package_name }}
```

Or install from source:

```bash
git clone https://github.com/{{ cookiecutter.github_username }}/{{ cookiecutter._project_slug }}.git
cd {{ cookiecutter._project_slug }}
just setup
```

## Quick Start

```python
import streamlit as st
from {{ cookiecutter.package_name }} import counter_button

# Basic usage
count = counter_button(label="Click me!", key="my_counter")
st.write(f"Button clicked {count} times")

# With styling
count = counter_button(
    label="Styled button",
    color="success",  # "primary" | "secondary" | "success" | "danger"
    size="large",     # "small" | "medium" | "large"
    key="styled",
)
```

## API Reference

### `counter_button`

```python
counter_button(
    label: str = "Click",
    *,
    initial_value: int = 0,
    color: Literal["primary", "secondary", "success", "danger"] = "primary",
    size: Literal["small", "medium", "large"] = "medium",
    disabled: bool = False,
    key: str | None = None,
) -> int
```

**Parameters:**

| Parameter       | Type          | Default     | Description                 |
| --------------- | ------------- | ----------- | --------------------------- |
| `label`         | `str`         | `"Click"`   | Button label text           |
| `initial_value` | `int`         | `0`         | Initial counter value       |
| `color`         | `str`         | `"primary"` | Button color variant        |
| `size`          | `str`         | `"medium"`  | Button size variant         |
| `disabled`      | `bool`        | `False`     | Whether button is disabled  |
| `key`           | `str \| None` | `None`      | Unique key for component    |

**Returns:** `int` - The current click count

## Development

### Prerequisites

- Python {{ cookiecutter._python_version }}+
- [Poetry](https://python-poetry.org/)
- [just](https://github.com/casey/just)

### Setup

```bash
just setup
```

### Run Example App

```bash
just dev-app
```

### Run Tests

```bash
just test
```

### Code Quality

```bash
just validate
```

## Project Structure

```text
{{ cookiecutter._project_slug }}/
├── {{ cookiecutter.package_name }}/     # Python package
│   ├── __init__.py
│   ├── component.py                     # Main component
│   └── frontend/                        # Frontend assets
├── tests/                               # Python tests
│   ├── unit/
│   └── integration/
├── example_app/                         # Demo Streamlit app
│   └── app.py
├── pyproject.toml                       # Project configuration
├── justfile                             # Development commands
└── README.md
```

## Built With

- [Streamlit](https://streamlit.io) - The app framework
- [Streamlit V2 Component API][v2-api] - Custom component framework

[v2-api]: https://docs.streamlit.io/develop/api-reference/custom-components

## License

MIT License - see [LICENSE](LICENSE) for details.

## Author

{{ cookiecutter.author_name }} <{{ cookiecutter.author_email }}>
