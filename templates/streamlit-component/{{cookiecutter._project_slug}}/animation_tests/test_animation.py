"""Animation tests for CounterButton component."""

from __future__ import annotations

import json
import os
from typing import TYPE_CHECKING

from PIL import Image

if TYPE_CHECKING:
    from pathlib import Path

    from playwright.sync_api import Page


def _is_ci_mode() -> bool:
    """Check if running in CI/pre-commit mode where timing is unreliable.

    Timing-sensitive animation assertions are skipped in CI mode because:
    - CI machines may be slower or have variable performance
    - Pre-commit runs may have resource contention
    - Animation frame capture timing is not deterministic
    """
    return os.environ.get("CI", "").lower() in ("true", "1", "yes")


def _capture_frames(
    page: Page,
    element_selector: str,
    output_dir: Path,
    prefix: str,
    duration_ms: int = 500,
    interval_ms: int = 50,
) -> list[Path]:
    """Capture frames of an element during an animation.

    Returns list of paths to captured frame images.
    """
    frames: list[Path] = []
    num_frames = duration_ms // interval_ms

    element = page.locator(element_selector)

    for i in range(num_frames):
        frame_path = output_dir / f"{prefix}_frame_{i:03d}.png"
        element.screenshot(path=frame_path)
        frames.append(frame_path)
        page.wait_for_timeout(interval_ms)

    return frames


def _analyze_animation_smoothness(frames: list[Path]) -> dict[str, int | float]:
    """Analyze captured frames for animation smoothness."""
    if len(frames) < 2:
        return {
            "frame_count": len(frames),
            "unique_frames": len(frames),
            "smoothness_score": 1.0,
        }

    # Load all frames
    images = [Image.open(f).convert("RGB") for f in frames]

    # Count unique frames (frames that differ from previous)
    unique_count = 1
    for i in range(1, len(images)):
        prev = images[i - 1]
        curr = images[i]

        # Compare images
        if prev.size != curr.size:
            unique_count += 1
            continue

        # Check if images are different
        diff = sum(
            1 for p1, p2 in zip(prev.getdata(), curr.getdata(), strict=False) if p1 != p2
        )
        if diff > 0:
            unique_count += 1

    # Smoothness score: ratio of unique frames to total frames
    # Higher is better (more frames = smoother animation)
    smoothness_score = unique_count / len(frames) if len(frames) > 0 else 1.0

    return {
        "frame_count": len(frames),
        "unique_frames": unique_count,
        "smoothness_score": smoothness_score,
    }


def _analyze_horizontal_movement(frames: list[Path]) -> dict[str, int | float | bool]:
    """Analyze captured frames for horizontal text movement (right-to-left scrolling).

    This function detects if there's consistent horizontal movement in the frames,
    which indicates a marquee-style scrolling animation.
    """
    if len(frames) < 3:
        return {
            "frame_count": len(frames),
            "has_horizontal_movement": False,
            "movement_detected": 0,
            "movement_score": 0.0,
        }

    # Load all frames
    images = [Image.open(f).convert("RGB") for f in frames]

    # Analyze horizontal pixel changes between consecutive frames
    # For right-to-left scrolling, we expect changes to propagate horizontally
    movement_count = 0

    for i in range(1, len(images)):
        prev = images[i - 1]
        curr = images[i]

        if prev.size != curr.size:
            continue

        width, height = prev.size
        prev_data = list(prev.getdata())
        curr_data = list(curr.getdata())

        # Check for horizontal changes by comparing left and right halves
        left_changes = 0
        right_changes = 0

        for y in range(height):
            for x in range(width):
                idx = y * width + x
                if prev_data[idx] != curr_data[idx]:
                    if x < width // 2:
                        left_changes += 1
                    else:
                        right_changes += 1

        # If there are changes in both halves, it suggests horizontal movement
        if left_changes > 0 and right_changes > 0:
            movement_count += 1

    # Movement score: ratio of frames with detected horizontal movement
    movement_score = movement_count / (len(frames) - 1) if len(frames) > 1 else 0.0

    return {
        "frame_count": len(frames),
        "has_horizontal_movement": movement_count > 0,
        "movement_detected": movement_count,
        "movement_score": movement_score,
    }


