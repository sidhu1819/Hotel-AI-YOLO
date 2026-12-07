from tests.conftest import API


def _detect(client, headers, tables, camera_id=1):
    return client.post(
        f"{API}/detections/batch",
        headers=headers,
        json={"camera_id": camera_id, "tables": tables},
    )


def test_detection_requires_api_key(client):
    response = client.post(
        f"{API}/detections/batch",
        headers={"X-API-Key": "wrong"},
        json={"camera_id": 1, "tables": []},
    )
    assert response.status_code == 401


def test_unknown_camera_returns_404(client, detector_headers):
    response = _detect(client, detector_headers, [], camera_id=9999)
    assert response.status_code == 404


def test_people_make_table_occupied(client, detector_headers, admin_headers):
    response = _detect(
        client,
        detector_headers,
        [{"table_number": "T-01", "people": 2, "plates": 1, "food": False, "confidence": 0.9}],
    )
    assert response.status_code == 200
    result = response.json()["results"][0]
    assert result["previous_status"] == "EMPTY"
    assert result["status"] == "OCCUPIED"

    tables = client.get(f"{API}/tables", headers=admin_headers).json()
    table = next(t for t in tables if t["table_number"] == "T-01")
    assert table["status"] == "OCCUPIED"
    assert table["people_count"] == 2
    assert table["occupied_since"] is not None


def test_leftovers_make_table_dirty_and_queue_task(client, detector_headers, staff_headers):
    response = _detect(
        client,
        detector_headers,
        [{"table_number": "T-02", "people": 0, "plates": 3, "food": True}],
    )
    assert response.json()["results"][0]["status"] == "DIRTY"

    tasks = client.get(f"{API}/tasks", headers=staff_headers).json()
    table_two = [task for task in tasks if task["table_number"] == "T-02"]
    assert len(table_two) == 1
    assert table_two[0]["status"] == "pending"


def test_empty_table_reports_empty(client, detector_headers, staff_headers):
    # T-03 starts EMPTY and nothing is detected in its ROI.
    response = _detect(
        client,
        detector_headers,
        [{"table_number": "T-03", "people": 0, "plates": 0, "food": False}],
    )
    assert response.json()["results"][0]["status"] == "EMPTY"


def test_unknown_table_number_is_ignored(client, detector_headers):
    response = _detect(
        client,
        detector_headers,
        [{"table_number": "T-99", "people": 5, "plates": 2, "food": True}],
    )
    body = response.json()
    assert body["received"] == 1
    assert body["updated"] == 0
    assert body["results"] == []


def test_recent_detections_are_recorded(client, detector_headers, staff_headers):
    _detect(
        client,
        detector_headers,
        [{"table_number": "T-04", "people": 1, "plates": 0, "food": False}],
    )
    events = client.get(f"{API}/detections/recent?limit=10", headers=staff_headers).json()
    assert any(event["table_number"] == "T-04" for event in events)
