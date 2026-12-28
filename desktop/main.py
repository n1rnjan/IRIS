#!/usr/bin/env python3
"""IRIS - Intelligent Real-Time Insight System

Main entry point for the desktop surveillance application.
"""

import sys
import os
from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox
from PySide6.QtCore import QSettings, Qt

from core.dashboard_window import DashboardWindow
from core.camera_backend import CameraBackend
from core.alert_manager import AlertManager
from windows.camera_manager import CameraManagerWindow
from database.models import Database

from windows.occupancy_analytics import OccupancyAnalyticsWindow


class IRISApplication(QMainWindow):
    """Main application window for IRIS."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("IRIS - Intelligent Real-Time Insight System")
        self.setMinimumSize(1200, 800)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowMaximizeButtonHint | Qt.WindowType.WindowMinimizeButtonHint)

        # Application settings
        self.settings = QSettings("IRIS", "IntelligentRealTimeInsightSystem")

        # Initialize database
        self.db = Database("iris.db")

        # Initialize backend dependencies
        self.camera_backend = CameraBackend()
        self.alert_manager = AlertManager()

        # Create the menu bar
        self._create_menu_bar()

        # Show dashboard as default
        self.show_dashboard()

    def _create_menu_bar(self):
        """Create the application menu bar."""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("&File")

        camera_action = file_menu.addAction("&Camera Manager")
        camera_action.triggered.connect(self.show_camera_manager)

        occupancy_action = file_menu.addAction("&Occupancy Analytics")
        occupancy_action.triggered.connect(self.show_occupancy_analytics)

        anomaly_action = file_menu.addAction("&Anomaly Detection")
        anomaly_action.triggered.connect(self.show_anomaly_detection)

        settings_action = file_menu.addAction("&Settings")
        settings_action.triggered.connect(self.show_settings)

        file_menu.addSeparator()
        exit_action = file_menu.addAction("E&xit")
        exit_action.triggered.connect(self.close)

        # Help menu
        help_menu = menubar.addMenu("&Help")

        about_action = help_menu.addAction("&About")
        about_action.triggered.connect(self.show_about)

    def show_dashboard(self):
        """Show the overview dashboard."""
        dashboard = DashboardWindow(self.camera_backend, self.alert_manager)
        self._set_central_widget(dashboard)

    def show_camera_manager(self):
        """Show the camera management window."""
        cam_mgr = CameraManagerWindow(self.db)
        self._set_central_widget(cam_mgr)

    def show_occupancy_analytics(self):
        """Show the occupancy analytics window."""
        analytics = OccupancyAnalyticsWindow(self.db)
        self._set_central_widget(analytics)

    def show_anomaly_detection(self):
        """Show the anomaly detection window."""
        from windows.placeholder_window import PlaceholderWindow
        anomaly = PlaceholderWindow("Anomaly Detection View")
        self._set_central_widget(anomaly)

    def show_settings(self):
        """Show the settings window."""
        from windows.placeholder_window import PlaceholderWindow
        settings = PlaceholderWindow("Settings")
        self._set_central_widget(settings)

    def show_about(self):
        """Show about dialog."""
        QMessageBox.about(self, "About IRIS",
            "<h3>IRIS - Intelligent Real-Time Insight System</h3>"
            "<p>AI-powered desktop surveillance, activity monitoring and anomaly detection</p>"
            "<p>Version 0.1.0</p>"
            "<p>Copyright (c) 2026</p>"
        )

    def _set_central_widget(self, widget):
        """Set the central widget, replacing current one."""
        if self.centralWidget():
            self.centralWidget().deleteLater()
        self.setCentralWidget(widget)

    def closeEvent(self, event):
        """Clean up resources on close."""
        self.camera_backend.release_all()
        self.alert_manager.shutdown()
        self.db.close()
        super().closeEvent(event)


def main():
    """Main entry point."""
    app = QApplication(sys.argv)
    app.setApplicationName("IRIS")
    app.setApplicationVersion("0.1.0")

    window = IRISApplication()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
