import unittest

from gesture_mouse.config import ActiveArea
from gesture_mouse.geometry import (
    cursor_anchor,
    distance,
    map_landmark_to_screen,
)
from gesture_mouse.types import Landmark


class GeometryTests(unittest.TestCase):
    def test_distance_uses_xyz(self):
        self.assertAlmostEqual(
            distance(Landmark(0, 0, 0), Landmark(3, 4, 12)),
            13.0,
        )

    def test_maps_active_area_to_screen_edges(self):
        area = ActiveArea(left=0.25, right=0.75, top=0.25, bottom=0.75)
        self.assertEqual(
            map_landmark_to_screen(Landmark(0.25, 0.25), (1000, 500), area),
            (0, 0),
        )
        self.assertEqual(
            map_landmark_to_screen(Landmark(0.75, 0.75), (1000, 500), area),
            (999, 499),
        )

    def test_edge_guard_keeps_pointer_inside_corners(self):
        area = ActiveArea()
        self.assertEqual(
            map_landmark_to_screen(
                Landmark(0, 0), (100, 100), area, edge_guard_px=2
            ),
            (2, 2),
        )

    def test_cursor_anchor_uses_palm_center_average(self):
        landmarks = [Landmark(0, 0) for _ in range(21)]
        landmarks[5] = Landmark(0.2, 0.4)
        landmarks[9] = Landmark(0.4, 0.4)
        landmarks[13] = Landmark(0.6, 0.6)
        landmarks[17] = Landmark(0.8, 0.6)
        anchor = cursor_anchor(landmarks, "palm_center")
        self.assertAlmostEqual(anchor.x, 0.5)
        self.assertAlmostEqual(anchor.y, 0.5)

    def test_cursor_anchor_can_use_pinky_mcp(self):
        landmarks = [Landmark(0, 0) for _ in range(21)]
        landmarks[17] = Landmark(0.8, 0.6)
        self.assertEqual(cursor_anchor(landmarks, "pinky_mcp"), Landmark(0.8, 0.6))


if __name__ == "__main__":
    unittest.main()
