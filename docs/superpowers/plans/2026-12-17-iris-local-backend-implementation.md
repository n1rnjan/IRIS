# IRIS Local-First Backend Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the local-first backend architecture for the IRIS surveillance system, integrating camera management, YOLO object detection, ByteTrack object tracking, zone-based people counting, and SQLite persistence into a cohesive PySide6 desktop application.

**Architecture:** Local-first design where all processing occurs on the client machine. The PySide6 desktop app handles camera acquisition, AI inference (YOLOv8), object tracking (ByteTrack), people counting (zone-based), and stores results in a local SQLite database with WAL mode. The dashboard UI reads from this local database. No dedicated server process required — all components run within the existing desktop application process.

**Tech Stack:** PySide6>=6.6.0, OpenCV, Ultralytics YOLO>=8.0.0, ByteTrack-inspired tracking, SQLite (WAL mode), Python threading/asyncio, numpy

**Spec:** This plan implements the local-first backend architecture selected from the brainstorming options. It builds upon the existing IRIS project structure: camera_manager.py, detection_engine.py, tracking_engine.py, people_counter.py, database/models.py, dashboard.py, and main.py.

---

## Global Constraints

- PySide6>=6.6.0 for desktop UI (cross-platform native performance)
- OpenCV for camera acquisition and frame processing
- Ultralytics YOLO>=8.0.0 for object detection
- SQLite with WAL mode for concurrent real-time dashboard reads
- Python 3.9+ for type hints and modern features
- No external server infrastructure — all processing local to desktop machine
- Camera formats: USB webcams, RTSP streams, IP cameras, local video files
- Zone-based counting using virtual polygons (not simple bounding box counting)

---

## Review Focus

1. **Camera disconnection handling:** Camera streams may drop; the system should gracefully handle reconnection without crashing the UI
2. **Zone polygon configuration:** Virtual entry/exit lines must be persistently configurable and survive application restarts
3. **Concurrent SQLite access:** WAL mode must properly handle multiple threads reading/writing (dashboard + processing threads)
4. **Tracking ID continuity:** ByteTrack IDs should persist across brief frame drops or camera reconnections
5. **Duplicate counting prevention:** Zone-based counting must not count the same person twice across camera views

---

# Task Overview

The plan consists of the following tasks, each producing a independently testable deliverable:

### Task 1: Camera Backend Orchestration
**Files:**
- Create: `core/camera_backend.py` — New file
- Modify: `core/camera_manager.py` — Add backend integration layer

**Interfaces:**
- Consumes: CameraConfig from camera_manager.py, CameraZone classes
- Produces: CameraBackend signals for frame_available, camera_error, camera_started, camera_stopped

**Step 1:** Write the failing test
- [ ] Create `tests/test_camera_backend.py` with test_camera_starts_and_stops that verifies camera lifecycle signals

**Step 2:** Run test to verify it fails
- Run: `pytest tests/test_camera_backend.py::test_camera_starts_and_stops -v`
- Expected: FAIL with "No module named camera_backend" or similar

**Step 3:** Implement `CameraBackend` class in `core/camera_backend.py`
- Create class that wraps camera_manager.py functionality with proper PySide6 signal support
- Initialize camera capture, start frame processing thread, emit frame_available signal with processed frames
- Handle camera startup/shutdown lifecycle with proper cleanup

**Step 4:** Run test to verify it passes
- Run: `pytest tests/test_camera_backend.py::test_camera_starts_and_stops -v`
- Expected: PASS

**Step 5:** Commit
```bash
git add core/camera_backend.py tests/test_camera_backend.py
git commit -m "add camera backend orchestration"
```

---

### Task 2: Detection-Tracking-Counting Pipeline Integration
**Files:**
- Modify: `core/detection_engine.py` — Add pipeline orchestration
- Modify: `core/tracking_engine.py` — Add pipeline orchestration  
- Modify: `core/people_counter.py` — Add pipeline orchestration

**Interfaces:**
- Consumes: numpy frames from camera_backend, CameraZone definitions
- Produces: Tracked objects with IDs, occupancy counts, zone crossing events

**Step 1:** Write the failing test
- [ ] Create `tests/test_pipeline.py` with test_detection_tracking_counting that verifies end-to-end pipeline processes a frame

**Step 2:** Run test to verify it fails
- Run: `pytest tests/test_pipeline.py::test_detection_tracking_counting -v`
- Expected: FAIL with import errors or missing pipeline logic

**Step 3:** Integrate detection_engine, tracking_engine, and people_counter into a unified pipeline
- wire camera frames through YOLO detection → ByteTrack tracking → zone-based counting
- emit pipeline_results signal with: detected_objects, tracked_objects, occupancy_count, zone_events

