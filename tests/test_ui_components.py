"""UI Components tests for IRIS surveillance system."""

import pytest


def test_camera_grid_creation():
    """Test that the CameraGrid UI component can be instantiated."""
    from core.ui_components import CameraGrid
    grid = CameraGrid()
    assert grid is not None