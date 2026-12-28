#!/usr/bin/env python3
"""Object Detection Engine for IRIS.

Handles real-time object detection using Ultralytics YOLO models.
Recognizes humans, vehicles, and other relevant objects for surveillance.
"""

import cv2
import numpy as np
import logging
import time
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)


class ObjectDetector:
    """YOLO-based object detector for surveillance footage."""

    def __init__(
        self,
        model_size: str = "yolov8n.pt",
        conf_threshold: float = 0.25,
        iou_threshold: float = 0.45,
        device: str = "cpu",
    ):
        """Initialize the object detector.

        Args:
            model_size: YOLO model size (yolov8n.pt, yolov8s.pt, etc.)
            conf_threshold: Confidence threshold for detections
            iou_threshold: IoU threshold for NMS
            device: computation device ("cpu" or "cuda")
        """
        self.model_size = model_size
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.device = device
        self.model = None
        self._load_model()

    def _load_model(self):
        """Load the YOLO model."""
        try:
            from ultralytics import YOLO
            self.model = YOLO(self.model_size)
            self.model.to(self.device)
            logger.info(f"YOLO model loaded: {self.model_size} on {self.device}")
        except ImportError:
            logger.error("Ultralytics YOLO not installed. Install with: pip install ultralytics")
            raise
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {e}")
            raise

    def detect(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Detect objects in a frame.

        Returns list of detections with:
            - bbox: [x1, y1, x2, y2] in pixel coordinates
            - class_id: integer class ID
            - class_name: string class name
            - confidence: float confidence score
        """
        if self.model is None:
            raise RuntimeError("Model not loaded")

        start_time = time.time()
        results = self.model(frame, conf=self.conf_threshold, iou=self.iou_threshold)
        inference_time = time.time() - start_time

        detections = []
        for result in results:
            boxes = result.boxes
            for box in boxes:
                # Get bounding box
                bbox = box.xyxy[0].cpu().numpy().tolist()  # [x1, y1, x2, y2]

                # Get class ID and name
                class_id = int(box.cls[0].item())
                class_name = self.model.names[class_id]

                # Get confidence
                confidence = float(box.conf[0].item())

                detections.append({
                    "bbox": bbox,
                    "class_id": class_id,
                    "class_name": class_name,
                    "confidence": confidence,
                })

        logger.debug(f"Detected {len(detections)} objects in {inference_time:.3f}s")
        return detections

    def draw_detections(
        self,
        frame: np.ndarray,
        detections: List[Dict[str, Any]],
        tracking_ids: List[int] = None,
    ) -> np.ndarray:
        """Draw bounding boxes and labels on a frame.

        Returns the frame with detections drawn.
        """
        output_frame = frame.copy()

        for i, detection in enumerate(detections):
            bbox = detection["bbox"]
            class_name = detection["class_name"]
            confidence = detection["confidence"]
            class_id = detection["class_id"]

            x1, y1, x2, y2 = map(int, bbox)

            # Choose color based on class
            color = self._get_class_color(class_id)

            # Draw bounding box
            cv2.rectangle(output_frame, (x1, y1), (x2, y2), color, 2)

            # Draw label background
            label = f"{class_name} {confidence:.2f}"
            label_size = cv2.getTextSize(
                label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2
            )[0]

            # Position label above bbox or inside if space
            label_y1 = max(y1, label_size[1] + 10)
            label_y2 = label_y1 + label_size[1] + 4

            cv2.rectangle(
                output_frame,
                (x1, label_y1 - label_size[1] - 4),
                (x1 + label_size[0] + 8, label_y2),
                color,
                -1,
            )

            # Put text
            cv2.putText(
                output_frame,
                label,
                (x1 + 4, label_y1 - 4),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                2,
            )

            # Draw tracking ID if provided
            if tracking_ids and i < len(tracking_ids):
                id_label = f"ID:{tracking_ids[i]}"
                cv2.putText(
                    output_frame,
                    id_label,
                    (x1 + 4, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 255, 0),
                    2,
                )

        return output_frame

    def _get_class_color(self, class_id: int) -> Tuple[int, int, int]:
        """Get RGB color for a class ID."""
        # Color palette for common surveillance classes
        colors = {
            0: (255, 0, 0),   # person - red
            1: (0, 255, 0),   # car - green
            2: (0, 0, 255),   # motorcycle - blue
            3: (255, 255, 0), # bus - yellow
            4: (255, 0, 255), # magenta
            5: (0, 255, 255), # cyan
        }
        return colors.get(class_id, (128, 128, 128))