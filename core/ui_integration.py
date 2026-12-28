"""Backend UI Integration for IRIS surveillance system.

Wires CameraBackend callbacks to UI components (CameraGrid and AlertsSidebar),
enabling real-time camera feed display and anomaly alert notifications.
"""

import logging
from typing import Dict, Optional

from PySide6.QtWidgets import QApplication

from core.camera_backend import CameraBackend
from core.alert_manager import AlertManager
from core.ui_components import CameraGrid
from core.dashboard_window import DashboardWindow

logger = logging.getLogger(__name__)


class UIRenderer:
    """Renders camera frames and updates UI components from backend signals."""

    def __init__(self, camera_grid: CameraGrid, alerts_sidebar=None):
        """Initialize the UI renderer.

        Args:
            camera_grid: The CameraGrid widget to display camera thumbnails
            alerts_sidebar: Optional AlertsSidebar for notification updates
        """
        self.camera_grid = camera_grid
        self.alerts_sidebar = alerts_sidebar
        self._frame_callbacks: Dict[str, callable] = {}

    def register_camera_callback(self, camera_id: str, callback: callable):
        """Register a frame callback for a specific camera.

        Args:
            camera_id: The camera identifier
            callback: Function to call with frame data (frame, detections, tracklets)
        """
        self._frame_callbacks[camera_id] = callback
        logger.debug(f"Registered frame callback for camera {camera_id}")

    def on_frame_available(self, camera_id: str, frame, detections: list, tracklets: list):
        """Handle a new frame from the camera backend.

        Args:
            camera_id: The camera identifier
            frame: The OpenCV frame array
            detections: List of detected objects
            tracklets: List of tracked objects
        """
        callback = self._frame_callbacks.get(camera_id)
        if callback is None:
            logger.debug(f"No callback registered for camera {camera_id}")
            return

        try:
            callback(frame, detections, tracklets)
        except Exception as e:
            logger.error(f"Error in frame callback for {camera_id}: {e}")

    def on_alert_show(self, alert_data: dict):
        """Handle a new alert from the alert manager.

        Args:
            alert_data: Alert data dictionary from AlertManager
        """
        logger.info(f"UI alert: {alert_data['anomaly_description']} "
                    f"from camera {alert_data['camera_id']} "
                    f"({alert_data['severity']} severity)")

        if self.alerts_sidebar is not None:
            # The alerts sidebar refreshes itself from the alert manager
            pass  # AlertManager handles its own display updates

    def on_camera_connected(self, camera_id: str):
        """Handle camera connection event.

        Args:
            camera_id: The camera identifier
        """
        logger.info(f"Camera connected: {camera_id}")
        # Could update grid thumbnail to show online status

    def on_camera_disconnected(self, camera_id: str):
        """Handle camera disconnection event.

        Args:
            camera_id: The camera identifier
        """
        logger.warning(f"Camera disconnected: {camera_id}")
        # Could update grid thumbnail to show offline status

    def on_camera_error(self, camera_id: str, error_message: str):
        """Handle camera error event.

        Args:
            camera_id: The camera identifier
            error_message: The error description
        """
        logger.error(f"Camera error [{camera_id}]: {error_message}")


def integrate_camera_backend_with_ui(
    camera_backend: CameraBackend,
    alert_manager: AlertManager,
    dashboard_window: DashboardWindow,
) -> UIRenderer:
    """Full integration of CameraBackend with UI components.

    Wires all CameraBackend signals to the dashboard window and
    sets up the UI renderer for real-time updates.

    Args:
        camera_backend: The CameraBackend instance
        alert_manager: The AlertManager instance
        dashboard_window: The DashboardWindow instance

    Returns:
        UIRenderer instance for further callback registration
    """
    renderer = UIRenderer(
        camera_grid=dashboard_window.camera_grid,
        alerts_sidebar=dashboard_window.alerts_sidebar,
    )

    # Connect camera backend signals to UI handler
    camera_backend.frame_available.connect(renderer.on_frame_available)

    camera_backend.camera_connected.connect(
        renderer.on_camera_connected
    )

    camera_backend.camera_disconnected.connect(
        renderer.on_camera_disconnected
    )

    camera_backend.camera_error.connect(
        renderer.on_camera_error
    )

    # Wire alert manager show_alert to UI
    alert_manager.show_alert_callback = renderer.on_alert_show

    # Connect camera selection from grid to backend
    # The camera grid emits camera_selected(str) signal
    from core.ui_components import CameraGrid
    if isinstance(dashboard_window.camera_grid, CameraGrid):
        dashboard_window.camera_grid.camera_selected.connect(
            camera_backend.set_active_camera
        )

    logger.info("Backend UI integration complete")
    return renderer


def setup_camera_feed_loop(renderer: UIRenderer, camera_backend: CameraBackend):
    """Set up the camera feed processing loop.

    Starts the camera backend frame processing and connects it
    to the UI renderer for real-time display.

    Args:
        renderer: The UIRenderer instance
        camera_backend: The CameraBackend instance
    """
    # Start the camera backend
    camera_backend.start_all()

    # The camera backend will emit frame_available signals
    # which the renderer will handle and update the UI
    logger.info("Camera feed loop started")


# Convenience function for full integration
def full_integration(
    camera_backend: CameraBackend,
    alert_manager: AlertManager,
    dashboard_window: DashboardWindow,
) -> UIRenderer:
    """Perform full backend-to-UI integration.

    Sets up all signal connections and starts the camera feed loop.

    Args:
        camera_backend: The CameraBackend instance
        alert_manager: The AlertManager instance
        dashboard_window: The DashboardWindow instance

    Returns:
        UIRenderer instance with all connections established
    """
    renderer = integrate_camera_backend_with_ui(
        camera_backend, alert_manager, dashboard_window,
    )
    setup_camera_feed_loop(renderer, camera_backend)
    return renderer