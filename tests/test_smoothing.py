import unittest

from gesture_mouse.smoothing import ExponentialSmoother


class SmoothingTests(unittest.TestCase):
    def test_first_point_passes_through(self):
        smoother = ExponentialSmoother(0.25)
        self.assertEqual(smoother.update((100, 80)), (100, 80))

    def test_subsequent_points_are_smoothed(self):
        smoother = ExponentialSmoother(0.5)
        smoother.update((0, 0))
        self.assertEqual(smoother.update((100, 50)), (50, 25))

    def test_reset_forgets_previous_point(self):
        smoother = ExponentialSmoother(0.5)
        smoother.update((0, 0))
        smoother.reset()
        self.assertEqual(smoother.update((100, 50)), (100, 50))

    def test_update_can_override_alpha(self):
        smoother = ExponentialSmoother(0.5)
        smoother.update((0, 0))
        self.assertEqual(smoother.update((100, 50), alpha=0.1), (10, 5))


if __name__ == "__main__":
    unittest.main()
