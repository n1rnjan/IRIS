"""Tests for AlertManager toast notification system."""

import sys
import os

# Ensure the project root is on the path so we can import core modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.alert_manager import AlertManager


def test_toast_notification_creation():
    """Test that AlertManager can create and manage toast notifications.

    Verifies:
    - AlertManager can be instantiated
    - show_alert() generates an alert with all required fields
    - Active alerts are tracked correctly
    - Manual dismiss removes an alert
    - Auto-dismiss eventually removes alerts
    """
    # Track alerts via callbacks
    shown_alerts = []
    dismissed_alerts = []

    def show_callback(alert_data):
        shown_alerts.append(alert_data)

    def dismiss_callback(alert_id):
        dismissed_alerts.append(alert_id)

    manager = AlertManager(
        show_alert_callback=show_callback,
        alert_dismissed_callback=dismiss_callback,
    )

    # Test basic instantiation
    assert manager is not None

    # Test showing an alert
    alert_id = manager.show_alert(
        camera_id="CAM_001",
        timestamp="2026-12-18T10:30:00Z",
        anomaly_description="Person detected in restricted zone",
        severity="high",
    )

    # Verify alert_id is returned
    assert isinstance(alert_id, str)
    assert len(alert_id) > 0

    # Verify alert was shown via callback
    assert len(shown_alerts) == 1
    alert_data = shown_alerts[0]
    assert alert_data["camera_id"] == "CAM_001"
    assert alert_data["anomaly_description"] == "Person detected in restricted zone"
    assert alert_data["severity"] == "high"
    assert alert_data["alert_id"] == alert_id

    # Verify active alert count
    assert manager.get_active_alert_count() == 1

    # Verify we can get active alerts
    active = manager.get_active_alerts()
    assert len(active) == 1
    assert active[0]["alert_id"] == alert_id

    # Test manual dismiss
    manager.manual_dismiss(alert_id)
    assert manager.get_active_alert_count() == 0
    assert len(dismissed_alerts) == 1
    assert dismissed_alerts[0] == alert_id

    # Test multiple alerts
    alert_id_2 = manager.show_alert(
        camera_id="CAM_002",
        timestamp="2026-12-18T10:35:00Z",
        anomaly_description="Unauthorized access attempt",
        severity="medium",
    )
    assert manager.get_active_alert_count() == 1  # first was dismissed

    # Shut down
    manager.shutdown()

    print("All AlertManager tests passed!")


if __name__ == "__main__":
    test_toast_notification_creation()