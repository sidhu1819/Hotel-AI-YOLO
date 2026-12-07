from .config import Point, TableZone


def point_in_polygon(point: Point, polygon: list[Point]) -> bool:
    """Ray-casting test for a point inside a simple polygon."""
    x, y = point
    inside = False
    count = len(polygon)
    if count < 3:
        return False

    j = count - 1
    for i in range(count):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if (yi > y) != (yj > y):
            x_intersect = (xj - xi) * (y - yi) / (yj - yi) + xi
            if x < x_intersect:
                inside = not inside
        j = i
    return inside


def bbox_anchor(bbox: tuple[float, float, float, float]) -> Point:
    """Bottom-centre of a detection box — the point that touches the floor/table."""
    x1, y1, x2, y2 = bbox
    return ((x1 + x2) / 2.0, y2)


def table_for_bbox(
    bbox: tuple[float, float, float, float], zones: list[TableZone]
) -> TableZone | None:
    anchor = bbox_anchor(bbox)
    for zone in zones:
        if point_in_polygon(anchor, zone.polygon):
            return zone
    return None
