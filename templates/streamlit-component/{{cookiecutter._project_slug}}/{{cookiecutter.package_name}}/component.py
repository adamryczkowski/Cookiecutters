"""Streamlit V2 custom component: CounterButton."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

import streamlit as st

if TYPE_CHECKING:
    from collections.abc import Mapping

# Path to the built frontend assets
_FRONTEND_BUILD_DIR = Path(__file__).parent / "frontend"

# Register the component once at module load
# The js parameter uses a glob pattern to match the hashed output file
_component = st.components.v2.component(  # type: ignore[attr-defined]
    "{{ cookiecutter.package_name }}.counter-button",
    js=str(_FRONTEND_BUILD_DIR / "index-*.js"),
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
    # Mount the component - V2 API returns a dict-like object
    result: Mapping[str, Any] = _component(  # type: ignore[assignment]
        key=key,
        data={
            "label": label,
            "count": initial_value,
            "color": color,
            "size": size,
            "disabled": disabled,
        },
        default={"num_clicks": initial_value},
        on_num_clicks_change=_on_num_clicks_change,
    )

    # Access the click count from the result
    # The result is a dict-like object with the state fields
    num_clicks = result.get("num_clicks", initial_value)
    return int(num_clicks) if num_clicks is not None else initial_value
