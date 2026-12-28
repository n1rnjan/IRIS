"""UI Components for IRIS surveillance dashboard.

Provides camera selection grid and alert/toast notification components
built on top of the local-first backend (CameraBackend, DetectionEngine,
TrackingEngine, PeopleCounter).
"""

import logging
import threading
from typing import Callable, Dict, List, Optional

try:
    from PySide6.QtWidgets import QWidget, QGridLayout, QLabel, QPushButton, QFrame, QSizePolicy
    from PySide6.QtGui import QPixmap, QImage
    from PySide6.QtCore import Qt, QTimer, Slot
    HAS_PYSIDE6 = True
    from PySide6.QtCore import Signal
except ImportError:
    HAS_PYSIDE6 = False
    logging.warning("PySide6 not available, using Python threading fallback")

    # Simple no-op Signal class when PySide6 is unavailable
    # Can be called as Signal(str) but emit is a no-op
    class Signal:
        """No-op signal class for headless environments without PySide6."""
        def __init__(self, *args, **kwargs):
            # Accept any args; emit is always a no-op
            pass

        def emit(self, *args, **kwargs):
            # Emit is a no-op; nothing happens
            pass


# At module level, Signal is always a class (or PySide6's Signal).
# camera_selected = Signal(str) below will instantiate it.


logger = logging.getLogger(__name__)


# ----------------------------------------------------------------------
# CameraGrid class: conditional inheritance based on PySide6 availability
# ----------------------------------------------------------------------


