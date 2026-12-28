"""Main Dashboard Window for IRIS surveillance interface.

Provides the dashboard window that hosts the camera selection grid
and alerts/toast notification panel using Approach 3 (dashboard-style
grid + right-sidebar alerts + toast notifications).
"""

import logging
from typing import Dict, List, Optional

from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                               QGridLayout, QLabel, QFrame, QSizePolicy)
from PySide6.QtCore import Qt, QSize, Signal, Slot
from PySide6.QtGui import QPixmap, QImage

from core.camera_backend import CameraBackend
from core.alert_manager import AlertManager

logger = logging.getLogger(__name__)


class CameraThumbnail(QLabel):
    """A clickable thumbnail widget for a camera feed."""

    camera_selected = Signal(str)  # camera_id

    def __init__(self, camera_id: str, pixmap: QPixmap, parent=None):
        super().__init__(parent)
        self.camera_id = camera_id
        self.setPixmap(pixmap)
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet("""
            QLabel {
                border: 2px solid #555555;
                border-radius: 4px;
                background-color: #1a1a2e;
                color: #ffffff;
                font-size: 12px;
                min-height: 100px;
                min-width: 100px;
            }
            QLabel:hover {
                border-color: #007acc;
                background-color: #2a3a5e;
            }
        """)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(f"Camera {camera_id}")

    def mousePressEvent(self, event):
        self.camera_selected.emit(self.camera_id)
        super().mousePressEvent(event)


class AlertsSidebar(QWidget):
    """Right-side panel displaying active alerts/toast notifications."""

    def __init__(self, alert_manager: AlertManager, parent=None):
        super().__init__(parent)
        self.alert_manager = alert_manager
        self.setFixedWidth(280)
        self.setStyleSheet("""
            QWidget {
                background-color: #1a1a2e;
                color: #ffffff;
                font-family: Arial;
            }
            QLabel {
                font-size: 13px;
                margin: 4px 8px;
            }
            QFrame {
                border: 1px solid #333333;
                border-radius: 4px;
                margin: 4px 8px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        # Header
        self.header_label = QLabel("Alerts")
        self.header_label.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: bold;
                padding: 4px 8px;
                background-color: #2a3a5e;
                border-radius: 4px;
                margin-bottom: 4px;
            }
        """)
        layout.addWidget(self.header_label)

        # Active alerts list
        self.alerts_list = QLabel("No active alerts")
        self.alerts_list.setStyleSheet("""
            QLabel {
                padding: 12px;
                color: #888888;
                font-style: italic;
            }
        """)
        self.alerts_list.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.alerts_list)

        # Connect to alert manager updates
        self._update_timer = None
        self._connect_signals()

    def _connect_signals(self):
        """Connect to alert manager signals for real-time updates."""
        # The alert manager callbacks are wired externally
        self._refresh_alerts()

    def _refresh_alerts(self):
        """Refresh the alerts display from the alert manager."""
        active_count = self.alert_manager.get_active_alert_count()
        active_alerts = self.alert_manager.get_active_alerts()

        if active_count == 0:
            self.alerts_list.setText("No active alerts")
            self.alerts_list.setStyleSheet("""
                QLabel {
                    padding: 12px;
                    color: #888888;
                    font-style: italic;
                }
            """)
        else:
            # Show count and first few alerts
            alert_text = f"{active_count} active alert{'s' if active_count != 1 else ''}"
            if len(active_alerts) > 0:
                latest = active_alerts[0]
                alert_text += f": {latest['anomaly_description'][:30]}..."
            self.alerts_list.setText(alert_text)
            self.alerts_list.setStyleSheet("""
                QLabel {
                    padding: 8px 12px;
                    color: #ff9900;
                    font-weight: bold;
                    background-color: #3a2a1a;
                    border-radius: 4px;
                }
            """)


