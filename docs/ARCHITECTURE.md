# Architecture

This document describes the internal design of the CS2 object detection and aim-assist pipeline: how threads communicate, what each module does, and how target selection and aiming work.

## System Overview

The application is a multi-threaded producer-consumer pipeline orchestrated by `main.py`. Each stage runs in its own thread and communicates through small bounded queues to keep latency low. Stale frames are dropped when a queue is full rather than buffered.

```mermaid
flowchart TB
    subgraph capture [Capture Thread]
        WU[get_cs2_window_region]
        MSS[mss.grab at 120 FPS]
        WU --> MSS
    end

    subgraph process [Process Thread]
        INF[perform_inference YOLO11]
        EN[get_enemy_detections]
        TS[TargetSelector]
        ANN[annotate_frame]
        INF --> EN --> TS --> ANN
    end

    subgraph outputs [Parallel Outputs]
        AIM[aim_at_target Alt key]
        OVL[Win32 overlay]
        STR[Flask Socket.IO stream]
    end

    CS2[CS2 Game Window] --> capture
    MSS --> FQ[frame_queue]
    FQ --> process
    TS --> TQ[target_queue]
    ANN --> EQ[encode_queue]
    TQ --> AIM
    EN --> OVL
    EQ --> STR
    AIM --> Mouse[Win32 Mouse]
    STR --> Browser[localhost:5000]
```

## Thread Model

`main.py` spawns seven threads on startup:

| Thread | Function | Module | Queue I/O |
|--------|----------|--------|-----------|
| Capture | `capture_frames` | `capture.py` | → `frame_queue` (maxsize=1) |
| Process | `process_frames` | `main.py` | `frame_queue` → `target_queue`, `encode_queue` |
| Aim | `aim_at_target` | `aiming.py` | ← `target_queue` (maxsize=1) |
| Stream encode | `encode_and_emit` | `streaming.py` | ← `encode_queue` (maxsize=5) |
| Web server | `run_socketio` | `streaming.py` | Flask on port 5000 |
| Overlay position | `overlay.update_position` | `overlay.py` | Tracks CS2 window every 1s |
| Shutdown | `keyboard.wait('q')` | `main.py` | Sets `stop_event` |

All worker threads are daemon threads except the shutdown listener. When `stop_event` is set (via `q` or Ctrl+C), each loop exits and the overlay window is destroyed.

### Queue Design

| Queue | Max Size | Producer | Consumer | Purpose |
|-------|----------|----------|----------|---------|
| `frame_queue` | 1 | Capture | Process | Latest raw frame only |
| `target_queue` | 1 | Process | Aim | Latest target center |
| `encode_queue` | 5 | Process | Stream | Annotated frames for browser |

Small queue sizes minimize end-to-end latency. Producers use `put_nowait` and silently drop data when the queue is full, so the pipeline always works on the most recent frame.

## End-to-End Data Flow

```
1. capture_frames (capture.py)
   └─ get_cs2_window_region() → screen coordinates
   └─ mss.grab(region) → BGR numpy array
   └─ frame_queue.put(img)

2. process_frames (main.py)
   └─ frame_queue.get(img)
   └─ perform_inference() → YOLO boxes at 640×360
   └─ get_enemy_detections() → heads[], bodies[] (enemy only, scaled to full resolution)
   └─ overlay.update_boxes(heads + bodies)
   └─ TargetSelector.select_target() → (box, smoothed_center) | None
   └─ annotate_frame() → annotated BGR image
   └─ target_queue.put(target_data)
   └─ encode_queue.put(annotated_frame)

3. aim_at_target (aiming.py)
   └─ target_queue.get() → last_target = smoothed_center
   └─ if Alt pressed:
        dx/dy = target_center - window_center
        proportional move (capped) → win32api.mouse_event()
```

## Detection Classes

The custom YOLO model is trained on five classes defined in `custom_data.yaml`:

| ID | Class | Description |
|----|-------|-------------|
| 0 | `none` | Background / no player |
| 1 | `ct_body` | Counter-Terrorist body |
| 2 | `ct_head` | Counter-Terrorist head |
| 3 | `t_body` | Terrorist body |
| 4 | `t_head` | Terrorist head |

At runtime, `utils.py` filters detections based on `player_team`:
- If `player_team == 'ct'`, only `t_head` and `t_body` are kept.
- If `player_team == 't'`, only `ct_head` and `ct_body` are kept.

## Module Reference

### `window_utils.py`

Finds the Counter-Strike 2 window and returns its client-area screen coordinates.

- **`get_cs2_window_region()`** — Uses `win32gui.FindWindow(None, "Counter-Strike 2")` to locate the game window, then converts the client rectangle to absolute screen coordinates. Returns `{"left", "top", "width", "height"}` or `None` if the window is not found or not visible.

Used by: `capture.py`, `aiming.py`, `overlay.py`

### `capture.py`

Captures frames from the CS2 window at a rate limited by `TARGET_FPS` (120).

- **`capture_frames(frame_queue, stop_event)`** — Main capture loop. On each tick:
  1. Checks elapsed time against `FRAME_INTERVAL` from `config.py`.
  2. Calls `get_cs2_window_region()` for current window position.
  3. If the window is missing, pushes `None` to the queue and sleeps 0.1s.
  4. Otherwise grabs the region with `mss`, converts BGRA to BGR, and pushes to `frame_queue`.

### `inference.py`

Loads the YOLO model and runs per-frame inference.

