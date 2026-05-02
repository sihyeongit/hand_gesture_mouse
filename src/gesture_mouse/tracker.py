from __future__ import annotations

import time

from .config import TrackingConfig
from .model_asset import ensure_model_file
from .types import HandFrame, Landmark


class HandTracker:
    def __init__(self, config: TrackingConfig) -> None:
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions
        from mediapipe.tasks.python import vision
        from mediapipe.tasks.python.vision.core import vision_task_running_mode

        self._mp = mp
        model_path = ensure_model_file(
            config.model_path,
            config.model_url,
            config.auto_download_model,
        )
        options = vision.HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(model_path)),
            running_mode=vision_task_running_mode.VisionTaskRunningMode.VIDEO,
            num_hands=config.max_num_hands,
            min_hand_detection_confidence=config.min_detection_confidence,
            min_hand_presence_confidence=config.min_hand_presence_confidence,
            min_tracking_confidence=config.min_tracking_confidence,
        )
        self._landmarker = vision.HandLandmarker.create_from_options(options)
        self._last_timestamp_ms = 0

    def process(self, frame) -> HandFrame | None:
        import cv2

        frame_height, frame_width = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = self._mp.Image(
            image_format=self._mp.ImageFormat.SRGB,
            data=rgb,
        )
        timestamp_ms = max(int(time.monotonic() * 1000), self._last_timestamp_ms + 1)
        self._last_timestamp_ms = timestamp_ms
        result = self._landmarker.detect_for_video(image, timestamp_ms)
        if not result.hand_landmarks:
            return None

        best_index = 0
        best_score = -1.0
        if result.handedness:
            for index, handedness in enumerate(result.handedness):
                score = float(handedness[0].score) if handedness else 0.0
                if score > best_score:
                    best_index = index
                    best_score = score

        raw_landmarks = result.hand_landmarks[best_index]
        handedness = "Unknown"
        confidence = 0.0
        if result.handedness and result.handedness[best_index]:
            classification = result.handedness[best_index][0]
            handedness = getattr(classification, "category_name", "Unknown")
            confidence = float(classification.score)

        landmarks = [
            Landmark(x=float(point.x), y=float(point.y), z=float(point.z))
            for point in raw_landmarks
        ]
        return HandFrame(
            landmarks=landmarks,
            handedness=handedness,
            confidence=confidence,
            frame_width=frame_width,
            frame_height=frame_height,
            timestamp=time.monotonic(),
            raw_landmarks=raw_landmarks,
        )

    def close(self) -> None:
        self._landmarker.close()
