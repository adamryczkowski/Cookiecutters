"""Streamlit V2 custom component: CounterButton."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import streamlit as st

# Path to the built frontend assets
_FRONTEND_BUILD_DIR = Path(__file__).parent / "frontend"

# Register the component once at module load
# The js parameter uses a glob pattern to match the hashed output file
_component = st.components.v2.component(  # type: ignore[attr-defined]
    "{{ cookiecutter.package_name }}.counter-button",
    js=str(_FRONTEND_BUILD_DIR / "index-*.js"),
    html='<div class="react-root"></div>',
)


def _on_num_clicks_change(value: int) -> int:
    """Callback for when num_clicks changes in the frontend."""
    return value


def counter_button(
    label: str = "Click",
    *,
    initial_value: int = 0,
    color: Literal["primary", "secondary", "success", "danger"] = "primary",
    size: Literal["small", "medium", "large"] = "medium",
    disabled: bool = False,
    key: str | None = None,
) -> int:
    """Create a CounterButton component.

    A button that displays a click count and increments on each click.

    Parameters
    ----------
    label
        The button label text.
    initial_value
        Initial counter value.
    color
        Button color variant.
    size
        Button size variant.
    disabled
        Whether the button is disabled.
    key
        Unique key for the component instance.

    Returns
    -------
    int
        The current click count.
    """
    # Get current count from session state or use initial value
    state_key = f"counter_button_{key or 'default'}"
    if state_key not in st.session_state:
        st.session_state[state_key] = initial_value

    current_count: int = st.session_state[state_key]

    # Mount the component
    result = _component(  # pyright: ignore[reportUnknownVariableType]
        key=key,
        data={
            "label": label,
            "count": current_count,
            "color": color,
            "size": size,
            "disabled": disabled,
        },
        default={"num_clicks": current_count},
        on_num_clicks_change=_on_num_clicks_change,
    )

    # Update session state if the count changed
    new_count: int | None = result.num_clicks  # type: ignore[union-attr]
    if new_count is not None and new_count != current_count:
        st.session_state[state_key] = new_count
        return int(new_count)  # pyright: ignore[reportUnknownArgumentType]

    return current_count