class TestButtonClickAnimation:
    """Test button click animation smoothness and label scrolling."""

    def test_button_is_double_width(
        self,
        animation_page: Page,
    ) -> None:
        """Verify that button is twice as wide as standard (min-width: 200px).

        The button should be wider to accommodate the scrolling label animation.
        """
        # Find the primary button
        button = animation_page.get_by_role("button", name="Click me!")

        # Get the button's bounding box
        bounding_box = button.bounding_box()
        assert bounding_box is not None, "Button not found or not visible"

        # Button should be at least 200px wide (2x the typical ~100px button)
        min_expected_width = 200
        assert bounding_box["width"] >= min_expected_width, (
            f"Button width {bounding_box['width']:.0f}px is less than "
            f"expected minimum {min_expected_width}px. "
            f"Button should be twice as wide to accommodate scrolling label."
        )

    def test_label_scrolls_right_to_left_on_click(
        self,
        animation_page: Page,
        frames_dir: Path,
        reports_dir: Path,
    ) -> None:
        """Verify that label scrolls from right to left after each click.

        The label text should animate with a marquee-style scroll from right to left
        when the button is clicked. This is a 1-second animation.
        """
        # Find the primary button
        button = animation_page.get_by_role("button", name="Click me!")

        # Hover to prepare
        button.hover()
        animation_page.wait_for_timeout(100)

        # Click the button to trigger the label scroll animation
        # Animation now triggers immediately on click (before Streamlit state update)
        button.click()

        # Small delay to ensure animation has started (animation triggers on click)
        animation_page.wait_for_timeout(50)

        # Capture frames during the label scroll animation
        # The animation is 1000ms, so we capture for 1200ms with 30ms intervals
        # This should give us ~40 frames with horizontal movement
        frames = _capture_frames(
            animation_page,
            'button:has-text("Click me!")',
            frames_dir,
            "label_scroll_animation",
            duration_ms=1200,
            interval_ms=30,
        )

        # Analyze horizontal movement (right-to-left scrolling)
        movement_analysis = _analyze_horizontal_movement(frames)

        # Also analyze general smoothness
        smoothness_analysis = _analyze_animation_smoothness(frames)

        # Combine reports
        report = {
            "movement": movement_analysis,
            "smoothness": smoothness_analysis,
        }

        # Save report
        report_path = reports_dir / "label_scroll_animation_report.json"
        report_path.write_text(json.dumps(report, indent=2))

        # Assert that horizontal movement was detected
        assert movement_analysis["has_horizontal_movement"], (
            f"No horizontal movement detected in label scroll animation. "
            f"Movement score: {movement_analysis['movement_score']:.2f}. "
            f"See frames in {frames_dir}"
        )

        # Assert minimum movement score (at least 7% of frames should show movement)
        # Note: This threshold is set conservatively to account for timing variations
        # Skip this assertion in CI mode where timing is unreliable
        if not _is_ci_mode():
            assert movement_analysis["movement_score"] >= 0.07, (
                f"Label scroll animation not smooth enough. "
                f"Movement score: {movement_analysis['movement_score']:.2f}. "
                f"Frames with movement: {movement_analysis['movement_detected']}/{movement_analysis['frame_count']}. "
                f"See frames in {frames_dir}"
            )

    def test_click_animation_is_smooth(
        self,
        animation_page: Page,
        frames_dir: Path,
        reports_dir: Path,
    ) -> None:
        """Verify that button click animation is smooth.

        The counter badge has a 400ms scroll-up animation when the count changes,
        and the label scrolls right-to-left for 1000ms.
        We click the button and wait for state update, then capture frames.
        """
        # Find the primary button
        button = animation_page.get_by_role("button", name="Click me!")

        # Hover to prepare
        button.hover()
        animation_page.wait_for_timeout(100)

        # Click the button to trigger the animations
        # Animation now triggers immediately on click (before Streamlit state update)
        button.click()

        # Small delay to ensure animation has started (animation triggers on click)
        animation_page.wait_for_timeout(50)

        # Start capturing frames during the animation
        # Capture for 1200ms to cover both animations
        frames = _capture_frames(
            animation_page,
            'button:has-text("Click me!")',
            frames_dir,
            "click_animation",
            duration_ms=1200,
            interval_ms=25,
        )

        # Analyze smoothness
        analysis = _analyze_animation_smoothness(frames)

        # Save report
        report_path = reports_dir / "click_animation_report.json"
        report_path.write_text(json.dumps(analysis, indent=2))

        # Assert minimum smoothness (at least 15% of frames should be unique)
        # With the label scroll animation, we should see many unique frames
        # Skip this assertion in CI mode where timing is unreliable
        if not _is_ci_mode():
            assert analysis["smoothness_score"] >= 0.15, (
                f"Animation not smooth enough. Score: {analysis['smoothness_score']:.2f}. "
                f"Unique frames: {analysis['unique_frames']}/{analysis['frame_count']}. "
                f"See frames in {frames_dir}"
            )


class TestHoverAnimation:
    """Test button hover animation."""

    def test_hover_animation_triggers(
        self,
        animation_page: Page,
        frames_dir: Path,
        reports_dir: Path,
    ) -> None:
        """Verify that hover animation triggers and is visible."""
        button = animation_page.get_by_role("button", name="Primary")

        # Capture frames before hover
        pre_hover_frames = _capture_frames(
            animation_page,
            'button:has-text("Primary")',
            frames_dir,
            "hover_pre",
            duration_ms=100,
            interval_ms=50,
        )

        # Hover over button
        button.hover()

        # Capture frames during hover
        hover_frames = _capture_frames(
            animation_page,
            'button:has-text("Primary")',
            frames_dir,
            "hover_during",
            duration_ms=300,
            interval_ms=30,
        )

        all_frames = pre_hover_frames + hover_frames
        analysis = _analyze_animation_smoothness(all_frames)

        # Save report
        report_path = reports_dir / "hover_animation_report.json"
        report_path.write_text(json.dumps(analysis, indent=2))

        # Hover should cause some visual change
        assert analysis["unique_frames"] > 1, (
            "Hover animation did not trigger any visual change"
        )
