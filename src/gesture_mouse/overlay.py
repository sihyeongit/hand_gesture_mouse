from __future__ import annotations

from .config import ActiveArea
from .types import GestureEvent, HandFrame


HAND_CONNECTIONS = [
    (0, 1),
    (1, 2),
    (2, 3),
    (3, 4),
    (0, 5),
    (5, 6),
    (6, 7),
    (7, 8),
    (5, 9),
    (9, 10),
    (10, 11),
    (11, 12),
    (9, 13),
    (13, 14),
    (14, 15),
    (15, 16),
    (13, 17),
    (17, 18),
    (18, 19),
    (19, 20),
    (0, 17),
]


def draw_overlay(
    frame,
    hand: HandFrame | None,
    active_area: ActiveArea,
    paused: bool,
    mode: str,
    events: list[GestureEvent],
    fps: float,
    sensitivity: float,
    saved: bool = False,
):
    import cv2

    height, width = frame.shape[:2]
    _draw_active_area(cv2, frame, active_area, width, height)
    if hand is not None:
        _draw_hand(cv2, frame, hand, width, height)

    status = "PAUSED" if paused else "ACTIVE"
    event_text = ",".join(event.name for event in events[-3:]) or "none"
    lines = [
        f"Status: {status}",
        f"Mode: {mode}",
        f"Events: {event_text}",
        f"FPS: {fps:.1f}",
        f"Sens: {sensitivity:.2f}",
        "fist 0.8s: pause/resume",
        "+/-: sensitivity    s: save    0: reset",
        "p: pause/resume    q/Esc: quit",
    ]
    if saved:
        lines.insert(0, "Saved config")
    for row, line in enumerate(lines):
        y = 28 + row * 26
        cv2.putText(
            frame,
            line,
            (14, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 0, 0),
            4,
            cv2.LINE_AA,
        )
        cv2.putText(
            frame,
            line,
            (14, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )
    return frame


def _draw_active_area(cv2, frame, area: ActiveArea, width: int, height: int) -> None:
    normalized = area.normalized()
    x1 = int(normalized.left * width)
    x2 = int(normalized.right * width)
    y1 = int(normalized.top * height)
    y2 = int(normalized.bottom * height)
    cv2.rectangle(frame, (x1, y1), (x2, y2), (30, 220, 80), 2)


def _draw_hand(cv2, frame, hand: HandFrame, width: int, height: int) -> None:
    points = [
        (int(landmark.x * width), int(landmark.y * height))
        for landmark in hand.landmarks
    ]
    for start, end in HAND_CONNECTIONS:
        cv2.line(frame, points[start], points[end], (255, 190, 60), 2, cv2.LINE_AA)
    for point in points:
        cv2.circle(frame, point, 4, (70, 255, 255), -1, cv2.LINE_AA)