class DashboardWindow(QMainWindow):
    """Main dashboard window for the IRIS surveillance system.

    Implements Approach 3: dashboard-style grid + right-sidebar alerts
    + toast notifications. Features:
    - Left: Camera selection grid
    - Right: Alerts sidebar with toast notifications
    - Center area for camera feed display
    """

    def __init__(self, camera_backend: CameraBackend, alert_manager: AlertManager,
                 parent=None):
        super().__init__(parent)
        self.camera_backend = camera_backend
        self.alert_manager = alert_manager

        self.setWindowTitle("IRIS - Intelligent Real-Time Insight System")
        self.resize(1400, 900)

        # Central widget and main layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Left: Camera grid
        self.camera_grid = QWidget()
        self.camera_grid.setMinimumWidth(800)
        self.camera_grid.setStyleSheet("background-color: #16213e;")
        self._setup_camera_grid(main_layout)

        # Right: Alerts sidebar
        self.alerts_sidebar = AlertsSidebar(alert_manager)
        main_layout.addWidget(self.alerts_sidebar, 0)  # fixed width

        # Center area for camera feed display
        self.feed_area = QWidget()
        self.feed_area.setStyleSheet("background-color: #0f0f23;")
        main_layout.addWidget(self.feed_area, 1)  # stretch

        # Connect camera backend signals
        self._connect_camera_backend()

        # Initial refresh
        self.alerts_sidebar._refresh_alerts()

    def _setup_camera_grid(self, main_layout):
        """Set up the camera selection grid on the left side."""
        from core.ui_components import CameraGrid

        self.camera_grid_layout = QGridLayout(self.camera_grid)
        self.camera_grid_layout.setContentsMargins(12, 12, 12, 12)
        self.camera_grid_layout.setSpacing(12)

        # Create camera thumbnails from camera backend
        self._populate_camera_grid()

        main_layout.addWidget(self.camera_grid, 1)

    def _populate_camera_grid(self):
        """Populate the camera grid from the camera backend."""
        # Get camera info from camera manager
        # For now, create placeholder thumbnails
        # In full implementation, these would show live camera feeds
        cameras = self._get_registered_cameras()

        for i, (camera_id, camera_info) in enumerate(cameras.items()):
            row = i // 3
            col = i % 3

            # Create placeholder pixmap
            pixmap = QPixmap(200, 150)
            pixmap.fill("#0f3460")

            thumbnail = CameraThumbnail(camera_id, pixmap)
            thumbnail.camera_selected.connect(self._on_camera_selected)
            self.camera_grid_layout.addWidget(thumbnail, row, col)

        # Store references
        self.camera_thumbnails = []  # type: ignore

    def _get_registered_cameras(self) -> Dict[str, dict]:
        """Get registered cameras from the camera backend."""
        # Placeholder - in full implementation would query camera manager
        return {
            "CAM_001": {"name": "Entrance Camera", "location": "Main Entrance"},
            "CAM_002": {"name": "Parking Lot", "location": "Parking Area"},
            "CAM_003": {"name": "Warehouse A", "location": "Warehouse Section A"},
            "CAM_004": {"name": "Warehouse B", "location": "Warehouse Section B"},
        }

    def _on_camera_selected(self, camera_id: str):
        """Handle camera selection from the grid."""
        logger.info(f"Camera selected: {camera_id}")
        # In full implementation, would switch camera feed display
        # and potentially start/stop tracking for that camera

    def _connect_camera_backend(self):
        """Connect camera backend signals to UI updates."""
        # Connect frame_available to feed update
        self.camera_backend.frame_available.connect(self._on_frame_available)

        # Connect camera lifecycle signals
        self.camera_backend.camera_connected.connect(self._on_camera_connected)
        self.camera_backend.camera_disconnected.connect(self._on_camera_disconnected)
        self.camera_backend.camera_error.connect(self._on_camera_error)

        # Subscribe alert manager show_alert to display alerts
        self.alert_manager.show_alert_callback = self._on_show_alert

    def _on_frame_available(self, frame_data):
        """Handle new frame from camera backend."""
        # In full implementation, would display frame in feed area
        pass

    def _on_camera_connected(self, camera_id: str):
        """Handle camera connection event."""
        logger.info(f"Camera connected: {camera_id}")
        # Update UI to show camera as online

    def _on_camera_disconnected(self, camera_id: str):
        """Handle camera disconnection event."""
        logger.warning(f"Camera disconnected: {camera_id}")
        # Update UI to show camera as offline

    def _on_camera_error(self, camera_id: str, error_message: str):
        """Handle camera error event."""
        logger.error(f"Camera error [{camera_id}]: {error_message}")
        # Show error in alerts

    def _on_show_alert(self, alert_data: dict):
        """Handle new alert from alert manager."""
        # Sidebar will update automatically via refresh
        self.alerts_sidebar._refresh_alerts()

    def closeEvent(self, event):
        """Clean up when window is closed."""
        self.camera_backend.release_all()
        self.alert_manager.shutdown()
        super().closeEvent(event)