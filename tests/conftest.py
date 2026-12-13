"""Pytest configuration for image_manipulator tests."""

import os
import sys

import pytest

# Add src to path so tests run without installing the package.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


@pytest.fixture(autouse=True)
def _reset_font_caches():
    """Keep the font lookup caches from leaking between tests."""
    from image_manipulator import text_overlay

    text_overlay._FONT_PATH_CACHE.clear()
    text_overlay._FONT_CANDIDATE_CACHE.clear()
    text_overlay._WARNED_UNRESOLVED_FAMILIES.clear()
    text_overlay._PLATFORM_FONT_FILES = None
    yield
    text_overlay._FONT_PATH_CACHE.clear()
    text_overlay._FONT_CANDIDATE_CACHE.clear()
    text_overlay._WARNED_UNRESOLVED_FAMILIES.clear()
    text_overlay._PLATFORM_FONT_FILES = None
