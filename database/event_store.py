"""Database Event Store for IRIS surveillance system.

Provides batched, asynchronous SQLite writes for detection and occupancy
events via a background worker thread. Prevents UI blocking during
high-frequency logging.
"""

import sqlite3
import logging
import threading
import time
import queue
from typing import Deque, Dict, List, Optional, Any

logger = logging.getLogger(__name__)


class EventStore:
    """Manages batched, asynchronous writes to the SQLite database.

    Uses a background worker thread with a queue to handle high-frequency
    detection and occupancy logging without blocking the UI or detection
    loop. Writes are committed in batches for better performance.

    Args:
        db: Database instance for SQLite connection
        batch_size: Number of events to accumulate before a batch write
        flush_interval: Seconds between batch flushes regardless of count
    """

    def __init__(self, db: "Database", batch_size: int = 50, flush_interval: float = 1.0):
        self.db = db
        self.batch_size = batch_size
        self.flush_interval = flush_interval

        # Thread-safe queue for incoming events
        self._event_queue: "queue.Queue[Dict[str, Any]]" = queue.Queue()
        self._worker_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

        # In-memory cache for the current batch (RLock: flush may be
        # re-entered from _process_event while holding the lock)
        self._batch: List[Dict[str, Any]] = []
        self._batch_lock = threading.RLock()

        # Start the background worker thread
        self._start_worker()

    def _start_worker(self):
        """Start the background event processing thread."""
        self._stop_event = threading.Event()
        self._worker_thread = threading.Thread(
            target=self._worker_loop,
            daemon=True,
        )
        self._worker_thread.start()
        logger.info("EventStore worker thread started")

    def _worker_loop(self):
        """Background loop that processes events from the queue."""
        while not self._stop_event.is_set():
            # Wait for either an event or the flush interval
            try:
                timeout = self.flush_interval
                event = self._event_queue.get(timeout=timeout)
                self._process_event(event)
            except queue.Empty:
                # Flush any accumulated batch on timeout
                self._flush_batch()

    def _process_event(self, event: Dict[str, Any]):
        """Process a single event: add to batch or flush if batch is full."""
        with self._batch_lock:
            self._batch.append(event)
            if len(self._batch) >= self.batch_size:
                self._flush_batch()

    def _flush_batch(self):
        """Write the current batch to the database."""
        with self._batch_lock:
            if not self._batch:
                return

            batch = list(self._batch)
            self._batch = []

        try:
            if not self.db.conn:
                logger.warning("Database connection not initialized")
                return

            cursor = self.db.conn.cursor()

            # Categorize events and write to appropriate tables
            detection_events = []
            occupancy_events = []

            for event in batch:
                event_type = event.get("_event_type", "detection")
                if event_type == "detection":
                    detection_events.append(event)
                elif event_type == "occupancy":
                    occupancy_events.append(event)

            # Write detection events
            for event in detection_events:
                self._write_detection(cursor, event)

            # Write occupancy events
            for event in occupancy_events:
                self._write_occupancy(cursor, event)

            self.db.commit()

            logger.debug(f"Flushed batch of {len(batch)} events to database")

        except Exception as e:
            logger.error(f"Error flushing event batch: {e}")

    def _write_detection(self, cursor: sqlite3.Cursor, event: Dict[str, Any]):
        """Write a detection event to the detections table."""
        cursor.execute(
            """INSERT INTO detections
               (camera_id, track_id, class_name, class_id, confidence,
                bbox, center_point, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))""",
            (
                event.get("camera_id"),
                event.get("track_id"),
                event.get("class_name"),
                event.get("class_id"),
                event.get("confidence"),
                event.get("bbox"),
                event.get("center_point"),
            ),
        )

    def _write_occupancy(self, cursor: sqlite3.Cursor, event: Dict[str, Any]):
        """Write an occupancy event to the occupancy_records table."""
        cursor.execute(
            """INSERT INTO occupancy_records
               (camera_id, zone_id, person_count, occupancy_rate, timestamp)
               VALUES (?, ?, ?, ?, datetime('now'))""",
            (
                event.get("camera_id"),
                event.get("zone_id"),
                event.get("person_count"),
                event.get("occupancy_rate"),
            ),
        )

    def flush(self):
        """Immediately flush the current batch to the database."""
        self._flush_batch()

    def record_detection(
        self,
        camera_id: str,
        track_id: Optional[int] = None,
        class_name: str = "",
        class_id: int = 0,
        confidence: float = 0.0,
        bbox: Optional[List[float]] = None,
        center_point: Optional[List[float]] = None,
    ):
        """Record a detection event.

        Args:
            camera_id: The camera identifier
            track_id: Optional tracking ID
            class_name: Detected object class name
            class_id: Detected object class ID
            confidence: Detection confidence score
            bbox: Bounding box [x, y, w, h]
            center_point: Center point [x, y]
        """
        event = {
            "_event_type": "detection",
            "camera_id": camera_id,
            "track_id": track_id,
            "class_name": class_name,
            "class_id": class_id,
            "confidence": confidence,
            "bbox": bbox,
            "center_point": center_point,
        }
        try:
            self._event_queue.put_nowait(event)
        except Exception as e:
            logger.error(f"Failed to queue detection event: {e}")

    def record_occupancy(
        self,
        camera_id: str,
        zone_id: Optional[str] = None,
        person_count: int = 0,
        occupancy_rate: float = 0.0,
    ):
        """Record an occupancy event.

        Args:
            camera_id: The camera identifier
            zone_id: Optional zone identifier
            person_count: Number of people detected in the zone
            occupancy_rate: Occupancy rate as a percentage (0.0 - 100.0)
        """
        event = {
            "_event_type": "occupancy",
            "camera_id": camera_id,
            "zone_id": zone_id,
            "person_count": person_count,
            "occupancy_rate": occupancy_rate,
        }
        try:
            self._event_queue.put_nowait(event)
        except Exception as e:
            logger.error(f"Failed to queue occupancy event: {e}")

    def shutdown(self):
        """Shut down the event store worker thread."""
        logger.info("Shutting down EventStore...")
        self._stop_event.set()

        # Flush any remaining batch
        self.flush()

        # Wait for the worker thread to finish (with timeout)
        if self._worker_thread is not None:
            self._worker_thread.join(timeout=3.0)
            logger.info("EventStore worker thread stopped")


# Convenience function for quick integration
def integrate_with_detection_engine(
    event_store: EventStore,
    detection_results: List[Dict[str, Any]],
    camera_id: str,
):
    """Batch record multiple detection results from a detection engine.

    Args:
        event_store: The EventStore instance
        detection_results: List of detection result dicts from the detector
        camera_id: The camera identifier these results belong to
    """
    for result in detection_results:
        event_store.record_detection(
            camera_id=camera_id,
            track_id=result.get("track_id"),
            class_name=result.get("class_name", ""),
            class_id=result.get("class_id", 0),
            confidence=result.get("confidence", 0.0),
            bbox=result.get("bbox"),
            center_point=result.get("center_point"),
        )