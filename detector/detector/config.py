import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

Point = tuple[float, float]


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except ValueError:
        return default


@dataclass
class TableZone:
    table_number: str
    polygon: list[Point]


@dataclass
class CameraConfig:
    id: int
    name: str
    source: str | int
    fps: float = 2.0
    tables: list[TableZone] = field(default_factory=list)


@dataclass
class Settings:
    backend_url: str = os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")
    api_key: str = os.getenv("DETECTOR_API_KEY", "dev-detector-key")
    weights: str = os.getenv("YOLO_WEIGHTS", "yolov8n.pt")
    device: str = os.getenv("YOLO_DEVICE", "cpu")
    confidence: float = _env_float("YOLO_CONFIDENCE", 0.35)
    image_size: int = int(_env_float("YOLO_IMAGE_SIZE", 640))
    interval: float = _env_float("DETECTION_INTERVAL", 1.0)
    cameras_config: Path = ROOT / os.getenv("CAMERAS_CONFIG", "config/cameras.yaml")


def _parse_source(value: object) -> str | int:
    if isinstance(value, int):
        return value
    text = str(value).strip()
    return int(text) if text.isdigit() else text


def load_cameras(path: Path) -> list[CameraConfig]:
    if not path.exists():
        raise FileNotFoundError(f"Camera config not found: {path}")

    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    cameras: list[CameraConfig] = []

    for entry in raw.get("cameras", []):
        tables = [
            TableZone(table_number=str(number), polygon=[(float(x), float(y)) for x, y in points])
            for number, points in (entry.get("tables") or {}).items()
        ]
        cameras.append(
            CameraConfig(
                id=int(entry["id"]),
                name=str(entry.get("name", f"Camera {entry['id']}")),
                source=_parse_source(entry["source"]),
                fps=float(entry.get("fps", 2.0)),
                tables=tables,
            )
        )
    return cameras
