"""E2E tests for the CounterButton component."""

from __future__ import annotations

from typing import TYPE_CHECKING

from playwright.sync_api import expect

if TYPE_CHECKING:
    from playwright.sync_api import Page

    from .shared.streamlit_runner import StreamlitRunner


class TestCounterButtonBasic:
    """Test basic CounterButton functionality."""

    def test_renders_with_correct_label(
        self,
        app_page: Page,
        streamlit_app: StreamlitRunner,  # noqa: ARG002
    ) -> None:
        """Component should render with the correct label text."""
        # The basic button has label "Click me!"
        button = app_page.get_by_role("button", name="Click me!")
        expect(button).to_be_visible()

    def test_displays_initial_count(
        self,
        app_page: Page,
        streamlit_app: StreamlitRunner,  # noqa: ARG002
    ) -> None:
        """Component should display the initial count value."""
        # The page shows "Button clicked **0** times" initially
        expect(app_page.get_by_text("Button clicked 0 times")).to_be_visible()

    def test_increments_count_on_click(
        self,
        app_page: Page,
        streamlit_app: StreamlitRunner,  # noqa: ARG002
    ) -> None:
        """Clicking the button should increment the count."""
        button = app_page.get_by_role("button", name="Click me!")
        button.click()

        # Wait for Streamlit to rerun and update
        app_page.wait_for_timeout(500)

        expect(app_page.get_by_text("Button clicked 1 times")).to_be_visible()

    def test_button_badge_updates_on_click(
        self,
        app_page: Page,
        streamlit_app: StreamlitRunner,  # noqa: ARG002
    ) -> None:
        """The button's badge (count display) should update after clicking.

        This test verifies the button's internal badge text updates,
        not just the Python-side text. This catches bugs where the
        component state is correct but the display data is stale.
        """
        # Find the button and verify initial badge shows 0
        button = app_page.get_by_role("button", name="Click me!")

        # Verify the button's aria-label shows the initial count
        # The aria-label is set in the frontend and includes the count
        expect(button).to_have_attribute("aria-label", "Click me!, clicked 0 times")

        # Click the button
        button.click()
        app_page.wait_for_timeout(500)

        # After clicking, the aria-label should update to show 1
        expect(button).to_have_attribute("aria-label", "Click me!, clicked 1 times")

        # Click again to verify it continues to update
        button.click()
        app_page.wait_for_timeout(500)

        expect(button).to_have_attribute("aria-label", "Click me!, clicked 2 times")


class TestCounterButtonWithInitialValue:
    """Test CounterButton with custom initial value."""

    def test_displays_custom_initial_value(
        self,
        app_page: Page,
        streamlit_app: StreamlitRunner,  # noqa: ARG002
    ) -> None:
        """Component should display the custom initial value."""
        # The "Start from 10" button section
        expect(app_page.get_by_text("Count: 10")).to_be_visible()


class TestCounterButtonColorVariants:
    """Test CounterButton color variants."""

    def test_all_color_variants_render(
        self,
        app_page: Page,
        streamlit_app: StreamlitRunner,  # noqa: ARG002
    ) -> None:
        """All color variant buttons should be visible."""
        expect(app_page.get_by_role("button", name="Primary")).to_be_visible()
        expect(app_page.get_by_role("button", name="Secondary")).to_be_visible()
        expect(app_page.get_by_role("button", name="Success")).to_be_visible()
        expect(app_page.get_by_role("button", name="Danger")).to_be_visible()


class TestCounterButtonSizeVariants:
    """Test CounterButton size variants."""

    def test_all_size_variants_render(
        self,
        app_page: Page,
        streamlit_app: StreamlitRunner,  # noqa: ARG002
    ) -> None:
        """All size variant buttons should be visible."""
        expect(app_page.get_by_role("button", name="Small")).to_be_visible()
        expect(app_page.get_by_role("button", name="Medium")).to_be_visible()
        expect(app_page.get_by_role("button", name="Large")).to_be_visible()


class TestCounterButtonDisabled:
    """Test CounterButton disabled state."""

    def test_disabled_button_is_visible(
        self,
        app_page: Page,
        streamlit_app: StreamlitRunner,  # noqa: ARG002
    ) -> None:
        """Disabled button should be visible."""
        button = app_page.get_by_role("button", name="Disabled")
        expect(button).to_be_visible()

    def test_disabled_button_cannot_be_clicked(
        self,
        app_page: Page,
        streamlit_app: StreamlitRunner,  # noqa: ARG002
    ) -> None:
        """Disabled button should not increment count when clicked."""
        button = app_page.get_by_role("button", name="Disabled")
        expect(button).to_be_disabled()

        # The count should remain 0
        expect(app_page.get_by_text("Count (won't change): 0")).to_be_visible()


class TestMultipleComponents:
    """Test multiple CounterButton instances."""

    def test_independent_state(
        self,
        app_page: Page,
        streamlit_app: StreamlitRunner,  # noqa: ARG002
    ) -> None:
        """Each button instance should maintain independent state."""
        # Scroll to Color Variants section first
        app_page.get_by_text("Color Variants").scroll_into_view_if_needed()
        app_page.wait_for_timeout(500)

        # Click the Primary button
        primary_button = app_page.get_by_role("button", name="Primary")
        primary_button.click()
        app_page.wait_for_timeout(1000)  # Wait longer for Streamlit rerun

        # Click the Secondary button twice
        secondary_button = app_page.get_by_role("button", name="Secondary")
        secondary_button.click()
        app_page.wait_for_timeout(1000)
        secondary_button.click()
        app_page.wait_for_timeout(1000)

        # Verify counts are independent by checking button aria-labels
        # This is more reliable than checking Python-side captions
        expect(primary_button).to_have_attribute("aria-label", "Primary, clicked 1 times")
        expect(secondary_button).to_have_attribute("aria-label", "Secondary, clicked 2 times")
