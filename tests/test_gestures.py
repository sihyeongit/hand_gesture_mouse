import unittest

from gesture_mouse.config import GestureConfig
from gesture_mouse.gestures import GestureRecognizer
from gesture_mouse.types import GestureNames, HandFrame, Landmark


class GestureTests(unittest.TestCase):
    def test_left_click_on_short_index_pinch_release(self):
        recognizer = GestureRecognizer(GestureConfig())
        recognizer.update(_hand(index_pinched=True), 0.0)
        events = recognizer.update(_hand(index_pinched=False), 0.15)
        self.assertEqual([event.name for event in events], [GestureNames.LEFT_CLICK])

    def test_fast_two_index_pinches_allow_double_click(self):
        recognizer = GestureRecognizer(GestureConfig(left_click_cooldown_sec=0.12))
        recognizer.update(_hand(index_pinched=True), 0.0)
        first = recognizer.update(_hand(index_pinched=False), 0.08)
        recognizer.update(_hand(index_pinched=True), 0.16)
        second = recognizer.update(_hand(index_pinched=False), 0.25)
        self.assertEqual([event.name for event in first], [GestureNames.LEFT_CLICK])
        self.assertEqual([event.name for event in second], [GestureNames.LEFT_CLICK])

    def test_double_click_on_index_and_middle_pinch_release(self):
        recognizer = GestureRecognizer(GestureConfig())
        recognizer.update(_hand(index_pinched=True, middle_pinched=True), 0.0)
        events = recognizer.update(
            _hand(index_pinched=False, middle_pinched=False),
            0.2,
        )
        self.assertEqual([event.name for event in events], [GestureNames.DOUBLE_CLICK])

    def test_double_pinch_suppresses_single_clicks(self):
        recognizer = GestureRecognizer(GestureConfig())
        recognizer.update(_hand(index_pinched=True), 0.0)
        recognizer.update(_hand(index_pinched=True, middle_pinched=True), 0.1)
        events = recognizer.update(
            _hand(index_pinched=False, middle_pinched=False),
            0.2,
        )
        self.assertEqual([event.name for event in events], [GestureNames.DOUBLE_CLICK])

    def test_tiny_left_click_jitter_is_debounced(self):
        recognizer = GestureRecognizer(GestureConfig(left_click_cooldown_sec=0.12))
        recognizer.update(_hand(index_pinched=True), 0.0)
        first = recognizer.update(_hand(index_pinched=False), 0.08)
        recognizer.update(_hand(index_pinched=True), 0.11)
        second = recognizer.update(_hand(index_pinched=False), 0.15)
        self.assertEqual([event.name for event in first], [GestureNames.LEFT_CLICK])
        self.assertEqual(second, [])

    def test_drag_starts_after_hold_and_ends_on_release(self):
        recognizer = GestureRecognizer(GestureConfig(drag_hold_sec=0.4))
        recognizer.update(_hand(index_pinched=True), 0.0)
        events = recognizer.update(_hand(index_pinched=True), 0.45)
        self.assertEqual([event.name for event in events], [GestureNames.DRAG_START])
        events = recognizer.update(_hand(index_pinched=False), 0.5)
        self.assertEqual([event.name for event in events], [GestureNames.DRAG_END])

    def test_right_click_on_middle_pinch_release(self):
        recognizer = GestureRecognizer(GestureConfig())
        recognizer.update(_hand(middle_pinched=True), 0.0)
        events = recognizer.update(_hand(middle_pinched=False), 0.15)
        self.assertEqual([event.name for event in events], [GestureNames.RIGHT_CLICK])

    def test_middle_pinch_does_not_click_when_index_pinch_joins(self):
        recognizer = GestureRecognizer(GestureConfig())
        recognizer.update(_hand(middle_pinched=True), 0.0)
        events = recognizer.update(
            _hand(index_pinched=True, middle_pinched=True),
            0.1,
        )
        self.assertEqual(events, [])

    def test_open_palm_toggles_pause_once_per_hold(self):
        recognizer = GestureRecognizer(
            GestureConfig(
                pause_gesture_enabled=True,
                pause_gesture="open_palm",
                pause_hold_sec=1.0,
            )
        )
        recognizer.update(_hand(open_palm=True), 0.0)
        events = recognizer.update(_hand(open_palm=True), 1.05)
        self.assertEqual([event.name for event in events], [GestureNames.TOGGLE_PAUSE])
        events = recognizer.update(_hand(open_palm=True), 2.5)
        self.assertEqual(events, [])

    def test_fist_toggles_pause_once_per_hold(self):
        recognizer = GestureRecognizer(
            GestureConfig(
                pause_gesture_enabled=True,
                pause_gesture="fist",
                pause_hold_sec=0.8,
            )
        )
        recognizer.update(_hand(fist=True), 0.0)
        events = recognizer.update(_hand(fist=True), 0.85)
        self.assertEqual([event.name for event in events], [GestureNames.TOGGLE_PAUSE])
        events = recognizer.update(_hand(fist=True), 2.0)
        self.assertEqual(events, [])

    def test_fist_snapshot_is_set(self):
        recognizer = GestureRecognizer(GestureConfig(pause_gesture_enabled=False))
        recognizer.update(_hand(fist=True), 0.0)
        self.assertTrue(recognizer.snapshot.fist)

    def test_fist_pause_suppresses_clicks(self):
        recognizer = GestureRecognizer(
            GestureConfig(
                pause_gesture_enabled=True,
                pause_gesture="fist",
                pause_hold_sec=0.8,
            )
        )
        recognizer.update(_hand(fist=True), 0.0)
        events = recognizer.update(_hand(fist=True), 0.85)
        self.assertEqual([event.name for event in events], [GestureNames.TOGGLE_PAUSE])
        events = recognizer.update(_hand(fist=False), 0.95)
        self.assertEqual(events, [])

    def test_open_palm_does_not_pause_when_gesture_disabled(self):
        recognizer = GestureRecognizer(
            GestureConfig(pause_gesture_enabled=False, pause_hold_sec=1.0)
        )
        recognizer.update(_hand(open_palm=True), 0.0)
        events = recognizer.update(_hand(open_palm=True), 1.05)
        self.assertEqual(events, [])

    def test_scroll_emits_signed_amount(self):
        recognizer = GestureRecognizer(
            GestureConfig(scroll_deadzone=0.01, scroll_sensitivity=1000)
        )
        recognizer.update(_hand(scroll=True, scroll_y=0.4), 0.0)
        events = recognizer.update(_hand(scroll=True, scroll_y=0.36), 0.1)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].name, GestureNames.SCROLL)
        self.assertGreater(events[0].value, 0)