class CameraGrid:
    """Grid of camera thumbnails for camera selection in the IRIS dashboard.

    Consumes CameraBackend signals:
    - camera_started(camera_id): enables selected camera thumbnail
    - camera_stopped(camera_id): disables thumbnail, shows offline state
    - frame_available(camera_id, frame): updates live feed thumbnail

    Produces:
    - camera_selected(camera_id) signal emitted when a camera thumbnail is clicked
    """

    # Signal emitted when a camera thumbnail is clicked
    # Note: Signal is PySide6's Qt Signal; when PySide6 unavailable, this
    # is a placeholder and actual signal emission is no-op
    camera_selected = Signal(str)  # camera_id

    def __init__(self, camera_manager=None, camera_backend=None, parent=None):
        """Initialize the CameraGrid.

        Args:
            camera_manager: Optional CameraManager instance
            camera_backend: Optional CameraBackend instance for frame integration
            parent: Optional QWidget parent (ignored when PySide6 unavailable)
        """
        self.camera_manager = camera_manager
        self.camera_backend = camera_backend
        self.camera_ids: List[str] = []
        self.camera_labels: Dict[str, object] = {}
        self.thumbnail_size = 180
        self._frame_placeholders: Dict[str, object] = {}

        # Setup UI - conditional on PySide6 availability
        if HAS_PYSIDE6:
            self._init_ui_pyside(parent)
        else:
            self._init_ui_fallback()

        # Register callbacks if CameraBackend is provided
        if self.camera_backend is not None and HAS_PYSIDE6:
            self._register_callbacks()

    def _init_ui_pyside(self, parent=None):
        """Initialize UI with PySide6 widgets."""
        from PySide6.QtWidgets import QGridLayout

        self.setLayout(QGridLayout())
        self.layout().setSpacing(10)
        self.layout().setContentsMargins(10, 10, 10, 10)

    def _init_ui_fallback(self):
        """Initialize minimal UI for headless/testing environments."""
        pass

    def set_camera_manager(self, camera_manager):
        """Set the CameraManager instance.

        Args:
            camera_manager: CameraManager instance
        """
        self.camera_manager = camera_manager

    def set_camera_backend(self, camera_backend):
        """Set the CameraBackend instance and register callbacks.

        Args:
            camera_backend: CameraBackend instance
        """
        self.camera_backend = camera_backend
        if HAS_PYSIDE6:
            self._register_callbacks()

    def _register_callbacks(self):
        """Register CameraBackend callback signals."""
        if self.camera_backend is None or not HAS_PYSIDE6:
            return

        try:
            self.camera_backend.register_callback("camera_started", self._on_camera_started)
            self.camera_backend.register_callback("camera_stopped", self._on_camera_stopped)
            self.camera_backend.register_callback("frame_available", self._on_frame_available)
            self.camera_backend.register_callback("camera_error", self._on_camera_error)
        except Exception as e:
            logger.error(f"Failed to register CameraBackend callbacks: {e}")

    def add_camera(self, camera_id: str, name: str = None):
        """Add a camera to the grid.

        Args:
            camera_id: Unique camera identifier
            name: Optional display name
        """
        self.camera_ids.append(camera_id)

        if HAS_PYSIDE6:
            self._add_camera_pyside(camera_id, name)
        else:
            self._add_camera_fallback(camera_id, name)

        logger.info(f"Added camera {camera_id} to grid")

    def _add_camera_pyside(self, camera_id: str, name: str = None):
        """Add camera using PySide6 widgets."""
        from PySide6.QtWidgets import QLabel

        label = QLabel()
        label.setFixedSize(self.thumbnail_size, self.thumbnail_size)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet(
            "QLabel {"
            "   border: 2px solid #666666;"
            "   border-radius: 8px;"
            "   background-color: #2d2d2d;"
            "   color: #888888;"
            "   font-size: 12px;"
            "}"
        )
        label.setText(name or camera_id)
        label.setToolTip(camera_id)

        # Connect click signal
        label.mousePressEvent = lambda event, cid=camera_id: self._on_camera_click(cid)

        # Store reference
        self.camera_labels[camera_id] = label

        # Add to grid - calculate position
        index = len(self.camera_labels) - 1
        row = index // 3
        col = index % 3

        self.layout().addWidget(label, row, col)

        # Initialize frame placeholder if not exists
        if camera_id not in self._frame_placeholders:
            # Placeholder - in real PySide6 would be QPixmap
            self._frame_placeholders[camera_id] = None
            label.setText(name or camera_id)

    def _add_camera_fallback(self, camera_id: str, name: str = None):
        """Add camera using fallback (no GUI)."""
        # Just track the camera ID; no visual widgets
        pass

    def remove_camera(self, camera_id: str):
        """Remove a camera from the grid.

        Args:
            camera_id: Camera identifier to remove
        """
        if camera_id in self.camera_labels:
            label = self.camera_labels.pop(camera_id)

            if HAS_PYSIDE6:
                self._remove_camera_pyside(camera_id)
            # Fallback: just remove from tracking

            self.camera_ids.remove(camera_id)

            # Remove placeholder
            self._frame_placeholders.pop(camera_id, None)

            # Re-layout remaining cameras
            self._re_layout_cameras()

        logger.info(f"Removed camera {camera_id} from grid")

    def _remove_camera_pyside(self, camera_id: str):
        """Remove camera widget using PySide6."""
        from PySide6.QtWidgets import QLabel

        if camera_id in self.camera_labels:
            label = self.camera_labels[camera_id]
            self.layout().removeWidget(label)
            label.deleteLater()

    def _re_layout_cameras(self):
        """Re-layout cameras after removal."""
        for i, camera_id in enumerate(self.camera_ids):
            label = self.camera_labels[camera_id]
            row = i // 3
            col = i % 3
            # Trigger layout update
            try:
                self.layout().setGeometry(
                    0, 0, self.width(), self.height()
                )
            except Exception:
                pass

    def update_frame(self, camera_id: str, frame):
        """Update the camera thumbnail with a new frame.

        Args:
            camera_id: Camera identifier
            frame: OpenCV frame (numpy array)
        """
        if camera_id not in self.camera_labels:
            return

        if HAS_PYSIDE6:
            self._update_frame_pyside(camera_id, frame)
        else:
            # Fallback: just log that frame was received
            logger.debug(f"Frame received for {camera_id} (headless mode)")

    def _update_frame_pyside(self, camera_id: str, frame):
        """Update camera thumbnail using PySide6."""
        from PySide6.QtWidgets import QLabel
        import cv2

        label = self.camera_labels[camera_id]

        try:
            # Convert OpenCV frame to QPixmap
            if frame is None:
                label.setText(camera_id)
                return

            # Convert BGR to RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            # Resize frame to thumbnail size
            height, width = rgb_frame.shape[:2]
            scale = min(
                self.thumbnail_size / width, self.thumbnail_size / height
            )
            new_width = max(1, int(width * scale))
            new_height = max(1, int(height * scale))
            resized = cv2.resize(rgb_frame, (new_width, new_height))

            # Convert to QImage
            qimage = QImage(
                resized.data, new_width, new_height,
                new_width * 3, QImage.Format.Format_RGB888,
            )

            # Convert to QPixmap
            pixmap = QPixmap.fromImage(qimage)
            label.setPixmap(pixmap.scaled(
                self.thumbnail_size, self.thumbnail_size,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            ))
        except Exception as e:
            logger.error(f"Failed to update frame for {camera_id}: {e}")
            label.setText(camera_id)

    # ------------------------------------------------------------------
    # Callback handlers for CameraBackend signals
    # ------------------------------------------------------------------

    def _on_camera_started(self, camera_id: str):
        """Handle camera_started signal from CameraBackend.

        Args:
            camera_id: Camera identifier
        """
        if camera_id in self.camera_labels:
            label = self.camera_labels[camera_id]
            if HAS_PYSIDE6:
                # Enable the thumbnail (reset to default style)
                label.setStyleSheet(
                    "QLabel {"
                    "   border: 2px solid #007AFF;"
                    "   border-radius: 8px;"
                    "   background-color: #2d2d2d;"
                    "   color: #ffffff;"
                    "   font-size: 12px;"
                    "}"
                )

    def _on_camera_stopped(self, camera_id: str):
        """Handle camera_stopped signal from CameraBackend.

        Args:
            camera_id: Camera identifier
        """
        if camera_id in self.camera_labels:
            label = self.camera_labels[camera_id]
            if HAS_PYSIDE6:
                # Disable the thumbnail
                label.setStyleSheet(
                    "QLabel {"
                    "   border: 2px solid #666666;"
                    "   border-radius: 8px;"
                    "   background-color: #2d2d2d;"
                    "   color: #888888;"
                    "   font-size: 12px;"
                    "}"
                )

    def _on_frame_available(self, camera_id: str, frame):
        """Handle frame_available signal from CameraBackend.

        Args:
            camera_id: Camera identifier
            frame: OpenCV frame
        """
        self.update_frame(camera_id, frame)

    def _on_camera_error(self, camera_id: str, message: str):
        """Handle camera_error signal from CameraBackend.

        Args:
            camera_id: Camera identifier
            message: Error message
        """
        logger.error(f"Camera {camera_id} error: {message}")
        if camera_id in self.camera_labels:
            label = self.camera_labels[camera_id]
            if HAS_PYSIDE6:
                label.setStyleSheet(
                    "QLabel {"
                    "   border: 2px solid #FF0000;"
                    "   border-radius: 8px;"
                    "   background-color: #2d2d2d;"
                    "   color: #ffffff;"
                    "   font-size: 12px;"
                    "}"
                )
                label.setText(f"{camera_id}\nERROR")

    def _on_camera_click(self, camera_id: str):
        """Handle camera thumbnail click.

        Args:
            camera_id: Camera identifier that was clicked
        """
        # Only emit real signal if PySide6 available; otherwise no-op
        if HAS_PYSIDE6:
            self.camera_selected.emit(camera_id)

    def get_selected_camera_id(self) -> str:
        """Get the ID of the currently selected/active camera.

        Returns:
            Camera ID string, or None if no camera is selected
        """
        # Return the first camera that appears active/running
        for camera_id in self.camera_ids:
            if camera_id in self.camera_labels:
                label = self.camera_labels[camera_id]
                # Check if style indicates active (green border)
                try:
                    style = label.styleSheet()
                    if "007AFF" in style or "#007AFF" in style:
                        return camera_id
                except Exception:
                    pass
        return None

    def clear_selection(self):
        """Clear any active camera selection."""
        for camera_id in self.camera_ids:
            if camera_id in self.camera_labels:
                label = self.camera_labels[camera_id]
                if HAS_PYSIDE6:
                    label.setStyleSheet(
                        "QLabel {"
                        "   border: 2px solid #666666;"
                        "   border-radius: 8px;"
                        "   background-color: #2d2d2d;"
                        "   color: #888888;"
                        "   font-size: 12px;"
                        "}"
                    )
                    label.setText(camera_id)

    def get_camera_ids(self) -> List[str]:
        """Get list of camera IDs in the grid.

        Returns:
            List of camera identifier strings
        """
        return self.camera_ids.copy()


