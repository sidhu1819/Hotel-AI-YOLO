import logging
from datetime import datetime, timezone

import requests

from .status import TableDetection

logger = logging.getLogger(__name__)


class BackendClient:
    def __init__(self, base_url: str, api_key: str, timeout: float = 5.0) -> None:
        self.endpoint = f"{base_url.rstrip('/')}/api/v1/detections/batch"
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {"X-API-Key": api_key, "Content-Type": "application/json"}
        )

    def send(self, camera_id: int, tables: list[TableDetection]) -> bool:
        payload = {
            "camera_id": camera_id,
            # UTC ISO-8601; pydantic parses it on the backend.
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "tables": [table.as_payload() for table in tables],
        }
        try:
            response = self.session.post(
                self.endpoint, json=payload, timeout=self.timeout
            )
            response.raise_for_status()
            return True
        except requests.RequestException as exc:
            logger.warning(
                "Detection upload failed (camera %s): %s", camera_id, exc
            )
            return False
