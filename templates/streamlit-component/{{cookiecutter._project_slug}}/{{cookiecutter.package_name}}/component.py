"""Streamlit V2 custom component: CounterButton."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

import streamlit as st

if TYPE_CHECKING:
    from collections.abc import Callable

# CSS for the CounterButton component
_CSS = """
.counter-button {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    padding: 8px 16px;
    border: none;
    border-radius: 4px;
    font-family: inherit;
    font-weight: 500;
    cursor: pointer;
    transition: transform 0.1s ease, filter 0.2s ease;
    user-select: none;
}

.counter-button:hover:not(:disabled) {
    filter: brightness(1.1);
}

.counter-button:active:not(:disabled) {
    transform: scale(0.95);
}

.counter-button:disabled {
    opacity: 0.5;
    cursor: not-allowed;
}

/* Color variants */
.counter-button--primary {
    background-color: var(--st-primary-color, #ff4b4b);
    color: white;
}

.counter-button--secondary {
    background-color: var(--st-secondary-background-color, #f0f2f6);
    color: var(--st-text-color, #262730);
}

.counter-button--success {
    background-color: #28a745;
    color: white;
}

.counter-button--danger {
    background-color: #dc3545;
    color: white;
}

/* Size variants */
.counter-button--small {
    padding: 4px 8px;
    font-size: 12px;
}

.counter-button--medium {
    padding: 8px 16px;
    font-size: 14px;
}

.counter-button--large {
    padding: 12px 24px;
    font-size: 16px;
}

.counter-badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 20px;
    height: 20px;
    padding: 0 6px;
    border-radius: 10px;
    background-color: rgba(255, 255, 255, 0.2);
    font-size: 12px;
    font-weight: 600;
}

/* Respect reduced motion preference */
@media (prefers-reduced-motion: reduce) {
    .counter-button {
        transition: none;
    }
    .counter-button:active:not(:disabled) {
        transform: none;
    }
}
"""

# JavaScript for the CounterButton component
_JS = """
export default function(component) {
    const { data, setTriggerValue, parentElement } = component;

    // Extract props from data
    const label = data.label || "Click";
    const count = data.count || 0;
    const color = data.color || "primary";
    const size = data.size || "medium";
    const disabled = data.disabled || false;

    // Create button element
    const button = document.createElement("button");
    button.className = `counter-button counter-button--${color} counter-button--${size}`;
    button.disabled = disabled;
    button.setAttribute("aria-label", `${label}, clicked ${count} times`);

    // Create label span
    const labelSpan = document.createElement("span");
    labelSpan.textContent = label;
    button.appendChild(labelSpan);

    // Create count badge
    const badge = document.createElement("span");
    badge.className = "counter-badge";
    badge.textContent = count.toString();
    button.appendChild(badge);

    // Add click handler
    button.onclick = () => {
        if (!disabled) {
            setTriggerValue("clicked", count + 1);
        }
    };

    // Clear and append to parent
    parentElement.innerHTML = "";
    parentElement.appendChild(button);
}
"""

# HTML template for the component
_HTML = '<div class="counter-button-container"></div>'


# Register the component once at module load
# Note: st.components.v2 is not fully typed in Streamlit yet
_component = st.components.v2.component(  # type: ignore[attr-defined]
    "counter-button",
    html=_HTML,
    css=_CSS,
    js=_JS,
)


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

    current_count = st.session_state[state_key]

    # Callback to update count when button is clicked
    def on_click(new_count: int) -> int:
        st.session_state[state_key] = new_count
        return new_count

    # Mount the component (st.components.v2 is not fully typed)
    result = _component(  # pyright: ignore[reportUnknownVariableType]
        key=key,
        data={
            "label": label,
            "count": current_count,
            "color": color,
            "size": size,
            "disabled": disabled,
        },
        default={"clicked": current_count},
        on_clicked_change=on_click,
    )

    # Return the current count (st.components.v2 result is not fully typed)
    clicked: int | None = result.clicked  # type: ignore[union-attr]
    return (
        int(clicked)  # pyright: ignore[reportUnknownArgumentType]
        if clicked is not None
        else current_count
    )