**Step 4:** Run test to verify it passes
- Run: `pytest tests/test_pipeline.py::test_detection_tracking_counting -v`
- Expected: PASS

**Step 5:** Commit
```bash
git add core/detection_engine.py core/tracking_engine.py core/people_counter.py tests/test_pipeline.py
git commit -m "integrate detection-tracking-counting pipeline"
```

---

### Task 3: SQLite Persistence Layer Enhancement
**Files:**
- Modify: `database/models.py` — Add occupancy and tracking persistence
- Create: `database/repositories.py` — Repository pattern for database operations

**Interfaces:**
- Consumes: occupancy_records, object_tracks, anomaly_events data from pipeline
- Produces: Persistent SQLite data readable by dashboard UI

**Step 1:** Write the failing test
- [ ] Create `tests/test_database.py` with test_occupancy_persistence that verifies occupancy data is saved and retrievable

**Step 2:** Run test to verify it fails
- Run: `pytest tests/test_database.py::test_occupancy_persistence -v`
- Expected: FAIL with schema or connection errors

**Step 3:** Enhance database/models.py with WAL mode configuration and repository pattern
- Add tables for real-time occupancy, tracking continuity
- Implement CameraRepository, OccupancyRepository with thread-safe session management
- Ensure all writes use WAL mode for concurrent dashboard access

**Step 4:** Run test to verify it passes
- Run: `pytest tests/test_database.py::test_occupancy_persistence -v`
- Expected: PASS

**Step 5:** Commit
```bash
git add database/models.py database/repositories.py tests/test_database.py
git commit -m "enhance SQLite persistence with repositories"
```

---

### Task 4: Dashboard Backend Integration
**Files:**
- Modify: `windows/dashboard.py` — Connect to backend signals and data sources
- Modify: `windows/__init__.py` — Update exports if needed

**Interfaces:**
- Consumes: CameraBackend signals, pipeline_results, repository data
- Produces: Updated UI displays for camera feeds, metrics, occupancy, anomaly alerts

**Step 1:** Write the failing test
- [ ] Create `tests/test_dashboard.py` with test_dashboard_displays_live_data that verifies UI receives backend updates

**Step 2:** Run test to verify it fails
- Run: `pytest tests/test_dashboard.py::test_dashboard_displays_live_data -v`
- Expected: FAIL with connection/signal errors

**Step 3:** Wire dashboard.py to receive CameraBackend signals and pipeline results
- Connect frame_available to live camera feed display
- Connect occupancy updates to metrics display
- Connect anomaly_events to alert panel
- Load historical data from SQLite repositories

**Step 4:** Run test to verify it passes
- Run: `pytest tests/test_dashboard.py::test_dashboard_displays_live_data -v`
- Expected: PASS

**Step 5:** Commit
```bash
git add windows/dashboard.py tests/test_dashboard.py
git commit -m "integrate dashboard with backend signals"
```

---

### Task 5: Main Application Wiring
**Files:**
- Modify: `desktop/main.py` — Wire camera backend, pipeline, and dashboard together

**Interfaces:**
- Consumes: CameraBackend, Pipeline results, Database repositories
- Produces: Full IRIS application with functional camera management and live analytics

**Step 1:** Write the failing test
- [ ] Create `tests/test_main.py` with test_full_application_starts that verifies main window initializes with all components

**Step 2:** Run test to verify it fails
- Run: `pytest tests/test_main.py::test_full_application_starts -v`
- Expected: FAIL with missing component initialization

**Step 3:** In main.py, instantiate CameraBackend, Pipeline orchestrator, SQLite repositories, and Dashboard window
- Set up signal connections between all components
- Configure camera addition UI to create CameraConfig objects passed to CameraBackend
- Start pipeline processing when cameras are added

**Step 4:** Run test to verify it passes
- Run: `pytest tests/test_main.py::test_full_application_starts -v`
- Expected: PASS

**Step 5:** Commit
```bash
git add desktop/main.py tests/test_main.py
git commit -m "wire main application with backend components"
```

---

# Task List for Execution

```json
[
  {"content": "Task 1: Camera Backend Orchestration - Create camera_backend.py and integrate with camera_manager.py", "status": "pending", "session": ""},
  {"content": "Task 2: Detection-Tracking-Counting Pipeline Integration - Integrate detection_engine, tracking_engine, people_counter into pipeline", "status": "pending", "session": ""},
  {"content": "Task 3: SQLite Persistence Layer Enhancement - Enhance models.py with repositories, WAL mode", "status": "pending", "session": ""},
  {"content": "Task 4: Dashboard Backend Integration - Wire dashboard.py to backend signals and data", "status": "pending", "session": ""},
  {"content": "Task 5: Main Application Wiring - Wire main.py with all backend components", "status": "pending", "session": ""}
]