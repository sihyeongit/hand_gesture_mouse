from __future__ import annotations

from dataclasses import dataclass

from .config import GestureConfig
from .geometry import distance, palm_size
from .types import GestureEvent, GestureNames, HandFrame, Landmark


THUMB_TIP = 4
INDEX_TIP = 8
MIDDLE_TIP = 12
RING_TIP = 16
PINKY_TIP = 20

INDEX_PIP = 6
MIDDLE_PIP = 10
RING_PIP = 14
PINKY_PIP = 18


@dataclass(slots=True)
class GestureSnapshot:
    mode: str = "idle"
    fist: bool = False
    index_pinch: bool = False
    middle_pinch: bool = False
    double_pinch: bool = False
    pause_pose: bool = False
    open_palm: bool = False


class GestureRecognizer:
    def __init__(self, config: GestureConfig) -> None:
        self.config = config
        self._index_pinching = False
        self._index_pinch_started = 0.0
        self._dragging = False
        self._middle_pinching = False
        self._double_pinching = False
        self._last_left_click_time = -999.0
        self._last_right_click_time = -999.0
        self._last_double_click_time = -999.0
        self._open_palm_started: float | None = None
        self._open_palm_armed = True
        self._last_scroll_anchor: float | None = None
        self.snapshot = GestureSnapshot()

    def reset(self) -> list[GestureEvent]:
        events: list[GestureEvent] = []
        if self._dragging:
            events.append(GestureEvent(GestureNames.DRAG_END))
        self._index_pinching = False
        self._dragging = False
        self._middle_pinching = False
        self._double_pinching = False
        self._open_palm_started = None
        self._open_palm_armed = True
        self._last_scroll_anchor = None
        self.snapshot = GestureSnapshot()
        return events

    def update(self, hand: HandFrame | None, now: float) -> list[GestureEvent]:
        if hand is None or len(hand.landmarks) < 21:
            return self.reset()

        landmarks = hand.landmarks
        open_palm = self._is_open_palm(landmarks, False, False)
        fist = self._is_fist(landmarks)
        pause_pose = self._is_pause_pose(open_palm, fist)
        scale = palm_size(landmarks)
        index_ratio = distance(landmarks[THUMB_TIP], landmarks[INDEX_TIP]) / scale
        middle_ratio = distance(landmarks[THUMB_TIP], landmarks[MIDDLE_TIP]) / scale
        index_candidate = False
        middle_candidate = False
        if not pause_pose:
            index_candidate = self._hysteresis(
                self._index_pinching or self._double_pinching,
                index_ratio,
                self.config.pinch_threshold,
            )
            middle_candidate = self._hysteresis(
                self._middle_pinching or self._double_pinching,
                middle_ratio,
                self.config.pinch_threshold,
            )
        double_pinch = self._is_double_pinch(
            index_candidate,
            middle_candidate,
            index_ratio,
            middle_ratio,
        ) and not self._dragging
        index_pinch, middle_pinch = False, False
        if not double_pinch:
            index_pinch, middle_pinch = self._resolve_competing_pinches(
                index_candidate,
                middle_candidate,
                index_ratio,
                middle_ratio,
            )
        scroll_mode = (
            self._is_extended(landmarks, INDEX_TIP, INDEX_PIP)
            and self._is_extended(landmarks, MIDDLE_TIP, MIDDLE_PIP)
            and not self._is_extended(landmarks, RING_TIP, RING_PIP)
            and not self._is_extended(landmarks, PINKY_TIP, PINKY_PIP)
            and not double_pinch
            and not index_pinch
            and not middle_pinch
            and not pause_pose
            and not open_palm
        )

        events: list[GestureEvent] = []
        events.extend(self._update_pause(pause_pose, now))
        double_events = self._update_double_pinch(double_pinch, now)
        events.extend(double_events)
        if not double_pinch and not double_events:
            events.extend(self._update_index_pinch(index_pinch, now))
            events.extend(self._update_middle_pinch(middle_pinch, index_pinch, now))
        events.extend(self._update_scroll(scroll_mode, landmarks, now))

        mode = "idle"
        if self._dragging:
            mode = "drag"
        elif pause_pose:
            mode = "pause_pose"
        elif double_pinch:
            mode = "double_pinch"
        elif scroll_mode:
            mode = "scroll"
        elif index_pinch:
            mode = "index_pinch"
        elif middle_pinch:
            mode = "middle_pinch"
        elif open_palm:
            mode = "open_palm"

        self.snapshot = GestureSnapshot(
            mode=mode,
            fist=fist,
            index_pinch=index_pinch,
            middle_pinch=middle_pinch,
            double_pinch=double_pinch,
            pause_pose=pause_pose,
            open_palm=open_palm,
        )
        return events

    def _hysteresis(self, currently_pinching: bool, ratio: float, start: float) -> bool:
        if currently_pinching:
            return ratio <= self.config.pinch_release_threshold
        return ratio <= start

    @staticmethod
    def _resolve_competing_pinches(
        index_candidate: bool,
        middle_candidate: bool,
        index_ratio: float,
        middle_ratio: float,
    ) -> tuple[bool, bool]:
        if not (index_candidate and middle_candidate):
            return index_candidate, middle_candidate
        if middle_ratio < index_ratio * 0.92:
            return False, True
        return True, False

    @staticmethod
    def _is_double_pinch(
        index_candidate: bool,
        middle_candidate: bool,
        index_ratio: float,
        middle_ratio: float,
    ) -> bool:
        if not (index_candidate and middle_candidate):
            return False
        larger = max(index_ratio, middle_ratio)
        smaller = min(index_ratio, middle_ratio)
        if larger <= 0:
            return False
        return smaller / larger >= 0.65

    def _update_index_pinch(self, pinching: bool, now: float) -> list[GestureEvent]:
        events: list[GestureEvent] = []
        if pinching and not self._index_pinching:
            self._index_pinching = True
            self._index_pinch_started = now
            return events

        if pinching and self._index_pinching:
            held_for = now - self._index_pinch_started
            if not self._dragging and held_for >= self.config.drag_hold_sec:
                self._dragging = True
                events.append(GestureEvent(GestureNames.DRAG_START))
            return events

        if not pinching and self._index_pinching:
            self._index_pinching = False
            if self._dragging:
                self._dragging = False
                events.append(GestureEvent(GestureNames.DRAG_END))
            elif now - self._last_left_click_time >= (
                self.config.left_click_cooldown_sec
            ):
                self._last_left_click_time = now
                events.append(GestureEvent(GestureNames.LEFT_CLICK))
        return events

    def _update_double_pinch(self, pinching: bool, now: float) -> list[GestureEvent]:
        events: list[GestureEvent] = []
        if pinching and not self._double_pinching:
            self._double_pinching = True
            self._index_pinching = False
            self._middle_pinching = False
            return events

        if not pinching and self._double_pinching:
            self._double_pinching = False
            if now - self._last_double_click_time >= (
                self.config.double_click_cooldown_sec
            ):
                self._last_double_click_time = now
                events.append(GestureEvent(GestureNames.DOUBLE_CLICK))
        return events

    def _update_middle_pinch(
        self, pinching: bool, index_pinching: bool, now: float
    ) -> list[GestureEvent]:
        events: list[GestureEvent] = []
        active = pinching and not index_pinching
        if active and not self._middle_pinching:
            self._middle_pinching = True
            return events

        if not active and self._middle_pinching:
            self._middle_pinching = False
            if (
                not index_pinching
                and now - self._last_right_click_time >= self.config.click_cooldown_sec
            ):
                self._last_right_click_time = now
                events.append(GestureEvent(GestureNames.RIGHT_CLICK))
        return events

    def _update_pause(self, pause_pose: bool, now: float) -> list[GestureEvent]:
        if not self.config.pause_gesture_enabled:
            self._open_palm_started = None
            self._open_palm_armed = True
            return []

        if not pause_pose:
            self._open_palm_started = None
            self._open_palm_armed = True
            return []

        if self._open_palm_started is None:
            self._open_palm_started = now
            return []

        held_for = now - self._open_palm_started
        if self._open_palm_armed and held_for >= self.config.pause_hold_sec:
            self._open_palm_armed = False
            return [GestureEvent(GestureNames.TOGGLE_PAUSE)]
        return []

    def _is_pause_pose(self, open_palm: bool, fist: bool) -> bool:
        gesture = self.config.pause_gesture.lower()
        if gesture == "open_palm":
            return open_palm
        if gesture == "fist":
            return fist
        return False

    def _update_scroll(
        self, scroll_mode: bool, landmarks: list[Landmark], now: float
    ) -> list[GestureEvent]:
        del now
        if not scroll_mode:
            self._last_scroll_anchor = None
            return []

        anchor = (landmarks[INDEX_TIP].y + landmarks[MIDDLE_TIP].y) / 2.0
        if self._last_scroll_anchor is None:
            self._last_scroll_anchor = anchor
            return []

        delta = anchor - self._last_scroll_anchor
        self._last_scroll_anchor = anchor
        if abs(delta) < self.config.scroll_deadzone:
            return []

        amount = int(round(-delta * self.config.scroll_sensitivity))
        if amount == 0:
            return []
        return [GestureEvent(GestureNames.SCROLL, amount)]

    def _is_open_palm(
        self, landmarks: list[Landmark], index_pinch: bool, middle_pinch: bool
    ) -> bool:
        extended = [
            self._is_extended(landmarks, INDEX_TIP, INDEX_PIP),
            self._is_extended(landmarks, MIDDLE_TIP, MIDDLE_PIP),
            self._is_extended(landmarks, RING_TIP, RING_PIP),
            self._is_extended(landmarks, PINKY_TIP, PINKY_PIP),
        ]
        return all(extended) and not index_pinch and not middle_pinch

    def _is_fist(self, landmarks: list[Landmark]) -> bool:
        folded = [
            self._is_folded(landmarks, INDEX_TIP, INDEX_PIP),
            self._is_folded(landmarks, MIDDLE_TIP, MIDDLE_PIP),
            self._is_folded(landmarks, RING_TIP, RING_PIP),
            self._is_folded(landmarks, PINKY_TIP, PINKY_PIP),
        ]
        return all(folded)

    @staticmethod
    def _is_extended(landmarks: list[Landmark], tip_index: int, pip_index: int) -> bool:
        return landmarks[tip_index].y < landmarks[pip_index].y - 0.015

    @staticmethod
    def _is_folded(landmarks: list[Landmark], tip_index: int, pip_index: int) -> bool:
        return landmarks[tip_index].y > landmarks[pip_index].y + 0.025
