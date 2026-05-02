from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class Landmark:
    x: float
    y: float
    z: float = 0.0


@dataclass(frozen=True, slots=True)
class HandFrame:
    landmarks: list[Landmark]
    handedness: str
    confidence: float
    frame_width: int
    frame_height: int
    timestamp: float
    raw_landmarks: Any = None


@dataclass(frozen=True, slots=True)
class GestureEvent:
    name: str
    value: int | None = None


class GestureNames:
    LEFT_CLICK = "left_click"
    RIGHT_CLICK = "right_click"
    DOUBLE_CLICK = "double_click"
    DRAG_START = "drag_start"
    DRAG_END = "drag_end"
    SCROLL = "scroll"
    TOGGLE_PAUSE = "toggle_pause"
