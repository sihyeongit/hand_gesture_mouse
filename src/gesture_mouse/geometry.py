from __future__ import annotations

from .config import ActiveArea
from .types import Landmark


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def distance(a: Landmark, b: Landmark) -> float:
    dx = a.x - b.x
    dy = a.y - b.y
    dz = a.z - b.z
    return (dx * dx + dy * dy + dz * dz) ** 0.5


def map_landmark_to_screen(
    landmark: Landmark,
    screen_size: tuple[int, int],
    active_area: ActiveArea,
    sensitivity: float = 1.0,
    edge_guard_px: int = 0,
) -> tuple[int, int]:
    area = active_area.normalized()
    width, height = screen_size

    x = clamp(landmark.x, area.left, area.right)
    y = clamp(landmark.y, area.top, area.bottom)
    norm_x = (x - area.left) / (area.right - area.left)
    norm_y = (y - area.top) / (area.bottom - area.top)

    norm_x = clamp(0.5 + (norm_x - 0.5) * sensitivity, 0.0, 1.0)
    norm_y = clamp(0.5 + (norm_y - 0.5) * sensitivity, 0.0, 1.0)

    guard = max(0, edge_guard_px)
    max_x = max(guard, width - 1 - guard)
    max_y = max(guard, height - 1 - guard)
    screen_x = round(guard + norm_x * max(0, max_x - guard))
    screen_y = round(guard + norm_y * max(0, max_y - guard))
    return int(screen_x), int(screen_y)


def palm_size(landmarks: list[Landmark]) -> float:
    if len(landmarks) < 18:
        return 0.1
    wrist_to_middle = distance(landmarks[0], landmarks[9])
    index_to_pinky = distance(landmarks[5], landmarks[17])
    return max(wrist_to_middle, index_to_pinky, 0.05)


def cursor_anchor(landmarks: list[Landmark], anchor: str) -> Landmark:
    if not landmarks:
        return Landmark(0.5, 0.5)

    anchors = {
        "index_tip": [8],
        "index_mcp": [5],
        "middle_mcp": [9],
        "ring_mcp": [13],
        "pinky_mcp": [17],
        "palm_center": [5, 9, 13, 17],
    }
    indexes = anchors.get(anchor, anchors["palm_center"])
    points = [landmarks[index] for index in indexes if index < len(landmarks)]
    if not points:
        return landmarks[min(8, len(landmarks) - 1)]

    count = len(points)
    return Landmark(
        x=sum(point.x for point in points) / count,
        y=sum(point.y for point in points) / count,
        z=sum(point.z for point in points) / count,
    )
