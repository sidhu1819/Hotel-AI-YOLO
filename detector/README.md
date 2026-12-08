# Detector (YOLO + PyTorch)

Reads camera streams, runs YOLO, counts people / plates / leftover food inside each
table ROI, and POSTs batches to the backend every second. It never touches the
database or the browser.

## Run

```bash
python -m venv .venv
source .venv/Scripts/activate      # .venv/bin/activate on Linux/macOS
pip install -r requirements.txt    # PyTorch + Ultralytics, ~2 GB
cp .env.example .env

python -m detector.main --mock     # synthetic data, no camera, no model download
python -m detector.main            # real cameras from config/cameras.yaml
```

The backend must be running and its `DETECTOR_API_KEY` must match `.env`.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

Covers camera config parsing, polygon ROI assignment and per-table aggregation.
No PyTorch or model weights are needed; live inference is not covered.

## Camera config

`config/cameras.yaml` — one block per camera:

```yaml
cameras:
  - id: 1                     # must match the backend Camera row id
    name: Main Hall CCTV
    source: "0"               # "0" webcam | "samples/hall.mp4" | "rtsp://..."
    fps: 2.0                  # frame reads per second
    tables:
      T-01: [[0.04, 0.42], [0.24, 0.42], [0.26, 0.92], [0.02, 0.92]]
```

- `id` joins to the `cameras` table in the backend. Create cameras in the admin UI or
  via `POST /api/v1/cameras` first; the seeded camera is `1`.
- Polygons are normalised `(x, y)` pairs, 0–1, clockwise. A detection counts for a
  table when the **bottom-centre** of its box falls inside the polygon — that is the
  point where a person's feet / a plate touches the surface.
- Every configured table is reported each cycle, including zeros, so the backend can
  compute `EMPTY`. If a camera dies, tables simply stop updating.

`DETECTION_INTERVAL` (default `1.0 s`) controls how often a batch is sent. Raise it on
CPU-only machines; YOLO inference is the bottleneck, not the network.

## Classes

`inference.py` maps raw model classes to four semantic labels:

| semantic | stock COCO classes |
| -------- | ------------------ |
| `person` | person |
| `table`  | dining table |
| `plate`  | bowl, cup, wine glass, fork, knife, spoon |
| `food`   | *none* |

**The stock model cannot see plates or leftover food.** For the real feature set you
need fine-tuned weights with `plate` and `leftover_food` classes.

Full procedure: **[../docs/training.md](../docs/training.md)**. Short version:

1. Label frames from your own CCTV: `person`, `plate`, `leftover_food`.
   (No `table` class — tables are ROI polygons in `cameras.yaml`.)
2. Train: `yolo detect train data=hotel.yaml model=yolov8s.pt epochs=100 imgsz=640`.
3. Save as `detector/weights/best.pt` and set `YOLO_WEIGHTS=weights/best.pt`.
4. If your class names differ, extend `DEFAULT_CLASS_MAP` in `inference.py`.

Weights and `data/` are git-ignored; distribute them out of band or via a release.

## GPU

```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124
# .env
YOLO_DEVICE=cuda
```

## Layout

```
detector/
  config.py     env settings + cameras.yaml parsing
  zones.py      point-in-polygon ROI assignment
  inference.py  YOLO wrapper, class mapping
  status.py     per-table aggregation
  api_client.py batched POST /api/v1/detections/batch
  pipeline.py   capture loop + reconnect
  mock.py       synthetic scenario generator
```

## Troubleshooting

| Symptom | Fix |
| ------- | --- |
| `401 Invalid detector API key` | `DETECTOR_API_KEY` in `detector/.env` ≠ backend `.env` |
| `Camera 1 unavailable` | webcam in use, bad RTSP URL, or wrong camera index |
| Everything reports 0 people | ROIs don't match the camera view; check polygon coords |
| Slow dashboard | lower camera `fps`, raise `DETECTION_INTERVAL`, use a GPU |
