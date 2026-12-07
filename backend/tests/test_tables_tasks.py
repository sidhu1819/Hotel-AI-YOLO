from tests.conftest import API


def _dirty(client, headers, table_number: str):
    return client.post(
        f"{API}/detections/batch",
        headers=headers,
        json={
            "camera_id": 1,
            "tables": [{"table_number": table_number, "people": 0, "plates": 2, "food": True}],
        },
    )


def test_staff_cannot_create_cameras_or_tables(client, staff_headers):
    camera = client.post(
        f"{API}/cameras",
        headers=staff_headers,
        json={"name": "Nope", "source": "0"},
    )
    assert camera.status_code == 403

    table = client.post(
        f"{API}/tables",
        headers=staff_headers,
        json={"table_number": "T-90", "name": "Nope", "capacity": 2},
    )
    assert table.status_code == 403


def test_admin_can_create_camera_and_table(client, admin_headers):
    camera = client.post(
        f"{API}/cameras",
        headers=admin_headers,
        json={"name": "Terrace CCTV", "location": "Terrace", "source": "rtsp://example/stream"},
    )
    assert camera.status_code == 201

    table = client.post(
        f"{API}/tables",
        headers=admin_headers,
        json={
            "table_number": "T-91",
            "name": "Table 91",
            "capacity": 2,
            "camera_id": camera.json()["id"],
        },
    )
    assert table.status_code == 201
    assert table.json()["status"] == "EMPTY"


def test_duplicate_table_number_conflicts(client, admin_headers):
    response = client.post(
        f"{API}/tables",
        headers=admin_headers,
        json={"table_number": "T-01", "name": "Duplicate", "capacity": 4},
    )
    assert response.status_code == 409


def test_mark_clean_resets_counts_and_completes_task(client, detector_headers, staff_headers):
    _dirty(client, detector_headers, "T-05")
    tasks = client.get(f"{API}/tasks", headers=staff_headers).json()
    task = next(t for t in tasks if t["table_number"] == "T-05")

    response = client.post(f"{API}/tables/{task['table_id']}/clean", headers=staff_headers)
    assert response.status_code == 200
    table = response.json()
    assert table["status"] == "CLEAN"
    assert table["plate_count"] == 0
    assert table["food_present"] is False

    open_tasks = client.get(f"{API}/tasks", headers=staff_headers).json()
    assert all(t["table_number"] != "T-05" for t in open_tasks)


def test_staff_completes_task_and_table_becomes_clean(client, detector_headers, staff_headers):
    _dirty(client, detector_headers, "T-06")
    tasks = client.get(f"{API}/tasks", headers=staff_headers).json()
    task = next(t for t in tasks if t["table_number"] == "T-06")

    started = client.patch(
        f"{API}/tasks/{task['id']}",
        headers=staff_headers,
        json={"status": "in_progress"},
    )
    assert started.status_code == 200
    assert started.json()["status"] == "in_progress"
    assert started.json()["assigned_to_id"] is not None

    completed = client.patch(
        f"{API}/tasks/{task['id']}",
        headers=staff_headers,
        json={"status": "completed"},
    )
    assert completed.json()["status"] == "completed"

    clean = client.get(f"{API}/tables?status=CLEAN", headers=staff_headers).json()
    assert any(t["table_number"] == "T-06" for t in clean)


def test_staff_cannot_take_over_another_users_task(
    client, detector_headers, admin_headers, staff_headers
):
    _dirty(client, detector_headers, "T-07")
    tasks = client.get(f"{API}/tasks", headers=admin_headers).json()
    task = next(t for t in tasks if t["table_number"] == "T-07")

    claimed = client.patch(
        f"{API}/tasks/{task['id']}",
        headers=admin_headers,
        json={"status": "in_progress"},
    )
    assert claimed.status_code == 200

    takeover = client.patch(
        f"{API}/tasks/{task['id']}",
        headers=staff_headers,
        json={"status": "completed"},
    )
    assert takeover.status_code == 403


def test_request_cleaning_creates_task(client, staff_headers):
    response = client.post(f"{API}/tables/1/request-cleaning", headers=staff_headers)
    assert response.status_code == 200
    assert response.json()["table_number"] == "T-01"


def test_dashboard_summary_shape(client, staff_headers):
    summary = client.get(f"{API}/dashboard/summary", headers=staff_headers).json()
    assert summary["total_tables"] >= 8
    assert summary["active_cameras"] >= 1
    assert summary["pending_tasks"] >= 0
