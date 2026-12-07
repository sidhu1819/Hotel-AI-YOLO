from detector.config import TableZone
from detector.zones import bbox_anchor, point_in_polygon, table_for_bbox

SQUARE = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
LEFT_HALF = [(0.0, 0.0), (0.5, 0.0), (0.5, 1.0), (0.0, 1.0)]
RIGHT_HALF = [(0.5, 0.0), (1.0, 0.0), (1.0, 1.0), (0.5, 1.0)]


def test_point_inside_polygon():
    assert point_in_polygon((0.5, 0.5), SQUARE) is True


def test_point_outside_polygon():
    assert point_in_polygon((1.5, 0.5), SQUARE) is False
    assert point_in_polygon((0.5, -0.1), SQUARE) is False


def test_degenerate_polygon_never_contains_points():
    assert point_in_polygon((0.5, 0.5), []) is False
    assert point_in_polygon((0.5, 0.5), [(0.0, 0.0), (1.0, 1.0)]) is False


def test_bbox_anchor_is_bottom_centre():
    assert bbox_anchor((0.1, 0.2, 0.3, 0.9)) == (0.2, 0.9)


def test_bbox_assigned_to_containing_zone():
    zones = [
        TableZone("T-01", LEFT_HALF),
        TableZone("T-02", RIGHT_HALF),
    ]
    left = table_for_bbox((0.05, 0.4, 0.2, 0.9), zones)
    right = table_for_bbox((0.6, 0.4, 0.8, 0.9), zones)

    assert left is not None and left.table_number == "T-01"
    assert right is not None and right.table_number == "T-02"


def test_bbox_outside_every_zone_returns_none():
    zones = [TableZone("T-01", LEFT_HALF)]
    # Distant object, e.g. a waiter walking past the table area.
    assert table_for_bbox((1.2, 0.1, 1.4, 0.3), zones) is None


def test_assignment_uses_bottom_centre_not_box_edges():
    zones = [TableZone("T-01", LEFT_HALF), TableZone("T-02", RIGHT_HALF)]
    # Box spans both halves, but its feet are at x=0.9 -> right table.
    zone = table_for_bbox((0.4, 0.5, 0.6, 0.85), zones)
    assert zone is not None and zone.table_number == "T-02"
