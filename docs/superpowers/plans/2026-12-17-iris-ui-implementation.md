# IRIS UI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement a dashboard-style surveillance UI for the IRIS local-first backend, featuring a camera selection grid with live feed thumbnails and real-time anomaly alerts via toast notifications.

**Architecture:** The UI will be built using PySide6 (with Python threading fallback) on top of the existing local-first backend. The dashboard presents a grid of camera thumbnails; clicking a thumbnail opens the full live feed for that camera. A persistent right-sidebar panel displays anomalies as toast notifications with camera source, timestamp, and description. All processing occurs client-side using the existing CameraBackend, DetectionEngine, TrackingEngine, and PeopleCounter components.

**Tech Stack:** PySide6>=6.6.0, OpenCV>=4.13.0, Ultralytics YOLO>=8.0.0, existing core modules (camera_manager.py, detection_engine.py, tracking_engine.py, people_counter.py, camera_backend.py)

**Spec:** `docs/superpowers/plans/2026-12-17-iris-local-backend-implementation.md` (local-first backend architecture)

---

## Global Constraints

- All processing occurs on client machine using PySide6 (fallback to Python threading if PySide6 unavailable)
- No dedicated server process required — pure local-first architecture
- Camera lifecycle: add/start/stop/release with proper OpenCV VideoCapture cleanup
- Frame processing loop runs in daemon threads for each camera
- Alerts/toast notifications must not block UI thread
- Must work with multi-camera configurations (USB webcams, RTSP streams, local video files)
- SQLite database with WAL mode for dashboard read concurrency (referenced in backend plan)

## Review Focus

- **Camera selection edge case**: User selects a camera that is already streaming — should reconnect or show error
- **Alert persistence across restarts**: Anomaly alerts should be retained in SQLite even after camera restart
- **Multiple anomaly detection per frame**: Ensure tracking engine correctly associates multiple detections with separate tracklets
- **Memory leak with many cameras**: Frame threads must properly terminate on release_all()
- **Toast auto-dismiss timing**: 5-second display with manual dismiss option, no stale references

---

## Task 1: Camera Selection Grid Component

**Files:**
- Create: `core/ui_components.py`
- Modify: None (existing backend already handles camera lifecycle)

**Interfaces:**
- Consumes: `CameraBackend.camera_started(camera_id)`, `CameraBackend.camera_stopped(camera_id)`, `CameraBackend.frame_available(camera_id, frame)`
- Produces: Grid of camera thumbnails with play/stop buttons; emits `camera_selected(camera_id)` signal

**Steps:**
- [ ] **Step 1: Write the failing test**
  Create `tests/test_ui_components.py::test_camera_grid_creation` that verifies the UI component can be instantiated without errors
  
- [ ] **Step 2: Run test to verify it fails**
  Run: `python -m pytest tests/test_ui_components.py::test_camera_grid_creation -v`
  Expected: FAIL with "module not found" or test function definition error
  
- [ ] **Step 3: Implement `CameraGrid` class in `core/ui_components.py`**
  Create a PySide6 QWidget with grid layout displaying camera thumbnails. Each thumbnail shows a small live feed or placeholder. Clicking a thumbnail emits `camera_selected(camera_id)`. Include Python threading fallback path.
  
- [ ] **Step 4: Run test to verify it passes**
  Run: `python -m pytest tests/test_ui_components.py::test_camera_grid_creation -v`
  Expected: PASS
  
- [ ] **Step 5: Commit**
  ```bash
  git add core/ui_components.py tests/test_ui_components.py
  git commit -m "add camera selection grid UI component"
  ```

---

## Task 2: Alerts/Toast Notification System

**Files:**
- Create: `core/alert_manager.py`
- Modify: None

**Interfaces:**
- Consumes: `CameraBackend.camera_error(camera_id, message)`, detection results from tracking engine
- Produces: Toast notifications displayed in right sidebar; emits `alert_dismissed(alert_id)` on user action

**Steps:**
- [ ] **Step 1: Write the failing test**
  Create `tests/test_alert_manager.py::test_toast_notification_creation` that verifies alert can be created and dismissed
  
