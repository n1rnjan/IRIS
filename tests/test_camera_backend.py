"""Test module for IRIS camera backend orchestration."""

import pytest


def test_camera_starts_and_stops():
    """Verify camera lifecycle signals work correctly.

    This test verifies that the CameraBackend module can be imported
    and that camera start/stop lifecycle signals are emitted properly.
    Currently expected to fail with import error since camera_backend.py
    has not been created yet.
    """
    from core.camera_backend import CameraBackend

    # Initialize camera backend
    backend = CameraBackend()

    # Verify camera can be started
    # (test will be expanded as backend implementation progresses)
    assert backend is not None

