#!/usr/bin/env python3
"""Occupancy Analytics Window for IRIS.

Provides a GUI for viewing occupancy analytics with time-series charts
showing occupancy trends over the last 24 hours.
"""

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                               QComboBox, QPushButton, QTableWidget,
                               QTableWidgetItem, QHeaderView, QGroupBox)
from PySide6.QtCore import Qt, QDateTime, QTimer
from PySide6.QtCharts import (QChartView, QChart, QLineSeries,
                              QDateTimeAxis, QValueAxis)
from PySide6.QtGui import QPainter

from database.models import Database, CameraRepository, OccupancyRepository


class OccupancyAnalyticsWindow(QWidget):
    """Window to display occupancy analytics and time-series charts."""

    TIME_RANGES_HOURS = [1, 6, 24]

    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self.camera_repository = CameraRepository(db)
        self.occupancy_repository = OccupancyRepository(db)
        self.setup_ui()
        self.refresh_data()

    def setup_ui(self):
        """Set up the UI components."""
        layout = QVBoxLayout(self)

        # Title
        title = QLabel("Occupancy Analytics")
        title.setStyleSheet("""
            QLabel {
                font-size: 24px;
                font-weight: bold;
                color: #ffffff;
                padding: 16px;
                background-color: #16213e;
                border-radius: 8px;
            }
        """)
        layout.addWidget(title)

        # Controls section
        controls = QHBoxLayout()

        # Camera selector
        controls.addWidget(QLabel("Camera:"))
        self.camera_selector = QComboBox()
        self.camera_selector.addItem("All Cameras", None)
        self._load_cameras()
        self.camera_selector.currentIndexChanged.connect(self.on_camera_changed)
        controls.addWidget(self.camera_selector, 1)

        # Time range selector
        controls.addWidget(QLabel("Time Range:"))
        self.time_selector = QComboBox()
        self.time_selector.addItems(["Last Hour", "Last 6 Hours", "Last 24 Hours"])
        self.time_selector.setCurrentIndex(2)  # default: 24 hours
        self.time_selector.currentIndexChanged.connect(self.on_time_range_changed)
        controls.addWidget(self.time_selector)

        # Refresh button
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.refresh_data)
        controls.addWidget(self.refresh_btn)

        layout.addLayout(controls)

        # Chart view
        self.chart_view = QChartView()
        self.chart_view.setRenderHint(QPainter.Antialiasing)
        layout.addWidget(self.chart_view, 1)

        # Occupancy table
        table_group = QGroupBox("Recent Occupancy Records")
        table_layout = QVBoxLayout(table_group)

        self.occupancy_table = QTableWidget()
        self.occupancy_table.setColumnCount(5)
        self.occupancy_table.setHorizontalHeaderLabels([
            "Camera", "Zone", "Person Count", "Occupancy Rate", "Timestamp"
        ])
        self.occupancy_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table_layout.addWidget(self.occupancy_table)

        layout.addWidget(table_group)

        # Initial chart setup
        self._setup_chart()

        # Timer for auto-refresh
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_data)
        self.timer.start(5000)  # Refresh every 5 seconds

    def _load_cameras(self):
        """Load cameras into the selector."""
        try:
            cameras = self.camera_repository.get_all()
            for cam in cameras:
                self.camera_selector.addItem(cam["name"], cam["camera_id"])
        except Exception:
            pass  # Table may not exist in a fresh database

    def _setup_chart(self):
        """Set up the base chart."""
        chart = QChart()
        chart.setTitle("Occupancy Rate Over Time")
        chart.setAnimationOptions(QChart.SeriesAnimations)
        self.chart_view.setChart(chart)

    def on_camera_changed(self, index):
        """Handle camera selection change."""
        self.refresh_data()

    def on_time_range_changed(self, index):
        """Handle time range selection change."""
        self.refresh_data()

    def _selected_hours(self) -> int:
        """Return the selected time range in hours."""
        idx = self.time_selector.currentIndex()
        if 0 <= idx < len(self.TIME_RANGES_HOURS):
            return self.TIME_RANGES_HOURS[idx]
        return 24

    def refresh_data(self):
        """Refresh occupancy data and charts from the database."""
        camera_id = self.camera_selector.currentData()
        hours = self._selected_hours()

        records = self.occupancy_repository.get_recent(
            camera_id=camera_id, hours=hours, limit=500
        )

        # Update table (most recent first)
        self.occupancy_table.setRowCount(0)
        for row, record in enumerate(records[:100]):
            self.occupancy_table.insertRow(row)
            self.occupancy_table.setItem(row, 0, QTableWidgetItem(
                str(record.get("camera_id", ""))))
            self.occupancy_table.setItem(row, 1, QTableWidgetItem(
                str(record.get("zone_id") or "All Zones")))
            self.occupancy_table.setItem(row, 2, QTableWidgetItem(
                str(record.get("person_count", 0))))
            rate = record.get("occupancy_rate")
            self.occupancy_table.setItem(row, 3, QTableWidgetItem(
                f"{rate:.1f}%" if rate is not None else "N/A"))
            self.occupancy_table.setItem(row, 4, QTableWidgetItem(
                str(record.get("timestamp", ""))))

        self._update_chart(records)

    def _update_chart(self, records):
        """Update the time-series chart with the given records."""
        chart = self.chart_view.chart()
        chart.removeAllSeries()

        # Group records into one series per camera+zone
        series_map = {}
        max_rate = 100.0
        for record in records:
            key = (record.get("camera_id", "All"), record.get("zone_id") or "All")
            if key not in series_map:
                series = QLineSeries()
                series.setName(f"{key[0]} - Zone {key[1]}")
                series_map[key] = series

            msec = self._timestamp_to_msec(record.get("timestamp", ""))
            rate = record.get("occupancy_rate") or 0.0
            max_rate = max(max_rate, rate)
            if msec is not None:
                series_map[key].append(msec, rate)

        for series in series_map.values():
            chart.addSeries(series)

        # Recreate axes each refresh
        axis_x = QDateTimeAxis()
        axis_x.setTitleText("Time")
        axis_x.setFormat("HH:mm")
        axis_x.setTickCount(6)
        chart.addAxis(axis_x, Qt.AlignBottom)

        axis_y = QValueAxis()
        axis_y.setTitleText("Occupancy Rate (%)")
        axis_y.setRange(0, max_rate * 1.1)
        chart.addAxis(axis_y, Qt.AlignLeft)

        for series in series_map.values():
            series.attachAxis(axis_x)
            series.attachAxis(axis_y)

        chart.legend().setVisible(True)

    @staticmethod
    def _timestamp_to_msec(timestamp: str):
        """Convert a SQLite datetime string to epoch milliseconds."""
        if not timestamp:
            return None
        dt = QDateTime.fromString(str(timestamp), "yyyy-MM-dd HH:mm:ss")
        if not dt.isValid():
            return None
        return dt.toMSecsSinceEpoch()
