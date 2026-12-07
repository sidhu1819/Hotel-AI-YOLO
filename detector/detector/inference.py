from dataclasses import dataclass

# Raw model class name (lowercase) -> semantic label used by the pipeline.
# The stock COCO model has no "plate" or "leftover food" class; a fine-tuned model
# can add them (see README). Until then bowls/cups/cutlery stand in for plates.
DEFAULT_CLASS_MAP: dict[str, str] = {
    "person": "person",
    "dining table": "table",
    "table": "table",
    "bowl": "plate",
    "plate": "plate",
    "dish": "plate",
    "cup": "plate",
    "wine glass": "plate",
    "fork": "plate",
    "knife": "plate",
    "spoon": "plate",
    "food": "food",
    "leftover food": "food",
    "leftover": "food",
    "leftovers": "food",
}


@dataclass(frozen=True)
class Detection:
    label: str  # "person" | "table" | "plate" | "food"
    confidence: float
    # Normalised (0..1) xyxy box so zone config is resolution independent.
    bbox: tuple[float, float, float, float]


class YoloDetector:
    """Thin wrapper around Ultralytics YOLO with semantic class mapping."""

    def __init__(
        self,
        weights: str = "yolov8n.pt",
        confidence: float = 0.35,
        device: str = "cpu",
        image_size: int = 640,
        class_map: dict[str, str] | None = None,
    ) -> None:
        # Imported lazily so --mock works without installing PyTorch.
        from ultralytics import YOLO

        self.model = YOLO(weights)
        self.confidence = confidence
        self.device = device
        self.image_size = image_size
        self.class_map = class_map or DEFAULT_CLASS_MAP

    def detect(self, frame) -> list[Detection]:
        height, width = frame.shape[:2]
        if not width or not height:
            return []

        results = self.model.predict(
            source=frame,
            conf=self.confidence,
            imgsz=self.image_size,
            device=self.device,
            verbose=False,
        )

        detections: list[Detection] = []
        for result in results:
            names = result.names or {}
            for box in result.boxes or []:
                raw_name = str(names.get(int(box.cls[0]), "")).lower().strip()
                label = self.class_map.get(raw_name)
                if label is None:
                    continue
                x1, y1, x2, y2 = (float(v) for v in box.xyxy[0].tolist())
                detections.append(
                    Detection(
                        label=label,
                        confidence=float(box.conf[0]),
                        bbox=(
                            x1 / width,
                            y1 / height,
                            x2 / width,
                            y2 / height,
                        ),
                    )
                )
        return detections
