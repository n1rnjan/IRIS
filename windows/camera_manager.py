#!/usr/bin/env python3
"""Camera Manager Window for IRIS.

Provides a GUI for managing surveillance cameras, including adding,
editing, and removing camera configurations.
"""

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QPushButton, QTableWidget,
                               QTableWidgetItem, QHBoxLayout, QHeaderView, QMessageBox)
from PySide6.QtCore import Qt, Signal
from database.models import Database, CameraRepository

class CameraManagerWindow(QWidget):
    """Window to manage camera configurations."""

    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self.repository = CameraRepository(db)
        self.setup_ui()
        self.refresh_cameras()

    def setup_ui(self):
        """Set up the UI components."""
        layout = QVBoxLayout(self)

        # Camera table
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["ID", "Name", "Location", "Stream URL"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        # Buttons
        button_layout = QHBoxLayout()
        self.add_btn = QPushButton("Add Camera")
        self.add_btn.clicked.connect(self.add_camera)
        button_layout.addWidget(self.add_btn)

        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.refresh_cameras)
        button_layout.addWidget(self.refresh_btn)

        self.delete_btn = QPushButton("Delete Selected")
        self.delete_btn.clicked.connect(self.delete_camera)
        button_layout.addWidget(self.delete_btn)

        layout.addLayout(button_layout)

    def refresh_cameras(self):
        """Refresh the camera table."""
        self.table.setRowCount(0)
        cameras = self.repository.get_all()
        for row, cam in enumerate(cameras):
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(cam["camera_id"]))
            self.table.setItem(row, 1, QTableWidgetItem(cam["name"]))
            self.table.setItem(row, 2, QTableWidgetItem(cam["location"]))
            self.table.setItem(row, 3, QTableWidgetItem(cam["stream_url"]))

    def add_camera(self):
        """Add a camera - placeholder for dialog."""
        QMessageBox.information(self, "Feature Coming Soon", "Add Camera dialog is under development.")

    def delete_camera(self):
        """Delete selected camera."""
        selected_row = self.table.currentRow()
        if selected_row == -1:
            QMessageBox.warning(self, "Selection Required", "Please select a camera to delete.")
            return

        camera_id = self.table.item(selected_row, 0).text()

        reply = QMessageBox.question(self, 'Delete Camera',
                                    f"Are you sure you want to delete camera {camera_id}?",
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No)

        if reply == QMessageBox.Yes:
            if self.repository.delete(camera_id):
                self.refresh_cameras()
            else:
                QMessageBox.critical(self, "Error", "Failed to delete camera.")
