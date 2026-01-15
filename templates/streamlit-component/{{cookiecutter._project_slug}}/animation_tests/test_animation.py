"""Animation tests for CounterButton component.

These tests capture frames during animations and verify smoothness.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

from PIL import Image

if TYPE_CHECKING:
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


def _analyze_animation_smoothness(frames: list[Path]) -> dict:
    """Analyze captured frames for animation smoothness.

    Returns a dict with analysis results including:
    - frame_count: Number of frames captured
    - unique_frames: Number of visually distinct frames
    - smoothness_score: 0-1 score (1 = perfectly smooth)
    """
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
        """Verify that button click animation is smooth."""
        # Find the primary button
        button = animation_page.get_by_role("button", name="Click me!")

        # Start capturing frames and click
        button.hover()
        animation_page.wait_for_timeout(100)

        # Capture frames during click animation
        frames = _capture_frames(
            animation_page,
            'button:has-text("Click me!")',
            frames_dir,
            "click_animation",
            duration_ms=300,
            interval_ms=30,
        )

        # Click the button to trigger animation
        button.click()

        # Capture more frames after click
        post_click_frames = _capture_frames(
            animation_page,
            'button:has-text("Click me!")',
            frames_dir,
            "click_animation_post",
            duration_ms=300,
            interval_ms=30,
        )

        all_frames = frames + post_click_frames

        # Analyze smoothness
        analysis = _analyze_animation_smoothness(all_frames)

        # Save report
        report_path = reports_dir / "click_animation_report.json"
        report_path.write_text(json.dumps(analysis, indent=2))

        # Assert minimum smoothness (at least 30% of frames should be unique)
        assert analysis["smoothness_score"] >= 0.3, (
            f"Animation not smooth enough. Score: {analysis['smoothness_score']:.2f}. "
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
