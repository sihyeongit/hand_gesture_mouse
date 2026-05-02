from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
import json
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class CameraConfig:
    index: int = 0
    width: int = 1280
    height: int = 720
    mirror: bool = True


@dataclass(slots=True)
class TrackingConfig:
    max_num_hands: int = 1
    min_detection_confidence: float = 0.65
    min_hand_presence_confidence: float = 0.65
    min_tracking_confidence: float = 0.65
    model_path: str = "models/hand_landmarker.task"
    model_url: str = (
        "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
        "hand_landmarker/float16/1/hand_landmarker.task"
    )
    auto_download_model: bool = True


@dataclass(slots=True)
class ActiveArea:
    left: float = 0.12
    right: float = 0.88
    top: float = 0.12
    bottom: float = 0.88

    def normalized(self) -> "ActiveArea":
        left = _clamp(self.left, 0.0, 0.95)
        right = _clamp(self.right, 0.05, 1.0)
        top = _clamp(self.top, 0.0, 0.95)
        bottom = _clamp(self.bottom, 0.05, 1.0)
        if right <= left:
            left, right = 0.12, 0.88
        if bottom <= top:
            top, bottom = 0.12, 0.88
        return ActiveArea(left=left, right=right, top=top, bottom=bottom)


@dataclass(slots=True)
class MappingConfig:
    cursor_anchor: str = "palm_center"
    lock_cursor_while_scrolling: bool = False
    pinch_smoothing_alpha: float = 0.12
    active_area: ActiveArea = field(default_factory=ActiveArea)
    sensitivity: float = 1.0
    smoothing_alpha: float = 0.32


@dataclass(slots=True)
class GestureConfig:
    pause_gesture_enabled: bool = False
    pause_gesture: str = "fist"
    pinch_threshold: float = 0.38
    pinch_release_threshold: float = 0.52
    left_click_cooldown_sec: float = 0.25
    double_click_cooldown_sec: float = 0.35
    click_cooldown_sec: float = 0.35
    drag_hold_sec: float = 0.4
    pause_hold_sec: float = 0.8
    scroll_deadzone: float = 0.012
    scroll_sensitivity: float = 1450.0


@dataclass(slots=True)
class MouseConfig:
    backend: str = "pynput"
    edge_guard_px: int = 2
    move_duration_sec: float = 0.0
    failsafe: bool = True


@dataclass(slots=True)
class UIConfig:
    show_overlay: bool = True
    max_fps: int = 30


@dataclass(slots=True)
class AppConfig:
    camera: CameraConfig = field(default_factory=CameraConfig)
    tracking: TrackingConfig = field(default_factory=TrackingConfig)
    mapping: MappingConfig = field(default_factory=MappingConfig)
    gestures: GestureConfig = field(default_factory=GestureConfig)
    mouse: MouseConfig = field(default_factory=MouseConfig)
    ui: UIConfig = field(default_factory=UIConfig)


def load_config(path: str | Path) -> AppConfig:
    config_path = Path(path)
    if not config_path.exists():
        return AppConfig()

    with config_path.open("r", encoding="utf-8") as handle:
        raw = json.load(handle)
    return app_config_from_dict(raw)


def save_config(config: AppConfig, path: str | Path) -> None:
    config_path = Path(path)
    with config_path.open("w", encoding="utf-8") as handle:
        json.dump(asdict(config), handle, indent=2)
        handle.write("\n")


def app_config_from_dict(raw: dict[str, Any]) -> AppConfig:
    if not isinstance(raw, dict):
        raw = {}
    defaults = AppConfig()
    camera = _dataclass_from_dict(CameraConfig, defaults.camera, raw.get("camera", {}))
    tracking = _dataclass_from_dict(
        TrackingConfig, defaults.tracking, raw.get("tracking", {})
    )

    mapping_raw = raw.get("mapping", {})
    if not isinstance(mapping_raw, dict):
        mapping_raw = {}
    active_area = _dataclass_from_dict(
        ActiveArea, defaults.mapping.active_area, mapping_raw.get("active_area", {})
    ).normalized()
    mapping = MappingConfig(
        cursor_anchor=str(
            mapping_raw.get("cursor_anchor", defaults.mapping.cursor_anchor)
        ),
        lock_cursor_while_scrolling=bool(
            mapping_raw.get(
                "lock_cursor_while_scrolling",
                defaults.mapping.lock_cursor_while_scrolling,
            )
        ),
        pinch_smoothing_alpha=float(
            mapping_raw.get(
                "pinch_smoothing_alpha",
                defaults.mapping.pinch_smoothing_alpha,
            )
        ),
        active_area=active_area,
        sensitivity=float(mapping_raw.get("sensitivity", defaults.mapping.sensitivity)),
        smoothing_alpha=float(
            mapping_raw.get("smoothing_alpha", defaults.mapping.smoothing_alpha)
        ),
    )

    gestures = _dataclass_from_dict(
        GestureConfig, defaults.gestures, raw.get("gestures", {})
    )
    mouse = _dataclass_from_dict(MouseConfig, defaults.mouse, raw.get("mouse", {}))
    ui = _dataclass_from_dict(UIConfig, defaults.ui, raw.get("ui", {}))
    return AppConfig(
        camera=camera,
        tracking=tracking,
        mapping=mapping,
        gestures=gestures,
        mouse=mouse,
        ui=ui,
    )


def _dataclass_from_dict(cls: type[Any], defaults: Any, raw: dict[str, Any]) -> Any:
    if not isinstance(raw, dict):
        raw = {}
    values = asdict(defaults)
    allowed = {field.name for field in fields(cls)}
    values.update({key: value for key, value in raw.items() if key in allowed})
    return cls(**values)


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))
