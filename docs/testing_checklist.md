# IRIS Surveillance System - Testing Checklist & Verification Plan

## Module Readiness Status

| Module | Location | Status | PySide6 Fallback | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Camera Manager** | `core/camera_manager.py` | ✅ Ready | N/A | Camera lifecycle & polygon zone math |
| **Detection Engine** | `core/detection_engine.py` | ✅ Ready | N/A | YOLOv8 object detection |
| **Tracking Engine** | `core/tracking_engine.py` | ✅ Ready | N/A | ByteTrack object tracking |
| **People Counter** | `core/people_counter.py` | ✅ Ready | N/A | Zone occupancy & entry/exit counting |
| **Camera Backend** | `core/camera_backend.py` | ✅ Ready | ✅ Native Threading | Thread-safe frame acquisition & signals |
| **UI Components** | `core/ui_components.py` | ✅ Ready | ✅ Headless Grid | Camera selection grid & thumbnails |
| **Alert Manager** | `core/alert_manager.py` | ✅ Ready | ✅ Headless Alerts | Toast alerts & auto-dismiss (5s) |
| **Dashboard Window** | `core/dashboard_window.py` | ✅ Ready | Requires PySide6 / Qt | Main window layout (Approach 3) |
| **UI Integration** | `core/ui_integration.py` | ✅ Ready | ✅ Headless Renderer | Glues backend signals to UI components |

---

## Testing Checklist for Next Session

### Phase 1: Standalone Unit Tests (PySide6-Independent)
- [ ] **Camera Backend (`tests/test_camera_backend.py`)**
  - [ ] `test_camera_starts_and_stops`: Verify initialization, add camera, start camera thread, and release resources.
- [ ] **UI Components (`tests/test_ui_components.py`)**
  - [ ] `test_camera_grid_creation`: Verify grid instantiation and thumbnail selection event handling.
- [ ] **Alert Manager (`tests/test_alert_manager.py`)**
  - [ ] `test_toast_notification_creation`: Verify alert creation, thread-safe dictionary, and 5-second auto-dismiss logic.

### Phase 2: PySide6 GUI Unit & Window Tests
- [ ] **Dashboard Window (`tests/test_dashboard_window.py`)**
  - [ ] `test_dashboard_window_creation`: Instantiate `QApplication` and `DashboardWindow`.
  - [ ] `test_camera_selection_signal`: Click camera thumbnail and verify active feed target updates.
  - [ ] `test_alert_sidebar_render`: Push alert and verify sidebar count and list update.

### Phase 3: End-to-End Backend & UI Integration Tests
- [ ] **UI Integration (`tests/test_ui_integration.py`)**
  - [ ] `test_ui_integration_basic`: Test `UIRenderer` initialization and signal callback attachments.
  - [ ] `test_ui_integration_signal_connections`: Simulate `frame_available` and `camera_error` signals and verify UI reaction.
  - [ ] `test_full_surveillance_pipeline`: Connect live camera backend or synthetic frame generator to `UIRenderer` and assert frame flow to `DashboardWindow`.

---

## Execution Command Reference

```bash
# Run standalone unit tests (works without PySide6)
python -m pytest tests/test_camera_backend.py tests/test_ui_components.py tests/test_alert_manager.py -v

# Run full test suite (with PySide6 installed)
python -m pytest tests/ -v
```
