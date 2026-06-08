# Simple CS2 Object Detection Aimbot

A real-time, vision-based player detection and aim-assist system for Counter-Strike 2. The application captures the CS2 game window, runs a custom-trained YOLO11 model to detect enemy heads and bodies, locks onto a target with temporal smoothing, and optionally moves the mouse toward that target when a hotkey is held.

This is a **vision-only** system: it does not read game memory, inject into the CS2 process, or interact with the game through any internal API. Screen capture and mouse input are handled entirely at the OS level.

## Features

- Custom YOLO11 object detection with five CS2-specific classes (CT/T heads and bodies)
- Team-aware enemy filtering based on your current side
- Target lock with persistence, head preference, and exponential smoothing
- Transparent in-game bounding-box overlay (Win32)
- Live annotated video stream in the browser via Flask and Socket.IO
- GPU-accelerated inference when CUDA is available

## How It Works

The pipeline runs as a multi-threaded producer-consumer system:

1. **Capture** — Grabs frames from the CS2 window at up to 120 FPS using MSS screen capture.
2. **Detect** — Resizes each frame and runs YOLO11 inference, filtering detections to enemy players only.
3. **Aim** — Selects and smooths a target center, then moves the mouse proportionally when Alt is held.

For a full breakdown of threads, modules, and algorithms, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Prerequisites

- **OS:** Windows 10 or later (uses Win32 APIs throughout)
- **Python:** 3.10–3.12 (managed automatically by [uv](https://docs.astral.sh/uv/))
- **uv:** Fast Python package manager ([install guide](https://docs.astral.sh/uv/getting-started/installation/))
- **GPU:** NVIDIA GPU with CUDA 12.6 drivers recommended (CPU fallback supported)
- **Game:** Counter-Strike 2 running in windowed or borderless windowed mode

## Installation

1. Install uv (one-time):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

2. Clone the repository:

```powershell
git clone <repository-url>
cd Simple-CS2-ObjectDetection-Aimbot
```

3. Install runtime dependencies (creates `.venv` automatically):

```powershell
uv sync
```

4. Verify PyTorch CUDA is available:

```powershell
uv run python -c "import torch; print(torch.__version__, torch.cuda.is_available())"
```

Expected output with a working NVIDIA GPU: `2.6.0+cu126 True`

5. Place trained model weights at `my_models/yolo11scs2_custom.pt`. If you do not have weights yet, train a model following [docs/TRAINING.md](docs/TRAINING.md).

### Optional: training dependencies

To run the Jupyter training notebooks, install the dev dependency group:

```powershell
uv sync --group dev
```

## Quick Start

1. Set your team in `main.py` (line 49):

```python
player_team = 'ct'  # 'ct' targets T players; 't' targets CT players
```

2. Launch Counter-Strike 2 in windowed or borderless mode.

3. Run the application:

```powershell
uv run python main.py
```

4. Open `http://localhost:5000` in a browser to view the annotated live stream.

5. Hold **Alt** to activate aim assist toward the locked target.

6. Press **q** to shut down.

## Controls

| Key | Action |
|-----|--------|
| **Alt** (hold) | Activate aim assist toward the current target |
| **q** | Shut down the application |

## Project Structure

| File | Role |
|------|------|
| `main.py` | Orchestrates threads, queues, and startup/shutdown |
| `config.py` | Timing constants (FPS, lock frames, tolerance) |
| `capture.py` | Rate-limited screen capture of the CS2 window |
| `window_utils.py` | Finds the CS2 window and returns screen coordinates |
| `inference.py` | Loads YOLO model and runs inference |
| `utils.py` | Filters detections by team and confidence |
| `target_selector.py` | Target lock, persistence, and smoothing logic |
| `aiming.py` | Mouse movement when Alt is held |
| `overlay.py` | Transparent Win32 overlay with bounding boxes |
| `annotator.py` | Draws detection boxes and target marker on frames |
| `streaming.py` | Flask + Socket.IO live video stream |
| `templates/index.html` | Browser viewer for the stream |
| `custom_data.yaml` | YOLO dataset configuration (classes and paths) |
| `train.ipynb` | Notebook for training custom YOLO11 models |
| `test.ipynb` | Notebook for single-image inference testing |
| `pyproject.toml` | Project metadata and dependencies (managed by uv) |
| `uv.lock` | Locked dependency versions for reproducible installs |
| `dataset/` | Training and validation labels (images not included) |

## Training

The project includes a labeled dataset and a Jupyter notebook for training YOLO11 variants on CS2 screenshots. Training produces a `.pt` weights file that the runtime loads from `my_models/`.

See [docs/TRAINING.md](docs/TRAINING.md) for dataset layout, training steps, and deploying weights.

## Configuration

Runtime settings such as capture FPS, target lock behavior, confidence thresholds, and aim sensitivity are defined as constants in the source files. There is no config file or CLI.

See [docs/CONFIGURATION.md](docs/CONFIGURATION.md) for a full reference of every tunable value and where to change it.

## Tech Stack

| Component | Library |
|-----------|---------|
| Object detection | [Ultralytics YOLO11](https://docs.ultralytics.com/) |
| Deep learning | PyTorch 2.6 (CUDA 12.6) |
| Image processing | OpenCV |
| Screen capture | MSS |
| Window/mouse APIs | pywin32 |
| Hotkey detection | keyboard |
| Live streaming | Flask + Flask-SocketIO |
| Package management | [uv](https://docs.astral.sh/uv/) |

## Known Limitations

- **Windows only** — Relies on Win32 window lookup, overlay, and mouse APIs.
- **Model weights not included** — You must train or provide `my_models/yolo11scs2_custom.pt`.
- **Dataset images not included** — Label files are committed, but screenshot images must be supplied separately for training.
- **No config file** — All runtime tuning requires editing source constants.
- **Inference resize mismatch** — Runtime inference resizes to 640×360, while training uses 640×640. This is intentional for speed but may affect detection quality at non-standard resolutions.

## Documentation

- [Architecture](docs/ARCHITECTURE.md) — Thread model, module reference, algorithms
- [Training](docs/TRAINING.md) — Dataset, training workflow, deploying weights
- [Configuration](docs/CONFIGURATION.md) — All tunable settings and where to change them
