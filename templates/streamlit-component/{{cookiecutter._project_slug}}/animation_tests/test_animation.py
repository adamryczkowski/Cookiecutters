"""Animation tests for CounterButton component."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from PIL import Image

if TYPE_CHECKING:
    from pathlib import Path

    from playwright.sync_api import Page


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


class TestButtonClickAnimation:
    """Test button click animation smoothness."""

    def test_click_animation_is_smooth(
        self,
        animation_page: Page,
        frames_dir: Path,
        reports_dir: Path,
    ) -> None:
        """Verify that button click animation is smooth.

        The counter badge has a 400ms scroll-up animation when the count changes.
        We click the button and immediately start capturing frames to catch the animation.
        """
        # Find the primary button
        button = animation_page.get_by_role("button", name="Click me!")

        # Hover to prepare
        button.hover()
        animation_page.wait_for_timeout(100)

        # Click the button to trigger the counter animation
        # The counter badge will animate (scroll up) for 400ms
        button.click()

        # Immediately start capturing frames during the animation
        # The animation is 400ms, so we capture for 500ms with 25ms intervals
        # This should give us ~20 frames, with many being unique during the animation
        frames = _capture_frames(
            animation_page,
            'button:has-text("Click me!")',
            frames_dir,
            "click_animation",
            duration_ms=500,
            interval_ms=25,
        )

        # Analyze smoothness
        analysis = _analyze_animation_smoothness(frames)

        # Save report
        report_path = reports_dir / "click_animation_report.json"
        report_path.write_text(json.dumps(analysis, indent=2))

        # Assert minimum smoothness (at least 15% of frames should be unique)
        # The counter scroll animation should produce several unique frames
        # We use a lower threshold because the animation is subtle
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
