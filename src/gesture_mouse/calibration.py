from __future__ import annotations

from .camera import CameraStream
from .config import ActiveArea, AppConfig, save_config


def run_calibration(config: AppConfig, config_path: str) -> int:
    import cv2

    camera = CameraStream(config.camera)
    area = config.mapping.active_area.normalized()
    saved = False

    try:
        while True:
            frame = camera.read()
            _draw_calibration_overlay(cv2, frame, area)
            cv2.imshow("Hand Gesture Mouse Calibration", frame)
            key = cv2.waitKey(1) & 0xFF

            if key in (27, ord("q")):
                break
            if key in (ord("+"), ord("=")):
                area = _with_margin(area, 0.02)
            elif key in (ord("-"), ord("_")):
                area = _with_margin(area, -0.02)
            elif key == ord("r"):
                area = ActiveArea()
            elif key == ord("s"):
                config.mapping.active_area = area.normalized()
                save_config(config, config_path)
                print(f"Saved calibration to {config_path}")
                saved = True
                break
    finally:
        camera.release()
        cv2.destroyAllWindows()

    return 0 if saved else 1


def _with_margin(area: ActiveArea, delta: float) -> ActiveArea:
    margin_x = max(0.0, min(0.35, area.left + delta))
    margin_y = max(0.0, min(0.35, area.top + delta))
    return ActiveArea(
        left=margin_x,
        right=1.0 - margin_x,
        top=margin_y,
        bottom=1.0 - margin_y,
    ).normalized()


def _draw_calibration_overlay(cv2, frame, area: ActiveArea) -> None:
    height, width = frame.shape[:2]
    normalized = area.normalized()
    x1 = int(normalized.left * width)
    x2 = int(normalized.right * width)
    y1 = int(normalized.top * height)
    y2 = int(normalized.bottom * height)

    cv2.rectangle(frame, (x1, y1), (x2, y2), (30, 220, 80), 2)
    lines = [
        "Calibration",
        "+/-: resize active area",
        "r: reset    s: save    q/Esc: quit",
    ]
    for row, line in enumerate(lines):
        y = 32 + row * 28
        cv2.putText(
            frame,
            line,
            (16, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.72,
            (0, 0, 0),
            4,
            cv2.LINE_AA,
        )
        cv2.putText(
            frame,
            line,
            (16, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.72,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