# ----------------------------------------------------------------------
# Python threading fallback when PySide6 is unavailable
# ----------------------------------------------------------------------


class CameraGridThreadingFallback:
    """Fallback CameraGrid implementation using Python threading when PySide6 is unavailable.

    Provides a minimal interface for camera selection grid functionality
    without GUI dependencies, useful for testing or headless environments.
    """

    def __init__(self, camera_manager=None, camera_backend=None):
        """Initialize the threading fallback.

        Args:
            camera_manager: Optional CameraManager instance
            camera_backend: Optional CameraBackend instance
        """
        self.camera_manager = camera_manager
        self.camera_backend = camera_backend
        self.camera_ids: List[str] = []
        self.camera_callbacks: Dict[str, Callable] = {}
        self._running = False

    def add_camera(self, camera_id: str, name: str = None):
        """Add a camera to the fallback grid.

        Args:
            camera_id: Unique camera identifier
            name: Optional display name
        """
        self.camera_ids.append(camera_id)
        self.camera_callbacks[camera_id] = []
        logger.info(f"Added camera {camera_id} to fallback grid")

    def register_camera_click(self, camera_id: str, callback: Callable):
        """Register a callback for when a camera is clicked.

        Args:
            camera_id: Camera identifier
            callback: Callable to invoke on click
        """
        self.camera_callbacks[camera_id] = callback

    def emit_camera_selected(self, camera_id: str):
        """Emit that a camera was selected (for testing/integration).

        Args:
            camera_id: Camera identifier
        """
        if camera_id in self.camera_callbacks and self.camera_callbacks[camera_id]:
            callback = self.camera_callbacks[camera_id]
            if callable(callback):
                callback(camera_id)

    def start_frame_processing(self, camera_id: str):
        """Start background frame processing for a camera.

        Args:
            camera_id: Camera identifier
        """
        if self._running:
            return
        self._running = True

        def process_frames():
            try:
                while self._running:
                    # Process frames in background thread
                    if self.camera_backend is not None:
                        # Would integrate with CameraBackend frame_available
                        pass
                    import time
                    time.sleep(0.1)
            except Exception as e:
                logger.error(f"Frame processing error for {camera_id}: {e}")
            finally:
                self._running = False

        thread = threading.Thread(target=process_frames, daemon=True)
        thread.start()

    def stop(self):
        """Stop the background processing threads."""
        self._running = False