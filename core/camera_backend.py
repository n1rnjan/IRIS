"""Camera Backend Module for IRIS.

Wraps camera_manager.py functionality for local-first backend camera
acquisition and frame processing. Uses Python threading for background
frame capture when PySide6 is not available.
"""

import cv2
import logging
import threading
import time
from typing import Dict, List, Optional, Any, Callable

try:
    from PySide6.QtCore import QObject, Signal
    HAS_PYSIDE6 = True
except ImportError:
    HAS_PYSIDE6 = False

    class QObject:
        """Dummy QObject for headless environments."""
        def __init__(self, *args, **kwargs):
            pass

    class Signal:
        """Dummy Signal for headless environments."""
        def __init__(self, *args, **kwargs):
            pass

        def emit(self, *args, **kwargs):
            pass

        def connect(self, *args, **kwargs):
            pass

logger = logging.getLogger(__name__)


class CameraBackend(QObject):
    """Manages camera streams for local-first backend camera acquisition.

    Provides camera lifecycle management with threading-based frame capture.
    Supports PySide6 signals when available, falling back to callbacks.
    """

    # PySide6 Signals
    frame_available = Signal(object)  # camera_id, frame
    camera_connected = Signal(str, bool)  # camera_id, is_connected
    camera_disconnected = Signal(str)  # camera_id
    camera_started = Signal(str)  # camera_id
    camera_stopped = Signal(str)  # camera_id
    camera_error = Signal(str, str)  # camera_id, error_message

    def __init__(self):
        super().__init__()
        self.camera_manager = None
        self.camera_threads: Dict[str, threading.Thread] = {}
        self.frame_processors: Dict[str, "FrameProcessor"] = {}
        self.is_running = True  # Changed to True by default for loop
        self._callbacks = {
            "camera_started": [],
            "camera_stopped": [],
            "camera_error": [],
            "frame_available": [],
            "camera_connected": [],
            "camera_disconnected": [],
        }

    def register_callback(self, event: str, callback: Callable):
        """Register a callback for a camera event (fallback for no PySide6)."""
        if event in self._callbacks:
            self._callbacks[event].append(callback)

    def _emit(self, event: str, *args):
        """Emit an event via PySide6 signals or fallback callbacks."""
        # 1. Emit via PySide6 Signal if available
        if HAS_PYSIDE6:
            signal = getattr(self, event, None)
            if signal and hasattr(signal, 'emit'):
                try:
                    signal.emit(*args)
                except Exception as e:
                    logger.error(f"Signal emit error for {event}: {e}")

        # 2. Emit via fallback callbacks
        for cb in self._callbacks.get(event, []):
            try:
                cb(*args)
            except Exception as e:
                logger.error(f"Callback error for {event}: {e}")

    def set_camera_manager(self, manager):
        """Inject the camera manager instance."""
        self.camera_manager = manager
        logger.info("Camera manager injected into CameraBackend")

    def add_camera(self, camera_id: str, name: str, location: str,
                   stream_type: str, stream_url: str = "",
                   zone_polygon: List[List[int]] = None,
                   occupancy_limit: int = 0) -> str:
        """Add a camera to the backend.

        Args:
            camera_id: Unique camera identifier
            name: Human-readable camera name
            location: Physical location
            stream_type: "usb", "rtsp", "file", "onvif"
            stream_url: RTSP URL or file path
            zone_polygon: Optional polygon for zone-based counting
            occupancy_limit: Optional occupancy limit

        Returns:
            camera_id
        """
        if self.camera_manager is None:
            from core.camera_manager import CameraManager
            self.camera_manager = CameraManager()

        from core.camera_manager import CameraConfig
        config = CameraConfig(
            camera_id=camera_id,
            name=name,
            location=location,
            stream_type=stream_type,
            stream_url=stream_url,
            zone_polygon=zone_polygon or [],
            occupancy_limit=occupancy_limit,
        )
        camera_id = self.camera_manager.add_camera(config)
        logger.info(f"Camera added via backend: {name} (ID: {camera_id})")
        return camera_id

    def start_camera(self, camera_id: str) -> bool:
        """Start a camera stream with background processing.

        Args:
            camera_id: Camera identifier

        Returns:
            True if started successfully
        """
        if self.camera_manager is None:
            logger.error("Camera manager not initialized")
            self._emit("camera_error", camera_id, "Camera manager not initialized")
            return False

        config = self.camera_manager.get_camera(camera_id)
        if not config:
            logger.error(f"Camera {camera_id} not found in manager")
            self._emit("camera_error", camera_id, f"Camera {camera_id} not found")
            return False

        # Stop any existing thread for this camera
        if camera_id in self.camera_threads:
            self.stop_camera(camera_id)

        # Create and start frame processing thread
        thread = threading.Thread(
            target=self._frame_process_loop,
            args=(camera_id, config),
            daemon=True,
        )
        self.camera_threads[camera_id] = thread
        self.frame_processors[camera_id] = None  # Will be set in loop

        thread.start()

        self._emit("camera_started", camera_id)
        self._emit("camera_connected", camera_id, True)

        logger.info(f"Camera started via backend: {camera_id}")
        return True

    def stop_camera(self, camera_id: str) -> bool:
        """Stop a camera stream and cleanup resources.

        Args:
            camera_id: Camera identifier

        Returns:
            True if stopped successfully
        """
        if camera_id in self.camera_threads:
            thread = self.camera_threads[camera_id]
            # Request the processor to stop (will be handled in thread loop)
            thread.join(timeout=5.0)  # Wait up to 5s
            del self.camera_threads[camera_id]

        if camera_id in self.frame_processors:
            del self.frame_processors[camera_id]

        if self.camera_manager:
            self.camera_manager.stop_camera(camera_id)

        self._emit("camera_stopped", camera_id)
        self._emit("camera_connected", camera_id, False)

        logger.info(f"Camera stopped via backend: {camera_id}")
        return True

    def _frame_process_loop(self, camera_id: str, config):
        """Main frame capture loop running in a daemon thread."""
        cap = cv2.VideoCapture(config.stream_url)

        if not cap.isOpened():
            logger.error(f"Could not open camera stream: {camera_id}")
            self._emit("camera_error", camera_id, f"Could not open stream: {config.stream_url}")
            self._emit("frame_available", camera_id, None)
            return

        self._emit("camera_connected", camera_id, True)

        try:
            while self.is_running:
                ret, frame = cap.read()
                if ret and frame is not None:
                    self._emit("frame_available", camera_id, frame)
                else:
                    # Frame drop or stream end - short wait before retry
                    time.sleep(0.033)  # ~30 FPS
        except Exception as e:
            logger.error(f"Frame processing error for {camera_id}: {e}")
            self._emit("camera_error", camera_id, str(e))
        finally:
            cap.release()
            self._emit("frame_available", camera_id, None)

    def release_all(self):
        """Release all camera resources."""
        self.is_running = False
        for camera_id in list(self.camera_threads.keys()):
            self.stop_camera(camera_id)
        if self.camera_manager:
            self.camera_manager.release_all()
