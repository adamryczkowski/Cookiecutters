"""Example Streamlit app demonstrating the CounterButton component."""

import streamlit as st

from {{ cookiecutter.package_name }} import counter_button

st.set_page_config(
    page_title="{{ cookiecutter.project_name }} Demo",
    page_icon="🔢",
    layout="centered",
)

st.title("🔢 CounterButton Demo")
st.markdown("A custom Streamlit V2 component that counts button clicks.")

st.divider()

# Basic usage
st.header("Basic Usage")
count = counter_button(label="Click me!", key="basic")
st.write(f"Button clicked **{count}** times")

st.divider()

# With initial value
st.header("With Initial Value")
count2 = counter_button(label="Start from 10", initial_value=10, key="initial")
st.write(f"Count: **{count2}**")

st.divider()

# Color variants
st.header("Color Variants")
cols = st.columns(4)

with cols[0]:
    c1 = counter_button(label="Primary", color="primary", key="primary")
    st.caption(f"Count: {c1}")

with cols[1]:
    c2 = counter_button(label="Secondary", color="secondary", key="secondary")
    st.caption(f"Count: {c2}")

with cols[2]:
    c3 = counter_button(label="Success", color="success", key="success")
    st.caption(f"Count: {c3}")

with cols[3]:
    c4 = counter_button(label="Danger", color="danger", key="danger")
    st.caption(f"Count: {c4}")

st.divider()

# Size variants
st.header("Size Variants")
size_cols = st.columns(3)

with size_cols[0]:
    s1 = counter_button(label="Small", size="small", key="small")
    st.caption(f"Count: {s1}")

with size_cols[1]:
    s2 = counter_button(label="Medium", size="medium", key="medium")
    st.caption(f"Count: {s2}")

with size_cols[2]:
    s3 = counter_button(label="Large", size="large", key="large")
    st.caption(f"Count: {s3}")

st.divider()

# Disabled state
st.header("Disabled State")
disabled_count = counter_button(label="Disabled", disabled=True, key="disabled")
st.write(f"Count (won't change): **{disabled_count}**")

st.divider()

# Footer
st.markdown("---")
st.markdown(
    "Built with [Streamlit](https://streamlit.io) using the V2 Component API."
)
