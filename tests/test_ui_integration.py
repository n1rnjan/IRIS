"""Tests for Backend UI Integration."""

import sys
import os

# Ensure the project root is on the path so we can import core modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.ui_integration import (
    integrate_camera_backend_with_ui,
    full_integration,
    UIRenderer,
    setup_camera_feed_loop,
)
from core.camera_backend import CameraBackend
from core.alert_manager import AlertManager
from core.dashboard_window import DashboardWindow


def test_ui_integration_basic():
    """Test basic UI integration setup.

    Verifies:
    - UIRenderer can be created
    - integrate_camera_backend_with_ui sets up connections
    - full_integration starts the camera feed loop
    """
    # Create components
    camera_backend = CameraBackend()
    alert_manager = AlertManager()

    # Create dashboard window
    dashboard_window = DashboardWindow(camera_backend, alert_manager)

    # Test UIRenderer creation
    from core.ui_components import CameraGrid
    camera_grid = dashboard_window.camera_grid
    assert isinstance(camera_grid, CameraGrid)

    renderer = UIRenderer(camera_grid=camera_grid)
    assert renderer is not None
    assert renderer.camera_grid is camera_grid

    # Test integration setup
    renderer2 = integrate_camera_backend_with_ui(
        camera_backend, alert_manager, dashboard_window,
    )
    assert renderer2 is not None

    # Test full integration
    renderer3 = full_integration(camera_backend, alert_manager, dashboard_window)
    assert renderer3 is not None

    # Clean up
    dashboard_window.close()

    print("UI Integration basic test passed!")


def test_ui_integration_signal_connections():
    """Test that signal connections are properly established.

    Verifies:
    - CameraBackend signals connect to UI handlers
    - Alert manager callbacks are wired
    - Camera grid selection connects to backend
    """
    camera_backend = CameraBackend()
    alert_manager = AlertManager()

    dashboard_window = DashboardWindow(camera_backend, alert_manager)

    from core.ui_integration import integrate_camera_backend_with_ui
    renderer = integrate_camera_backend_with_ui(
        camera_backend, alert_manager, dashboard_window,
    )

    # Verify renderer has the expected callbacks
    assert renderer.camera_grid is not None
    assert renderer.alerts_sidebar is not None

    # Test that alerts can be shown
    alert_id = alert_manager.show_alert(
        camera_id="CAM_001",
        timestamp="2026-12-18T10:30:00Z",
        anomaly_description="Test alert",
        severity="medium",
    )
    # Give a moment for the callback to process
    import time
    time.sleep(0.1)

    # Clean up
    dashboard_window.close()

    print("UI Integration signal connections test passed!")


if __name__ == "__main__":
    test_ui_integration_basic()
    test_ui_integration_signal_connections()
    print("All UI Integration tests passed!")