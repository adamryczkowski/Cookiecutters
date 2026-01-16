#!/usr/bin/env python3
"""Interactive demo script for the CounterButton component.

This script launches the Streamlit example app and opens a browser to showcase
the component in action. It reuses the shared StreamlitRunner infrastructure
from the E2E tests for DRY consistency.

Usage:
    poetry run python scripts/run_demo.py [--headless] [--auto-click]

Options:
    --headless    Run in headless mode (no visible browser)
    --auto-click  Automatically click buttons to demonstrate functionality
"""

from __future__ import annotations

import argparse
import sys
import webbrowser
from pathlib import Path

# Add project root to path for imports
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from e2e_playwright.shared import EXAMPLE_APP, StreamlitRunner  # noqa: E402


def run_demo(*, headless: bool = False, auto_click: bool = False) -> None:
    """Run the interactive demo.

    Parameters
    ----------
    headless
        If True, don't open a browser window (useful for CI).
    auto_click
        If True, use Playwright to automatically click buttons
        to demonstrate the component functionality.
    """
    print("🚀 Starting CounterButton Demo...")
    print(f"   App: {EXAMPLE_APP}")

    with StreamlitRunner(EXAMPLE_APP) as runner:
        print(f"✅ Streamlit server running at: {runner.server_url}")

        if auto_click:
            _run_automated_demo(runner.server_url, headless=headless)
        else:
            if not headless:
                print("🌐 Opening browser...")
                webbrowser.open(runner.server_url)

            print("\n" + "=" * 60)
            print("Demo is running! Press Ctrl+C to stop.")
            print("=" * 60 + "\n")

            try:
                # Keep the server running until interrupted
                while True:
                    import time

                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n\n👋 Stopping demo...")


def _run_automated_demo(server_url: str, *, headless: bool = False) -> None:
    """Run an automated demo using Playwright.

    This demonstrates the component by automatically clicking buttons
    and showing the state changes.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("❌ Playwright not installed. Run: just install-playwright")
        print("   Falling back to manual demo mode...")
        webbrowser.open(server_url)
        return

    print("🎭 Running automated demo with Playwright...")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        page = browser.new_page()

        # Navigate to the app
        page.goto(server_url)
        page.wait_for_selector('[data-testid="stAppViewContainer"]', timeout=10000)
        page.wait_for_timeout(1000)

        print("\n📍 Demo Steps:")
        print("-" * 40)

        # Step 1: Click the basic button
        print("1. Clicking 'Click me!' button...")
        button = page.get_by_role("button", name="Click me!")
        for i in range(3):
            button.click()
            page.wait_for_timeout(500)
            print(f"   → Click {i + 1}: Counter updated")

        # Step 2: Click color variant buttons
        print("\n2. Testing color variants...")
        for color in ["Primary", "Secondary", "Success", "Danger"]:
            btn = page.get_by_role("button", name=color)
            btn.click()
            page.wait_for_timeout(300)
            print(f"   → Clicked {color} button")

        # Step 3: Click size variant buttons
        print("\n3. Testing size variants...")
        for size in ["Small", "Medium", "Large"]:
            btn = page.get_by_role("button", name=size)
            btn.click()
            page.wait_for_timeout(300)
            print(f"   → Clicked {size} button")

        # Step 4: Verify disabled button
        print("\n4. Verifying disabled button...")
        disabled_btn = page.get_by_role("button", name="Disabled")
        if disabled_btn.is_disabled():
            print("   ✅ Disabled button is correctly disabled")
        else:
            print("   ❌ Disabled button should be disabled!")

        print("\n" + "=" * 40)
        print("✅ Automated demo complete!")
        print("=" * 40)

        if not headless:
            print("\nBrowser will stay open. Press Ctrl+C to close.")
            try:
                while True:
                    page.wait_for_timeout(1000)
            except KeyboardInterrupt:
                pass

        browser.close()


def main() -> None:
    """Parse arguments and run the demo."""
    parser = argparse.ArgumentParser(
        description="Run an interactive demo of the CounterButton component.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run without opening a browser window",
    )
    parser.add_argument(
        "--auto-click",
        action="store_true",
        help="Automatically click buttons to demonstrate functionality",
    )

    args = parser.parse_args()
    run_demo(headless=args.headless, auto_click=args.auto_click)


if __name__ == "__main__":
    main()
