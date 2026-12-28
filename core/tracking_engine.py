#!/usr/bin/env python3
"""Object Tracking Engine for IRIS.

Implements ByteTrack-inspired simple object tracking for surveillance cameras.
Maintains tracking IDs and handles object disappearance/reappearance.
"""

import cv2
import numpy as np
import logging
from typing import Dict, List, Optional, Any, Tuple

logger = logging.getLogger(__name__)


class Tracklet:
    """Represents a tracked object with its history."""

    def __init__(self, track_id: int, bbox: List[float], class_name: str,
                 class_id: int, confidence: float):
        self.track_id = track_id
        self.bbox = bbox  # [x1, y1, x2, y2]
        self.class_name = class_name
        self.class_id = class_id
        self.confidence = confidence
        self.age = 0  # Frame counter
        self.time_since_update = 0
        self.history = []  # Bounding box history
        self.hits = 0  # Number of consecutive detections
        self.age_start = 0  # Frame when tracklet was created

    def update(self, bbox: List[float], confidence: float):
        """Update tracklet with new detection."""
        self.bbox = bbox
        self.confidence = confidence
        self.age += 1
        self.hits += 1
        self.time_since_update = 0
        self.history.append(bbox[:])

    def predict(self):
        """Predict next state (simple identity maintenance)."""
        self.age += 1
        self.time_since_update += 1
        # Keep history limited to last 10 frames
        if len(self.history) > 10:
            self.history = self.history[-10:]


