from __future__ import annotations

from collections import deque
import time
from pathlib import Path

from .camera import CameraStream
from .config import AppConfig, save_config
from .geometry import cursor_anchor, map_landmark_to_screen
from .gestures import GestureRecognizer
from .mouse import MouseController
from .overlay import draw_overlay
from .smoothing import ExponentialSmoother
from .tracker import HandTracker
from .types import GestureNames


class GestureMouseApp:
    def __init__(
        self,
        config: AppConfig,
        config_path: str | Path = "config.json",
        show_overlay: bool | None = None,
    ) -> None:
        self.config = config
        self.config_path = Path(config_path)
        self.show_overlay = config.ui.show_overlay if show_overlay is None else show_overlay
        self.paused = False
        self._config_saved_message_until = 0.0

    def run(self) -> int:
        import cv2

        camera = CameraStream(self.config.camera)
        tracker = HandTracker(self.config.tracking)
        mouse = MouseController(self.config.mouse)
        recognizer = GestureRecognizer(self.config.gestures)
        smoother = ExponentialSmoother(self.config.mapping.smoothing_alpha)
        frame_times: deque[float] = deque(maxlen=30)
        min_frame_time = 1.0 / max(1, self.config.ui.max_fps)

        try:
            while True:
                loop_started = time.monotonic()
                frame = camera.read()
                hand = tracker.process(frame)
                now = time.monotonic()
                events = recognizer.update(hand, now)

                for event in events:
                    if event.name == GestureNames.TOGGLE_PAUSE:
                        self._toggle_pause(mouse, smoother)

                if hand is None:
                    smoother.reset()
                elif not self.paused:
                    target = map_landmark_to_screen(
                        cursor_anchor(
                            hand.landmarks,
                            self.config.mapping.cursor_anchor,
                        ),
                        mouse.screen_size,
                        self.config.mapping.active_area,
                        sensitivity=self.config.mapping.sensitivity,
                        edge_guard_px=self.config.mouse.edge_guard_px,
                    )
                    smoothing_alpha = self.config.mapping.smoothing_alpha
                    if recognizer.snapshot.mode in {
                        "index_pinch",
                        "middle_pinch",
                        "double_pinch",
                    }:
                        smoothing_alpha = self.config.mapping.pinch_smoothing_alpha
                    target = smoother.update(target, alpha=smoothing_alpha)
                    if (
                        recognizer.snapshot.mode != "scroll"
                        or not self.config.mapping.lock_cursor_while_scrolling
                    ):
                        mouse.move_to(*target)

                    for event in events:
                        if event.name != GestureNames.TOGGLE_PAUSE:
                            mouse.apply(event)

                frame_times.append(now)
                fps = _fps(frame_times)
                if self.show_overlay:
                    draw_overlay(
                        frame,
                        hand,
                        self.config.mapping.active_area,
                        self.paused,
                        recognizer.snapshot.mode,
                        events,
                        fps,
                        self.config.mapping.sensitivity,
                        now < self._config_saved_message_until,
                    )
                    cv2.imshow("Hand Gesture Mouse", frame)
                    key = cv2.waitKey(1) & 0xFF
                    if key in (27, ord("q")):
                        break
                    if key == ord("p"):
                        self._toggle_pause(mouse, smoother)
                    elif key in (ord("+"), ord("=")):
                        self._adjust_sensitivity(0.1)
                    elif key in (ord("-"), ord("_")):
                        self._adjust_sensitivity(-0.1)
                    elif key == ord("0"):
                        self.config.mapping.sensitivity = 1.0
                    elif key == ord("s"):
                        save_config(self.config, self.config_path)
                        self._config_saved_message_until = time.monotonic() + 1.5

                elapsed = time.monotonic() - loop_started
                if elapsed < min_frame_time:
                    time.sleep(min_frame_time - elapsed)
        finally:
            mouse.release_drag()
            tracker.close()
            camera.release()
            cv2.destroyAllWindows()
        return 0

    def _adjust_sensitivity(self, delta: float) -> None:
        next_value = self.config.mapping.sensitivity + delta
        self.config.mapping.sensitivity = round(max(0.3, min(5.0, next_value)), 2)

    def _toggle_pause(
        self,
        mouse: MouseController,
        smoother: ExponentialSmoother,
    ) -> None:
        if not self.paused:
            self.paused = True
            mouse.release_drag()
            smoother.reset()
            return

        self.paused = False


def _fps(frame_times: deque[float]) -> float:
    if len(frame_times) < 2:
        return 0.0
    elapsed = frame_times[-1] - frame_times[0]
    if elapsed <= 0:
        return 0.0
    return (len(frame_times) - 1) / elapsed
