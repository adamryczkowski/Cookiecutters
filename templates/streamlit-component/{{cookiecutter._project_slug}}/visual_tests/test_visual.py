"""Visual regression tests for CounterButton component."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest
from PIL import Image, ImageChops

if TYPE_CHECKING:
    from pathlib import Path

    from playwright.sync_api import Page


def _images_are_similar(img1_path: Path, img2_path: Path, threshold: float = 0.01) -> bool:
    """Compare two images and return True if they are similar within threshold.

    The threshold is the maximum allowed percentage of different pixels.
    """
    img1 = Image.open(img1_path)
    img2 = Image.open(img2_path)

    if img1.size != img2.size:
        return False

    diff = ImageChops.difference(img1.convert("RGB"), img2.convert("RGB"))
    diff_pixels = sum(1 for pixel in diff.getdata() if pixel != (0, 0, 0))
    total_pixels = img1.size[0] * img1.size[1]
    diff_ratio = diff_pixels / total_pixels

    return diff_ratio <= threshold


class TestVisualRegression:
    """Visual regression tests for the CounterButton component."""

    def test_full_page_screenshot(
        self,
        visual_page: Page,
        baselines_dir: Path,
        screenshots_dir: Path,
        update_baselines: bool,
    ) -> None:
        """Compare full page screenshot against baseline."""
        baseline_path = baselines_dir / "full_page.png"
        screenshot_path = screenshots_dir / "full_page.png"

        # Take screenshot
        visual_page.screenshot(path=screenshot_path, full_page=True)

        if update_baselines:
            # Update baseline
            screenshot_path.rename(baseline_path)
            pytest.skip("Baseline updated")
        elif not baseline_path.exists():
            # Auto-generate baseline on first run
            import shutil
            shutil.copy(screenshot_path, baseline_path)
            pytest.skip(f"Baseline auto-generated: {baseline_path.name}. Re-run to verify.")
        else:
            assert _images_are_similar(baseline_path, screenshot_path), (
                f"Visual regression detected. Compare:\n"
                f"  Baseline: {baseline_path}\n"
                f"  Current:  {screenshot_path}"
            )

    def test_color_variants_section(
        self,
        visual_page: Page,
        baselines_dir: Path,
        screenshots_dir: Path,
        update_baselines: bool,
    ) -> None:
        """Compare color variants section screenshot against baseline."""
        baseline_path = baselines_dir / "color_variants.png"
        screenshot_path = screenshots_dir / "color_variants.png"

        # Scroll to color variants section
        visual_page.get_by_text("Color Variants").scroll_into_view_if_needed()
        visual_page.wait_for_timeout(500)

        # Take screenshot of the section
        section = visual_page.locator("text=Color Variants").locator("xpath=..")
        section.screenshot(path=screenshot_path)

        if update_baselines:
            screenshot_path.rename(baseline_path)
            pytest.skip("Baseline updated")
        elif not baseline_path.exists():
            # Auto-generate baseline on first run
            import shutil
            shutil.copy(screenshot_path, baseline_path)
            pytest.skip(f"Baseline auto-generated: {baseline_path.name}. Re-run to verify.")
        else:
            assert _images_are_similar(baseline_path, screenshot_path), (
                f"Visual regression detected in color variants section"
            )

    def test_size_variants_section(
        self,
        visual_page: Page,
        baselines_dir: Path,
        screenshots_dir: Path,
        update_baselines: bool,
    ) -> None:
        """Compare size variants section screenshot against baseline."""
        baseline_path = baselines_dir / "size_variants.png"
        screenshot_path = screenshots_dir / "size_variants.png"

        # Scroll to size variants section
        visual_page.get_by_text("Size Variants").scroll_into_view_if_needed()
        visual_page.wait_for_timeout(500)

        # Take screenshot of the section
        section = visual_page.locator("text=Size Variants").locator("xpath=..")
        section.screenshot(path=screenshot_path)

        if update_baselines:
            screenshot_path.rename(baseline_path)
            pytest.skip("Baseline updated")
        elif not baseline_path.exists():
            # Auto-generate baseline on first run
            import shutil
            shutil.copy(screenshot_path, baseline_path)
            pytest.skip(f"Baseline auto-generated: {baseline_path.name}. Re-run to verify.")
        else:
            assert _images_are_similar(baseline_path, screenshot_path), (
                f"Visual regression detected in size variants section"
            )

    def test_disabled_state(
        self,
        visual_page: Page,
        baselines_dir: Path,
        screenshots_dir: Path,
        update_baselines: bool,
    ) -> None:
        """Compare disabled button screenshot against baseline."""
        baseline_path = baselines_dir / "disabled_button.png"
        screenshot_path = screenshots_dir / "disabled_button.png"

        # Scroll to disabled section
        visual_page.get_by_text("Disabled State").scroll_into_view_if_needed()
        visual_page.wait_for_timeout(500)

        # Take screenshot of the disabled button
        button = visual_page.get_by_role("button", name="Disabled")
        button.screenshot(path=screenshot_path)

        if update_baselines:
            screenshot_path.rename(baseline_path)
            pytest.skip("Baseline updated")
        elif not baseline_path.exists():
            # Auto-generate baseline on first run
            import shutil
            shutil.copy(screenshot_path, baseline_path)
            pytest.skip(f"Baseline auto-generated: {baseline_path.name}. Re-run to verify.")
        else:
            assert _images_are_similar(baseline_path, screenshot_path), (
                f"Visual regression detected in disabled button"
            )
