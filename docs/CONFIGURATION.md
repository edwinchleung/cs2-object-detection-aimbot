# Configuration

All runtime settings are defined as constants in the source code. There is no config file, environment variable, or CLI for tuning. To change a value, edit the corresponding file and restart the application.

## Timing and Target Lock

Defined in `config.py`:

| Setting | Default | Description |
|---------|---------|-------------|
| `TARGET_FPS` | `120` | Target capture frame rate. Higher values increase CPU/GPU load. |
| `FRAME_INTERVAL` | `1/120` (~8.3ms) | Minimum time between captures. Derived from `TARGET_FPS`. |
| `TIME_TOLERANCE` | `0.3` (seconds) | How long to hold a lost target before clearing the lock. Prevents flicker when detections briefly disappear. |
| `MIN_LOCK_FRAMES` | `12` | Number of consecutive frames a detection must appear before a new target is locked. At 120 FPS this is ~0.1 seconds. |

To change capture rate:

```python
# config.py
TARGET_FPS = 60  # Lower for reduced resource usage
FRAME_INTERVAL = 1.0 / TARGET_FPS
MIN_LOCK_FRAMES = int(TARGET_FPS * 0.1)  # Keep at 10% of FPS
```

## Runtime Settings

Defined in `main.py`:

| Setting | Location | Default | Description |
|---------|----------|---------|-------------|
| `player_team` | Line 49 | `'ct'` | Your current team. `'ct'` targets T players; `'t'` targets CT players. |
| Model path | Line 58 | `'my_models/yolo11scs2_custom.pt'` | Path to the trained YOLO weights file. |

To play as Terrorist:

```python
# main.py, line 49
player_team = 't'
```

To use a different model:

```python
# main.py, line 58
model = load_model('my_models/yolo11mcs2_custom.pt')
```

## Inference

Defined in `inference.py`:

| Setting | Location | Default | Description |
|---------|----------|---------|-------------|
| Inference size | Line 15 | `(640, 360)` | Frame resize dimensions before YOLO inference. Smaller = faster, less accurate. |
| FP16 | Line 17 | `torch.cuda.is_available()` | Uses half-precision on GPU for faster inference. |

To increase detection quality at the cost of speed:

```python
# inference.py, line 15
inference_size = (640, 480)
```

Note: The model is trained at 640×640 (`imgsz=640` in `train.ipynb`). The runtime uses 640×360 for speed. Changing inference size affects the `scale_x`/`scale_y` mapping but does not require retraining.

## Detection Confidence

Defined in `utils.py`:

| Setting | Location | Default | Description |
|---------|----------|---------|-------------|
| Body confidence | Line 10 | `0.5` | Minimum confidence for body detections (`ct_body`, `t_body`). |
| Head confidence | Line 10 | `0.3` | Minimum confidence for head detections (`ct_head`, `t_head`). Heads use a lower threshold because they are smaller and harder to detect. |

To reduce false positives:

```python
# utils.py, line 10
if confidence > 0.6 or (confidence > 0.4 and label in ['t_head', 'ct_head']):
```

The same thresholds are mirrored in `annotator.py` (line 10) for consistent visualization.

## Target Selection

Defined in `target_selector.py`:

| Setting | Location | Default | Description |
|---------|----------|---------|-------------|
| `LOCK_THRESHOLD` | Line 22 | `100` (pixels) | Maximum distance to re-acquire a previously locked target. |
| Smoothing reset distance | Line 58 | `50` (pixels) | If the target center jumps more than this, smoothing resets instead of blending. |
| Smoothing alpha (close) | Line 61 | `0.2` | EMA weight when target moves less than 10px per frame. Lower = smoother. |
| Smoothing alpha (far) | Line 61 | `0.5` | EMA weight when target moves 10–50px per frame. Higher = more responsive. |

To make target lock more sticky:

```python
# target_selector.py, line 22
LOCK_THRESHOLD = 150
```

To make smoothing more responsive:

```python
# target_selector.py, line 61
alpha = 0.4 if self.distance(current_center, self.prev_target_center) < 10 else 0.7
```

## Aiming

Defined in `aiming.py`:

| Setting | Location | Default | Description |
|---------|----------|---------|-------------|
| Activation key | Line 21 | `'alt'` | Hotkey that must be held to activate aim assist. |
| Dead zone | Line 31 | `10` (pixels) | Skip mouse movement if target is within this distance of crosshair. |
| Speed min (`k_min`) | Line 35 | `0.05` | Movement scale factor when target is close. |
| Speed max (`k_max`) | Line 35 | `0.5` | Movement scale factor when target is far. |
| Slowdown distance | Line 36 | `200` (pixels) | Distance at which `k` reaches its maximum value. |
| Max move per tick | Lines 41–42 | `±20` (pixels) | Clamps each mouse movement to prevent overshooting. |
| Loop interval | Line 46 | `0.01` (10ms) | Aim thread sleep duration (~100 updates/sec). |

To make aiming faster and more aggressive:

```python
# aiming.py
k_min, k_max = 0.1, 0.8
move_x = max(min(move_x, 40), -40)
move_y = max(min(move_y, 40), -40)
```

To make aiming slower and subtler:

```python
# aiming.py
k_min, k_max = 0.02, 0.3
move_x = max(min(move_x, 10), -10)
move_y = max(min(move_y, 10), -10)
```

To change the activation key:

```python
# aiming.py, line 21
if keyboard.is_pressed('shift') and last_target is not None:
```

## Streaming

Defined in `streaming.py`:

| Setting | Location | Default | Description |
|---------|----------|---------|-------------|
| Display size | Line 29 | `(1280, 720)` | Resolution of frames sent to the browser. |
| JPEG quality | Line 31 | `50` | Compression quality (0–100). Lower = smaller payloads, more artifacts. |
| Host | Line 49 | `'0.0.0.0'` | Bind address for the Flask server. |
| Port | Line 49 | `5000` | HTTP port for the browser stream. |

To view the stream at full resolution:

```python
# streaming.py, line 29
display_size = (1920, 1080)
```

## Overlay

Defined in `overlay.py`:

| Setting | Location | Default | Description |
|---------|----------|---------|-------------|
| Box color | Line 21 | Green (`RGB(0, 255, 0)`) | Bounding box pen color on the in-game overlay. |
| Pen width | Line 21 | `2` (pixels) | Thickness of overlay bounding boxes. |
| Position update interval | Line 87 | `1` (second) | How often the overlay re-aligns to the CS2 window. |

## Shutdown

Defined in `main.py`:

| Setting | Location | Default | Description |
|---------|----------|---------|-------------|
| Stop key | Line 68 | `'q'` | Keypress that triggers graceful shutdown. |

To change the stop key:

```python
# main.py, line 68
threading.Thread(target=lambda: (keyboard.wait('esc'), ...), daemon=False)
```

## Quick Reference: Common Adjustments

| Goal | File | What to change |
|------|------|----------------|
| Play as Terrorist | `main.py:49` | `player_team = 't'` |
| Use a different model | `main.py:58` | Change model path |
| Reduce CPU/GPU load | `config.py:1` | Lower `TARGET_FPS` |
| Fewer false detections | `utils.py:10` | Raise confidence thresholds |
| Faster aim movement | `aiming.py:35,41` | Increase `k_max` and move clamp |
| Slower aim movement | `aiming.py:35,41` | Decrease `k_max` and move clamp |
| Different aim key | `aiming.py:21` | Change `'alt'` to desired key |
| Higher quality stream | `streaming.py:29,31` | Increase `display_size` and JPEG quality |