- [ ] **Step 2: Run test to verify it fails**
  Run: `python -m pytest tests/test_alert_manager.py::test_toast_notification_creation -v`
  Expected: FAIL with "module not found"
  
- [ ] **Step 3: Implement `AlertManager` class in `core/alert_manager.py`**
  Create a notification system that:
  - Accepts anomaly events from tracking engine (track_id, center_point, class_name, confidence)
  - Generates toast notifications with camera source, timestamp, anomaly description
  - Auto-dismisses after 5 seconds with manual dismiss option
  - Persists alerts to SQLite for session retention
  - Emits signals for UI integration
  
- [ ] **Step 4: Run test to verify it passes**
  Run: `python -m pytest tests/test_alert_manager.py::test_toast_notification_creation -v`
  Expected: PASS
  
- [ ] **Step 5: Commit**
  ```bash
  git add core/alert_manager.py tests/test_alert_manager.py
  git commit -m "add alerts/toast notification system"
  ```

---

## Task 3: Main Dashboard Window

**Files:**
- Create: `core/dashboard_window.py`
- Modify: None

**Interfaces:**
- Consumes: `CameraGrid.camera_selected(camera_id)`, `AlertManager.show_alert(alert_data)`
- Produces: Full application window with camera grid on left, live feed center, alerts panel on right

**Steps:**
- [ ] **Step 1: Write the failing test**
  Create `tests/test_dashboard.py::test_dashboard_window_creation` that verifies main window can be instantiated
  
- [ ] **Step 2: Run test to verify it fails**
  Run: `python -m pytest tests/test_dashboard.py::test_dashboard_window_creation -v`
  Expected: FAIL with "module not found"
  
- [ ] **Step 3: Implement `DashboardWindow` class in `core/dashboard_window.py`**
  Create main application window integrating:
  - CameraGrid on left panel for camera selection
  - Live video feed area showing selected camera's stream
  - Alerts panel on right showing toast notifications
  - Status bar with camera count and connection status
  - Proper cleanup on close (release all camera resources)
  
- [ ] **Step 4: Run test to verify it passes**
  Run: `python -m pytest tests/test_dashboard.py::test_dashboard_window_creation -v`
  Expected: PASS
  
- [ ] **Step 5: Commit**
  ```bash
  git add core/dashboard_window.py tests/test_dashboard.py
  git commit -m "add main dashboard window"
  ```

---

## Task 4: Backend UI Integration

**Files:**
- Modify: `core/camera_backend.py`
- Create: None additional (uses existing CameraBackend)

**Interfaces:**
- Consumes: UI event signals from dashboard_window.py
- Produces: Emits camera_started, camera_stopped, frame_available, camera_error callbacks

**Steps:**
- [ ] **Step 1: Wire CameraBackend callbacks to UI components**
  Update `core/camera_backend.py` to connect:
  - `camera_started` → CameraGrid enables selected camera thumbnail
  - `camera_stopped` → CameraGrid disables thumbnail, shows offline state
  - `frame_available` → Updates corresponding live feed in dashboard
  - `camera_error` → AlertManager shows error toast
  
- [ ] **Step 2: Run integration test**
  Run existing test: `python -m pytest tests/test_camera_backend.py::test_camera_starts_and_stops -v`
  Expected: PASS (verifies backend still works with UI wiring)
  
- [ ] **Step 3: Commit**
  ```bash
  git add core/camera_backend.py
  git commit -m "wire UI integration callbacks to CameraBackend"
  ```

---

## Task 5: Testing and Refinement

**Files:**
- Modify: Existing test files
- Create: Refinement tests for edge cases

**Steps:**
- [ ] **Step 1: Run full test suite**
  Run: `python -m pytest tests/ -v`
  Expected: All tests pass including test_camera_starts_and_stops
  
- [ ] **Step 2: Manual verification**
  Launch application and verify:
  - Camera grid displays available cameras
  - Selecting a camera starts stream and shows live feed
  - Anomaly detections produce toast notifications
  - Multiple cameras can run concurrently
  - Clean shutdown releases all resources
  
- [ ] **Step 3: Commit**
  ```bash
  git add tests/
  git commit -m "add UI integration tests and verification"
  ```

---
