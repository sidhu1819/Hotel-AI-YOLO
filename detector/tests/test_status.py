from detector.config import TableZone
from detector.inference import Detection
from detector.status import aggregate

ZONES = [
    TableZone("T-01", [(0.0, 0.0), (0.5, 0.0), (0.5, 1.0), (0.0, 1.0)]),
    TableZone("T-02", [(0.5, 0.0), (1.0, 0.0), (1.0, 1.0), (0.5, 1.0)]),
]


def _detection(label: str, bbox: tuple[float, float, float, float], confidence: float = 0.9):
    return Detection(label=label, confidence=confidence, bbox=bbox)


def _by_number(results):
    return {result.table_number: result for result in results}


def test_counts_people_plates_and_food_per_table():
    results = _by_number(
        aggregate(
            [
                _detection("person", (0.05, 0.4, 0.15, 0.9)),
                _detection("person", (0.2, 0.4, 0.3, 0.9)),
                _detection("plate", (0.1, 0.5, 0.15, 0.6)),
                _detection("food", (0.11, 0.52, 0.14, 0.58)),
                _detection("plate", (0.7, 0.5, 0.75, 0.6)),
            ],
            ZONES,
        )
    )

    assert (results["T-01"].people, results["T-01"].plates, results["T-01"].food) == (2, 1, True)
    assert (results["T-02"].people, results["T-02"].plates, results["T-02"].food) == (0, 1, False)


def test_every_configured_zone_is_reported_even_when_empty():
    results = aggregate([], ZONES)

    assert [result.table_number for result in results] == ["T-01", "T-02"]
    assert all(result.people == 0 and result.plates == 0 and result.food is False for result in results)
    assert all(result.confidence is None for result in results)


def test_detections_outside_all_zones_are_ignored():
    results = _by_number(aggregate([_detection("person", (0.95, 0.05, 1.4, 0.2))], ZONES))

    assert results["T-01"].people == 0
    assert results["T-02"].people == 0


def test_table_class_is_counted_as_neither_person_nor_plate():
    results = _by_number(aggregate([_detection("table", (0.1, 0.5, 0.4, 0.8))], ZONES))

    assert results["T-01"].people == 0
    assert results["T-01"].plates == 0


def test_confidence_is_average_of_zone_detections():
    results = _by_number(
        aggregate(
            [
                _detection("person", (0.05, 0.4, 0.15, 0.9), 0.8),
                _detection("plate", (0.1, 0.5, 0.15, 0.6), 0.6),
            ],
            ZONES,
        )
    )

    assert results["T-01"].confidence == 0.7
    assert results["T-02"].confidence is None


def test_payload_contains_backend_fields_only():
    payload = aggregate([], ZONES)[0].as_payload()

    assert set(payload) == {"table_number", "people", "plates", "food", "confidence"}
