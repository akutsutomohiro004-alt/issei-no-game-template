
"""Palmimo camera frame receiver."""

from __future__ import annotations

import threading
from typing import Any


class PalmimoCamera:
    """Receive frames from Palmimo's HeadCamera."""

    def __init__(self, camera: Any) -> None:
        """Initialize the camera receiver."""
        self.camera = camera
        self.latest_frame: Any | None = None
        self.latest_timestamp: float | None = None
        self._lock = threading.Lock()
        self._event = threading.Event()

        self.camera.add_consumer(self._on_frame)

    def _on_frame(self, frame: Any, timestamp: float) -> None:
        """Receive a frame from the SDK camera."""
        with self._lock:
            self.latest_frame = frame
            self.latest_timestamp = timestamp
            self._event.set()

    def get_frame(self, timeout: float = 2.0) -> tuple[Any, float]:
        """Wait for the latest camera frame."""
        if not self._event.wait(timeout):
            raise TimeoutError("Camera frame was not received")

        with self._lock:
            if self.latest_frame is None:
                raise RuntimeError("Camera frame is unavailable")

            return self.latest_frame, self.latest_timestamp