- **`load_model(model_path)`** — Loads a `.pt` weights file via Ultralytics, moves to CUDA if available.
- **`perform_inference(model, frame)`** — Resizes the frame to 640×360, runs YOLO with `stream=True` and FP16 on GPU, returns `(results, scale_x, scale_y)` to map bounding boxes back to the original resolution.

### `utils.py`

Post-processes raw YOLO detections into enemy head and body lists.

- **`get_enemy_detections(detections, scale_x, scale_y, player_team)`** — Iterates over detection boxes, applies confidence thresholds (0.5 for bodies, 0.3 for heads), scales coordinates to the original frame size, and splits results into `heads` and `bodies` lists based on team filtering.

### `target_selector.py`

Manages target acquisition, lock-on, and smoothing.

- **`TargetSelector`** — Stateful class that tracks the previous target, recent detection history, and a smoothed center point.
- **`select_target(heads, bodies, current_time, center_x, center_y)`** — Returns `(target_box, smoothed_center)` or `None`. See [Target Selection Algorithm](#target-selection-algorithm) below.

### `aiming.py`

Moves the mouse toward the locked target when activated.

- **`aim_at_target(target_queue, stop_event)`** — Polls `target_queue` non-blocking at ~100 Hz. When Alt is held and a target exists, computes the offset from the window center and issues a proportional mouse move via `win32api.mouse_event`. See [Aiming Algorithm](#aiming-algorithm) below.

### `overlay.py`

Draws a transparent Win32 overlay on top of the CS2 window.

- **`Overlay`** — Creates a layered, topmost, click-through popup window aligned to the CS2 client area.
- **`update_boxes(boxes)`** — Sets the bounding boxes to draw and triggers a repaint.
- **`update_position(stop_event)`** — Re-aligns the overlay to the CS2 window every second (handles window moves/resizes).

Bounding boxes are drawn in green with a 2px pen. The overlay uses a color-keyed black background for transparency.

### `annotator.py`

Draws detection annotations on frames for the browser stream.

- **`annotate_frame(frame, detections, scale_x, scale_y, target_data)`** — Draws colored rectangles and confidence labels for all detections (green for CT, red for T). Draws a blue filled circle at the smoothed target center when a target is locked.

### `streaming.py`

Serves an annotated live video feed over the web.

- **`encode_and_emit(encode_queue, stop_event)`** — Resizes annotated frames to 1280×720, JPEG-encodes at quality 50, base64-encodes, and emits via Socket.IO as `video_frame` events. Logs stream FPS every second.
- **`run_socketio()`** — Starts the Flask app on `0.0.0.0:5000`.
- **`templates/index.html`** — Simple page that displays the stream in an `<img>` tag.

## Target Selection Algorithm

`TargetSelector.select_target()` runs three phases on every processed frame:

### Phase 1: Re-acquire Locked Target

If a previous target exists (`prev_target_box` is set), search all current head and body boxes for the one closest to `prev_target_center` within a **100px** radius (`LOCK_THRESHOLD`). If found, update the lock and refresh `last_detection_time`.

### Phase 2: Persistence on Brief Loss

If no box is within 100px but the target was seen recently, hold the previous target box for up to **`TIME_TOLERANCE`** (0.3 seconds). This prevents flicker when detections briefly drop out.

If the tolerance expires, clear the target.

### Phase 3: Acquire New Target

When no target is locked, append the current `(heads, bodies)` to a rolling buffer of **`MIN_LOCK_FRAMES`** (12) entries. Once the buffer is full, compute the set intersection across all frames to find detections that appeared consistently.

From the consistent set:
1. Prefer **heads** over bodies.
2. Among candidates of the preferred type, pick the box whose center is closest to the screen center.

### Smoothing

Once a target box is selected, its center is smoothed with an exponential moving average:
- If the center jumped more than 50px, reset smoothing to the new center.
- Otherwise apply EMA with `alpha = 0.2` (close movement) or `alpha = 0.5` (larger movement).

The smoothed center is what the aim thread uses for mouse movement.

## Aiming Algorithm

`aim_at_target()` runs at approximately 100 Hz (10ms sleep per iteration):

1. Read the latest target from `target_queue` (non-blocking). Update `last_target` with the smoothed center, or clear it if `None`.
2. If **Alt** is not held or `last_target` is `None`, skip.
3. Compute `dx` and `dy` as the offset from the CS2 window center to the target center.
4. **Dead zone:** If both `|dx| < 10` and `|dy| < 10`, skip (target is close enough to crosshair).
5. **Speed scaling:** Compute distance `dist = sqrt(dx² + dy²)`. Scale factor `k` interpolates linearly from 0.05 (close) to 0.5 (far), reaching maximum at 200px.
6. **Movement:** `move_x = int(k * dx)`, `move_y = int(k * dy)`, clamped to ±20 pixels per tick.
7. Issue `win32api.mouse_event(MOUSEEVENTF_MOVE, move_x, move_y)`.

This produces smooth, distance-proportional aim movement that slows down as the crosshair approaches the target.

## CS2 Integration

The only game-specific coupling is:

- **Window title:** `"Counter-Strike 2"` (hardcoded in `window_utils.py`)
- **Detection classes:** CT and T head/body labels trained on CS2 screenshots
- **Overlay alignment:** Tracks the CS2 client area position and size

There is no game memory access, no entity list reading, no bone matrix computation, and no process injection. All interaction is external: screen pixels in, OS mouse events out.
