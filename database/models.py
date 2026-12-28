#!/usr/bin/env python3
"""Database Models for IRIS.

Defines the database schema and models for the application.
"""

import sqlite3
import json
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)


class Database:
    """SQLite database manager for IRIS."""

    def __init__(self, db_path: str = "iris.db"):
        self.db_path = db_path
        self.conn = None
        self._init_db()

    def _init_db(self):
        """Initialize database tables."""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")

        cursor = self.conn.cursor()

        # Cameras table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cameras (
                camera_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                location TEXT,
                stream_type TEXT NOT NULL,
                stream_url TEXT,
                zone_id TEXT,
                occupancy_limit INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active INTEGER DEFAULT 1,
                FOREIGN KEY (zone_id) REFERENCES camera_zones(zone_id)
            )
        """)

        # Camera zones table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS camera_zones (
                zone_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                polygon TEXT,
                camera_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (camera_id) REFERENCES cameras(camera_id)
            )
        """)

        # Detections table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS detections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                camera_id TEXT NOT NULL,
                track_id INTEGER,
                class_name TEXT NOT NULL,
                class_id INTEGER NOT NULL,
                confidence REAL NOT NULL,
                bbox TEXT NOT NULL,
                center_point TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (camera_id) REFERENCES cameras(camera_id),
                FOREIGN KEY (track_id) REFERENCES object_tracks(track_id)
            )
        """)

        # Object tracks table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS object_tracks (
                track_id INTEGER PRIMARY KEY,
                camera_id TEXT NOT NULL,
                class_name TEXT NOT NULL,
                class_id INTEGER NOT NULL,
                confidence REAL NOT NULL,
                bbox TEXT NOT NULL,
                center_point TEXT,
                last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                frame_count INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1
            )
        """)

        # Occupancy records table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS occupancy_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                camera_id TEXT NOT NULL,
                zone_id TEXT,
                person_count INTEGER NOT NULL,
                occupancy_rate REAL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (camera_id) REFERENCES cameras(camera_id),
                FOREIGN KEY (zone_id) REFERENCES camera_zones(zone_id)
            )
        """)

        # Anomaly events table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS anomaly_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                camera_id TEXT NOT NULL,
                event_category TEXT NOT NULL,
                event_description TEXT,
                anomaly_score REAL,
                snapshot_path TEXT,
                severity TEXT DEFAULT 'medium',
                detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (camera_id) REFERENCES cameras(camera_id)
            )
        """)

        # System logs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS system_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                level TEXT NOT NULL,
                message TEXT NOT NULL,
                category TEXT,
                source TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        self.conn.commit()
        logger.info("Database initialized successfully")

    def commit(self):
        """Commit pending transactions."""
        if self.conn:
            self.conn.commit()

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")


class CameraRepository:
    """Repository for camera operations."""

    def __init__(self, db: Database):
        self.db = db

    def create(self, camera_id: str, name: str, location: str,
                stream_type: str, stream_url: str = "",
                zone_id: str = None, occupancy_limit: int = 0) -> bool:
        """Create a new camera record."""
        try:
            self.db.conn.execute(
                """INSERT INTO cameras
                   (camera_id, name, location, stream_type, stream_url,
                    zone_id, occupancy_limit, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))""",
                (camera_id, name, location, stream_type, stream_url, zone_id, occupancy_limit)
            )
            self.db.commit()
            return True
        except sqlite3.IntegrityError as e:
            logger.error(f"Failed to create camera: {e}")
            return False

    def get_all(self) -> List[Dict[str, Any]]:
        """Get all cameras."""
        cursor = self.db.conn.execute(
            "SELECT * FROM cameras ORDER BY created_at DESC"
        )
        columns = [desc[0] for desc in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def get_by_id(self, camera_id: str) -> Optional[Dict[str, Any]]:
        """Get camera by ID."""
        cursor = self.db.conn.execute(
            "SELECT * FROM cameras WHERE camera_id = ?", (camera_id,)
        )
        row = cursor.fetchone()
        if row is None:
            return None
        columns = [desc[0] for desc in cursor.description]
        return dict(zip(columns, row))

    def update(self, camera_id: str, **kwargs) -> bool:
        """Update camera properties."""
        try:
            set_clause = ", ".join([f"{k} = ?" for k in kwargs.keys()])
            values = list(kwargs.values()) + [camera_id]
            self.db.conn.execute(
                f"UPDATE cameras SET {set_clause} WHERE camera_id = ?",
                values
            )
            self.db.commit()
            return True
        except Exception as e:
            logger.error(f"Failed to update camera: {e}")
            return False

    def delete(self, camera_id: str) -> bool:
        """Delete a camera."""
        try:
            self.db.conn.execute(
                "DELETE FROM cameras WHERE camera_id = ?", (camera_id,)
            )
            self.db.commit()
            return True
        except Exception as e:
            logger.error(f"Failed to delete camera: {e}")
            return False


class OccupancyRepository:
    """Repository for occupancy operations."""

    def __init__(self, db: Database):
        self.db = db

    def record_occupancy(self, camera_id: str, zone_id: str = None,
                         person_count: int = 0, occupancy_rate: float = 0.0) -> Optional[int]:
        """Record an occupancy reading."""
        try:
            cursor = self.db.conn.execute(
                """INSERT INTO occupancy_records
                   (camera_id, zone_id, person_count, occupancy_rate, timestamp)
                   VALUES (?, ?, ?, ?, datetime('now', 'localtime'))""",
                (camera_id, zone_id, person_count, occupancy_rate)
            )
            self.db.commit()
            return cursor.lastrowid
        except Exception as e:
            logger.error(f"Failed to record occupancy: {e}")
            return None

    def get_recent(
        self,
        camera_id: str = None,
        limit: int = 100,
        hours: int = None,
    ) -> List[Dict[str, Any]]:
        """Get recent occupancy records.

        Args:
            camera_id: Filter by camera ID, or None for all cameras
            limit: Maximum number of records to return
            hours: If set, only return records from the last N hours
        """
        if hours is not None:
            cutoff = (datetime.now() - timedelta(hours=hours)).strftime(
                "%Y-%m-%d %H:%M:%S")
        else:
            cutoff = None

        if camera_id and cutoff is not None:
            cursor = self.db.conn.execute(
                "SELECT * FROM occupancy_records WHERE camera_id = ? "
                "AND timestamp >= ? ORDER BY timestamp DESC LIMIT ?",
                (camera_id, cutoff, limit)
            )
        elif camera_id:
            cursor = self.db.conn.execute(
                "SELECT * FROM occupancy_records WHERE camera_id = ? "
                "ORDER BY timestamp DESC LIMIT ?",
                (camera_id, limit)
            )
        elif cutoff is not None:
            cursor = self.db.conn.execute(
                "SELECT * FROM occupancy_records WHERE timestamp >= ? "
                "ORDER BY timestamp DESC LIMIT ?",
                (cutoff, limit)
            )
        else:
            cursor = self.db.conn.execute(
                "SELECT * FROM occupancy_records ORDER BY timestamp DESC LIMIT ?",
                (limit,)
            )
        columns = [desc[0] for desc in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]