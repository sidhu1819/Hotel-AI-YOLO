import pytest

from detector.config import load_cameras


def _write_config(tmp_path, text: str):
    path = tmp_path / "cameras.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_loads_cameras_and_normalised_polygons(tmp_path):
    path = _write_config(
        tmp_path,
        """
cameras:
  - id: 1
    name: Main Hall
    source: "0"
    fps: 1.5
    tables:
      T-01: [[0.04, 0.42], [0.24, 0.42], [0.26, 0.92], [0.02, 0.92]]
""",
    )

    cameras = load_cameras(path)

    assert len(cameras) == 1
    camera = cameras[0]
    assert (camera.id, camera.name, camera.source, camera.fps) == (1, "Main Hall", 0, 1.5)
    assert [zone.table_number for zone in camera.tables] == ["T-01"]
    assert camera.tables[0].polygon[0] == (0.04, 0.42)


def test_rtsp_source_stays_a_string(tmp_path):
    path = _write_config(
        tmp_path,
        """
cameras:
  - id: 2
    source: "rtsp://user:pass@192.168.1.64:554/stream"
    tables: {}
""",
    )

    camera = load_cameras(path)[0]

    assert camera.source == "rtsp://user:pass@192.168.1.64:554/stream"
    assert camera.fps == 2.0  # default
    assert camera.tables == []


def test_missing_config_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_cameras(tmp_path / "nope.yaml")
