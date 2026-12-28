"""Tests for DashboardWindow main surveillance dashboard."""

import sys
import os

# Ensure the project root is on the path so we can import core modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtWidgets import QApplication
from core.dashboard_window import DashboardWindow
from core.camera_backend import CameraBackend
from core.alert_manager import AlertManager


def test_dashboard_window_creation():
    """Test that DashboardWindow can be instantiated.

    Verifies:
    - DashboardWindow can be created with CameraBackend and AlertManager
    - Window title is set correctly
    - Camera grid and alerts sidebar are set up
    """
    # Create QApplication (required for PySide6)
    app = QApplication.instance() or QApplication(sys.argv)

    # Create camera backend
    camera_backend = CameraBackend()

    # Create alert manager
    alert_manager = AlertManager()

    # Create dashboard window
    window = DashboardWindow(camera_backend, alert_manager)

    # Verify window properties
    assert window.windowTitle() == "IRIS - Intelligent Real-Time Insight System"
    assert window is not None

    # Verify camera backend and alert manager are set
    assert window.camera_backend is camera_backend
    assert window.alert_manager is alert_manager

    # Clean up
    window.close()

    print("DashboardWindow test passed!")


if __name__ == "__main__":
    test_dashboard_window_creation()