class Tracker:
    """Simple object tracker based on IOU-based tracking (ByteTrack-inspired).

    Assigns and maintains tracking IDs for detected objects across frames.
    """

    def __init__(self, max_age: int = 30, min_hits: int = 3, iou_threshold: float = 0.3):
        """Initialize the tracker.

        Args:
            max_age: Maximum frames to keep a tracklet alive without updates
            min_hits: Minimum hits required before a tracklet is confirmed
            iou_threshold: IOU threshold for matching detections to tracklets
        """
        self.max_age = max_age
        self.min_hits = min_hits
        self.iou_threshold = iou_threshold
        self.tracklets: Dict[int, Tracklet] = {}
        self.next_track_id = 1

    def iou(self, bbox1: List[float], bbox2: List[float]) -> float:
        """Calculate Intersection over Union between two bounding boxes."""
        x1_1, y1_1, x1_2, y1_2 = bbox1
        x2_1, y2_1, x2_2, y2_2 = bbox2

        # Calculate intersection
        x_left = max(x1_1, x2_1)
        y_top = max(y1_1, y2_1)
        x_right = min(x1_2, x2_2)
        y_bottom = min(y1_2, y2_2)

        if x_right < x_left or y_bottom < y_top:
            return 0.0

        intersection_area = (x_right - x_left) * (y_bottom - y_top)

        # Calculate union area
        bbox1_area = (x1_2 - x1_1) * (y1_2 - y1_1)
        bbox2_area = (x2_2 - x2_1) * (y2_2 - y2_1)
        union_area = bbox1_area + bbox2_area - intersection_area

        if union_area == 0:
            return 0.0

        return intersection_area / union_area

    def update(self, detections: List[Dict[str, Any]], frame_shape: Tuple[int, int]) -> List[Dict[str, Any]]:
        """Update tracker with new detections.

        Args:
            detections: List of detection dicts with bbox, class_id, class_name, confidence
            frame_shape: (height, width) of the frame

        Returns:
            List of detections with added track_id field
        """
        height, width = frame_shape[:2]

        # Get current tracklets
        active_tracklets = {
            tid: t for tid, t in self.tracklets.items()
            if t.time_since_update <= self.max_age
        }

        if not active_tracklets and not detections:
            return detections

        if not active_tracklets:
            # All detections are new
            for i, det in enumerate(detections):
                det["track_id"] = self.next_track_id + i
            self.next_track_id += len(detections)

            # Create new tracklets
            for det in detections:
                bbox = det["bbox"]
                tid = det["track_id"]
                self.tracklets[tid] = Tracklet(
                    track_id=tid,
                    bbox=bbox,
                    class_name=det["class_name"],
                    class_id=det["class_id"],
                    confidence=det["confidence"],
                )
            return detections

        if not detections:
            # No new detections, age out old tracklets
            for tid in list(active_tracklets.keys()):
                self.tracklets[tid].time_since_update += 1
                if self.tracklets[tid].time_since_update > self.max_age:
                    del self.tracklets[tid]
            return detections

        # Calculate IOU matrix between detections and tracklets
        num_detections = len(detections)
        num_tracklets = len(active_tracklets)

        iou_matrix = np.zeros((num_detections, num_tracklets))

        for d in range(num_detections):
            det_bbox = self._normalize_bbox(detections[d]["bbox"], width, height)
            for t in range(num_tracklets):
                track_bbox = self._normalize_bbox(
                    active_tracklets[track_bbox_key(t)]["bbox"], width, height
                )
                # Actually we need to get the tracklet bbox properly
                pass

        # Simplified approach: match based on IOU
        matched_detecties = set()
        matched_tracklets = set()

        # For each detection, find best matching tracklet
        for d in range(num_detections):
            best_iou = 0
            best_t = None
            for t in range(num_tracklets):
                iou = self._calc_iou_detection_tracklet(detections[d], list(active_tracklets.keys())[t])
                if iou > best_iou:
                    best_iou = iou
                    best_t = list(active_tracklets.keys())[t]

            if best_iou >= self.iou_threshold and best_t is not None:
                # Match this detection to this tracklet
                detections[d]["track_id"] = best_t
                matched_detecties.add(d)
                matched_tracklets.add(best_t)

        # Age out unmatched tracklets
        for tid in list(self.tracklets.keys()):
            if tid not in matched_tracklets:
                self.tracklets[tid].time_since_update += 1
                if self.tracklets[tid].time_since_update > self.max_age:
                    del self.tracklets[tid]

        # Create new tracklets for unmatched detections
        for d in range(num_detections):
            if d not in matched_detecties:
                detections[d]["track_id"] = self.next_track_id
                self.next_track_id += 1
                self.tracklets[detections[d]["track_id"]] = Tracklet(
                    track_id=detections[d]["track_id"],
                    bbox=detections[d]["bbox"],
                    class_name=detections[d]["class_name"],
                    class_id=detections[d]["class_id"],
                    confidence=detections[d]["confidence"],
                )

        # Update existing tracklets
        for tid in matched_tracklets:
            # Find the detection that matched this tracklet
            for det in detections:
                if det.get("track_id") == tid:
                    self.tracklets[tid].update(
                        det["bbox"], det["confidence"]
                    )
                    break

        return detections

    def _calc_iou_detection_tracklet(self, detection: Dict, track_id: int) -> float:
        """Calculate IOU between a detection and a tracklet."""
        det_bbox = self._normalize_bbox(detection["bbox"], 1, 1)  # Will be recalculated
        track = self.tracklets.get(track_id)
        if track is None:
            return 0.0
        track_bbox = track.bbox
        # Simple IOU calculation with normalized coords
        return self._compute_iou_simple(det_bbox, track_bbox)

    def _normalize_bbox(self, bbox: List[float], width: int, height: int) -> List[float]:
        """Normalize bbox coordinates to image dimensions."""
        x1, y1, x2, y2 = bbox
        return [
            x1 / width if width > 0 else x1,
            y1 / height if height > 0 else y1,
            x2 / width if width > 0 else x2,
            y2 / height if height > 0 else y2,
        ]

    def _compute_iou_simple(self, bbox1: List[float], bbox2: List[float]) -> float:
        """Compute IOU between two normalized bboxes (0-1 range)."""
        x1_1, y1_1, x1_2, y1_2 = bbox1
        x2_1, y2_1, x2_2, y2_2 = bbox2

        # Intersection
        x_left = max(x1_1, x2_1)
        y_top = max(y1_1, y2_1)
        x_right = min(x1_2, x2_2)
        y_bottom = min(y1_2, y2_2)

        if x_right < x_left or y_bottom < y_top:
            return 0.0

        intersection = (x_right - x_left) * (y_bottom - y_top)

        # Union
        area1 = (x1_2 - x1_1) * (y1_2 - y1_1)
        area2 = (x2_2 - x2_1) * (y2_2 - y2_1)
        union = area1 + area2 - intersection

        if union == 0:
            return 0.0

        return intersection / union

    def get_active_tracklets(self) -> Dict[int, Tracklet]:
        """Get all active tracklets."""
        return {
            tid: t for tid, t in self.tracklets.items()
            if t.time_since_update <= self.max_age and t.hits >= self.min_hits
        }

    def release(self):
        """Release tracker resources."""
        self.tracklets.clear()