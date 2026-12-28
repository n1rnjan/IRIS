#!/usr/bin/env python3
"""People Counter Module for IRIS.

Implements zone-based people counting for classrooms and monitored spaces.
Uses object tracking to prevent duplicate counting across frames.
"""

import numpy as np
import logging
from typing import Dict, List, Optional, Any, Tuple
from collections import defaultdict

logger = logging.getLogger(__name__)


class VirtualZone:
    """Virtual entry/exit zone for counting people."""

    def __init__(self, zone_id: str, name: str, polygon: List[List[int]]):
        self.zone_id = zone_id
        self.name = name
        self.polygon = polygon  # List of [x, y] vertices
        self.entry_count = 0
        self.exit_count = 0
        self.current_occupancy = 0
        self.tracked_ids: set = set()  # Track IDs currently in zone

    def is_point_in_zone(self, point: List[int]) -> bool:
        """Check if a point is inside the zone polygon using ray casting."""
        x, y = point
        inside = False

        if not self.polygon:
            return False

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

    def count_object(self, track_id: int, center_point: List[int]) -> Tuple[int, int]:
        """Count an object entering/leaving the zone.

        Returns (entry_count, exit_count) delta for this observation.
        """
        was_in_zone = track_id in self.tracked_ids
        is_in_zone = self.is_point_in_zone(center_point)

        if is_in_zone and not was_in_zone:
            # Object entered the zone
            self.tracked_ids.add(track_id)
            self.current_occupancy = max(0, self.current_occupancy + 1)
            self.entry_count += 1

        elif not is_in_zone and was_in_zone:
            # Object left the zone
            self.tracked_ids.discard(track_id)
            self.current_occupancy = max(0, self.current_occupancy - 1)
            self.exit_count += 1

        return self.entry_count, self.exit_count


class PeopleCounter:
    """Main people counting system for monitored spaces."""

    def __init__(self):
        self.zones: Dict[str, VirtualZone] = {}
        self.object_tracking: Dict[int, Any] = {}  # track_id -> tracking info

    def add_zone(self, zone: VirtualZone):
        """Add a counting zone."""
        self.zones[zone.zone_id] = zone
        logger.info(f"Counting zone added: {zone.name} (ID: {zone.zone_id})")

    def remove_zone(self, zone_id: str) -> bool:
        """Remove a counting zone."""
        if zone_id in self.zones:
            del self.zones[zone_id]
            logger.info(f"Counting zone removed: {zone_id}")
            return True
        return False

    def process_detection(self, track_id: int, center_point: List[int],
                          zone_polygons: List[List[List[int]]]) -> Dict[str, any]:
        """Process a detected object through all zones.

        Args:
            track_id: Tracking ID of the detected object
            center_point: [x, y] center point of the object
            zone_polygons: List of polygon coordinates for each zone

        Returns:
            Dict with zone counts and current occupancies
        """
        results = {}

        # Create zones if polygons provided
        zone_ids = []
        for i, polygon in enumerate(zone_polygons):
            zone_id = f"zone_{i}"
            if zone_id not in self.zones:
                self.zones[zone_id] = VirtualZone(
                    zone_id=zone_id,
                    name=f"Zone {i}",
                    polygon=polygon
                )
            zone_ids.append(zone_id)

        # Process through each zone
        for zone_id in zone_ids:
            zone = self.zones[zone_id]
            entry, exit_ = zone.count_object(track_id, center_point)
            results[zone_id] = {
                "entry_count": entry,
                "exit_count": exit_,
                "current_occupancy": zone.current_occupancy,
                "zone_name": zone.name,
            }

        return results

    def get_zone_summary(self) -> Dict[str, any]:
        """Get summary of all zone counts and occupancies."""
        summary = {
            "total_entries": 0,
            "total_exits": 0,
            "zones": {},
        }

        for zone_id, zone in self.zones.items():
            summary["zones"][zone_id] = {
                "name": zone.name,
                "entry_count": zone.entry_count,
                "exit_count": zone.exit_count,
                "current_occupancy": zone.current_occupancy,
            }
            summary["total_entries"] += zone.entry_count
            summary["total_exits"] += zone.exit_count

        return summary