#!/usr/bin/env python3
"""Overview Dashboard Window for IRIS.

Displays summary statistics:
- Total connected cameras
- Active camera feeds
- Current total people detected
- Current occupancy by classroom
- Active anomaly alerts
- Recent surveillance events
"""

import tkinter as tk
from tkinter import ttk, messagebox
import cv2
import numpy as np
from typing import Dict, List, Any, Optional

logger = __import__('logging').getLogger(__name__)


class DashboardWindow(ttk.Frame):
    """Main dashboard showing IRIS system overview."""

    def __init__(self, parent=None, camera_manager=None, people_counter=None,
                 anomaly_detector=None):
        super().__init__(parent)
        self.camera_manager = camera_manager
        self.people_counter = people_counter
        self.anomaly_detector = anomaly_detector

        self.pack(fill=tk.BOTH, expand=True)
        self.create_widgets()
        self.update_metrics()

    def create_widgets(self):
        """Create dashboard UI components."""
        # Main frame with paned layout
        main_pane = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        main_pane.pack(fill=tk.BOTH, expand=True)

        # Left panel - Camera feeds
        left_frame = ttk.Frame(main_pane, width=600)
        main_pane.add(left_frame)

        # Right panel - Statistics and alerts
        right_frame = ttk.Frame(main_pane, width=600)
        main_pane.add(right_frame)

        # === LEFT: Camera Feeds ===
        ttk.Label(left_frame, text="Live Camera Feeds",
                  font=("Helvetica", 16, "bold")).pack(pady=10)

        self.camera_canvas = tk.Canvas(left_frame, bg="black", height=400)
        self.camera_canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Camera status list
        status_frame = ttk.LabelFrame(left_frame, text="Camera Status")
        status_frame.pack(fill=tk.X, padx=5, pady=5)

        self.camera_listbox = tk.Listbox(status_frame, height=5)
        self.camera_listbox.pack(fill=tk.X, padx=5, pady=5)

        # === RIGHT: Statistics ===
        ttk.Label(right_frame, text="System Metrics",
                  font=("Helvetica", 16, "bold")).pack(pady=10)

        # Camera count
        stats_frame = ttk.LabelFrame(right_frame, text="Cameras")
        stats_frame.pack(fill=tk.X, padx=5, pady=5)

        self.label_total_cameras = ttk.Label(stats_frame, text="Total: 0")
        self.label_total_cameras.pack(anchor=tk.W, padx=5, pady=2)

        self.label_active_cameras = ttk.Label(stats_frame, text="Active: 0")
        self.label_active_cameras.pack(anchor=tk.W, padx=5, pady=2)

        # People detection
        people_frame = ttk.LabelFrame(right_frame, text="People Detection")
        people_frame.pack(fill=tk.X, padx=5, pady=5)

        self.label_total_people = ttk.Label(people_frame, text="Total Detected: 0")
        self.label_total_people.pack(anchor=tk.W, padx=5, pady=2)

        # Occupancy
        occupancy_frame = ttk.LabelFrame(right_frame, text="Occupancy")
        occupancy_frame.pack(fill=tk.X, padx=5, pady=5)

        self.label_occupancy = ttk.Label(occupancy_frame, text="Occupancy: 0")
        self.label_occupancy.pack(anchor=tk.W, padx=5, pady=2)

        # Anomaly alerts
        alerts_frame = ttk.LabelFrame(right_frame, text="Active Anomalies")
        alerts_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.anomaly_listbox = tk.Listbox(alerts_frame, height=5)
        self.anomaly_listbox.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

    def update_metrics(self):
        """Update dashboard metrics from data sources."""
        try:
            # Update camera counts
            if self.camera_manager:
                cameras = self.camera_manager.list_cameras()
                total = len(cameras)
                active = sum(1 for c in cameras if c.is_active)

                self.label_total_cameras.config(text=f"Total: {total}")
                self.label_active_cameras.config(text=f"Active: {active}")

                # Update camera list
                self.camera_listbox.delete(0, tk.END)
                for cam in cameras:
                    status = "ON" if cam.is_active else "OFF"
                    self.camera_listbox.insert(tk.END, f"{cam.name}: {status}")

            # Update people count
            if self.people_counter:
                summary = self.people_counter.get_zone_summary()
                total_people = sum(z.get("current_occupancy", 0) for z in summary.get("zones", {}).values())
                self.label_total_people.config(text=f"Total Detected: {total_people}")

            # Update anomaly alerts
            if self.anomaly_detector:
                # Would query anomaly events from database
                self.anomaly_listbox.delete(0, tk.END)
                # Placeholder - will be populated from actual anomaly data

        except Exception as e:
            logger.error(f"Error updating dashboard metrics: {e}")

        # Schedule next update
        self.after(2000, self.update_metrics)