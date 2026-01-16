"""Streamlit V2 custom component: CounterButton."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

import streamlit as st

if TYPE_CHECKING:
    from collections.abc import Mapping

# CSS to make the component fill its container
_COMPONENT_CSS = """
.react-root {
    width: 100%;
    height: 100%;
    display: flex;
}
"""

# Register the component once at module load
# The js parameter uses a glob pattern to match the hashed output file
# The asset_dir is configured in this package's pyproject.toml
_component = st.components.v2.component(  # type: ignore[attr-defined]
    "{{ cookiecutter.package_name }}.counter-button",
    js="index-*.js",
    css=_COMPONENT_CSS,
    html='<div class="react-root"></div>',
)


def _on_num_clicks_change() -> None:
    """Callback for when num_clicks changes in the frontend.

    V2 API: This callback is invoked when the frontend updates the state.
    The actual value is accessed from the component result, not passed here.
    """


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
    # Determine width based on size
    width_map = {"small": 160, "medium": 200, "large": 240}
    component_width = width_map.get(size, 200)

    # Use session state to track the current count for this component
    # This allows us to pass the current count to the frontend on each render
    state_key = f"_counter_button_{key}" if key else "_counter_button_default"
    if state_key not in st.session_state:
        st.session_state[state_key] = initial_value

    current_count = st.session_state[state_key]

    # Mount the component - V2 API returns a dict-like object
    result: Mapping[str, Any] = _component(  # type: ignore[assignment]
        key=key,
        data={
            "label": label,
            "count": current_count,  # Pass current count, not initial_value
            "color": color,
            "size": size,
            "disabled": disabled,
        },
        default={"num_clicks": current_count},
        width=component_width,
        on_num_clicks_change=_on_num_clicks_change,
    )

    # Access the click count from the result
    # The result is a dict-like object with the state fields
    num_clicks = result.get("num_clicks", current_count)
    new_count = int(num_clicks) if num_clicks is not None else current_count

    # Update session state if the count changed
    if new_count != current_count:
        st.session_state[state_key] = new_count

    return new_count
