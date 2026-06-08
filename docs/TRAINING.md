# Training

This guide covers how to prepare the dataset, train a custom YOLO11 model on CS2 screenshots, and deploy the resulting weights for runtime inference.

## Dataset Structure

The project uses the standard YOLO directory layout:

```
dataset/
├── train/
│   ├── images/       # Training screenshots (not included in repo)
│   └── labels/       # ~335 YOLO label files (included)
└── val/
    ├── images/       # Validation screenshots (not included in repo)
    └── labels/       # ~88 YOLO label files (included)
```

Each label file corresponds to an image with the same base filename. For example, `dataset/train/labels/screenshot_10.txt` pairs with `dataset/train/images/screenshot_10.png` (or `.jpg`).

### Label Format

Each line in a label file follows the YOLO normalized format:

```
class_id center_x center_y width height
```

All coordinate values are normalized to the range 0–1 relative to image width and height.

Example (`screenshot_10.txt`):

```
1 0.512 0.445 0.082 0.210
2 0.515 0.352 0.035 0.048
```

This indicates a `ct_body` (class 1) and a `ct_head` (class 2) in the image.

### Classes

Defined in `custom_data.yaml`:

| ID | Name | Description |
|----|------|-------------|
| 0 | `none` | Background / empty |
| 1 | `ct_body` | Counter-Terrorist player body |
| 2 | `ct_head` | Counter-Terrorist player head |
| 3 | `t_body` | Terrorist player body |
| 4 | `t_head` | Terrorist player head |

## Dataset Configuration

The training data paths are set in `custom_data.yaml`:

```yaml
train: dataset/train
val: dataset/val

nc: 5

names: ["none", "ct_body", "ct_head", "t_body", "t_head"]
```

YOLO expects each split directory to contain `images/` and `labels/` subdirectories. The `images/` folders are not committed to this repository — you must provide your own CS2 screenshots with filenames matching the existing label files.

## Prerequisites for Training

1. **Images** — Place screenshot images in `dataset/train/images/` and `dataset/val/images/`. Filenames must match the corresponding label files (e.g. `screenshot_10.png` for `screenshot_10.txt`).
2. **Base model weights** — Ultralytics auto-downloads base YOLO11 weights on first use (e.g. `yolo11s.pt`). You can also place them manually in a `models/` directory.
3. **CUDA GPU** — Training requires a CUDA-capable GPU. The notebook verifies `torch.cuda.is_available()` before starting.
4. **Jupyter** — Install the dev dependency group to run `train.ipynb`:

```powershell
uv sync --group dev
```

## Training Workflow

Launch the training notebook:

```powershell
uv run jupyter notebook train.ipynb
```

Run the cells in order:

### 1. Verify Environment

The first cells check PyTorch and CUDA versions:

```python
import torch
print(torch.__version__)          # Expected: 2.6.0+cu126
print(torch.cuda.is_available())  # Should be True
```

### 2. Load Base Model

```python
from ultralytics import YOLO

model = YOLO("models/yolo11s.pt")
```

The notebook includes experiments with multiple YOLO11 variants:

| Variant | Base weights | Run name |
|---------|-------------|----------|
| YOLO11n | `yolo11n.pt` | `yolo11ncs2_custom` |
| YOLO11s | `yolo11s.pt` | `yolo11scs2_custom` |
| YOLO11m | `yolo11m.pt` | `yolo11mcs2_custom` |
| YOLO11l | `yolo11l.pt` | `yolo11lcs2_custom` |

### 3. Train

```python
results = model.train(
    data="custom_data.yaml",
    imgsz=640,
    epochs=100,
    batch=8,
    name="yolo11scs2_custom"
)
```

Training parameters used across all experiments:
- **Image size:** 640×640
- **Epochs:** 100
- **Batch size:** 8
- **Optimizer:** auto (Ultralytics default)
- **AMP:** enabled

Training output is saved to `runs/detect/<name>/` (gitignored).

### 4. Deploy Weights

After training completes, copy the best weights to the runtime location:

```bash
mkdir my_models
copy runs\detect\yolo11scs2_custom\weights\best.pt my_models\yolo11scs2_custom.pt
```

The runtime in `main.py` loads from this path:

```python
model = load_model('my_models/yolo11scs2_custom.pt')
```

## Testing a Trained Model

Use `test.ipynb` for a quick sanity check on a single image:

1. Place a test image in `testimages/` (e.g. `testimages/e.png`).
2. Load the trained weights:

```python
from ultralytics import YOLO
model = YOLO("runs/detect/yolo11scs2_custom/weights/best.pt")
```

3. Run inference and save the result:

```python
results = model("testimages/e.png")
results[0].save("results.jpg")
```

Inspect `results.jpg` to verify that heads and bodies are detected with reasonable confidence and bounding box placement.

## Collecting New Training Data

To expand the dataset with new screenshots:

1. Capture CS2 gameplay screenshots at a consistent resolution.
2. Annotate using a YOLO-compatible labeling tool (e.g. [LabelImg](https://github.com/HumanSignal/labelImg), [CVAT](https://www.cvat.ai/), or [Roboflow](https://roboflow.com/)).
3. Export labels in YOLO format (one `.txt` per image).
4. Place images and labels in the appropriate `dataset/train/` or `dataset/val/` subdirectories.
5. Re-train following the workflow above.

Aim for a balanced mix of:
- Both teams (CT and T)
- Various maps and lighting conditions
- Different distances and angles
- Head and body visibility at varied scales

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `FileNotFoundError` for images | Ensure `dataset/train/images/` and `dataset/val/images/` exist with files matching label names |
| CUDA out of memory | Reduce `batch` size (e.g. from 8 to 4) |
| Low mAP after training | Add more training images, check label quality, try a larger model variant (e.g. YOLO11m) |
| Model not found at runtime | Copy `best.pt` to `my_models/yolo11scs2_custom.pt` |
