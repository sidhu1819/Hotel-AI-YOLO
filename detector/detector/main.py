import argparse
import logging
import threading
from pathlib import Path

from .api_client import BackendClient
from .config import Settings, load_cameras

logger = logging.getLogger("detector")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="YOLO hotel table monitor")
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Emit synthetic detections instead of running YOLO (no camera needed)",
    )
    parser.add_argument("--config", type=Path, help="Path to cameras.yaml")
    parser.add_argument(
        "--camera", type=int, action="append", help="Only run this camera id (repeatable)"
    )
    parser.add_argument(
        "--interval", type=float, help="Seconds between inference passes"
    )
    return parser.parse_args()


def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    args = parse_args()
    settings = Settings()
    if args.interval:
        settings.interval = args.interval

    cameras = load_cameras(args.config or settings.cameras_config)
    if args.camera:
        cameras = [camera for camera in cameras if camera.id in args.camera]
    if not cameras:
        logger.error("No cameras configured — edit config/cameras.yaml")
        return

    client = BackendClient(settings.backend_url, settings.api_key)
    stop = threading.Event()
    workers = []

    if args.mock:
        from .mock import MockWorker

        workers = [
            MockWorker(camera, client, interval=max(settings.interval, 1.0))
            for camera in cameras
        ]
    else:
        from .inference import YoloDetector
        from .pipeline import CameraWorker

        detector = YoloDetector(
            weights=settings.weights,
            confidence=settings.confidence,
            device=settings.device,
            image_size=settings.image_size,
        )
        workers = [
            CameraWorker(camera, detector, client, interval=settings.interval)
            for camera in cameras
        ]

    threads = [
        threading.Thread(
            target=worker.run, args=(stop,), daemon=True, name=f"camera-{worker.camera.id}"
        )
        for worker in workers
    ]
    for thread in threads:
        thread.start()

    logger.info(
        "Detector running for %d camera(s) in %s mode → %s",
        len(workers),
        "mock" if args.mock else "live",
        settings.backend_url,
    )
    try:
        while any(thread.is_alive() for thread in threads):
            for thread in threads:
                thread.join(timeout=1.0)
    except KeyboardInterrupt:
        logger.info("Stopping detector…")
    finally:
        stop.set()
        for thread in threads:
            thread.join(timeout=3.0)


if __name__ == "__main__":
    main()
