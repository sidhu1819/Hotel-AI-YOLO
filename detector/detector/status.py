from dataclasses import dataclass

from .config import TableZone
from .inference import Detection
from .zones import table_for_bbox


@dataclass
class TableDetection:
    table_number: str
    people: int
    plates: int
    food: bool
    confidence: float | None

    def as_payload(self) -> dict:
        return {
            "table_number": self.table_number,
            "people": self.people,
            "plates": self.plates,
            "food": self.food,
            "confidence": self.confidence,
        }


def aggregate(detections: list[Detection], zones: list[TableZone]) -> list[TableDetection]:
    """Count objects per table ROI. Every configured zone is reported, even if empty,
    so the backend can mark a table EMPTY rather than leaving it stale."""
    buckets = {
        zone.table_number: {"people": 0, "plates": 0, "food": False, "conf": []}
        for zone in zones
    }

    for detection in detections:
        zone = table_for_bbox(detection.bbox, zones)
        if zone is None:
            continue
        bucket = buckets[zone.table_number]
        bucket["conf"].append(detection.confidence)
        if detection.label == "person":
            bucket["people"] += 1
        elif detection.label == "plate":
            bucket["plates"] += 1
        elif detection.label == "food":
            bucket["food"] = True

    results: list[TableDetection] = []
    for zone in zones:
        bucket = buckets[zone.table_number]
        confidences: list[float] = bucket["conf"]
        results.append(
            TableDetection(
                table_number=zone.table_number,
                people=int(bucket["people"]),
                plates=int(bucket["plates"]),
                food=bool(bucket["food"]),
                confidence=(
                    round(sum(confidences) / len(confidences), 3) if confidences else None
                ),
            )
        )
    return results
