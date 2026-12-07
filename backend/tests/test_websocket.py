from starlette.websockets import WebSocketDisconnect

from tests.conftest import API


def test_snapshot_on_connect(client, staff_token):
    with client.websocket_connect(f"{API}/ws/tables?token={staff_token}") as socket:
        message = socket.receive_json()
        assert message["type"] == "snapshot"
        assert len(message["tables"]) >= 8
        assert {"table_number", "status"} <= message["tables"][0].keys()


def test_detection_is_pushed_to_socket(client, staff_token, detector_headers):
    with client.websocket_connect(f"{API}/ws/tables?token={staff_token}") as socket:
        socket.receive_json()  # snapshot

        response = client.post(
            f"{API}/detections/batch",
            headers=detector_headers,
            json={
                "camera_id": 1,
                "tables": [{"table_number": "T-08", "people": 2, "plates": 0, "food": False}],
            },
        )
        assert response.status_code == 200

        message = socket.receive_json()
        assert message["type"] == "table_update"
        assert message["table"]["table_number"] == "T-08"
        assert message["table"]["status"] == "OCCUPIED"


def test_socket_rejects_invalid_token(client):
    try:
        with client.websocket_connect(f"{API}/ws/tables?token=bad-token") as socket:
            socket.receive_json()
    except WebSocketDisconnect as exc:
        assert exc.code == 1008
    else:
        raise AssertionError("socket should have been closed with 1008")
