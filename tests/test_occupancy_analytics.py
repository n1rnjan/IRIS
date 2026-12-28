"""Smoke tests for the OccupancyAnalyticsWindow."""

import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from PySide6.QtWidgets import QApplication

from database.models import Database
from windows.occupancy_analytics import OccupancyAnalyticsWindow

app = QApplication.instance() or QApplication([])


@pytest.fixture
def db():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    database = Database(path)
    yield database
    database.close()
    os.unlink(path)


def test_window_creates(db):
    win = OccupancyAnalyticsWindow(db)
    assert win.camera_selector.count() >= 1  # "All Cameras" always present
    assert win.occupancy_table.columnCount() == 5
    win.deleteLater()


def test_refresh_with_data(db):
    from database.models import CameraRepository, OccupancyRepository

    cams = CameraRepository(db)
    cams.create("lobby-cam", "Lobby Cam", "Lobby",
                stream_type="rtsp", stream_url="rtsp://example/stream")
    camera_id = "lobby-cam"

    occ = OccupancyRepository(db)
    occ.record_occupancy(camera_id, zone_id=None, person_count=4, occupancy_rate=40.0)
    occ.record_occupancy(camera_id, zone_id=None, person_count=8, occupancy_rate=80.0)

    win = OccupancyAnalyticsWindow(db)
    win.refresh_data()

    assert win.occupancy_table.rowCount() == 2
    assert win.chart_view.chart().series() != []

    # Time-range filter: 1 hour should still see both just-written records
    win.time_selector.setCurrentIndex(0)
    assert win.occupancy_table.rowCount() == 2
    win.deleteLater()
