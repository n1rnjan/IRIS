#!/usr/bin/env python3
"""Camera Manager Module for IRIS.

Handles surveillance camera connection, configuration, and lifecycle management.
Supports USB/webcams, RTSP/IP cameras, and local video files.
"""

import cv2
import json
import os
import logging
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


class CameraConfig:
    """Configuration for a single camera."""

    def __init__(
        self,
        camera_id: str,
        name: str,
        location: str,
        stream_type: str,  # "usb", "rtsp", "file", "onvif"
        stream_url: str = "",
        zone_polygon: List[List[int]] = None,
        occupancy_limit: int = 0,
    ):
        self.camera_id = camera_id
        self.name = name
        self.location = location
        self.stream_type = stream_type
        self.stream_url = stream_url
        self.zone_polygon = zone_polygon or []
        self.occupancy_limit = occupancy_limit
        self.is_active = False
        self.is_connected = False
        self.frame_count = 0
        self.people_count = 0


class CameraManager:
    """Manages multiple camera streams and their lifecycle."""

    def __init__(self):
        self.cameras: Dict[str, Any] = {}
        self.camera_configs: Dict[str, CameraConfig] = {}
        self.stream_processors = {}

    def add_camera(self, config: CameraConfig) -> str:
        """Add a new camera with the given configuration.

        Returns the camera ID.
        """
        camera_id = config.camera_id
        self.camera_configs[camera_id] = config
        self.cameras[camera_id] = None  # Will hold VideoCapture object
        self.stream_processors[camera_id] = None  # Will hold processing thread

        logger.info(f"Camera added: {config.name} (ID: {camera_id})")
        return camera_id

    def remove_camera(self, camera_id: str) -> bool:
        """Remove a camera and stop its stream."""
        if camera_id not in self.cameras:
            logger.warning(f"Camera {camera_id} not found")
            return False

        self.stop_camera(camera_id)
        del self.cameras[camera_id]
        del self.camera_configs[camera_id]
        del self.stream_processors[camera_id]

        logger.info(f"Camera removed: {camera_id}")
        return True

    def get_camera(self, camera_id: str) -> Optional[CameraConfig]:
        """Get camera configuration by ID."""
        return self.camera_configs.get(camera_id)

    def list_cameras(self) -> List[CameraConfig]:
        """List all camera configurations."""
        return list(self.camera_configs.values())

    def start_camera(self, camera_id: str) -> bool:
        """Start a camera stream."""
        config = self.get_camera(camera_id)
        if not config:
            logger.error(f"Camera {camera_id} not found")
            return False

        # Release any existing capture
        self.stop_camera(camera_id)

        # Open the video stream
        cap = cv2.VideoCapture(config.stream_url)

        if not cap.isOpened():
            logger.error(f"Could not open camera stream: {camera_id}")
            return False

        self.cameras[camera_id] = cap
        config.is_connected = True
        config.is_active = True

        logger.info(f"Camera started: {camera_id}")
        return True

    def stop_camera(self, camera_id: str) -> bool:
        """Stop a camera stream."""
        if camera_id not in self.cameras:
            return True

        cap = self.cameras[camera_id]
        if cap is not None:
            cap.release()

        self.cameras[camera_id] = None
        if camera_id in self.camera_configs:
            self.camera_configs[camera_id].is_active = False
            self.camera_configs[camera_id].is_connected = False

        logger.info(f"Camera stopped: {camera_id}")
        return True

    def read_frame(self, camera_id: str) -> Optional[Any]:
        """Read a frame from a camera."""
        cap = self.cameras.get(camera_id)
        if cap is None:
            return None

        ret, frame = cap.read()
        if not ret:
            return None

        return frame

    def release_all(self):
        """Release all camera resources."""
        for camera_id in list(self.cameras.keys()):
            self.stop_camera(camera_id)


class CameraZone:
    """Represents a detection zone for a camera."""

    def __init__(self, zone_id: str, name: str, polygon: List[List[int]]):
        self.zone_id = zone_id
        self.name = name
        self.polygon = polygon  # List of [x, y] points
        self.entry_count = 0
        self.exit_count = 0
        self.current_occupancy = 0

    def is_point_in_zone(self, point: List[int]) -> bool:
        """Check if a point is inside the zone polygon."""
        # Simple point-in-polygon using ray casting
        x, y = point
        inside = False

        p1x, p1y = self.polygon[0]
        for i in range(len(self.polygon) + 1):
            p2x, p2y = self.polygon[i % len(self.polygon)]
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xinters:
                            inside = not inside
            p1x, p1y = p2x, p2y

        return inside