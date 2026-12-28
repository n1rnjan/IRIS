"""Alert Manager for IRIS surveillance dashboard.

Provides toast notification functionality for anomaly detections,
displayed in a right-side panel with auto-dismiss and manual dismiss.
"""

import logging
import threading
import time
from collections import deque
from typing import Callable, Deque, Dict, List, Optional

logger = logging.getLogger(__name__)


class AlertManager:
    """Manages toast notifications for anomaly detections.

    Consumes anomaly events from the tracking engine and generates
    toast notifications with camera source, timestamp, and description.
    Notifications auto-dismiss after 5 seconds with manual dismiss option.

    Callbacks:
        - show_alert(alert_data): Called when a new alert should be shown
        - alert_dismissed(alert_id): Called when an alert is dismissed (manual or auto)
    """

    AUTO_DISMISS_DELAY = 5.0  # seconds

    def __init__(
        self,
        show_alert_callback: Optional[Callable[[Dict], None]] = None,
        alert_dismissed_callback: Optional[Callable[[str], None]] = None,
    ):
        """Initialize the AlertManager.

        Args:
            show_alert_callback: Optional callback(alert_data) to display alerts in UI
            alert_dismissed_callback: Optional callback(alert_id) when alert is dismissed
        """
        self.show_alert_callback = show_alert_callback
        self.alert_dismissed_callback = alert_dismissed_callback

        # Thread-safe storage
        self._lock = threading.Lock()
        self._active_alerts: Dict[str, Dict] = {}  # alert_id -> alert_data
        self._alert_counter = 0
        self._dismiss_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

        # Start auto-dismiss timer thread
        self._start_dismiss_thread()

    def _start_dismiss_thread(self):
        """Start the background thread that handles auto-dismissal."""
        self._stop_event = threading.Event()
        self._dismiss_thread = threading.Thread(target=self._dismiss_loop, daemon=True)
        self._dismiss_thread.start()

    def _dismiss_loop(self):
        """Background loop that auto-dismisses alerts after timeout."""
        while not self._stop_event.is_set():
            self._stop_event.wait(0.5)
            if self._stop_event.is_set():
                break

            with self._lock:
                now = time.time()
                to_dismiss = []
                for alert_id, alert in self._active_alerts.items():
                    created = alert.get("_created_at", 0)
                    if now - created > self.AUTO_DISMISS_DELAY and not alert.get("_manual_dismissed", False):
                        to_dismiss.append(alert_id)

                for alert_id in to_dismiss:
                    self._dismiss_alert(alert_id, auto_dismiss=True)

    def _dismiss_alert(self, alert_id: str, auto_dismiss: bool = False):
        """Dismiss an alert and notify callbacks.

        Args:
            alert_id: The alert identifier
            auto_dismiss: Whether this was auto-dismissed (vs manual)
        """
        with self._lock:
            alert = self._active_alerts.pop(alert_id, None)

        if alert is None:
            return

        # Notify callback if provided
        if self.alert_dismissed_callback is not None:
            try:
                self.alert_dismissed_callback(alert_id)
            except Exception as e:
                logger.error(f"Error in alert_dismissed_callback: {e}")

        # Mark as manually dismissed if not auto
        if not auto_dismiss:
            with self._lock:
                if alert_id in self._active_alerts:
                    self._active_alerts[alert_id]["_manual_dismissed"] = True

        logger.debug(f"Alert dismissed: {alert_id} (auto={auto_dismiss})")

    def show_alert(
        self,
        camera_id: str,
        timestamp: str,
        anomaly_description: str,
        severity: str = "medium",
    ) -> str:
        """Generate and display a toast alert.

        Args:
            camera_id: The camera identifier where the anomaly was detected
            timestamp: ISO format timestamp of the detection
            anomaly_description: Description of the detected anomaly
            severity: Alert severity ("low", "medium", "high")

        Returns:
            The generated alert_id
        """
        alert_id = f"alert_{int(time.time() * 1000)}_{self._alert_counter}"
        self._alert_counter += 1

        alert_data = {
            "alert_id": alert_id,
            "camera_id": camera_id,
            "timestamp": timestamp,
            "anomaly_description": anomaly_description,
            "severity": severity,
            "_created_at": time.time(),
            "_manual_dismissed": False,
        }

        with self._lock:
            self._active_alerts[alert_id] = alert_data

        # Notify UI callback
        if self.show_alert_callback is not None:
            try:
                self.show_alert_callback(alert_data)
            except Exception as e:
                logger.error(f"Error in show_alert_callback: {e}")

        logger.info(f"Alert shown: {alert_data}")
        return alert_id

    def manual_dismiss(self, alert_id: str):
        """Manually dismiss an alert.

        Args:
            alert_id: The alert identifier to dismiss
        """
        with self._lock:
            alert = self._active_alerts.get(alert_id)
            if alert is not None:
                alert["_manual_dismissed"] = True
        self._dismiss_alert(alert_id, auto_dismiss=False)

    def get_active_alerts(self) -> List[Dict]:
        """Get list of currently active alerts.

        Returns:
            List of alert data dicts for currently active (non-dismissed) alerts
        """
        with self._lock:
            return [
                alert
                for alert in self._active_alerts.values()
                if not alert.get("_manual_dismissed", False)
            ]

    def get_active_alert_count(self) -> int:
        """Get count of currently active (non-dismissed) alerts.

        Returns:
            Number of active alerts
        """
        with self._lock:
            return sum(
                1
                for alert in self._active_alerts.values()
                if not alert.get("_manual_dismissed", False)
            )

    def shutdown(self):
        """Shut down the AlertManager, stopping background threads."""
        self._stop_event.set()
        if self._dismiss_thread is not None:
            self._dismiss_thread.join(timeout=2.0)
        with self._lock:
            self._active_alerts.clear()