def _hand(
    *,
    index_pinched: bool = False,
    middle_pinched: bool = False,
    open_palm: bool = False,
    fist: bool = False,
    scroll: bool = False,
    scroll_y: float = 0.35,
) -> HandFrame:
    landmarks = [Landmark(0.5, 0.7) for _ in range(21)]
    landmarks[0] = Landmark(0.5, 0.75)
    landmarks[5] = Landmark(0.42, 0.55)
    landmarks[9] = Landmark(0.5, 0.52)
    landmarks[17] = Landmark(0.58, 0.55)
    landmarks[4] = Landmark(0.35, 0.55)

    _set_finger(landmarks, tip=8, pip=6, extended=True, y=0.32)
    _set_finger(landmarks, tip=12, pip=10, extended=False, y=0.62)
    _set_finger(landmarks, tip=16, pip=14, extended=False, y=0.62)
    _set_finger(landmarks, tip=20, pip=18, extended=False, y=0.62)

    if index_pinched:
        landmarks[4] = Landmark(0.48, 0.35)
        landmarks[8] = Landmark(0.5, 0.35)
    if middle_pinched:
        landmarks[4] = Landmark(0.48, 0.38)
        landmarks[12] = Landmark(0.5, 0.38)
    if index_pinched and middle_pinched:
        landmarks[4] = Landmark(0.5, 0.365)
        landmarks[8] = Landmark(0.48, 0.35)
        landmarks[12] = Landmark(0.52, 0.38)
    if open_palm:
        _set_finger(landmarks, tip=8, pip=6, extended=True, y=0.28)
        _set_finger(landmarks, tip=12, pip=10, extended=True, y=0.27)
        _set_finger(landmarks, tip=16, pip=14, extended=True, y=0.3)
        _set_finger(landmarks, tip=20, pip=18, extended=True, y=0.33)
        landmarks[4] = Landmark(0.28, 0.45)
    if fist:
        _set_finger(landmarks, tip=8, pip=6, extended=False, y=0.62)
        _set_finger(landmarks, tip=12, pip=10, extended=False, y=0.63)
        _set_finger(landmarks, tip=16, pip=14, extended=False, y=0.64)
        _set_finger(landmarks, tip=20, pip=18, extended=False, y=0.65)
        landmarks[4] = Landmark(0.45, 0.62)
    if scroll:
        _set_finger(landmarks, tip=8, pip=6, extended=True, y=scroll_y)
        _set_finger(landmarks, tip=12, pip=10, extended=True, y=scroll_y)
        _set_finger(landmarks, tip=16, pip=14, extended=False, y=0.66)
        _set_finger(landmarks, tip=20, pip=18, extended=False, y=0.67)
        landmarks[4] = Landmark(0.25, 0.55)

    return HandFrame(
        landmarks=landmarks,
        handedness="Right",
        confidence=0.99,
        frame_width=1280,
        frame_height=720,
        timestamp=0.0,
    )


def _set_finger(
    landmarks: list[Landmark],
    *,
    tip: int,
    pip: int,
    extended: bool,
    y: float,
) -> None:
    landmarks[pip] = Landmark(landmarks[pip].x, y + 0.08 if extended else y - 0.08)
    landmarks[tip] = Landmark(landmarks[tip].x, y)


if __name__ == "__main__":
    unittest.main()
