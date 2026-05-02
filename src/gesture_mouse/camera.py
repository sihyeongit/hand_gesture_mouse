from __future__ import annotations

from .config import CameraConfig


class CameraStream:
    def __init__(self, config: CameraConfig) -> None:
        import cv2

        self._cv2 = cv2
        backend = cv2.CAP_DSHOW if hasattr(cv2, "CAP_DSHOW") else 0
        self._capture = cv2.VideoCapture(config.index, backend)
        self._capture.set(cv2.CAP_PROP_FRAME_WIDTH, config.width)
        self._capture.set(cv2.CAP_PROP_FRAME_HEIGHT, config.height)
        self._mirror = config.mirror
        if not self._capture.isOpened():
            raise RuntimeError(f"Could not open camera index {config.index}.")

    def read(self):
        ok, frame = self._capture.read()
        if not ok or frame is None:
            raise RuntimeError("Could not read a frame from the camera.")
        if self._mirror:
            frame = self._cv2.flip(frame, 1)
        return frame

    def release(self) -> None:
        self._capture.release()

