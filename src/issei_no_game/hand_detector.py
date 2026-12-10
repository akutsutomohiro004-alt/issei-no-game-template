
"""Detect raised thumbs using MediaPipe HandLandmarker."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import (
    HandLandmarker,
    HandLandmarkerOptions,
    RunningMode,
)

from palmimo_sdk.download import download_atomic


HAND_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/latest/hand_landmarker.task"
)
DEFAULT_MODEL = str(Path.home() / "hand_landmarker.task")

# MediaPipe landmark indices.
THUMB_MCP = 2
THUMB_IP = 3
THUMB_TIP = 4
INDEX_MCP = 5


@dataclass(frozen=True)
class HandObservation:
    """Observed thumb states."""

    left_thumb_up: bool
    right_thumb_up: bool

    @property
    def raised_hands(self) -> set[str]:
        """Return hands with raised thumbs."""
        result: set[str] = set()

        if self.left_thumb_up:
            result.add("left")
        if self.right_thumb_up:
            result.add("right")

        return result


class ThumbClassifier:
    """Classify a thumb-up gesture from hand landmarks."""

    def __init__(
        self,
        vertical_margin: float = 0.025,
        extension_ratio: float = 1.15,
    ) -> None:
        """Initialize gesture thresholds."""
        self.vertical_margin = vertical_margin
        self.extension_ratio = extension_ratio

    def classify(self, landmarks: list[Any]) -> bool:
        """Return whether the thumb points upward from a fist."""
        mcp = landmarks[THUMB_MCP]
        ip = landmarks[THUMB_IP]
        tip = landmarks[THUMB_TIP]
        index = landmarks[INDEX_MCP]

        # Image coordinates have their origin at the top-left.
        points_upward = (
            tip.y < mcp.y - self.vertical_margin
            and tip.y < ip.y
        )

        tip_distance = (
            (tip.x - index.x) ** 2
            + (tip.y - index.y) ** 2
        ) ** 0.5

        ip_distance = (
            (ip.x - index.x) ** 2
            + (ip.y - index.y) ** 2
        ) ** 0.5

        thumb_extended = (
            tip_distance > ip_distance * self.extension_ratio
        )

        return points_upward and thumb_extended


class MediaPipeThumbDetector:
    """Detect left and right raised thumbs from camera frames."""

    def __init__(
        self,
        model_path: str = DEFAULT_MODEL,
        stable_frames: int = 5,
        detection_confidence: float = 0.7,
    ) -> None:
        """Initialize MediaPipe hand detection."""
        if stable_frames < 1:
            raise ValueError("stable_frames must be positive")

        path = Path(model_path)

        if not path.exists():
            download_atomic(
                HAND_MODEL_URL,
                str(path),
                timeout=30.0,
            )

        options = HandLandmarkerOptions(
            base_options=BaseOptions(
                model_asset_path=str(path)
            ),
            running_mode=RunningMode.VIDEO,
            num_hands=2,
            min_hand_detection_confidence=detection_confidence,
            min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )

        self._landmarker = HandLandmarker.create_from_options(
            options
        )
        self._classifier = ThumbClassifier()
        self._history: dict[str, deque[bool]] = {
            "Left": deque(maxlen=stable_frames),
            "Right": deque(maxlen=stable_frames),
        }
        self._timestamp_ms = 0
        self._cv2 = cv2
        self._mp = mp

    def process(
        self,
        frame: Any,
        timestamp: float,
    ) -> HandObservation:
        """Analyze one camera frame."""
        rgb = self._cv2.cvtColor(
            frame,
            self._cv2.COLOR_BGR2RGB,
        )

        image = self._mp.Image(
            image_format=self._mp.ImageFormat.SRGB,
            data=rgb,
        )

        timestamp_ms = max(
            self._timestamp_ms + 1,
            int(timestamp * 1000),
        )
        self._timestamp_ms = timestamp_ms

        result = self._landmarker.detect_for_video(
            image,
            timestamp_ms,
        )

        current: dict[str, bool] = {}

        for landmarks, handedness in zip(
            result.hand_landmarks or [],
            result.handedness or [],
        ):
            if not handedness:
                continue

            label = handedness[0].category_name

            if label not in self._history:
                continue

            current[label] = self._classifier.classify(
                landmarks
            )

        for label, history in self._history.items():
            if label in current:
                history.append(current[label])
            else:
                history.clear()

        left = self._is_stable("Left")
        right = self._is_stable("Right")

        return HandObservation(
            left_thumb_up=left,
            right_thumb_up=right,
        )

    def _is_stable(self, label: str) -> bool:
        """Check whether the recent frames agree."""
        history = self._history[label]

        if not history:
            return False

        if len(history) < history.maxlen:
            return False

        return sum(history) >= (len(history) // 2 + 1)

    def close(self) -> None:
        """Release MediaPipe resources."""
        self._landmarker.close()
