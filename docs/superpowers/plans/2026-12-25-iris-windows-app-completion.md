# IRIS Windows App Completion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Complete the IRIS Windows desktop application by implementing missing PySide6 GUI modules, unifying the UI framework, and integrating persistent storage for surveillance events.

**Architecture:** Local-first PySide6 application. Core surveillance logic (OpenCV/YOLOv8) runs in background threads (`CameraBackend`), emitting signals to a main window stack (`IRISApplication`). Persistent data is stored in a local SQLite database via a dedicated repository layer.

**Tech Stack:** Python 3.10+, PySide6 (Qt for Python), OpenCV, SQLite, SQLAlchemy/Native SQL.

**Spec:** `HANDOFF.md` (and existing `core/*.py` modules).

## Global Constraints

- **UI Framework:** PySide6 ONLY. No Tkinter or other GUI libraries.
- **Concurrency:** GUI must remain responsive; all video processing and DB writes must happen in background threads.
- **Persistence:** All camera configurations, occupancy counts, and anomaly events must be stored in `iris.db`.
- **Styling:** Maintain a dark "Surveillance Dashboard" aesthetic (Dark blue/charcoal colors, consistent with `core/dashboard_window.py`).

## Review Focus

- **Camera Hot-Plugging:** Adding/removing cameras at runtime must not crash the application or the dashboard grid.
- **Database Performance:** High-frequency detection logging (multiple detections per frame across multiple cameras) must be batched or asynchronous to avoid blocking the UI or the detection loop.
- **Resource Cleanup:** Closing the main window must gracefully shut down all camera threads and release hardware resources.
- **Missing Module Imports:** `desktop/main.py` currently attempts to import non-existent modules; these must be implemented or reconciled.
- **Frame Conversions:** Ensure OpenCV (BGR) to Qt (RGB) image conversions are efficient and don't leak memory.

---

### Task 1: Unify Application Entry Point and Fix `desktop/main.py`

**Files:**
- Modify: `desktop/main.py`
- Create: `windows/placeholder_window.py` (Temporary for missing modules)

**Interfaces:**
- Consumes: `windows.dashboard.DashboardWindow` (PySide6 version)
- Produces: Corrected `IRISApplication` class that handles navigation between views.

- [ ] **Step 1: Fix typos and imports in `desktop/main.py`**
  Correct `self central_stack` to `self.central_stack` and ensure all imports point to PySide6 versions.
- [ ] **Step 2: Create `windows/placeholder_window.py`**
  A simple PySide6 `QWidget` with a "Coming Soon" label to prevent `ImportError` while building other modules.
- [ ] **Step 3: Update `desktop/main.py` to use `core/dashboard_window.py` as the default dashboard**
- [ ] **Step 4: Verify the app launches with a basic PySide6 window**
  Run: `python desktop/main.py`
  Expected: App window opens, menu bar is visible, dashboard area shows.

### Task 2: Implement Camera Manager Module (`windows/camera_manager.py`)

**Files:**
- Create: `windows/camera_manager.py`
- Modify: `database/models.py` (if repo methods need refinement)

**Interfaces:**
- Consumes: `database.models.CameraRepository`
- Produces: `CameraManagerWindow` (QWidget) with list/add/remove/edit functionality.

- [ ] **Step 1: Implement `CameraManagerWindow` UI**
  Create a QTableWidget or QListView to show registered cameras from `iris.db`.
- [ ] **Step 2: Add "Add Camera" Dialog**
  A sub-dialog to input Camera ID, Name, and Stream URL (RTSP/Webcam index).
- [ ] **Step 3: Integrate with `CameraRepository`**
  Ensure changes persist to `iris.db`.
- [ ] **Step 4: Connect "Apply" signal to `CameraBackend`**
  When a camera is added/removed, the `CameraBackend` should start/stop the corresponding thread.

### Task 3: Implement Database Event Store (`database/event_store.py`)

**Files:**
- Create: `database/event_store.py`
- Modify: `core/ui_integration.py`

**Interfaces:**
- Consumes: `DetectionEngine` / `PeopleCounter` results.
- Produces: `EventStore` class that performs batched writes of occupancy and detection logs.

- [ ] **Step 1: Create `EventStore` with background worker**
  Use a queue and a separate thread to handle SQLite writes to avoid blocking detection.
- [ ] **Step 2: Implement `record_detection` and `record_occupancy`**
- [ ] **Step 3: Hook into `UIRenderer` or detection loop**
  Modify `core/ui_integration.py` to forward detection events to `EventStore`.

### Task 4: Implement Occupancy Analytics Window (`windows/occupancy_analytics.py`)

**Files:**
- Create: `windows/occupancy_analytics.py`

**Interfaces:**
- Consumes: `database.models.OccupancyRepository`
- Produces: `OccupancyAnalyticsWindow` (QWidget) with time-series charts.

- [ ] **Step 1: Integrate Matplotlib with PySide6**
  Add `FigureCanvasQTAgg` to the window.
- [ ] **Step 2: Fetch and Plot Data**
  Query `occupancy_records` for the last 24 hours and plot occupancy per zone/camera.

### Task 5: Implement Anomaly Detection & Settings Windows

**Files:**
- Create: `windows/anomaly_detection.py`
- Create: `windows/settings.py`

**Interfaces:**
- Consumes: `database.models.Database` and `QSettings`.
- Produces: Log viewers and configuration forms.

- [ ] **Step 1: Build `AnomalyDetectionWindow`**
  A list of past alerts with timestamps and severity, fetched from `anomaly_events` table.
- [ ] **Step 2: Build `SettingsWindow`**
  Form for editing YOLO model path, alert confidence thresholds, and storage limits.

### Task 6: Final Integration and Packaging Prep

**Files:**
- Modify: `desktop/main.py`
- Create: `requirements.txt` (update with PySide6, Matplotlib, etc.)

- [ ] **Step 1: Wire all navigation buttons in `main.py` to real windows**
- [ ] **Step 2: Verify full surveillance flow**
  Add camera -> View in Dashboard -> Check Analytics -> See Alerts.
- [ ] **Step 3: Final performance check**
  Run with 4+ synthetic streams and ensure CPU/Memory usage is stable.
